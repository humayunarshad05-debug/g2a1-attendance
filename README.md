# G2-A1 Automatic Class Attendance Monitoring
CS-477 Computer Vision · SEECS CV Face-Off 2026 · Target: NVIDIA Jetson Orin Nano 8GB
**Team Lead:** Hamayun Arshad

## 📂 Final submission (`v1.0-final`) — every deliverable and its exact path

**Documents** — in [`deliverables/`](deliverables)

| Deliverable | Exact path in this repository | Release asset name |
|---|---|---|
| System Engineering Document | [`deliverables/System_Engineering_Document.docx`](deliverables/System_Engineering_Document.docx) | `System_Engineering_Document.docx` |
| Face-Off Presentation | [`deliverables/FaceOff_Presentation.pptx`](deliverables/FaceOff_Presentation.pptx) | `FaceOff_Presentation.pptx` |

**Videos** — the complete demo in [`deliverables/`](deliverables), each sub-group's demo in its own `midterm/` folder. Every file is a committed `.mp4` well under GitHub's 100 MB limit.

| Video | Exact path in this repository | Size | Release asset name |
|---|---|---|---|
| Complete end-to-end demo | [`deliverables/end_to_end_demo.mp4`](deliverables/end_to_end_demo.mp4) | 2 MB | `end_to_end_demo.mp4` |
| SG-1 detection — classroom | [`module_sg1/midterm/sg1_detection_demo_classroom_FINAL.mp4`](module_sg1/midterm/sg1_detection_demo_classroom_FINAL.mp4) | 11 MB | `sg1_detection_demo_classroom_FINAL.mp4` |
| SG-1 detection — live | [`module_sg1/midterm/sg1_detection_demo_FINAL.mp4`](module_sg1/midterm/sg1_detection_demo_FINAL.mp4) | 20 MB | `sg1_detection_demo_FINAL.mp4` |
| SG-2 quality & alignment | [`module_sg2/midterm/sg2_quality_alignment_demo_FINAL.mp4`](module_sg2/midterm/sg2_quality_alignment_demo_FINAL.mp4) | 20 MB | `sg2_quality_alignment_demo_FINAL.mp4` |
| SG-3 recognition | [`module_sg3/midterm/sg3_recognition_demo_FINAL.mp4`](module_sg3/midterm/sg3_recognition_demo_FINAL.mp4) | 4 MB | `sg3_recognition_demo_FINAL.mp4` |
| SG-4 tracking | [`module_sg4/midterm/sg4_tracking_demo_FINAL.mp4`](module_sg4/midterm/sg4_tracking_demo_FINAL.mp4) | 4 MB | `sg4_tracking_demo_FINAL.mp4` |
| SG-5 attendance decision | [`module_sg5/midterm/sg5_attendance_decision_demo_FINAL.mp4`](module_sg5/midterm/sg5_attendance_decision_demo_FINAL.mp4) | 4 MB | `sg5_attendance_decision_demo_FINAL.mp4` |
| SG-6 Jetson deployment | [`embedded_sg6/midterm/sg6_jetson_deployment_demo_FINAL.mp4`](embedded_sg6/midterm/sg6_jetson_deployment_demo_FINAL.mp4) | 1.3 MB | `sg6_jetson_deployment_demo_FINAL.mp4` |

**Source code** — sub-group-wise in [`module_sg1`](module_sg1) … [`module_sg5`](module_sg5) and [`embedded_sg6`](embedded_sg6); the complete integrated pipeline in [`integration/`](integration).

**Release** — [`v1.0-final`](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final), with every file above attached as a downloadable asset.

Full index with a description of each item: **[`deliverables/README.md`](deliverables/README.md)**

```
Camera → SG-1 Detect → SG-2 Quality/Align → SG-3 Recognize → SG-4 Track → SG-5 Decide → attendance.json
                         all integrated and running on the Jetson by SG-6
```

## Quick start (every member should do this once)
```bash
pip install -r requirements.txt
python run_all_gate_tests.py          # 7/7 - every module + the pipeline on mock data
python3 embedded_sg6/check_integration.py   # 9/9 - the same check CI runs on every PR
```

## Where the project stands (Week 8, midterm)

| SG | Module | Reached | Headline result on our own recording |
|---|---|---|---|
| 1 | Detection | Lab 8 | YuNet @0.5 native: **P 0.964 / R 0.976 / F1 0.970**, 72 ms |
| 2 | Quality & alignment | Lab 8 | Config E: residual tilt **18.4° → 1.8°**; defaults accept only **2.5%** of real faces |
| 3 | Recognition | Lab 8 | cosine 0.60: **FAR 0.0%**, zero wrong identities; portrait gallery **does not transfer** to our camera |
| 4 | Tracking | Lab 8 | IoU + `max_missed=15`: **2 ID switches**, 0.75 ms. SORT measured as worse |
| 5 | Attendance decision | Lab 8 | `vote_60`: 4 false attendances vs baseline 8 — **synthetic data only** |
| 6 | Jetson & integration | Lab 9 | Jetson booted and measured: **30 FPS live at 640x480**, 0.8 FPS on 2560x1440 video |

**Start here for the midterm:** [`documentation/WEEK8_MIDTERM_TEAM.md`](documentation/WEEK8_MIDTERM_TEAM.md)
— demo running order, rubric mapping, and the three gaps to state out loud.
Each pair has its own `module_sgN/WEEK8_MIDTERM.md` with a timed script and a
"be ready to explain" list.

## Live demo — the whole system, with a picture

```bash
python integration/live_demo.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --start 1200 --gallery module_sg3/week5_sface/galleries/verified.json

python integration/live_demo.py --camera 0 --gallery module_sg3/week5_sface/galleries/verified.json
```

