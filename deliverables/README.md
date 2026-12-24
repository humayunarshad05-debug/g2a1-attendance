# G2-A1 — Final Deliverables (`v1.0-final`)

**Automatic Class Attendance Monitoring**
CS-477 Computer Vision · SEECS, NUST · December 2026
Hardware target: NVIDIA Jetson Orin Nano 8 GB

Every item on the submission checklist, with its exact path in this repository.

| # | Deliverable | Exact path |
|---|---|---|
| 1 | System Engineering Document | [`deliverables/System_Engineering_Document.docx`](System_Engineering_Document.docx) |
| 2 | Face-Off Presentation | [`deliverables/FaceOff_Presentation.pptx`](FaceOff_Presentation.pptx) |
| 3 | Sub-group demo videos | one per sub-group, inside each sub-group's own `midterm/` folder — [table below](#3--sub-group-demo-videos) |
| 4 | Complete end-to-end demo | [`deliverables/end_to_end_demo.mp4`](end_to_end_demo.mp4) |
| 5 | Sub-group source code | [`module_sg1`](../module_sg1) … [`module_sg5`](../module_sg5), [`embedded_sg6`](../embedded_sg6) |
| 6 | Integrated source code | [`integration/`](../integration) |
| 7 | GitHub Release | tag [`v1.0-final`](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) |

Every video is a committed `.mp4` under GitHub's 100 MB limit, and each is also
attached to the `v1.0-final` release as a downloadable asset.

---

## 1 · System Engineering Document

[`System_Engineering_Document.docx`](System_Engineering_Document.docx) — the
latest version: requirements, the six-stage architecture, the interface
contracts between sub-groups, the hardware platform and the measured results.

Supporting material:

- [`../documentation/diagrams/hardware_connection.svg`](../documentation/diagrams/hardware_connection.svg) — camera, Jetson, power and display
- [`../documentation/diagrams/software_data_flow.svg`](../documentation/diagrams/software_data_flow.svg) — frame to register, stage by stage
- [`../documentation/system_engineering_plan.md`](../documentation/system_engineering_plan.md) — the working plan behind the document

## 2 · Face-Off Presentation

[`FaceOff_Presentation.pptx`](FaceOff_Presentation.pptx) — the five-slide deck
presented at the SEECS CV Face-Off 2026 final. The demo clip is embedded in
slide 2 and plays in PowerPoint's slideshow mode; speaker notes are attached to
every slide. The spoken script is at
[`../documentation/faceoff_script.md`](../documentation/faceoff_script.md).

## 3 · Sub-group demo videos

One video per sub-group, each committed inside its own sub-group's `midterm/`
folder, as the submission instructions ask.

| Sub-group | Stage | Committed video file | Length | Size |
|---|---|---|---|---|
| SG-1 | Face detection — classroom | [`module_sg1/midterm/sg1_detection_demo_classroom_FINAL.mp4`](../module_sg1/midterm/sg1_detection_demo_classroom_FINAL.mp4) | 10 s | 11 MB |
| SG-1 | Face detection — live | [`module_sg1/midterm/sg1_detection_demo_FINAL.mp4`](../module_sg1/midterm/sg1_detection_demo_FINAL.mp4) | 18 s | 20 MB |
| SG-2 | Quality check and alignment | [`module_sg2/midterm/sg2_quality_alignment_demo_FINAL.mp4`](../module_sg2/midterm/sg2_quality_alignment_demo_FINAL.mp4) | 18 s | 20 MB |
| SG-3 | Recognition | [`module_sg3/midterm/sg3_recognition_demo_FINAL.mp4`](../module_sg3/midterm/sg3_recognition_demo_FINAL.mp4) | 11 s | 4 MB |
| SG-4 | Tracking across frames | [`module_sg4/midterm/sg4_tracking_demo_FINAL.mp4`](../module_sg4/midterm/sg4_tracking_demo_FINAL.mp4) | 11 s | 4 MB |
| SG-5 | Attendance decision | [`module_sg5/midterm/sg5_attendance_decision_demo_FINAL.mp4`](../module_sg5/midterm/sg5_attendance_decision_demo_FINAL.mp4) | 17 s | 3 MB |
| SG-6 | Jetson deployment | [`embedded_sg6/midterm/sg6_jetson_deployment_demo_FINAL.mp4`](../embedded_sg6/midterm/sg6_jetson_deployment_demo_FINAL.mp4) | 6 s | 1.3 MB |

