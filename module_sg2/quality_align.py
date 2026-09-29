"""
SG-2  Face Quality, Alignment & Preprocessing
INPUT : the full frame + ONE face from SG-1's "faces" list
OUTPUT: {"face_id", "accepted", "reject_reason", "quality_score", "quality_details", "aligned_face"}
        aligned_face = 112x112x3 uint8 BGR image when accepted, None when rejected.

Pipeline for one face:
  1. ALIGN:  use the 5 landmarks (eyes, nose, mouth corners) to rotate/scale the
             face so the eyes sit at fixed positions -> every face looks "straight".
             If SG-1 gave no landmarks, fall back to a simple crop + resize.
  2. CHECK QUALITY (on the aligned face so every face is judged at the same size):
       too_small   : face box narrower than min_face_width pixels
       blurry      : Laplacian variance too low (few sharp edges = blurry)
       too_dark / too_bright : average brightness out of range
       turned_away : nose far from the middle of the two eyes (head turned sideways)
  3. Accept or reject, give a quality_score in 0..1.

ALL THRESHOLDS BELOW ARE STARTING GUESSES. Tuning them on real classroom faces
is exactly the Lab 5-6 experiment for this pair.
"""
import cv2
import numpy as np

ALIGNED_SIZE = 112

# Standard 5-point positions used by ArcFace-style recognizers for a 112x112 face:
# left eye, right eye, nose tip, left mouth corner, right mouth corner.
ARCFACE_TEMPLATE = np.array([
    [38.2946, 51.6963],
    [73.5318, 51.5014],
    [56.0252, 71.7366],
    [41.5493, 92.3655],
    [70.7299, 92.2041]], dtype=np.float32)

DEFAULTS = dict(
    min_face_width=40,     # pixels, measured on the ORIGINAL box
    min_blur=100.0,        # Laplacian variance on the aligned face
    min_brightness=40,     # 0..255
    max_brightness=220,
    max_yaw_ratio=0.35,    # |nose offset| / eye distance
)


class FaceQualityAligner:
    def __init__(self, **overrides):
        self.cfg = {**DEFAULTS, **overrides}

    # ---------- step 1: alignment ----------
    @staticmethod
    def align(frame, box, landmarks):
        if landmarks is not None:
            src = np.array(landmarks, dtype=np.float32)
            # "similarity transform" = rotate + scale + shift (no stretching)
            M, _ = cv2.estimateAffinePartial2D(src, ARCFACE_TEMPLATE, method=cv2.LMEDS)
            if M is not None:
                return cv2.warpAffine(frame, M, (ALIGNED_SIZE, ALIGNED_SIZE), borderValue=0)
        # fallback: crop the box and resize
        x, y, w, h = [int(v) for v in box]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(frame.shape[1], x + w), min(frame.shape[0], y + h)
        if x1 <= x0 or y1 <= y0:
            return None
        return cv2.resize(frame[y0:y1, x0:x1], (ALIGNED_SIZE, ALIGNED_SIZE))

    @staticmethod
    def yaw_ratio(landmarks):
        """How far the head is turned. 0 = looking straight. None if no landmarks."""
        if landmarks is None:
            return None
        le, re, nose = np.array(landmarks[0]), np.array(landmarks[1]), np.array(landmarks[2])
        eye_dist = np.linalg.norm(re - le)
        if eye_dist < 1e-6:
            return None
        mid = (le + re) / 2.0
        return float((nose[0] - mid[0]) / eye_dist)

    # ---------- steps 2 + 3: quality + decision ----------
    def process(self, frame, face):
        c = self.cfg
        box, lms = face["box"], face.get("landmarks")
        aligned = self.align(frame, box, lms)
        if aligned is None:
            return self._result(face, False, "invalid_box", 0.0, {}, None)

        gray = cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY)
        blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        bright = float(gray.mean())
        yaw = self.yaw_ratio(lms)
        width = float(box[2])
        details = {"face_width": width, "blur": round(blur, 1),
                   "brightness": round(bright, 1),
                   "yaw_ratio": None if yaw is None else round(yaw, 3)}

        # Each check becomes a 0..1 sub-score; quality_score = the worst one.
        scores = [
            min(1.0, width / max(1e-6, 2 * c["min_face_width"])),
            min(1.0, blur / max(1e-6, 2 * c["min_blur"])),
            1.0 - abs(bright - 128) / 128,
            1.0 if yaw is None else max(0.0, 1.0 - abs(yaw) / (2 * c["max_yaw_ratio"])),
        ]
        quality = round(float(max(0.0, min(scores))), 3)

        reason = None
        if width < c["min_face_width"]:
            reason = "too_small"
        elif blur < c["min_blur"]:
            reason = "blurry"
        elif bright < c["min_brightness"]:
            reason = "too_dark"
        elif bright > c["max_brightness"]:
            reason = "too_bright"
        elif yaw is not None and abs(yaw) > c["max_yaw_ratio"]:
            reason = "turned_away"

        accepted = reason is None
        return self._result(face, accepted, reason, quality, details, aligned if accepted else None)

    @staticmethod
    def _result(face, accepted, reason, quality, details, aligned):
        return {"face_id": face["face_id"], "accepted": accepted, "reject_reason": reason,
                "quality_score": quality, "quality_details": details, "aligned_face": aligned}
