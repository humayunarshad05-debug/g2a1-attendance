# SG-3 - Student Face Recognition
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-3
**Members:** Mudassar Shakeel (454982), Taha Mahmood (454573)
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo video (updated version):** [`sg3_recognition_demo_FINAL.mp4`](sg3_recognition_demo_FINAL.mp4) — committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Turns an aligned 112x112 face into a student ID or `UNKNOWN`. The module that decides whether a stranger can ever be marked present.

## 2. Selected algorithm

### Primary
**SFace** (OpenCV Zoo, 128-d embedding), **cosine similarity**, threshold **0.65**, with the gallery **enrolled from the classroom camera**.

**Why:** The threshold is the lowest value at which **no held-out stranger is ever accepted** (enrolled students score 0.598, real strangers 0.514). It is deliberately not the value that maximises accuracy: because attendance aggregates over hundreds of frames, time amplifies the noise as well as the signal, so a stranger with an 8.8% per-frame false-accept rate is still certain to be marked present. Camera enrolment is primary because phone portraits score 0.33 against classroom crops - the level of a deliberately *wrong* match - while camera-enrolled crops score 0.60.

### Backup / alternative
**SFace, cosine 0.60**, and **buffalo_s** (InsightFace `w600k_mbf.onnx` through onnxruntime) as an alternative model.

**Why:** 0.60 is the fallback if SG-4 and SG-5 show the voting cannot absorb the reject rate that 0.65 implies. buffalo_s is documented and wired but not calibrated - its feasibility is established, its threshold is not, and it carries a non-commercial research licence.

### Considered and rejected
**cosine 0.363**, the OpenCV Zoo tutorial default: a 30-36% false-accept rate, which disqualifies it for attendance. **Normalised L2** at the equivalent radius: measured *identical* to cosine, confirming it is decision-equivalent rather than an improvement. **Raw-pixel matching** (the Lab 4 baseline): works on mock data only.

## 3. Measured results

| Metric | Value |
|---|---|
| False accept rate at 0.65, held-out people | **0.0%** |
| Wrong-identity errors | **0** at every threshold tested |
| Rank-1, camera-enrolled gallery | 61-76% |
| Portrait gallery vs classroom crops | 0.33 - the level of a wrong match |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
cd module_sg3/week5_sface && python3 -m unittest discover -s tests -v
```

```bash
python3 datasets/tools/build_named_gallery.py
```

```bash
python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180
```

```bash
cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py
```

The unit tests need no model or data. The gallery builders need the photos or the recording; the open-set experiment reproduces the threshold choice.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `module_sg3/week5_sface/results/open_set/`, `.../camera_enrolment/`, `.../aggregation/`
- `module_sg3/weekly_work/*/README.md` - four experiment write-ups
- `module_sg3/week5_sface/models/manifest.json` - models pinned by SHA-256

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
