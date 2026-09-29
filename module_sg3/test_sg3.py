"""LAB 3 GATE TEST - SG-3.  Run: python module_sg3/test_sg3.py
Mock SG-2 aligned faces -> SG-3 -> output must pass the frozen interface."""
import json, os, sys
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "interfaces"))
from recognizer import FaceRecognizer
import validate as V

MOCK = os.path.join(ROOT, "interfaces", "mock")
rec = FaceRecognizer()
# enrollment from mock photos (simple crop, same style as mock SG-2 faces)
for e in json.load(open(os.path.join(MOCK, "enrollment", "enrollment.json"))):
    img = cv2.imread(os.path.join(MOCK, e["image"])); x, y, w, h = e["box"]
    rec.enroll(e["student_id"], cv2.resize(img[y:y + h, x:x + w], (112, 112)))
expected = {(d["frame_id"], d["face_id"]): d["student_id"] for d in json.load(open(os.path.join(MOCK, "sg3_output.json")))}
correct = total = 0
for d in json.load(open(os.path.join(MOCK, "sg2_output.json"))):
    if not d["accepted"]:
        continue
    out = rec.process(d["face_id"], cv2.imread(os.path.join(MOCK, d["aligned_face_path"])))
    V.validate_sg3(out)
    total += 1
    correct += out["student_id"] == expected[(d["frame_id"], d["face_id"])]
print(f"SG-3 GATE TEST: PASS  (interface OK; {correct}/{total} identities match mock labels, incl. UNKNOWN visitor)")