Each `midterm/demo_link.md` describes what its own video shows.

**Why some footage is shared.** SG-1 and SG-2 share a recording, and SG-3 and
SG-4 share another, because those stages run in the same pass over the same
frames — a face cannot be shown being aligned without first being detected, and
tracking is what carries a recognised face from frame to frame. SG-5's video is
its own recording, made on the Jetson. Each sub-group has its own video file in
its own folder.

## 4 · Complete end-to-end demo

[`end_to_end_demo.mp4`](end_to_end_demo.mp4) (2 MB) — one full pass of the whole
system over a recorded lecture: faces detected and named as the video plays,
while the register on the right fills itself and records the time each student
arrived. This is the clip embedded in the Face-Off deck.

## 5 · Sub-group source code

| SG | Directory | Stage |
|---|---|---|
| 1 | [`../module_sg1`](../module_sg1) | Face detection (YuNet) |
| 2 | [`../module_sg2`](../module_sg2) | Quality check and alignment |
| 3 | [`../module_sg3`](../module_sg3) | Recognition (SFace / ArcFace) |
| 4 | [`../module_sg4`](../module_sg4) | Tracking across frames |
| 5 | [`../module_sg5`](../module_sg5) | Attendance decision |
| 6 | [`../embedded_sg6`](../embedded_sg6) | Jetson deployment and integration |

Each has its own `README.md` and a `midterm/` folder holding that sub-group's
evaluation README, run instructions, latency figures and demo video. The
contracts the stages pass between each other are in
[`../interfaces`](../interfaces); measured results per stage are in
[`../evaluation`](../evaluation).

## 6 · Complete integrated source code

[`../integration`](../integration) wires all six stages into one running
pipeline. Verified on 23 December 2026:

```bash
pip install -r ../requirements.txt

python ../run_all_gate_tests.py              # 7/7  - ALL GATE TESTS PASSED
python ../embedded_sg6/check_integration.py  # 9 passed, 0 failed
```

Run the whole system:

```bash
# live, on a camera
python ../integration/live_demo.py --camera 0 \
    --gallery ../module_sg3/week5_sface/galleries/verified.json

# on a recorded lecture
python ../integration/live_demo.py --video <lecture.mp4> --start 900 \
    --gallery ../module_sg3/week5_sface/galleries/verified.json
```

Full options and keyboard controls: [`../integration/LIVE_DEMO.md`](../integration/LIVE_DEMO.md).

> **Note on data.** Enrolment galleries, class recordings and face crops are
> real students' personal data and are deliberately kept out of this
> repository. The pipeline runs against mock data out of the box; point
> `--gallery` and `--video` at your own files to reproduce our results.

## 7 · Release

[`v1.0-final`](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final).
Every file above is committed in the repository and also attached to the
release as a downloadable asset, so nothing needs cloning to be opened.

---

## The system in one line

```
Camera → SG-1 Detect → SG-2 Quality/Align → SG-3 Recognise → SG-4 Track → SG-5 Decide → attendance register
                              all six stages running on the Jetson Orin Nano, integrated by SG-6
```

Measured on our own lecture recordings: 207 ms per frame at 2560×1440 (down
from 651 ms after TensorRT conversion), 28.4 FPS at 1080p on 8.4 W, 81 of 83
faces detected, and zero false identifications at a match threshold of 0.65.
