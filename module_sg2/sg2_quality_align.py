"""
SG2 - Face Quality, Alignment & Preprocessing
CS-477 SEECS CV Face-Off 2026 | Project 1: Automatic Class Attendance

Position in the pipeline:
    Camera -> SG1 Face Detection -> [SG2 Quality/Alignment] -> SG3 Recognition -> ...

V1 interface (see interface/SG2_V1_INTERFACE.md):
    INPUT : full frame (BGR uint8 numpy array) + one SG1 detection dict
            {"face_id", "bbox": [x, y, w, h], "confidence", "landmarks": optional 5 x [x, y]}
    OUTPUT: dict with "accepted" (bool), "reject_reasons" (list), "quality" metrics,
            "normalized_face" (112x112 BGR uint8, or None if rejected), alignment info.

What this module does, in order:
    1. Clean up the box from SG1 (clip to image, reject broken boxes).
    2. Find the eyes (and nose/mouth if possible) inside the face.
    3. Measure how tilted the face is (roll angle) and how much it is turned sideways (yaw).
    4. ROTATE + scale + crop the face so the eyes are level and always at the same place
       (this is "alignment" - it happens at run time for every face, for any tilt).
    5. Measure quality: size, blur, brightness, contrast, pose.
    6. Fix lighting (CLAHE) so dark/bright rooms look more alike.
    7. Decide ACCEPT or REJECT, with the reasons written down.
"""
import json
import math
import os
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# Standard 5-point face template used by ArcFace/InsightFace-style recognizers (112x112 output).
# Order: image-left eye, image-right eye, nose tip, image-left mouth corner, image-right mouth corner.
ARCFACE_TEMPLATE_112 = np.array(
    [[38.2946, 51.6963],
     [73.5318, 51.5014],
     [56.0252, 71.7366],
     [41.5493, 92.3655],
     [70.7299, 92.2041]], dtype=np.float32)

DEFAULT_CONFIG = {
    "name": "default",
    "output_size": 112,            # output face is output_size x output_size pixels
    "landmark_source": "auto",     # "auto" | "input" | "yunet_roi" | "haar_eyes" | "none"
    "align": True,                 # rotate/scale so eyes are level (False = plain crop)
    "crop_margin": 0.15,           # extra border when doing a plain crop (no alignment)
    "normalize": "clahe",          # "clahe" | "none"
    "min_face_size": 40,           # pixels (shorter side of SG1 box)
    "min_blur": 60.0,              # Laplacian variance on the 112x112 face; lower = blurrier
    "min_brightness": 40.0,        # mean gray level (0-255)
    "max_brightness": 215.0,
    "min_contrast": 20.0,          # std-dev of gray level
    "max_yaw_dev": 0.22,           # |nose position between eyes - 0.5|; 0 = looking straight
    "max_abs_roll": 60.0,          # degrees; we can rotate it back, but very extreme = suspicious
    "min_det_conf": 0.0,           # optionally reject weak SG1 detections
    "require_landmarks": False,    # reject if no eyes could be found
    "refine_passes": 0,            # 2-pass alignment: straighten, re-find landmarks upright, repeat
    "refine_min_roll": 8.0,        # only refine when the face is tilted more than this (degrees)
    "keep_rejected_faces": False,  # True = also return the crop for rejected faces (debugging)
    "yunet_model": "models/face_detection_yunet_2023mar.onnx",
}


def load_config(path_or_dict=None):
    cfg = dict(DEFAULT_CONFIG)
    if path_or_dict is None:
        return cfg
    if isinstance(path_or_dict, str):
        with open(path_or_dict, "r") as f:
            path_or_dict = json.load(f)
    cfg.update(path_or_dict)
    return cfg


def _similarity_from_two_points(src, dst):
    """Rotation + uniform scale + shift that maps 2 src points exactly onto 2 dst points."""
    (sx0, sy0), (sx1, sy1) = src
    (dx0, dy0), (dx1, dy1) = dst
    s_vec = complex(sx1 - sx0, sy1 - sy0)
    d_vec = complex(dx1 - dx0, dy1 - dy0)
    if abs(s_vec) < 1e-6:
        return None
    z = d_vec / s_vec                      # z = scale * e^(i*angle)
    a, b = z.real, z.imag
    tx = dx0 - (a * sx0 - b * sy0)
    ty = dy0 - (b * sx0 + a * sy0)
    return np.array([[a, -b, tx], [b, a, ty]], dtype=np.float64)


def transform_points(M, pts):
    pts = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
    return pts @ M[:, :2].T + M[:, 2]


