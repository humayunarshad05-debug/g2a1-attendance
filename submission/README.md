# G2-A1 — Final Submission (`v1.0-final`)

**Automatic Class Attendance Monitoring**
CS-477 Computer Vision · SEECS, NUST · December 2026
Hardware target: NVIDIA Jetson Orin Nano 8 GB

Everything on the submission checklist is listed below, with a direct link.

| # | Deliverable | Where it is |
|---|---|---|
| 1 | System Engineering Document | [`System_Engineering_Document.docx`](System_Engineering_Document.docx) |
| 2 | Face-Off Presentation | [`FaceOff_Presentation.pptx`](FaceOff_Presentation.pptx) |
| 3 | Sub-group demo videos | [`subgroup_demo_videos/`](subgroup_demo_videos) |
| 4 | Complete end-to-end demo | [`end_to_end_demo.mp4`](end_to_end_demo.mp4) |
| 5 | Sub-group source code | [`../module_sg1`](../module_sg1) … [`../module_sg5`](../module_sg5), [`../embedded_sg6`](../embedded_sg6) |
| 6 | Integrated source code | [`../integration`](../integration) |
| 7 | GitHub Release | tag `v1.0-final` on this repository |

---

## 1 · System Engineering Document

[`System_Engineering_Document.docx`](System_Engineering_Document.docx) — the
latest version, covering requirements, the six-stage architecture, interface
contracts between sub-groups, the hardware platform, and the measured results.

Supporting material already in the repository:

- [`../documentation/diagrams/hardware_connection.svg`](../documentation/diagrams/hardware_connection.svg) — camera, Jetson, power and display
- [`../documentation/diagrams/software_data_flow.svg`](../documentation/diagrams/software_data_flow.svg) — frame to register, stage by stage
- [`../documentation/system_engineering_plan.md`](../documentation/system_engineering_plan.md) — the working plan the document was built from

## 2 · Face-Off Presentation

[`FaceOff_Presentation.pptx`](FaceOff_Presentation.pptx) — the five-slide deck
presented at the SEECS CV Face-Off 2026 final. The demo clip is embedded in
slide 2 and plays in PowerPoint's slideshow mode. Full speaker notes are
attached to every slide; the spoken script is in
[`../documentation/faceoff_script.md`](../documentation/faceoff_script.md).

## 3 · Sub-group demo videos

One video per sub-group.

| Sub-group | Stage | Video | Length |
|---|---|---|---|
| SG-1 | Face detection | [`sg1_detection.mp4`](subgroup_demo_videos/sg1_detection.mp4) | 18 s |
| SG-2 | Quality check and alignment | [`sg2_quality_alignment.mp4`](subgroup_demo_videos/sg2_quality_alignment.mp4) | 18 s |
| SG-3 | Recognition | [`sg3_recognition.mp4`](subgroup_demo_videos/sg3_recognition.mp4) | 11 s |
| SG-4 | Tracking across frames | [`sg4_tracking.mp4`](subgroup_demo_videos/sg4_tracking.mp4) | 11 s |
| SG-5 | Attendance decision | [`sg5_attendance_decision.mp4`](subgroup_demo_videos/sg5_attendance_decision.mp4) | 11 s |
| SG-6 | Jetson deployment | [`sg6_jetson_deployment.mp4`](subgroup_demo_videos/sg6_jetson_deployment.mp4) | 6 s |

**What each one shows.** SG-1 and SG-2 share a recording, and SG-3, SG-4 and
SG-5 share another, because those stages run in the same pass over the same
frames — a face cannot be shown being aligned without first being detected, and
the attendance decision only exists because recognition and tracking produced
it. Each file is provided under its own sub-group's name so every stage has its
own deliverable.

- **SG-1 / SG-2** — the pipeline running live on a webcam: a face found, its
  quality checked, aligned, accepted, and marked present, with the per-stage
  timings printed on screen (SG-1 detect 22.5 ms, SG-2 align 2.0 ms).
- **SG-3 / SG-4 / SG-5** — a real room: several people identified by name,
  tracked across frames as they move, and written into the register with the
  time each one arrived, at 35.6 FPS.
- **SG-6** — the NVIDIA Jetson Orin Nano and camera as physically deployed.

## 4 · Complete end-to-end demo

[`end_to_end_demo.mp4`](end_to_end_demo.mp4) — one full pass of the system over
a recorded lecture: faces detected and named as the video plays, while the
register on the right fills itself and records the time each student arrived.
This is the same clip embedded in the Face-Off deck.

## 5 · Sub-group source code

Each sub-group owns one directory, each with its own `README.md`:

| SG | Directory | Stage |
|---|---|---|
| 1 | [`../module_sg1`](../module_sg1) | Face detection (YuNet) |
| 2 | [`../module_sg2`](../module_sg2) | Quality check and alignment |
| 3 | [`../module_sg3`](../module_sg3) | Recognition (SFace / ArcFace) |
| 4 | [`../module_sg4`](../module_sg4) | Tracking across frames |
| 5 | [`../module_sg5`](../module_sg5) | Attendance decision |
| 6 | [`../embedded_sg6`](../embedded_sg6) | Jetson deployment and integration |

The contracts the stages pass to each other are in
[`../interfaces`](../interfaces); measured results per stage are in
[`../evaluation`](../evaluation).

## 6 · Complete integrated source code

[`../integration`](../integration) wires all six stages into one running
pipeline.

```bash
pip install -r ../requirements.txt

# every module plus the pipeline, on mock data - expect 7/7
python ../run_all_gate_tests.py

# the integration check CI runs on every PR - expect 9/9
python ../embedded_sg6/check_integration.py
```

Run the whole system and watch it work:

```bash
# live, on a camera
python ../integration/live_demo.py --camera 0 \
    --gallery ../module_sg3/week5_sface/galleries/verified.json

# on a recorded lecture
python ../integration/live_demo.py --video <lecture.mp4> --start 900 \
    --gallery ../module_sg3/week5_sface/galleries/verified.json
```

Full options and the keyboard controls are in
[`../integration/LIVE_DEMO.md`](../integration/LIVE_DEMO.md).

> **Note on data.** Enrolment galleries, class recordings and face crops are
> real students' personal data and are deliberately kept out of this
> repository. The pipeline runs against mock data out of the box; point
> `--gallery` and `--video` at your own files to reproduce our results.

## 7 · Release

Tagged `v1.0-final` on this repository. The deliverables above are committed to
the repository itself, so the release is a tag of this exact state rather than
a separate upload.

---

## The system in one line

```
Camera → SG-1 Detect → SG-2 Quality/Align → SG-3 Recognise → SG-4 Track → SG-5 Decide → attendance register
                              all six stages running on the Jetson Orin Nano, integrated by SG-6
```

Measured on our own lecture recordings: 207 ms per frame at 2560×1440 (down
from 651 ms after TensorRT conversion), 28.4 FPS at 1080p on 8.4 W, 81 of 83
faces detected, and zero false identifications at a match threshold of 0.65.
