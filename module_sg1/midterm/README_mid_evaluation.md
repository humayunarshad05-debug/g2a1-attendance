# SG-1 - Classroom Face Detection
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-1
**Members:** Abbas Rahman (453811), Hamayun Arshad (454460)
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo videos (updated versions):** [`sg1_detection_demo_classroom_FINAL.mp4`](sg1_detection_demo_classroom_FINAL.mp4) (detection on a full lecture room) and [`sg1_detection_demo_FINAL.mp4`](sg1_detection_demo_FINAL.mp4) (live on a webcam) — both committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Takes one camera frame and returns a box, a confidence and 5 landmarks for every face. Everything downstream depends on it: a face missed here can never be marked present.

## 2. Selected algorithm

### Primary
**YuNet** (OpenCV `FaceDetectorYN`, ~75k-parameter CNN), score threshold **0.5**, run at **native camera resolution**.

**Why:** Best on every column we measured, on 83 hand-checked faces from our own lecture: precision 0.964, recall 0.976, F1 0.970, small-face recall 1.000 - and at 72 ms/frame it is also the **fastest** of the three candidates. It is the only one of the three that is both accurate here and small enough for the Jetson (232 KB).

### Backup / alternative
**SCRFD-10GF with 2x2 tiled inference** (InsightFace model via onnxruntime).

**Why:** Reaches the same F1 (0.969) by a completely different route, and is **resolution-independent** - 0.940 recall whether it is fed 2560 px or 1280 px. That matters because YuNet collapses to 0.289 recall at 1280 px, so if the Jetson cannot afford full-resolution frames this is the fallback. It costs about 10x the compute, which is why it is the backup and not the primary.

### Considered and rejected
**Haar cascade** (the Week 4 baseline): recall 0.108 on real classroom faces, and the slowest of the three at 271 ms - a 2001 method on a 2026 problem. **SCRFD without tiling**: 0.759 recall, beaten by a model 1/70th its size, because it letterboxes every input to 640x640 and throws the resolution away.

## 3. Measured results

| Metric | Value |
|---|---|
| Precision / Recall / F1 @IoU 0.5 | 0.964 / 0.976 / 0.970 |
| Recall on small faces (<40 px) | 1.000 |
| False positives per frame | 1.00 |
| Test set | 83 hand-checked faces + 4 ignore regions, 3 frames of our own lecture |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
python3 module_sg1/test_sg1.py
```

```bash
python3 module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29
```

The first command is the interface gate test and needs no data or model. The second reproduces the full comparison table and needs the YuNet model (see `module_sg1/README.md` for the one-line download) and the labelled frames.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `evaluation/sg1_cr29_lab6.md`, `evaluation/sg1_cr29_lab7.md` - generated tables
- `evaluation/sg1_results.json` - 32 logged runs
- `module_sg1/weekly_work/lab{6,7,8}_*/README.md` - per-lab write-ups

## 6. Known limitations

Stated in full in the module's `WEEK8_MIDTERM.md` and the per-lab write-ups under
`weekly_work/`. The project-wide gaps that affect every sub-group are: **no roster**
(identities are folder names or seat numbers, with no consent recorded), **no manual
roll call** for any lecture (so end-to-end attendance accuracy has no ground truth),
and **no GPU path on the Jetson** (every reading is CPU-only).

## AI-generated and open-source code (required disclosure)

**AI assistance.** A part of this module - code, experiments and the
written documentation - was produced with the help of **Claude (Anthropic), used through Claude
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
