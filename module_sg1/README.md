# SG-1 Classroom Face Detection
**Members:** Abbas Rahman (453811), Hamayun Arshad (454460)

## In plain words
Look at a classroom picture and draw a box around **every face**. We don't know *who* anyone is, only *where the faces are*. Everything after us depends on this: a face we miss can never be marked present.

---

## Lab 1: Problem & system definition
- **Input:** one camera frame (image) + `frame_id` + `timestamp`
- **Processing:** run a face detector and keep boxes above a confidence threshold
- **Output:** list of face boxes + confidence + 5 landmarks (see `interfaces/INTERFACES.md`)
- **Why it's hard in a classroom:** faces are **small** (back rows), **many** at once, turned at angles, partly hidden (hands, other heads), and lighting is uneven.
- **Data needs:** a public face-detection dataset with small faces, plus our own classroom frames with hand-drawn boxes.
- **Dependencies:** camera setup (SG-6). **Who depends on us:** SG-2 (needs boxes + landmarks) and SG-4 (needs boxes).

## Lab 2: Candidate approaches
| Approach | How it works (simply) | Good | Bad | Jetson suitability |
|---|---|---|---|---|
| **Haar cascade** (Viola–Jones, 2001), *our baseline* | Slides a window over the image checking simple light/dark patterns | Built into OpenCV, fast on CPU, no download | Misses small/turned faces, many false boxes, no landmarks | Runs, but accuracy too low |
| **YuNet** (OpenCV `FaceDetectorYN`) | Tiny neural network | Very small and fast, gives **5 landmarks** | Weaker on very small faces than bigger models | Very good |
| **RetinaFace / SCRFD** (InsightFace) | Deeper neural networks trained on WIDER FACE | Strong on **small faces**, gives **5 landmarks** | Heavier; best with GPU/TensorRT | Good with TensorRT / ONNX Runtime GPU |
| **YOLO-based face detectors** | General object detector trained for faces | Fast on GPU, easy to fine-tune | Landmarks depend on the variant | Good with TensorRT |

**Baseline chosen for Lab 3–4:** Haar (already coded, needs nothing). **Plan:** compare against YuNet and SCRFD/RetinaFace in Labs 5–6.

## Lab 3: Interface, data, metrics, experiment plan
- **Frozen interface:** SG-1 section of `interfaces/INTERFACES.md`
- **Mock input:** `interfaces/mock/frames/*.png` and `mock_video.avi`
- **Mock output we provide to others:** `interfaces/mock/sg1_output.json`
- **Datasets:** **WIDER FACE** (public, has easy/medium/hard subsets with many small faces). Our own: ~50 classroom frames with boxes drawn by us (tool: CVAT or LabelImg). Record only with classmates' permission.
- **Metrics:**
  - **Precision** = of the boxes we drew, how many are real faces
  - **Recall** = of the real faces, how many we found (the most important one for attendance!)
  - A detection counts as correct if it overlaps the true box with **IoU ≥ 0.5**
  - Recall on **small faces** (width < 40 px) reported separately
  - **Speed:** ms per frame (PC now, Jetson in Lab 9)
- **Experiment plan:** run Haar vs YuNet vs SCRFD on the same frames → table of precision, recall, small-face recall, ms/frame → choose using the evidence. Also test 2–3 confidence thresholds and input resolutions.

## How to run
```bash
python module_sg1/test_sg1.py      # Lab 3 gate test
```

## Current performance
Interface: ✅ passes. Accuracy: not measured yet (Lab 4). On cartoon mock frames Haar finds only some shapes, as expected, which is why it's only the baseline.

## Be ready to explain
- **What is IoU?** Overlap area ÷ combined area of two boxes. 1 = identical, 0 = no overlap.
- **Precision vs recall?** Precision: "are my boxes correct?" Recall: "did I find everyone?"
- **Why do we need landmarks?** SG-2 uses them to straighten faces before recognition.
- **Why is Haar the baseline and not the final choice?** No landmarks, misses small and turned faces.
- **What happens when no face is found?** We return `"faces": []`, never crash.

---
## Lab 4–6 work (added)

### Files
- `detector.py`: modes `mock`, `haar` (Lab 4 baseline) and `yunet` (Lab 5 candidate, gives 5 landmarks).
- `eval_sg1.py`: precision / recall / F1 / AP@0.5, recall by face size, FP per frame, ms per frame. Every run is appended to `evaluation/sg1_results.json`.
- `test_sg1.py`: interface gate + YuNet output-conversion test (runs without the model).

### Getting the YuNet model (not committed; `*.onnx` is in .gitignore)
```bash
mkdir -p module_sg1/models
wget -O module_sg1/models/face_detection_yunet_2023mar.onnx \
  https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
```
Check the file is ~230 KB. If it is ~100 bytes you downloaded a Git-LFS pointer: open the file page on GitHub and use the "Download raw file" button instead. Needs OpenCV >= 4.8 (`cv2.FaceDetectorYN`).

### Run
```bash
python module_sg1/eval_sg1.py --mode haar
python module_sg1/eval_sg1.py --mode yunet
python module_sg1/eval_sg1.py --mode yunet --frames <dir> --gt <gt.json> --tag room1
```

### Results log (mock data = pipeline check only, NOT accuracy evidence)
| Dataset | Method | P | R | AP@0.5 | R small | ms/frame (PC) |
|---|---|---|---|---|---|---|
| mock | mock | 1.00 | 1.00 | 1.00 | 1.00 | – (evaluator sanity check) |
| mock | Haar | 1.00 | 0.16 | 0.16 | 0.00 | 35 |
| real | Haar | | | | | |
| real | YuNet @0.6 | | | | | |
