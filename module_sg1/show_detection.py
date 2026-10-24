import sys, cv2
from detector import FaceDetector

mode = sys.argv[2] if len(sys.argv) > 2 else "yunet"
import os
HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "detection.png")
img = cv2.imread(path)
if img is None:
    sys.exit(f"Could not read image: {path}")
out = FaceDetector(mode).process(img, 0, 0.0)

for f in out["faces"]:
    x, y, w, h = f["box"]
    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(img, str(f["confidence"]), (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    for (px, py) in f["landmarks"] or []:
        cv2.circle(img, (int(px), int(py)), 2, (0, 0, 255), -1)

print(f"{len(out['faces'])} faces found")
cv2.imwrite("detections.png", img)
print("saved detections.png")