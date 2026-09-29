# SG-6 Embedded Deployment & System Integration
**Members:** Malik Muhammad Rizwan (406651), Ghulam Muhammad Khan (476849)

## In plain words
Two jobs:
1. **Glue:** connect all five modules into **one program** that goes camera → attendance record.
2. **Jetson:** make that program run on the **NVIDIA Jetson Orin Nano 8GB** (a small computer with a GPU) and **measure** how fast it is.

The project guide is clear: **no end-to-end system on the Jetson = the team loses up to half of the 40% team grade.** This module is critical.

---

## Lab 1: Problem & system definition
- **Input:** all modules + camera
- **Processing:** capture frames → call SG-1…SG-5 in order → save attendance; measure time per module
- **Output:** a working Jetson application + performance numbers (FPS, latency, memory)
- **Challenges:** limited memory (8 GB shared between CPU and GPU), installing libraries on ARM, real-time speed, camera drivers.
- **Dependencies:** every other SG. **Everyone depends on us** for the shared Jetson environment.

## Lab 2: Candidate approaches (how to run models on the Jetson)
| Approach | Good | Bad |
|---|---|---|
| **Plain Python + OpenCV + ONNX Runtime (GPU)**, *our baseline* | Easy; same code as on PC | Not the fastest |
| **TensorRT engines** (convert ONNX → TensorRT, FP16) | Usually the fastest on Jetson | Conversion step; engines are device-specific |
| **NVIDIA DeepStream** (GStreamer pipelines) | Very efficient multi-stream video | Steep learning curve; hard to fit our custom Python modules |

**Camera options:** USB webcam (simplest, works with `cv2.VideoCapture(0)`) or CSI camera (e.g. IMX219, via a GStreamer pipeline).
**Baseline:** Python + OpenCV + ONNX Runtime, USB camera. Move heavy models (SG-1, SG-3) to TensorRT in Lab 10 if they're too slow.

## Lab 3: Interface, data, metrics, experiment plan
- **Integration interface:** every module is a class with `process(...)`; runner = `integration/run_pipeline.py` (see `interfaces/INTERFACES.md`, SG-6 section)
- **Mock test:** `python integration/run_pipeline.py` runs the whole chain on mock data and prints timing
- **Metrics:**
  - **End-to-end FPS** (frames per second)
  - **Latency per module** (ms), printed automatically by the runner
  - **Memory** (RAM/GPU) via `tegrastats` or `jtop`
  - Power mode used (`sudo nvpmodel -q`)
- **Experiment plan:** measure baseline on PC now → same on Jetson (Lab 9) → try FP16 TensorRT for SG-1/SG-3, lower input resolution, "recognize every N frames" (with SG-4) → table of FPS vs accuracy.

## Current performance
Full mock pipeline on a normal PC: ~260 FPS (cartoon frames, trivial models, so **not meaningful** for Jetson). Real-video path with Haar detector: ~26 FPS on PC. **Jetson numbers: to be measured.**

See **`jetson_setup.md`** for the setup checklist.

## Be ready to explain
- **What is FPS vs latency?** FPS = how many frames per second the system handles. Latency = how long one frame takes from camera to decision.
- **Why is the Jetson different from a laptop?** ARM CPU, small shared memory, different library installs; you must use the GPU well (TensorRT) to be fast.
- **What is TensorRT?** NVIDIA's tool that optimizes a trained model for their GPUs (e.g. using FP16 half-precision numbers).
- **How do you find the bottleneck?** The runner prints ms per module; the slowest one is optimized first.
