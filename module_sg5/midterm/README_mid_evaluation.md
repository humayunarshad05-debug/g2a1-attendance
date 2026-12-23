# SG-5 - Attendance Decision & Validation
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-5
**Members:** Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo video (updated version):** [`sg5_attendance_decision_demo_FINAL.mp4`](sg5_attendance_decision_demo_FINAL.mp4) — committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Turns a stream of identity observations into one attendance record per enrolled student, and records when each student arrived and left. Exists because recognition accuracy and attendance accuracy are not the same thing.

## 2. Selected algorithm

### Primary
**`vote_60`** - a 60% majority vote over a 5-second evidence window, requiring at least 3 observations above confidence 0.70, with a mean confidence of at least 0.75.

**Why:** Chosen by a rule written down **before** looking at the results - minimise `5 x false attendance + missed attendance` on development data only. It gives **4 false attendances against the baseline's 8** at 95.0% accuracy, over 120 labelled sessions with a seed-separated holdout. The 5:1 weight follows the project's own success criterion that a false Present is the error that defeats the system.

### Backup / alternative
**`count_n2`** - present after 2 confident observations.

**Why:** Better headline accuracy (96.67% against 95.00%) and six times faster to confirm (0.39 s against 2.33 s), but it **doubles false attendances**. It is the fallback if the team decides, after seeing real data, that missed attendance is the costlier error.

### Considered and rejected
The three **persistence** configurations: identical error counts to `count_n5_strict` but 1.6-3.5 s slower to confirm, so the extra waiting bought nothing. **`vote_90_strict`**: 8 more missed students for no reduction in false attendances.

## 3. Measured results

| Metric | Value |
|---|---|
| False attendances (development / holdout) | **4 / 2** (baseline 8 / 4) |
| Precision / recall / accuracy | 92.86% / 72.22% / 95.00% |
| Mean confirmation delay | 2.33 s |
| Unit tests | 28 / 28 passing, standard library only |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
cd module_sg5 && python3 -m sg5_attendance generate --output data
```

```bash
cd module_sg5 && python3 -m sg5_attendance evaluate
```

```bash
cd module_sg5 && python3 -m unittest discover -s tests -v
```

```bash
python3 module_sg5/session_log.py
```

**No packages to install** - SG-5 uses the Python standard library only. `generate` recreates the 120 labelled sessions from fixed seeds (hash verified), `evaluate` compares all nine rule configurations, and `session_log.py` self-tests the arrival/departure logic.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `module_sg5/results/week5/week5_report.md` - the generated comparison
- `module_sg5/configs/experiments/` - the nine configurations
- `module_sg5/data/` - 120 labelled sessions with SHA-256 manifest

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
