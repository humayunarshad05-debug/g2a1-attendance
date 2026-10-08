# Lab 5 — Alternative / Parameter Experiments (SG-1)
Deliverable: a second candidate detector + a controlled comparison against the
Lab 4 baseline.

## What was built
- `detector.py` (snapshot in this folder, same file as Lab 4's — YuNet was added
  to the existing `FaceDetector` class rather than a new file): `"yunet"` mode —
  OpenCV `cv2.FaceDetectorYN` (~75k-parameter CNN, ONNX). Unlike Haar it returns
  a real score **and 5 landmarks**, which SG-2 needs for alignment.
  - `parse_yunet()` re-sorts YuNet's eye/mouth pairs by x-coordinate, because
    YuNet labels them by the *subject's* left/right, while our frozen interface
    defines "left" as smaller x **in the image** — this mismatch was caught by
    the Lab-3 gate test and fixed here.
  - Boxes are clipped to the frame so they never go negative or off-image.
  - Model file (`face_detection_yunet_2023mar.onnx`, ~230KB) is **not committed**
    (`.gitignore`) — see `module_sg1/README.md` → "Getting the YuNet model" for
    the download command.
- `live_camera.py`: real-time webcam demo, lets you switch Haar↔YuNet live with
  `f`, adjust the YuNet score threshold with `+`/`-`, toggle an HOG person
  detector overlay with `p`, and save a screenshot with `s`. Used for quick
  qualitative checks on real faces (not just cartoons).
- `show_detection.py`: single-image CLI — runs a chosen mode on one image file
  and writes `detections.png` with boxes/landmarks drawn, for quick before/after
  comparisons and report screenshots.

## First logged result (still mock cartoon data)
```
python module_sg1/eval_sg1.py --mode yunet
```
| Metric | Haar (Lab 4) | YuNet (Lab 5) |
|---|---|---|
| Precision | 1.00 | 1.00 |
| Recall | 0.161 | **0.679** |
| F1 | 0.277 | **0.809** |
| AP@0.5 | 0.161 | **0.679** |
| Landmark rate | 0.0 | **1.0** |
| ms/frame | 8.36 | 6.52 |

YuNet is already clearly ahead on mock data and is faster — but mock cartoon
faces are not real evidence of accuracy.

## What's still open for this lab (not yet done)
The real Lab 5 experiment is still outstanding: run both detectors on **real
classroom frames / WIDER FACE**, not just the cartoon mock set, and sweep 2-3
YuNet score thresholds + input resolutions, e.g.:
```
python module_sg1/eval_sg1.py --mode yunet --frames datasets/raw/room1/frames \
    --gt datasets/raw/room1/gt.json --tag room1 --score 0.5
```
Results get appended automatically to `evaluation/sg1_results.json` for the
Lab 6 comparison table.
