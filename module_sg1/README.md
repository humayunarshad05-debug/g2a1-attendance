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
→ **Done in Lab 6. Outcome: YuNet wins on every axis** (accuracy, small faces, speed); SCRFD-10GF
loses because its fixed 640x640 input throws away the resolution these small faces need.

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
python module_sg1/test_sg1.py      # Lab 3 gate test (no model needed)
```

## Current performance (Week 8 / Lab 6-8)
**Shipped configuration: YuNet, `score_threshold=0.5`, native camera resolution.**
Measured on 83 hand-checked faces from our own lecture recording
(`datasets/raw/cr29_2026-10-06`, 3 labelled frames):

| | Precision | Recall | F1 | Recall small <40px | ms/frame (laptop CPU) |
|---|---|---|---|---|---|
| Haar (Week 4 baseline) | 0.900 | 0.108 | 0.194 | 0.120 | 271 |
| **YuNet @0.5 (shipped)** | **0.964** | **0.976** | **0.970** | **1.000** | **72** |
| SCRFD-10GF @0.5 | 0.913 | 0.759 | 0.829 | 0.720 | 145 |
| SCRFD-10GF @0.5 tiled 2x2 (backup) | 1.000 | 0.940 | 0.969 | 0.920 | 743 |

Interface: ✅ passes, unchanged since Lab 3. Full write-ups:
[Lab 6 comparison](weekly_work/lab6_quantitative_comparison/README.md) ·
[Lab 7 robustness](weekly_work/lab7_robustness/README.md) ·
[Lab 8 integration gate](weekly_work/lab8_integration_gate/README.md) ·
[**Week 8 midterm report & demo script**](WEEK8_MIDTERM.md).

**Read the recall column with care:** the ground truth was seeded by detectors and corrected by
hand, so recall figures are upper bounds and the comparison is biased towards the models that
seeded it. `datasets/README.md` explains the protocol and the fix.

## Be ready to explain
- **What is IoU?** Overlap area ÷ combined area of two boxes. 1 = identical, 0 = no overlap.
- **Precision vs recall?** Precision: "are my boxes correct?" Recall: "did I find everyone?"
- **Why do we need landmarks?** SG-2 uses them to straighten faces before recognition.
- **Why is Haar the baseline and not the final choice?** No landmarks, misses small and turned faces.
- **What happens when no face is found?** We return `"faces": []`, never crash.

---
## Lab 4–6 work (added)

### Files
- `detector.py`: modes `mock`, `haar` (Lab 4 baseline), `yunet` (Lab 5-6 winner, 5 landmarks) and
  `scrfd` (Lab 6 candidate, SCRFD-10GF via onnxruntime). Plus `resize=` (inference resolution)
  and `tiles="2x2"` (Lab 7 tiled inference); boxes always come back in original frame pixels.
- `eval_sg1.py`: precision / recall / F1 / AP@0.5, recall by face size, FP per frame, ms per
  frame, **ignore-region scoring**. Every run is appended to `evaluation/sg1_results.json`.
- `compare_sg1.py`: runs a whole experiment suite (`lab6`, `lab7`, `jetson`) and writes the
  Markdown comparison table.
- `make_demo_images.py`: annotated Haar/YuNet/SCRFD comparison images for the demo.
- `test_sg1.py`: interface gate + YuNet output-conversion test (runs without the model).

### Getting the models (not committed; `*.onnx` is in .gitignore)
```bash
mkdir -p module_sg1/models
# YuNet (~230 KB) - the shipped detector
wget -O module_sg1/models/face_detection_yunet_2023mar.onnx \
  https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
# SCRFD-10GF (~17 MB) - the Lab 6 candidate / Lab 7 backup. Needs: pip install onnxruntime
wget -O module_sg1/models/scrfd_10g.onnx \
  https://huggingface.co/public-data/insightface/resolve/main/models/buffalo_l/det_10g.onnx
```
Check the file is ~230 KB. If it is ~100 bytes you downloaded a Git-LFS pointer: open the file page on GitHub and use the "Download raw file" button instead. Needs OpenCV >= 4.8 (`cv2.FaceDetectorYN`).

### Run
```bash
python module_sg1/eval_sg1.py --mode haar                    # mock data
python module_sg1/eval_sg1.py --mode yunet --score 0.5
python module_sg1/eval_sg1.py --mode scrfd --tiles 2x2       # Lab 7 tiled inference
python module_sg1/eval_sg1.py --mode yunet --resize 1280     # Lab 6 resolution sweep

# the real test set, whole suite at once -> evaluation/sg1_cr29_lab6.md
python module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt     datasets/raw/cr29_2026-10-06/gt.json --tag cr29
```
Building that test set from the raw recording: see `datasets/README.md`.

### Results log
`evaluation/sg1_results.json` holds all 32 logged runs. Mock-data rows prove the pipeline
connects; only the `cr29` rows are accuracy evidence.

| Dataset | Method | P | R | AP@0.5 | R small | ms/frame (PC) |
|---|---|---|---|---|---|---|
| mock | mock | 1.00 | 1.00 | 1.00 | 1.00 | – (evaluator sanity check) |
| mock | Haar | 1.00 | 0.16 | 0.16 | 0.00 | 35 |
| **cr29 (real)** | Haar | 0.900 | 0.108 | 0.106 | 0.120 | 271 |
| **cr29 (real)** | **YuNet @0.5** | **0.964** | **0.976** | **0.976** | **1.000** | **72** |
| **cr29 (real)** | SCRFD @0.5 | 0.913 | 0.759 | 0.733 | 0.720 | 145 |
| **cr29 (real)** | SCRFD @0.5 tiled 2x2 | 1.000 | 0.940 | 0.940 | 0.920 | 743 |
