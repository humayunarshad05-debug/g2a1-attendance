"""LAB 3 GATE TEST - SG-2.  Run: python module_sg2/test_sg2.py
Mock SG-1 output + frames -> SG-2 -> output must pass the frozen interface."""
import json, os, sys
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "interfaces"))
from quality_align import FaceQualityAligner
import validate as V

MOCK = os.path.join(ROOT, "interfaces", "mock")
sg1 = json.load(open(os.path.join(MOCK, "sg1_output.json")))
expected = {(d["frame_id"], d["face_id"]): d for d in json.load(open(os.path.join(MOCK, "sg2_output.json")))}
q = FaceQualityAligner()
agree = total = 0
for fr in sg1:
    img = cv2.imread(os.path.join(MOCK, "frames", f"frame_{fr['frame_id']:03d}.png"))
    for face in fr["faces"]:
        out = q.process(img, face)
        V.validate_sg2(out)
        total += 1
        agree += out["accepted"] == expected[(fr["frame_id"], face["face_id"])]["accepted"]
# no-landmark fallback must also work
out = q.process(img, {"face_id": 0, "box": [100, 100, 90, 108], "landmarks": None}); V.validate_sg2(out)
print(f"SG-2 GATE TEST: PASS  (interface OK; accept/reject agrees with mock labels on {agree}/{total} faces)")