class FaceQualityAligner:
    def __init__(self, config=None):
        self.cfg = load_config(config)
        self._yunet = None
        self._yunet_tried = False
        self._eye_cascade = None

    # ------------------------------------------------------------------ helpers
    def _get_yunet(self):
        if not self._yunet_tried:
            self._yunet_tried = True
            path = self.cfg["yunet_model"]
            if not os.path.isabs(path):
                path = os.path.join(HERE, path)
            if os.path.exists(path) and os.path.getsize(path) > 10000:
                try:
                    self._yunet = cv2.FaceDetectorYN.create(path, "", (320, 320), 0.5, 0.3, 20)
                except Exception as e:  # old OpenCV builds may not have FaceDetectorYN
                    print("[SG2] YuNet unavailable:", e)
        return self._yunet

    def _get_eye_cascade(self):
        if self._eye_cascade is None:
            candidates = []
            if hasattr(cv2, "data"):
                candidates.append(os.path.join(cv2.data.haarcascades, "haarcascade_eye.xml"))
            candidates += ["/usr/share/opencv4/haarcascades/haarcascade_eye.xml",  # Jetson / apt
                           "/usr/share/opencv/haarcascades/haarcascade_eye.xml"]
            for c in candidates:
                if os.path.exists(c):
                    self._eye_cascade = cv2.CascadeClassifier(c)
                    break
        return self._eye_cascade

    def _landmarks_yunet_roi(self, frame, box):
        """Run the small YuNet detector only on an enlarged area around SG1's box."""
        det = self._get_yunet()
        if det is None:
            return None
        x, y, w, h = box
        H, W = frame.shape[:2]
        pad = 0.5 * max(w, h)
        x0, y0 = int(max(0, x - pad)), int(max(0, y - pad))
        x1, y1 = int(min(W, x + w + pad)), int(min(H, y + h + pad))
        roi = frame[y0:y1, x0:x1]
        if roi.size == 0:
            return None
        # small faces: upscale the area so YuNet can see them
        scale = 1.0
        if max(w, h) < 80:
            scale = 80.0 / max(w, h, 1)
            roi = cv2.resize(roi, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        det.setInputSize((roi.shape[1], roi.shape[0]))
        _, faces = det.detect(roi)
        if faces is None or len(faces) == 0:
            return None
        cx, cy = x + w / 2.0, y + h / 2.0
        best, best_d = None, 1e18
        for f in faces:  # pick the face closest to SG1's box centre
            fx = f[0] / scale + x0 + f[2] / scale / 2
            fy = f[1] / scale + y0 + f[3] / scale / 2
            d = (fx - cx) ** 2 + (fy - cy) ** 2
            if d < best_d:
                best, best_d = f, d
        if best_d > (0.5 * max(w, h)) ** 2:
            return None
        pts = best[4:14].reshape(5, 2) / scale + np.array([x0, y0])
        return pts.astype(np.float32)

    def _landmarks_haar_eyes(self, frame, box):
        """Classic method: Haar eye detector in the upper part of the face. Returns 2 points."""
        casc = self._get_eye_cascade()
        if casc is None:
            return None
        x, y, w, h = [int(round(v)) for v in box]
        roi = frame[y:y + int(h * 0.65), x:x + w]
        if roi.size == 0:
            return None
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        scale = 1.0
        if w < 120:  # eye detector needs some pixels to work
            scale = 120.0 / max(w, 1)
            gray = cv2.resize(gray, None, fx=scale, fy=scale)
        gray = cv2.equalizeHist(gray)
        fw = gray.shape[1]
        eyes = casc.detectMultiScale(gray, 1.1, 4, minSize=(int(fw * 0.12), int(fw * 0.12)),
                                     maxSize=(int(fw * 0.45), int(fw * 0.45)))
        if len(eyes) < 2:
            return None
        centers = [((ex + ew / 2) / scale + x, (ey + eh / 2) / scale + y, ew * eh) for ex, ey, ew, eh in eyes]
        centers.sort(key=lambda c: -c[2])  # biggest first
        best = None
        for i in range(len(centers)):
            for j in range(i + 1, len(centers)):
                a, b = centers[i], centers[j]
                dist = math.hypot(a[0] - b[0], a[1] - b[1])
                if 0.25 * w < dist < 0.75 * w:  # two eyes should be a sensible distance apart
                    best = (a, b)
                    break
            if best:
                break
        if best is None:
            return None
        pts = sorted([best[0][:2], best[1][:2]], key=lambda p: p[0])  # image-left eye first
        return np.array(pts, dtype=np.float32)

    def _refine_upright(self, frame, box, pts):
        """Landmark detectors are less accurate on tilted faces. So: rotate a small area around
        the face until it is (roughly) upright, find the landmarks again there, and map them back."""
        x, y, w, h = box
        for _ in range(self.cfg["refine_passes"]):
            roll = self.roll_degrees(pts)
            if abs(roll) < self.cfg["refine_min_roll"]:
                break
            cx, cy = float(np.mean(pts[:2, 0])), float(np.mean(pts[:2, 1]))
            side = int(2.2 * max(w, h))
            A = cv2.getRotationMatrix2D((cx, cy), roll, 1.0)       # undo the tilt
            A[:, 2] += np.array([side / 2.0 - cx, side / 2.0 - cy])  # put face in the middle
            patch = cv2.warpAffine(frame, A, (side, side), borderMode=cv2.BORDER_REPLICATE)
            # box centre in patch: map SG1 box centre
            bc = transform_points(A, [[x + w / 2.0, y + h / 2.0]])[0]
            new = self._landmarks_yunet_roi(patch, (bc[0] - w / 2.0, bc[1] - h / 2.0, w, h))
            if new is None:
                break
            pts = transform_points(cv2.invertAffineTransform(A), new).astype(np.float32)
        return pts

    def find_landmarks(self, frame, box, detection):
        pts, method = self._find_landmarks_once(frame, box, detection)
        if pts is not None and len(pts) >= 5 and self.cfg["refine_passes"] > 0 and self._get_yunet() is not None:
            refined = self._refine_upright(frame, box, pts)
            if refined is not pts:
                return refined, method + "+upright_refine"
        return pts, method

    def _find_landmarks_once(self, frame, box, detection):
        src = self.cfg["landmark_source"]
        given = detection.get("landmarks")
        if src in ("auto", "input") and given is not None and len(given) >= 2:
            return np.asarray(given, dtype=np.float32).reshape(-1, 2), "input_landmarks"
        if src == "input":
            return None, "none"
        if src in ("auto", "yunet_roi"):
            pts = self._landmarks_yunet_roi(frame, box)
            if pts is not None:
                return pts, "yunet_roi"
            if src == "yunet_roi":
                return None, "none"
        if src in ("auto", "haar_eyes"):
            pts = self._landmarks_haar_eyes(frame, box)
            if pts is not None:
                return pts, "haar_eyes"
        return None, "none"

    # ------------------------------------------------------------------ geometry
    @staticmethod
    def roll_degrees(pts):
        (lx, ly), (rx, ry) = pts[0], pts[1]
        return math.degrees(math.atan2(ry - ly, rx - lx))

    @staticmethod
    def yaw_deviation(pts):
        """Where is the nose between the two eyes? 0.5 = centre (frontal). Needs 5 points."""
        if pts is None or len(pts) < 3:
            return None
        le, re, nose = pts[0], pts[1], pts[2]
        e = re - le
        denom = float(e @ e)
        if denom < 1e-6:
            return None
        t = float((nose - le) @ e) / denom
        return abs(t - 0.5)

    def alignment_matrix(self, box, pts):
        S = self.cfg["output_size"]
        tmpl = ARCFACE_TEMPLATE_112 * (S / 112.0)
        if self.cfg["align"] and pts is not None:
            if len(pts) >= 5:
                M, _ = cv2.estimateAffinePartial2D(pts[:5], tmpl, method=cv2.LMEDS)
                if M is not None:
                    return M, "similarity_5pt"
            M = _similarity_from_two_points(pts[:2], tmpl[:2])
            if M is not None:
                return M, "similarity_2pt_eyes"
        # plain square crop around the SG1 box (no rotation)
        x, y, w, h = box
        side = max(w, h) * (1 + 2 * self.cfg["crop_margin"])
        cx, cy = x + w / 2.0, y + h / 2.0
        s = S / side
        M = np.array([[s, 0, -(cx - side / 2) * s], [0, s, -(cy - side / 2) * s]], dtype=np.float64)
        return M, "crop_only"

    # ------------------------------------------------------------------ quality
    def measure_quality(self, face_bgr):
        S = face_bgr.shape[0]
        gray = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2GRAY)
        c0, c1 = int(S * 0.2), int(S * 0.8)          # centre region (no black warp borders)
        centre = gray[c0:c1, c0:c1]
        blur = float(cv2.Laplacian(centre, cv2.CV_64F).var())
        return {"blur": round(blur, 2),
                "brightness": round(float(centre.mean()), 2),
                "contrast": round(float(centre.std()), 2)}

    def decide(self, q):
        """q = quality dict. Returns list of reject reasons (empty = ACCEPT). Kept separate so
        experiments can re-run the decision with different thresholds without re-processing."""
        c, r = self.cfg, []
        if q.get("det_confidence") is not None and q["det_confidence"] < c["min_det_conf"]:
            r.append("low_detection_confidence")
        if q["face_size"] < c["min_face_size"]:
            r.append("too_small")
        if q["blur"] < c["min_blur"]:
            r.append("too_blurry")
        if q["brightness"] < c["min_brightness"]:
            r.append("too_dark")
        if q["brightness"] > c["max_brightness"]:
            r.append("too_bright")
        if q["contrast"] < c["min_contrast"]:
            r.append("low_contrast")
        if q.get("yaw_dev") is not None and q["yaw_dev"] > c["max_yaw_dev"]:
            r.append("extreme_pose_yaw")
        if q.get("roll_deg") is not None and abs(q["roll_deg"]) > c["max_abs_roll"]:
            r.append("extreme_roll")
        if c["require_landmarks"] and not q.get("landmarks_found"):
            r.append("no_landmarks")
        return r

    def quality_score(self, q):
        c = self.cfg
        # The score is "how far past the minimum are we", so each threshold is a
        # divisor. A threshold of 0 is legitimate (it means "do not reject on this
        # at all", which SG-3's size experiments need), so guard the division
        # instead of crashing: with no minimum, anything non-zero scores full marks.
        def _ratio(value, minimum):
            return 1.0 if minimum <= 0 else min(1.0, value / (2.0 * minimum))

        parts = [_ratio(q["face_size"], c["min_face_size"]),
                 _ratio(q["blur"], c["min_blur"]),
                 max(0.0, 1.0 - abs(q["brightness"] - 128.0) / 128.0),
                 _ratio(q["contrast"], c["min_contrast"])]
        if q.get("yaw_dev") is not None:
            parts.append(max(0.0, 1.0 - q["yaw_dev"] / 0.5))
        return round(float(np.mean(parts)), 3)

    @staticmethod
    def normalize_light(face_bgr):
        lab = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
        return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

    # ------------------------------------------------------------------ main API
    def process(self, frame, detection, frame_id=None):
        t0 = time.perf_counter()
        out = {"frame_id": frame_id, "face_id": detection.get("face_id"),
               "bbox": None, "accepted": False, "reject_reasons": [],
               "quality": {}, "alignment": {}, "normalized_face": None, "processing_ms": None}

        if frame is None or frame.ndim != 3 or frame.shape[2] != 3:
            out["reject_reasons"] = ["invalid_frame"]
            return out
        H, W = frame.shape[:2]
        try:
            x, y, w, h = [float(v) for v in detection["bbox"]]
        except Exception:
            out["reject_reasons"] = ["invalid_bbox"]
            return out
        x0, y0 = max(0.0, x), max(0.0, y)
        x1, y1 = min(float(W), x + w), min(float(H), y + h)
        if x1 - x0 < 2 or y1 - y0 < 2:
            out["reject_reasons"] = ["invalid_bbox"]
            return out
        box = (x0, y0, x1 - x0, y1 - y0)
        out["bbox"] = [round(v, 1) for v in box]

        pts, lm_method = self.find_landmarks(frame, box, detection)
        M, align_method = self.alignment_matrix(box, pts)
        S = self.cfg["output_size"]
        face = cv2.warpAffine(frame, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        q = self.measure_quality(face)
        q["face_size"] = int(round(min(box[2], box[3])))
        q["det_confidence"] = detection.get("confidence")
        q["landmarks_found"] = pts is not None
        q["roll_deg"] = round(self.roll_degrees(pts), 2) if pts is not None else None
        yd = self.yaw_deviation(pts)
        q["yaw_dev"] = round(yd, 3) if yd is not None else None
        q["score"] = self.quality_score(q)

        reasons = self.decide(q)
        if self.cfg["normalize"] == "clahe":
            face = self.normalize_light(face)

        out["quality"] = q
        out["reject_reasons"] = reasons
        out["accepted"] = len(reasons) == 0
        out["alignment"] = {"landmark_method": lm_method, "align_method": align_method,
                            "rotation_applied_deg": round(-q["roll_deg"], 2)
                            if (q["roll_deg"] is not None and align_method != "crop_only") else 0.0,
                            "landmarks": pts.round(1).tolist() if pts is not None else None,
                            "matrix": np.round(M, 5).tolist()}
        if out["accepted"] or self.cfg["keep_rejected_faces"]:
            out["normalized_face"] = face
        out["processing_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return out

    def process_frame(self, frame, detections, frame_id=None):
        """Convenience: run SG2 on every SG1 detection of one frame."""
        return [self.process(frame, d, frame_id) for d in (detections or [])]


def to_json(result, face_save_path=None):
    """Make an SG2 result JSON-safe (the image itself is saved as a file, not put in JSON)."""
    r = dict(result)
    face = r.pop("normalized_face", None)
    r["normalized_face_shape"] = list(face.shape) if face is not None else None
    if face is not None and face_save_path:
        cv2.imwrite(face_save_path, face)
        r["normalized_face_path"] = face_save_path
    return r
