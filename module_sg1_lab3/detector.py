"""
SG-1  Classroom Face Detection
INPUT : one video frame (numpy image, BGR) + frame_id + timestamp
OUTPUT: {"frame_id", "timestamp", "faces": [{"face_id", "box":[x,y,w,h], "confidence", "landmarks"}]}

Two modes:
  "mock" - reads pre-made answers from interfaces/mock/sg1_output.json
           (lets everyone downstream develop NOW)
  "haar" - a REAL but simple baseline: OpenCV's Haar cascade (Viola-Jones, 2001).
           Ships inside OpenCV, no download needed. Weak on small/turned faces and
           gives NO landmarks -> this is the baseline you will beat in Labs 4-6
           with YuNet / RetinaFace / SCRFD (which DO give 5 landmarks).
"""
import json
import math

import cv2
import numpy as np


class FaceDetector:
    def __init__(self, mode="haar", mock_file=None, min_face=20):
        self.mode = mode
        if mode == "mock":
            with open(mock_file) as fh:
                self.mock = {d["frame_id"]: d for d in json.load(fh)}
        elif mode == "haar":
            path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            self.cascade = cv2.CascadeClassifier(path)
            self.min_face = min_face
        else:
            raise ValueError("mode must be 'mock' or 'haar'")

    def process(self, frame, frame_id, timestamp):
        if self.mode == "mock":
            d = self.mock.get(frame_id, {"faces": []})
            return {"frame_id": frame_id, "timestamp": timestamp, "faces": d["faces"]}

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        boxes, _, weights = self.cascade.detectMultiScale3(
            gray, scaleFactor=1.1, minNeighbors=5,
            minSize=(self.min_face, self.min_face), outputRejectLevels=True)
        faces = []
        for i, (box, w) in enumerate(zip(boxes, np.ravel(weights))):
            # Haar gives a raw score, not a probability. Squash it into 0..1 so it
            # follows our interface. (A real model gives a proper confidence.)
            conf = 1.0 / (1.0 + math.exp(-float(w)))
            faces.append({"face_id": i, "box": [int(v) for v in box],
                          "confidence": round(conf, 3), "landmarks": None})
        return {"frame_id": frame_id, "timestamp": timestamp, "faces": faces}
