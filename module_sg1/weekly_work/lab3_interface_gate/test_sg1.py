"""LAB 3 GATE TEST - SG-1.  Run: python module_sg1/test_sg1.py
Mock input (frames) -> SG-1 -> output must pass the frozen interface."""
import glob, os, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "interfaces"))
from detector import FaceDetector
import validate as V

MOCK = os.path.join(ROOT, "interfaces", "mock")
# 1) mock mode on every frame
det = FaceDetector("mock", os.path.join(MOCK, "sg1_output.json"))
for i, p in enumerate(sorted(glob.glob(os.path.join(MOCK, "frames", "*.png")))):
    V.validate_sg1(det.process(cv2.imread(p), i, i / 10))
# 2) real Haar baseline: must return correct format (even if it finds nothing on cartoons)
haar = FaceDetector("haar")
out = haar.process(cv2.imread(os.path.join(MOCK, "frames", "frame_000.png")), 0, 0.0)
V.validate_sg1(out)
# 3) empty-output behaviour: a blank image must give faces == [] (not a crash)
out = haar.process(np.zeros((480, 640, 3), np.uint8), 1, 0.1)
V.validate_sg1(out); assert out["faces"] == []
print("SG-1 GATE TEST: PASS  (mock + haar output follow the V1 interface, empty frame -> [])")

# 4) YuNet output conversion (no model file needed): landmark order + clipping + interface
row = np.array([[-5, 10, 60, 70,  50, 30,  20, 31,  35, 45,  48, 60,  22, 61,  0.93]], np.float32)
faces = FaceDetector.parse_yunet(row, 640, 480)
V.validate_sg1({"frame_id": 0, "timestamp": 0.0, "faces": faces})
lm = faces[0]["landmarks"]
assert lm[0][0] < lm[1][0] and lm[3][0] < lm[4][0], "left eye/mouth must have the smaller x"
assert faces[0]["box"][0] == 0, "box must be clipped to the frame"
assert FaceDetector.parse_yunet(None, 640, 480) == []
print("SG-1 YuNet parser test: PASS  (landmark order, clipping, None -> [])")
