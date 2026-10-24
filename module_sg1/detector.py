"""
SG-1  Classroom Face Detection
INPUT : one video frame (numpy image, BGR) + frame_id + timestamp
OUTPUT: {"frame_id", "timestamp", "faces": [{"face_id", "box":[x,y,w,h], "confidence", "landmarks"}]}

Modes:
  "mock"  - reads pre-made answers from interfaces/mock/sg1_output.json
  "haar"  - Lab 4 BASELINE: OpenCV Haar cascade (Viola-Jones, 2001). No download,
            no landmarks, weak on small/turned faces. Its "confidence" is a squashed
            raw score and is NOT a calibrated probability.
  "yunet" - Lab 5 CANDIDATE: OpenCV YuNet (small CNN, ~75k params, ONNX).
            Gives a real score AND 5 landmarks (which SG-2 needs for alignment).
  "scrfd" - Lab 6 CANDIDATE: SCRFD-10GF (InsightFace, ONNX via onnxruntime).
            Much heavier than YuNet but built for crowded scenes with small faces,
            which is exactly the classroom back-row problem. Also gives 5 landmarks.

Two settings apply to every CNN mode and are the subject of the Lab 6-7 experiments:
  resize=<px>   run inference on a downscaled copy (0 = native resolution).
                Smaller = faster but small faces disappear. Boxes are always
                reported back in ORIGINAL frame pixels, whatever the detector saw.
  tiles="RxC"   Lab 7: cut the frame into overlapping tiles and detect in each one,
                so a back-row face is a LARGE face inside its tile. Results are
                merged with NMS. Costs R*C inferences per frame.

Model files are not in git (*.onnx is gitignored) - see module_sg1/README.md.
"""
import json
import math
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_YUNET = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")
DEFAULT_SCRFD = os.path.join(HERE, "models", "scrfd_10g.onnx")


def _haar_path():
    """cv2.data is missing in some JetPack OpenCV builds -> fall back to known paths."""
    name = "haarcascade_frontalface_default.xml"
    candidates = []
    if hasattr(cv2, "data"):
        candidates.append(os.path.join(cv2.data.haarcascades, name))
    candidates += [os.path.join(HERE, "models", name),
                   f"/usr/share/opencv4/haarcascades/{name}",
                   f"/usr/local/share/opencv4/haarcascades/{name}"]
    for p in candidates:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"{name} not found; copy it into module_sg1/models/")


def nms(faces, iou_thr=0.4):
    """Greedy non-maximum suppression over our own face dicts (used to merge tiles)."""
    keep = []
    for f in sorted(faces, key=lambda d: -d["confidence"]):
        if all(_iou(f["box"], k["box"]) < iou_thr for k in keep):
            keep.append(f)
    return keep


def _iou(a, b):
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


