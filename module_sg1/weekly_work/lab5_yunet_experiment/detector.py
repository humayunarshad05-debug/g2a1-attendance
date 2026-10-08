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
            Model file (not in git): see module_sg1/README.md -> "Getting the YuNet model".
"""
import json
import math
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_YUNET = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")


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


class FaceDetector:
    def __init__(self, mode="haar", mock_file=None, min_face=20,
                 model_path=DEFAULT_YUNET, score_threshold=0.6, nms_threshold=0.3):
        self.mode = mode
        self.min_face = min_face
        if mode == "mock":
            with open(mock_file) as fh:
                self.mock = {d["frame_id"]: d for d in json.load(fh)}
        elif mode == "haar":
            self.cascade = cv2.CascadeClassifier(_haar_path())
            if self.cascade.empty():
                raise RuntimeError("Haar cascade failed to load")
        elif mode == "yunet":
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"YuNet model not found at {model_path} (see README)")
            # input size is a placeholder; it is reset per frame in process()
            self.yunet = cv2.FaceDetectorYN.create(model_path, "", (320, 320),
                                                   score_threshold, nms_threshold, 5000)
            self._size = None
        else:
            raise ValueError("mode must be 'mock', 'haar' or 'yunet'")

    def process(self, frame, frame_id, timestamp):
        empty = {"frame_id": frame_id, "timestamp": timestamp, "faces": []}
        if self.mode == "mock":
            d = self.mock.get(frame_id, {"faces": []})
            return {"frame_id": frame_id, "timestamp": timestamp, "faces": d["faces"]}
        if frame is None or frame.size == 0:
            return empty                      # contract: never crash, return []
        if self.mode == "haar":
            faces = self._haar(frame)
        else:
            faces = self._yunet(frame)
        return {"frame_id": frame_id, "timestamp": timestamp, "faces": faces}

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
