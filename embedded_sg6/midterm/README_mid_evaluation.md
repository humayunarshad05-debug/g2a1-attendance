# SG-6 - Embedded Deployment & System Integration
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-6
**Members:** Malik Muhammad Rizwan, Ghulam Muhammad Khan
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo video (updated version):** [`sg6_jetson_deployment_demo_FINAL.mp4`](sg6_jetson_deployment_demo_FINAL.mp4) — committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Keeps one reproducible environment across the laptop and the Jetson, checks every module still works after merging, and measures what the system costs on the target hardware.

## 2. Selected algorithm

### Primary
**Sampled pipeline on the Jetson Orin Nano**: detection every 3rd frame, recognition at most once per track per 2 seconds, tracking and the attendance decision on every frame; USB camera at 640x480 via V4L2.

**Why:** It is the configuration that actually keeps up. Measured on the board on 27 Oct: **30 FPS live at 640x480**, limited by the camera rather than the computation, at 7.7 W and 52 C. Running every stage on every frame instead gives 0.8 FPS on 2560x1440 video.

### Backup / alternative
**Recorded-video processing** with `--every N` sampling, and the laptop as the development host.

**Why:** A lecture does not need 30 decisions a second - about one sample per second is plenty for attendance. Sampling walks a 70-minute recording in about 3 minutes and produces the same session report, which is the fallback if live throughput is ever insufficient.

### Considered and rejected
**Shrinking the detector input to buy FPS.** It is the obvious lever and we rejected it on SG-1's evidence: recall collapses from 0.976 to 0.289 at 1280 px, so it would buy speed with most of the system's accuracy. The correct lever is the GPU, which is currently unavailable (blocker 1).

## 3. Measured results

| Metric | Value |
|---|---|
| Jetson boots, stack documented | Ubuntu 24.04.5, L4T R39.2.1, Python 3.12.3, OpenCV 4.11.0 |
| Integration checks on the Jetson | **9 / 9 passing**; gate tests 7 / 7 |
| Live camera pipeline | **30.0 FPS at 640x480**, 48% CPU, 7.7 W |
| Whole pipeline on 2560x1440 video | 0.8 FPS (laptop 2.7 FPS) |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
python3 run_all_gate_tests.py
```

```bash
python3 embedded_sg6/check_integration.py
```

```bash
python3 embedded_sg6/jetson_benchmark.py \
    --model module_sg1/models/face_detection_yunet_2023mar.onnx \
    --width 2560 --height 1440 --frames 100 --warmup 20
```

```bash
python3 integration/live_demo.py --camera 0 \
    --gallery module_sg3/week5_sface/galleries/class.json
```

On the Jetson, activate the project environment first: `source ~/venv-g2a1/bin/activate`. The system OpenCV 4.6 is too old for the YuNet model and will fail.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `documentation/G2A1_Jetson_Readings.pdf` - the 27 Oct measurements
- `embedded_sg6/results/` - benchmark CSV/Markdown and system info
- `embedded_sg6/INTEGRATION_ISSUES.md` - issues with owners and status

## 6. Known limitations

Stated in full in the module's `WEEK8_MIDTERM.md` and the per-lab write-ups under
`weekly_work/`. The project-wide gaps that affect every sub-group are: **no roster**
(identities are folder names or seat numbers, with no consent recorded), **no manual
roll call** for any lecture (so end-to-end attendance accuracy has no ground truth),
and **no GPU path on the Jetson** (every reading is CPU-only).

## AI-generated and open-source code (required disclosure)

**AI assistance.** A substantial part of this module - code, experiments and all of the
written documentation - was produced with **Claude (Anthropic), used through Claude
Code**. The work was directed by the sub-group: we supplied the problem, the data, the
constraints and the decisions about what to measure, and we reviewed and ran everything
that is committed here. The experiments and their numbers are real runs on our own data,
not generated text. This disclosure covers the whole repository, not only this module,
and is repeated in the root `README.md`.

**Open-source components used.**

| Component | Source | Licence / terms |
|---|---|---|
| OpenCV (`opencv-python`) | https://opencv.org | Apache 2.0 |
| YuNet face detector (`face_detection_yunet_2023mar.onnx`) | OpenCV Zoo - https://github.com/opencv/opencv_zoo | MIT (model card in `module_sg1/models/`) |
| SFace recogniser (`face_recognition_sface_2021dec.onnx`) | OpenCV Zoo - https://github.com/opencv/opencv_zoo | Apache 2.0 (licence file kept in `module_sg3/week5_sface/models/`) |
| SCRFD-10GF detector (`det_10g.onnx`, from InsightFace `buffalo_l`) | https://github.com/deepinsight/insightface | **Non-commercial research use only** - acceptable for this coursework, must not ship in a product |
| SORT tracking algorithm | Bewley et al., 2016 - https://github.com/abewley/sort | re-implemented from the paper, not copied |
| ByteTrack two-stage association | Zhang et al., 2022 - https://github.com/ifzhang/ByteTrack | idea only, re-implemented |
| NumPy, SciPy, onnxruntime, reportlab | PyPI | BSD / MIT / Apache 2.0 |

No code was copied from another student group or from a course solution.


---

*This README is generated by `documentation/make_midterm_submissions.py` so that the six
sub-group submissions stay consistent. Edit the generator, not this file.*