class FaceDetector:
    def __init__(self, mode="haar", mock_file=None, min_face=20,
                 model_path=None, score_threshold=0.6, nms_threshold=0.3,
                 resize=0, tiles=None, tile_overlap=0.2):
        self.mode = mode
        self.min_face = min_face
        self.score_threshold = score_threshold
        self.nms_threshold = nms_threshold
        self.resize = int(resize or 0)
        self.tile_overlap = tile_overlap
        self.tiles = None
        if tiles:
            r, c = str(tiles).lower().split("x")
            self.tiles = (int(r), int(c))

        if mode == "mock":
            with open(mock_file) as fh:
                self.mock = {d["frame_id"]: d for d in json.load(fh)}
        elif mode == "haar":
            self.cascade = cv2.CascadeClassifier(_haar_path())
            if self.cascade.empty():
                raise RuntimeError("Haar cascade failed to load")
        elif mode == "yunet":
            path = model_path or DEFAULT_YUNET
            if not os.path.exists(path):
                raise FileNotFoundError(f"YuNet model not found at {path} (see README)")
            # input size is a placeholder; it is reset per frame in _yunet()
            self.yunet = cv2.FaceDetectorYN.create(path, "", (320, 320),
                                                   score_threshold, nms_threshold, 5000)
            self._size = None
        elif mode == "scrfd":
            self.scrfd = SCRFD(model_path or DEFAULT_SCRFD, score_threshold, nms_threshold)
        else:
            raise ValueError("mode must be 'mock', 'haar', 'yunet' or 'scrfd'")

    # ---------------------------------------------------------------- public API
    def process(self, frame, frame_id, timestamp):
        empty = {"frame_id": frame_id, "timestamp": timestamp, "faces": []}
        if self.mode == "mock":
            d = self.mock.get(frame_id, {"faces": []})
            return {"frame_id": frame_id, "timestamp": timestamp, "faces": d["faces"]}
        if frame is None or frame.size == 0:
            return empty                      # contract: never crash, return []
        faces = self._detect_tiled(frame) if self.tiles else self._detect(frame)
        for i, f in enumerate(faces):         # face_id unique within the frame
            f["face_id"] = i
        return {"frame_id": frame_id, "timestamp": timestamp, "faces": faces}

    # ------------------------------------------------------------- whole frame
    def _detect(self, frame):
        """Detect on one image, honouring self.resize. Boxes come back in `frame` pixels."""
        img, scale = frame, 1.0
        if self.resize and max(frame.shape[:2]) > self.resize:
            scale = self.resize / max(frame.shape[:2])
            img = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        if self.mode == "haar":
            faces = self._haar(img)
        elif self.mode == "yunet":
            faces = self._yunet(img)
        else:
            faces = self.scrfd.detect(img, self.min_face * scale)
        if scale != 1.0:
            for f in faces:
                f["box"] = [int(round(v / scale)) for v in f["box"]]
                if f["landmarks"]:
                    f["landmarks"] = [[round(x / scale, 1), round(y / scale, 1)] for x, y in f["landmarks"]]
        return faces

    # -------------------------------------------------- Lab 7: tiled inference
    def _detect_tiled(self, frame):
        """Cut the frame into overlapping tiles, detect in each, merge with NMS.

        A 45-px back-row face is hopeless at 640x640 input, but inside a 1/4-frame
        tile the detector sees it at (roughly) twice the relative size. The overlap
        stops a face that straddles a tile edge from being cut in half; NMS then
        removes the duplicate copies of faces seen in two tiles."""
        H, W = frame.shape[:2]
        rows, cols = self.tiles
        th, tw = H / rows, W / cols
        oy, ox = th * self.tile_overlap, tw * self.tile_overlap
        out = []
        for r in range(rows):
            for c in range(cols):
                y0, x0 = int(max(0, r * th - oy)), int(max(0, c * tw - ox))
                y1, x1 = int(min(H, (r + 1) * th + oy)), int(min(W, (c + 1) * tw + ox))
                tile = frame[y0:y1, x0:x1]
                if tile.size == 0:
                    continue
                for f in self._detect(tile):
                    b = f["box"]
                    f["box"] = [b[0] + x0, b[1] + y0, b[2], b[3]]
                    if f["landmarks"]:
                        f["landmarks"] = [[x + x0, y + y0] for x, y in f["landmarks"]]
                    out.append(f)
        return nms(out, iou_thr=0.4)

    # ---------------- Haar baseline ----------------
    def _haar(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        boxes, _, weights = self.cascade.detectMultiScale3(
            gray, scaleFactor=1.1, minNeighbors=5,
            minSize=(self.min_face, self.min_face), outputRejectLevels=True)
        faces = []
        for i, (box, w) in enumerate(zip(boxes, np.ravel(weights))):
            conf = 1.0 / (1.0 + math.exp(-float(w)))   # squashed, NOT calibrated
            faces.append({"face_id": i, "box": [int(v) for v in box],
                          "confidence": round(conf, 3), "landmarks": None})
        return faces

    # ---------------- YuNet candidate ----------------
    def _yunet(self, frame):
        h, w = frame.shape[:2]
        if self._size != (w, h):
            self.yunet.setInputSize((w, h))
            self._size = (w, h)
        _, dets = self.yunet.detect(frame)
        return self.parse_yunet(dets, w, h, self.min_face)

    @staticmethod
    def parse_yunet(dets, img_w, img_h, min_face=0):
        """YuNet row: x,y,w,h, re(x,y), le(x,y), nose(x,y), rmouth(x,y), lmouth(x,y), score.
        YuNet's 'right eye' is the SUBJECT's right. Our contract says left = smaller x in
        the IMAGE, so we sort each pair by x instead of trusting the model's naming."""
        faces = []
        if dets is None:
            return faces
        for row in dets:
            x, y, bw, bh = row[:4]
            # clip to the frame so boxes never go negative / off-image
            x0, y0 = max(0.0, x), max(0.0, y)
            x1, y1 = min(float(img_w), x + bw), min(float(img_h), y + bh)
            if x1 - x0 < max(1, min_face) or y1 - y0 < 1:
                continue
            p = row[4:14].reshape(5, 2)
            eyes = sorted([p[0], p[1]], key=lambda q: q[0])
            mouth = sorted([p[3], p[4]], key=lambda q: q[0])
            lms = [[round(float(a), 1), round(float(b), 1)] for a, b in (eyes[0], eyes[1], p[2], mouth[0], mouth[1])]
            faces.append({"face_id": len(faces),
                          "box": [int(round(x0)), int(round(y0)), int(round(x1 - x0)), int(round(y1 - y0))],
                          "confidence": round(float(np.clip(row[14], 0, 1)), 3),
                          "landmarks": lms})
        return faces


class SCRFD:
    """SCRFD-10GF (InsightFace) run directly through onnxruntime.

    We deliberately do NOT install the whole insightface package: it pulls in a
    large dependency tree that is painful on the Jetson, and all we need is the
    ONNX file plus ~40 lines of anchor decoding. The model has 3 output strides
    (8, 16, 32), 2 anchors per cell, and predicts for each anchor: a score, the
    four distances (left, top, right, bottom) from the anchor centre to the box
    edges, and 5 landmark offsets - all in units of the stride.
    """
    STRIDES = (8, 16, 32)
    NUM_ANCHORS = 2
    INPUT = 640                     # square network input (letterboxed, not stretched)

    def __init__(self, model_path, score_threshold=0.5, nms_threshold=0.4):
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"SCRFD model not found at {model_path}\n"
                "  python datasets/tools/download_models.py       (or see module_sg1/README.md)")
        try:
            import onnxruntime as ort
        except ImportError as e:                                   # pragma: no cover
            raise ImportError("SCRFD needs onnxruntime:  pip install onnxruntime") from e
        so = ort.SessionOptions()
        so.log_severity_level = 3
        self.sess = ort.InferenceSession(model_path, so, providers=["CPUExecutionProvider"])
        self.input_name = self.sess.get_inputs()[0].name
        self.outputs = [o.name for o in self.sess.get_outputs()]
        self.score_threshold = score_threshold
        self.nms_threshold = nms_threshold
        self._anchors = {}

    def _anchor_centres(self, stride, h, w):
        """Cell centres for one stride, each repeated NUM_ANCHORS times."""
        key = (stride, h, w)
        if key not in self._anchors:
            ys, xs = np.mgrid[:h, :w]
            pts = np.stack([xs, ys], axis=-1).astype(np.float32) * stride
            self._anchors[key] = np.repeat(pts.reshape(-1, 2), self.NUM_ANCHORS, axis=0)
        return self._anchors[key]

    def detect(self, frame, min_face=0):
        H, W = frame.shape[:2]
        scale = min(self.INPUT / W, self.INPUT / H)
        rw, rh = int(round(W * scale)), int(round(H * scale))
        canvas = np.zeros((self.INPUT, self.INPUT, 3), dtype=np.uint8)   # letterbox, top-left
        canvas[:rh, :rw] = cv2.resize(frame, (rw, rh), interpolation=cv2.INTER_LINEAR)
        blob = cv2.dnn.blobFromImage(canvas, 1.0 / 128, (self.INPUT, self.INPUT),
                                     (127.5, 127.5, 127.5), swapRB=True)
        net_out = self.sess.run(self.outputs, {self.input_name: blob})

        faces = []
        for i, stride in enumerate(self.STRIDES):
            scores = net_out[i].reshape(-1)
            bboxes = net_out[i + len(self.STRIDES)].reshape(-1, 4) * stride
            kps = net_out[i + 2 * len(self.STRIDES)].reshape(-1, 5, 2) * stride
            side = self.INPUT // stride
            centres = self._anchor_centres(stride, side, side)
            keep = np.where(scores >= self.score_threshold)[0]
            for j in keep:
                cx, cy = centres[j]
                x0, y0 = cx - bboxes[j][0], cy - bboxes[j][1]
                x1, y1 = cx + bboxes[j][2], cy + bboxes[j][3]
                x0, y0, x1, y1 = (v / scale for v in (x0, y0, x1, y1))     # back to frame pixels
                x0, y0 = max(0.0, x0), max(0.0, y0)
                x1, y1 = min(float(W), x1), min(float(H), y1)
                if x1 - x0 < max(1, min_face) or y1 - y0 < 1:
                    continue
                p = centres[j] + kps[j]
                p = p / scale
                eyes = sorted([p[0], p[1]], key=lambda q: q[0])            # image-left = smaller x
                mouth = sorted([p[3], p[4]], key=lambda q: q[0])
                faces.append({"face_id": 0,
                              "box": [int(round(x0)), int(round(y0)),
                                      int(round(x1 - x0)), int(round(y1 - y0))],
                              "confidence": round(float(min(scores[j], 1.0)), 3),
                              "landmarks": [[round(float(a), 1), round(float(b), 1)]
                                            for a, b in (eyes[0], eyes[1], p[2], mouth[0], mouth[1])]})
        return nms(faces, self.nms_threshold)
