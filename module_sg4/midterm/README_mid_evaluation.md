# SG-4 - Multi-Person Tracking & Identity Association
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** SG-4
**Members:** Shehryar Khan (425520), Muhammad Hussain (457358)
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** 2026-11-17


**Final demo video (updated version):** [`sg4_tracking_demo_FINAL.mp4`](sg4_tracking_demo_FINAL.mp4) — committed in this folder, and attached to the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same name. See [`demo_link.md`](demo_link.md) for what it shows.

---

## 1. What this module does

Links boxes across frames so one person keeps one track ID, identity votes accumulate over time, and recognition does not have to run on every face in every frame.

## 2. Selected algorithm

### Primary
**IoU tracker** (greedy overlap matching), `iou_threshold=0.3`, **`max_missed=15`**, with identity by highest total vote confidence.

**Why:** Best on every metric measured on 1631 real detections: **2 ID switches**, 1.05 tracks per seat, 95.1% of seats held by a single track, 0.75 ms per frame. The decisive parameter is `max_missed`: raising it from 5 to 15 frames cut switches from 6 to 2 for 0.03 ms, because SG-1 loses a face whenever a student turns their head and a short memory kills the track.

### Backup / alternative
**SORT** - a constant-velocity Kalman filter with globally optimal Hungarian assignment - implemented and available via `--tracker sort`.

**Why:** Kept for the condition under which it should win: a moving camera, or measuring arrivals and departures rather than mid-lecture, where people actually walk. It is the backup rather than the primary because we measured it losing here - see below.

### Considered and rejected
**SORT as the primary** (10-14 ID switches) and **SORT + ByteTrack two-stage association** (12). This was the surprise: seated students have no motion, so a constant-velocity filter estimates velocity from detector jitter and then predicts movement that never happens, pushing the predicted box off the real face. A negative result we kept rather than hid.

## 3. Measured results

| Metric | Value |
|---|---|
| ID switches (1631 real detections, 60 frames) | **2** (SORT: 10-14) |
| Tracks per seat (ideal 1.00) | 1.05 |
| Seats held by a single track | 95.1% |
| Detections assigned to a track | 100% |

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

```bash
python3 module_sg4/test_sg4.py
```

```bash
python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \
    --start 1200 --frames 60 --stride 5
```

The gate test needs no data. The evaluation runs SG-1 over real video and scores six tracker configurations against a seat-position reference.

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

- `evaluation/sg4_cr29_lab6.md` - six-tracker comparison table
- `evaluation/sg4_results.json` - logged runs
- `module_sg4/weekly_work/*/README.md` - write-ups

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