Real time (~22-25 FPS at 2560x1440) by detecting every 3rd frame and recognising each
track at most once every 2 seconds. Boxes are colour-coded: green Present, yellow
recognised, grey UNKNOWN, **red rejected by SG-2 with the reason printed underneath**.
Full guide, keys and flags: [`integration/LIVE_DEMO.md`](integration/LIVE_DEMO.md).

## The same pipeline without a window (batch run)
```bash
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json
```

## What's where
| Folder | Owner | Contents |
|---|---|---|
| `interfaces/` | whole team | **`INTERFACES.md` (frozen V1 contract)**, `validate.py`, `make_mock_data.py` |
| `module_sg1/` | Abbas, Hamayun | face detection — Haar, YuNet, SCRFD, tiled inference |
| `module_sg2/` | Ibraheem, Haleema | quality checks + 5-point alignment |
| `module_sg3/` | Mudassar, Taha | recognition with UNKNOWN rejection (SFace) |
| `module_sg4/` | Shehryar, Hussain | IoU / SORT / ByteTrack tracking with identity voting |
| `module_sg5/` | Omer, Mahad | attendance decision rules |
| `embedded_sg6/` | Rizwan, Ghulam | Jetson setup, benchmark, integration check |
| `integration/` | SG-6 | `run_pipeline.py` — the full system (mock / video / camera) |
| `datasets/` | whole team | **how the test set and enrolment set are built** + consent rules |
| `evaluation/` | whole team | agreed metrics and every logged result |
| `documentation/` | lead | system definition, status board, midterm pack, report template |

Every module folder has a `README.md`, a `WEEK8_MIDTERM.md`, and `weekly_work/labN_*/`
write-ups for each lab.

## Our data
Both live outside git (gitignored, and they are photographs of identifiable classmates):

* **`Class Dataset/CR # 29 ... .mp4`** — 70 min, 2560x1440, ~30 students. The real test data.
* **`Class Dataset/IMG_*.HEIC`** — 52 enrolment portraits (2 captures per student).

`datasets/README.md` has the procedure for turning both into labelled sets, the
annotation protocol, and the consent rules. **Nobody's face, gallery or embedding goes
into git.**

## Important honesty notes
- Mock data is **cartoon faces**. It proves the modules **connect** (the Lab 3 gate). It
  proves nothing about accuracy. Only results tagged `cr29` are accuracy evidence.
- SG-1's ground truth was **seeded by detectors and corrected by hand**, so its recall
  figures are upper bounds. Stated wherever they appear.
- **SG-5's attendance results are entirely synthetic.**
- **Jetson readings exist since 27 Oct 2026** (`documentation/G2A1_Jetson_Readings.pdf`), but they are
  **CPU-only**: the Orin GPU is unused because no CUDA toolkit is installed. Figures elsewhere in
  this repository dated before that are laptop-only.
- **No end-to-end attendance accuracy exists**, because no lecture has a manual roll call
  and enrolment does not yet transfer to the classroom camera.


## Post-midterm submission (advisory of 17 Nov 2026)

Each sub-group's submission is in `<module>/midterm/`:

| Sub-group | Folder |
|---|---|
| SG-1 Detection | `module_sg1/midterm/` |
| SG-2 Quality & alignment | `module_sg2/midterm/` |
| SG-3 Recognition | `module_sg3/midterm/` |
| SG-4 Tracking | `module_sg4/midterm/` |
| SG-5 Attendance decision | `module_sg5/midterm/` |
| SG-6 Jetson & integration | `embedded_sg6/midterm/` |

Each contains `README_mid_evaluation.md` (primary and backup algorithm with the reason),
`code/` (run command + requirements), `latency.md` (laptop **and** Jetson figures, shared
across sub-groups) and `demo_link.md`. Email drafts: `documentation/midterm_demo_emails.md`.

## AI-generated and open-source code (disclosure)

**AI assistance.** A substantial part of this repository - code, experiments and all of
the written documentation - was produced with **Claude (Anthropic), used through Claude
Code**. The team directed the work: we supplied the problem, the data, the constraints
and the decisions about what to measure, and we reviewed and ran what is committed. Every
number reported is a real run on our own data. Several results overturned our own earlier
conclusions and are recorded as such rather than quietly corrected.

**Open-source components.**

| Component | Source | Licence / terms |
|---|---|---|
| OpenCV (`opencv-python`) | https://opencv.org | Apache 2.0 |
| YuNet detector `face_detection_yunet_2023mar.onnx` | [OpenCV Zoo](https://github.com/opencv/opencv_zoo) | MIT |
| SFace recogniser `face_recognition_sface_2021dec.onnx` | [OpenCV Zoo](https://github.com/opencv/opencv_zoo) | Apache 2.0 |
| SCRFD-10GF `det_10g.onnx` (InsightFace `buffalo_l`) | [InsightFace](https://github.com/deepinsight/insightface) | **Non-commercial research use only** |
| SORT tracker | [Bewley et al. 2016](https://github.com/abewley/sort) | re-implemented from the paper |
| ByteTrack two-stage association | [Zhang et al. 2022](https://github.com/ifzhang/ByteTrack) | idea only, re-implemented |
| NumPy, SciPy, onnxruntime, reportlab | PyPI | BSD / MIT / Apache 2.0 |

No code was copied from another student group or from a course solution. The InsightFace
licence is the one to watch: it permits this coursework but not a shipped product.

## Git rules (from the project guide)
- `main` = stable, integrated code only (protected in GitHub settings)
- Each pair works on its own branch and merges by **pull request** reviewed by another member
- Commit often with meaningful messages ("SG-2: tune blur threshold to 120 after test on 200 crops")
- Tag working versions at every gate: `git tag lab3-gate`
- Before committing, check `git status` — personal data belongs under the gitignored paths
