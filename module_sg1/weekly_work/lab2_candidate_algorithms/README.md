# Lab 2 — Research & Candidate Algorithms (SG-1)

No code this week (implementation starts Lab 3-4) — deliverable is the
literature/technology survey and baseline choice.

## Candidate approaches considered

| Approach | How it works (simply) | Good | Bad | Jetson suitability |
|---|---|---|---|---|
| **Haar cascade** (Viola–Jones, 2001), *our baseline* | Slides a window over the image checking simple light/dark patterns | Built into OpenCV, fast on CPU, no download | Misses small/turned faces, many false boxes, no landmarks | Runs, but accuracy too low |
| **YuNet** (OpenCV `FaceDetectorYN`) | Tiny neural network | Very small and fast, gives **5 landmarks** | Weaker on very small faces than bigger models | Very good |
| **RetinaFace / SCRFD** (InsightFace) | Deeper neural networks trained on WIDER FACE | Strong on **small faces**, gives **5 landmarks** | Heavier; best with GPU/TensorRT | Good with TensorRT / ONNX Runtime GPU |
| **YOLO-based face detectors** | General object detector trained for faces | Fast on GPU, easy to fine-tune | Landmarks depend on the variant | Good with TensorRT |

## Baseline decision
**Chosen for Lab 3-4: Haar** (already available in OpenCV, needs no download,
lets everyone downstream start immediately). **Plan:** compare against YuNet and
SCRFD/RetinaFace in Labs 5-6 using real data, then switch the pipeline to
whichever wins on evidence.

*(Source: `module_sg1/README.md`, "Lab 2" section.)*
