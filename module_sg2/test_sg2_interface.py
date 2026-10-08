"""Interface test: checks that SG2 obeys the frozen V1 contract.
Runs WITHOUT SG1 and without any downloaded model (uses a synthetic frame + mock detections).
    python test_sg2_interface.py        -> prints PASS/FAIL for each check
"""
import json
import os

import cv2
import numpy as np

from sg2_quality_align import FaceQualityAligner, to_json

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ["frame_id", "face_id", "bbox", "accepted", "reject_reasons", "quality",
            "alignment", "normalized_face", "processing_ms"]

frame = np.full((480, 640, 3), 128, np.uint8)
cv2.circle(frame, (320, 240), 80, (150, 170, 200), -1)                      # fake "face"
rng = np.random.default_rng(0)
frame[160:320, 240:400] = np.repeat(rng.integers(40, 220, (160, 160, 1), dtype=np.uint8), 3, axis=2)  # textured "face"
with open(os.path.join(HERE, "interface", "example_input.json")) as f:
    example = json.load(f)

sg2 = FaceQualityAligner(os.path.join(HERE, "configs", "selected.json"))
fails = 0


def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


for det in example["detections"]:
    r = sg2.process(frame, det, frame_id=example["frame_id"])
    check(f"face {det.get('face_id')}: all output keys present", all(k in r for k in REQUIRED))
    check(f"face {det.get('face_id')}: accepted is bool", isinstance(r["accepted"], bool))
    if r["accepted"]:
        f = r["normalized_face"]
        check(f"face {det.get('face_id')}: normalized_face is 112x112x3 uint8",
              f is not None and f.shape == (112, 112, 3) and f.dtype == np.uint8)
    else:
        check(f"face {det.get('face_id')}: rejected -> normalized_face is None and reasons given",
              r["normalized_face"] is None and len(r["reject_reasons"]) > 0)
    json.dumps(to_json(r))  # must be JSON-serialisable

# error / empty behaviour
check("empty detection list -> empty result list", sg2.process_frame(frame, []) == [])
check("box outside image -> invalid_bbox", sg2.process(frame, {"bbox": [900, 900, 50, 50]})["reject_reasons"] == ["invalid_bbox"])
check("missing bbox -> invalid_bbox", sg2.process(frame, {"face_id": 9})["reject_reasons"] == ["invalid_bbox"])
check("bad frame -> invalid_frame", sg2.process(None, {"bbox": [0, 0, 10, 10]})["reject_reasons"] == ["invalid_frame"])
print("\nALL PASS" if fails == 0 else f"\n{fails} FAILED")
