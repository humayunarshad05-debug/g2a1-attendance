# SG-2 - Face Quality, Alignment & Preprocessing
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-2
**Members:** Muhammad Ibraheem (414115), Haleema Kausar
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo video (updated version):** [`sg2_quality_alignment_demo_FINAL.mp4`](sg2_quality_alignment_demo_FINAL.mp4) — committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Decides which detected faces are worth recognising, and straightens the ones that are so the recogniser always sees eyes in the same place.

## 2. Selected algorithm

### Primary
**Config E** - use SG-1's 5 landmarks, align by 5-point similarity transform, then a **second upright refinement pass**; CLAHE lighting correction; output 112x112 BGR.

**Why:** Best on every alignment metric, measured on 154 damage variants of 11 real student faces: residual tilt **18.35 deg -> 1.76 deg**, landmark error 38.5% -> 6.5% NME, consistency 0.259 -> 0.816. The second pass costs **0.08 ms**.

### Backup / alternative
**Config D** - the same 5-point alignment with a single pass.

**Why:** 0.47 ms instead of 0.55 ms and about 4 deg worse residual tilt. It is the fallback if Jetson profiling shows the refinement pass is unaffordable, since on a strongly tilted face the refinement re-runs the landmark detector and can cost 15-20 ms.

### Considered and rejected
**Config A** (crop and resize only, the Week 4 baseline): 20.55 deg residual tilt and no landmarks. **Config B** (Haar eye detector): finds eyes on only 93% of faces and is 7x slower than D. **Config C** (re-running YuNet inside the box): identical to D to three decimals for **16x the time** - which is the concrete argument for keeping landmarks in the frozen interface instead of each module re-detecting them.

## 3. Measured results

| Metric | Value |
|---|---|
| Residual tilt after alignment | 1.76 deg (baseline 18.35 deg) |
| Landmark error (NME) | 6.5% (baseline 38.5%) |
| Consistency, rotated vs clean | 0.816 (baseline 0.259) |
| Accept rate on real classroom faces | **2.5% at Week 5 defaults**, 45.5% relaxed |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
python3 module_sg2/test_sg2_interface.py
```

```bash
python3 module_sg2/get_test_faces.py --enrollment
```

```bash
python3 module_sg2/run_experiment.py --images test_data
```

```bash
python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4
```

The first command is the interface gate test and needs no model. The others build the test set from our own enrolment photos and reproduce the five-config comparison and the threshold sweep.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `evaluation/sg2_cr29_thresholds.md` - threshold sweep on 314 real faces
- `module_sg2/results/` - the five-config comparison output
- `module_sg2/interface/SG2_V1_INTERFACE.md` - the contract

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
