"""
live_camera.py  -  SG-1 experiment: real-time detection from the webcam.

Run (from repo root):
    python3 module_sg1/live_camera.py            # YuNet faces, camera 0
    python3 module_sg1/live_camera.py haar       # Haar faces
    python3 module_sg1/live_camera.py yunet 1    # use camera 1 (e.g. iPhone / USB cam)

Keys while running:
    f  = switch face detector (YuNet <-> Haar)
    p  = toggle full-body PERSON detection (OpenCV HOG, slower)
    +/- = raise / lower YuNet score threshold
    s  = save a screenshot
    q  = quit
"""
import os
import sys
import time

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from detector import FaceDetector  # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "yunet"
cam_id = int(sys.argv[2]) if len(sys.argv) > 2 else 0
score = 0.6

cap = cv2.VideoCapture(cam_id)
if not cap.isOpened():
    sys.exit("Could not open camera. On Mac: System Settings > Privacy & Security > Camera "
             "> allow Terminal / VS Code, then restart it.")
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

det = FaceDetector(mode, score_threshold=score) if mode == "yunet" else FaceDetector(mode)
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
show_person = False
fps, frame_id, t_prev = 0.0, 0, time.perf_counter()

while True:
    ok, frame = cap.read()
    if not ok:
        break
    frame = cv2.flip(frame, 1)                       # mirror view, feels natural

    t0 = time.perf_counter()
    out = det.process(frame, frame_id, 0.0)
    det_ms = 1000 * (time.perf_counter() - t0)

    for f in out["faces"]:
        x, y, w, h = f["box"]
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(frame, f"{f['confidence']:.2f}  {w}px", (x, y - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        for px, py in f["landmarks"] or []:
            cv2.circle(frame, (int(px), int(py)), 3, (0, 0, 255), -1)

    if show_person:                                  # HOG runs on a smaller image for speed
        small = cv2.resize(frame, None, fx=0.5, fy=0.5)
        rects, _ = hog.detectMultiScale(small, winStride=(8, 8), padding=(8, 8), scale=1.05)
        for (x, y, w, h) in rects:
            cv2.rectangle(frame, (2 * x, 2 * y), (2 * (x + w), 2 * (y + h)), (255, 128, 0), 2)
            cv2.putText(frame, "person", (2 * x, 2 * y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 128, 0), 1)

    now = time.perf_counter()
    fps = 0.9 * fps + 0.1 / max(now - t_prev, 1e-6)  # smoothed FPS
    t_prev = now
    info = (f"{det.mode.upper()}  faces={len(out['faces'])}  detect={det_ms:.1f}ms  FPS={fps:.1f}"
            + (f"  score={score:.1f}" if det.mode == "yunet" else "") + ("  +PERSON" if show_person else ""))
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 30), (0, 0, 0), -1)
    cv2.putText(frame, info, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.imshow("SG-1 live  (q=quit f=switch p=person +/- threshold s=save)", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("q"):
        break
    elif key == ord("f"):
        mode = "haar" if det.mode == "yunet" else "yunet"
        det = FaceDetector(mode, score_threshold=score) if mode == "yunet" else FaceDetector(mode)
    elif key == ord("p"):
        show_person = not show_person
    elif key in (ord("+"), ord("=")) and det.mode == "yunet":
        score = min(0.95, score + 0.1); det = FaceDetector("yunet", score_threshold=score)
    elif key == ord("-") and det.mode == "yunet":
        score = max(0.1, score - 0.1); det = FaceDetector("yunet", score_threshold=score)
    elif key == ord("s"):
        name = f"live_{int(time.time())}.png"
        cv2.imwrite(name, frame)
        print("saved", name)
    frame_id += 1

cap.release()
cv2.destroyAllWindows()
