"""
mock_sg1.py  -  a stand-in for SG1, so SG2 never has to wait for them.

SG2's input is "a frame + one SG1 detection". This produces detections in exactly
the frozen V1 shape, three ways:

    from_frozen_mock()   replay interfaces/mock/sg1_output.json (cartoon faces, no
                         model needed, guaranteed to match the contract)
    from_yunet(frame)    run YuNet here, inside SG2, when a real image is needed
    from_boxes(boxes)    hand-written boxes, for a unit test

Use in code:
    from mock_sg1 import detect
    for det in detect(frame):            # -> {"face_id", "bbox", "confidence", "landmarks"}
        result = sg2.process(frame, det)

Note the key name: the team's frozen contract (interfaces/INTERFACES.md) calls the
box "box", while this module's own API calls it "bbox". That mismatch is real and is
logged as integration issue 6; `as_v1()` / `from_v1()` convert, and the pipeline uses
the adapter in integration/run_pipeline.py. Do not "fix" it by silently renaming one
side - it needs a team decision and a change-log entry.
"""
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FROZEN_MOCK = os.path.join(ROOT, "interfaces", "mock", "sg1_output.json")
YUNET_MODEL = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")

_detector = None


def as_v1(det):
    """SG2's dict -> the team's frozen V1 field names."""
    out = dict(det)
    out["box"] = out.pop("bbox", None)
    return out


def from_v1(face):
    """A frozen V1 face dict (what SG1 really sends) -> what SG2's process() expects."""
    out = dict(face)
    out["bbox"] = out.pop("box", None)
    return out


def from_frozen_mock(frame_id=0):
    """Replay the agreed mock answers. No model, no network, always contract-correct."""
    if not os.path.exists(FROZEN_MOCK):
        raise SystemExit(f"{FROZEN_MOCK} missing - run: python interfaces/make_mock_data.py")
    with open(FROZEN_MOCK) as fh:
        frames = {d["frame_id"]: d for d in json.load(fh)}
    return [from_v1(f) for f in frames.get(frame_id, {"faces": []})["faces"]]


def from_boxes(boxes, confidence=0.9):
    """Hand-written boxes for a unit test. boxes = [[x, y, w, h], ...]"""
    return [{"face_id": i, "bbox": [int(v) for v in b], "confidence": confidence, "landmarks": None}
            for i, b in enumerate(boxes)]


def from_yunet(frame, score_threshold=0.5, model_path=YUNET_MODEL):
    """Really detect, when SG2 needs a real image. Same model SG1 settled on in Lab 6."""
    global _detector
    if not os.path.exists(model_path):
        raise SystemExit(f"model missing: {model_path}\n  run: python download_models.py")
    h, w = frame.shape[:2]
    if _detector is None:
        _detector = cv2.FaceDetectorYN.create(model_path, "", (w, h), score_threshold, 0.3, 5000)
    _detector.setInputSize((w, h))
    _, dets = _detector.detect(frame)
    faces = []
    if dets is None:
        return faces
    for row in dets:
        x, y, bw, bh = row[:4]
        x0, y0 = max(0.0, float(x)), max(0.0, float(y))
        x1, y1 = min(float(w), x + bw), min(float(h), y + bh)
        if x1 - x0 < 1 or y1 - y0 < 1:
            continue
        p = row[4:14].reshape(5, 2)
        eyes = sorted([p[0], p[1]], key=lambda q: q[0])      # image-left = smaller x
        mouth = sorted([p[3], p[4]], key=lambda q: q[0])
        faces.append({"face_id": len(faces),
                      "bbox": [int(round(x0)), int(round(y0)), int(round(x1 - x0)), int(round(y1 - y0))],
                      "confidence": round(float(np.clip(row[14], 0, 1)), 3),
                      "landmarks": [[round(float(a), 1), round(float(b), 1)]
                                    for a, b in (eyes[0], eyes[1], p[2], mouth[0], mouth[1])]})
    return faces


def detect(frame, frame_id=0, prefer="yunet"):
    """Whatever is available: real detection if the model is there, frozen mock otherwise."""
    if prefer == "yunet" and os.path.exists(YUNET_MODEL):
        return from_yunet(frame)
    return from_frozen_mock(frame_id)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        img = cv2.imread(sys.argv[1])
        if img is None:
            raise SystemExit(f"could not read {sys.argv[1]}")
        found = from_yunet(img)
        print(f"{sys.argv[1]}: {len(found)} faces")
        for f in found[:10]:
            print("  ", f["bbox"], f["confidence"], "landmarks" if f["landmarks"] else "no landmarks")
    else:
        print(f"frozen mock frame 0: {len(from_frozen_mock(0))} faces")
        print("pass an image path to run the real detector instead")
