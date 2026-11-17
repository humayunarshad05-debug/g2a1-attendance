"""
make_midterm_submissions.py  -  build the post-midterm submission folder for every sub-group.

The Post-Midterm Advisory (deadline 17 Nov 2026) asks each sub-group for a `midterm/`
subfolder inside its module folder containing:

    README_mid_evaluation.md   the README presented in the midterm evaluation
    code/                      executable code + requirements, with the run command
    latency.md                 latency / FPS of the algorithm, shared with the others
    demo_video.mp4             or demo_link.md

and, separately, an AI / open-source disclosure in the README and one demo-video email
per sub-group.

This generates all of it from one table so the six folders cannot drift apart, and so a
changed number is changed in one place. Latency figures come from two measured sources:
the laptop baselines in embedded_sg6/WEEK8_MIDTERM.md and the Jetson readings of
27 Oct 2026 in documentation/G2A1_Jetson_Readings.pdf.

    python3 documentation/make_midterm_submissions.py
"""
import os
import stat
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = date.today().isoformat()

# --------------------------------------------------------------------------- shared
AI_DISCLOSURE = """## AI-generated and open-source code (required disclosure)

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
"""

REQS = """# Minimum packages for this module. Python 3.9+ (the Jetson runs 3.12.3).
# Install:  python3 -m pip install -r requirements.txt
opencv-python>=4.8      # 4.8+ is required: YuNet 2023mar needs cv2.FaceDetectorYN
numpy>=1.21
"""
REQS_SG3 = REQS + "onnxruntime>=1.16    # only for the optional SCRFD / buffalo_s backends\n"
REQS_SG4 = REQS + "scipy>=1.9           # Hungarian assignment for the SORT tracker\n"
REQS_SG5 = ("# SG-5 runs on the Python standard library only - nothing to install.\n"
            "# Python 3.9 or newer.\n")

DEMO_RECIPE = """## Demo video

The video is **not committed**: it shows identifiable classmates, and everything under
`*.mp4` is gitignored for that reason. Record it, keep it out of the repository, and
attach it to the sub-group email (see `documentation/midterm_demo_emails.md`).

### Record it

```bash
{record}
```

That writes an annotated MP4 showing the module working on our own data. Keep it under
about 2 minutes; the evaluation asks for a short demo, not a full lecture.

### What the video should show
{shows}

### Where the file is
Put it next to this file as `demo_video.mp4` (gitignored), or if the team stores it on
Drive, replace this file's last line with the link.

**Current status:** not yet recorded. Owner: {owner}.
"""


def write(path, text, executable=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text.rstrip() + "\n")
    if executable:
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


# --------------------------------------------------------------------------- the data
SUBGROUPS = [
    dict(
        tag="SG-1", folder="module_sg1", name="Classroom Face Detection",
        members="Abbas Rahman (453811), Hamayun Arshad (454460)",
        role="Takes one camera frame and returns a box, a confidence and 5 landmarks for "
             "every face. Everything downstream depends on it: a face missed here can never "
             "be marked present.",
        primary="**YuNet** (OpenCV `FaceDetectorYN`, ~75k-parameter CNN), score threshold "
                "**0.5**, run at **native camera resolution**.",
        primary_why="Best on every column we measured, on 83 hand-checked faces from our own "
                    "lecture: precision 0.964, recall 0.976, F1 0.970, small-face recall 1.000 "
                    "- and at 72 ms/frame it is also the **fastest** of the three candidates. "
                    "It is the only one of the three that is both accurate here and small "
                    "enough for the Jetson (232 KB).",
        backup="**SCRFD-10GF with 2x2 tiled inference** (InsightFace model via onnxruntime).",
        backup_why="Reaches the same F1 (0.969) by a completely different route, and is "
                   "**resolution-independent** - 0.940 recall whether it is fed 2560 px or "
                   "1280 px. That matters because YuNet collapses to 0.289 recall at 1280 px, "
                   "so if the Jetson cannot afford full-resolution frames this is the fallback. "
                   "It costs about 10x the compute, which is why it is the backup and not the "
                   "primary.",
        rejected="**Haar cascade** (the Week 4 baseline): recall 0.108 on real classroom faces, "
                 "and the slowest of the three at 271 ms - a 2001 method on a 2026 problem. "
                 "**SCRFD without tiling**: 0.759 recall, beaten by a model 1/70th its size, "
                 "because it letterboxes every input to 640x640 and throws the resolution away.",
        results=[
            ("Precision / Recall / F1 @IoU 0.5", "0.964 / 0.976 / 0.970"),
            ("Recall on small faces (<40 px)", "1.000"),
            ("False positives per frame", "1.00"),
            ("Test set", "83 hand-checked faces + 4 ignore regions, 3 frames of our own lecture"),
        ],
        run=["python3 module_sg1/test_sg1.py",
             "python3 module_sg1/compare_sg1.py --suite lab6 \\\n"
             "    --frames datasets/raw/cr29_2026-10-06/frames \\\n"
             "    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29"],
        run_note="The first command is the interface gate test and needs no data or model. "
                 "The second reproduces the full comparison table and needs the YuNet model "
                 "(see `module_sg1/README.md` for the one-line download) and the labelled "
                 "frames.",
        reqs=REQS,
        latency_rows=[
            ("Detector, 640x480", "6.50 ms", "26.81 ms", "37.3"),
            ("Detector, 1280x720", "17.39 ms", "64.46 ms", "15.5"),
            ("Detector, 1920x1080", "48.18 ms", "140.51 ms", "7.1"),
            ("Detector, 2560x1440 (our camera)", "87.47 ms", "311.50 ms", "3.2"),
            ("In the full pipeline, 2560x1440", "104.55 ms", "345.94 ms", "-"),
            ("In the live demo, 640x480 camera", "-", "27.7 ms", "30.0 (camera-limited)"),
        ],
        latency_note="SG-1 is **46% of the whole pipeline's time on the Jetson** and the "
                     "single biggest optimisation target. The Jetson figures are CPU-only: "
                     "the Orin GPU is unused because no CUDA toolkit is installed, which is "
                     "blocker 1 in the Jetson readings. Expect these to improve substantially "
                     "once a CUDA or TensorRT path exists.",
        shows="- the gate test passing (contract honoured)\n"
              "- boxes drawn on a real classroom frame, with the comparison against Haar\n"
              "- the resolution sweep, which is the finding: accuracy is governed by "
              "pixels-on-face, not by which model you pick",
        record="python3 module_sg1/make_demo_images.py \\\n"
               "    --frame datasets/raw/cr29_2026-10-06/frames/frame_0003.png \\\n"
               "    --gt datasets/raw/cr29_2026-10-06/gt.json --frame_id 3\n"
               "# then screen-record the comparison image and evaluation/sg1_cr29_lab6.md",
        owner="Abbas / Hamayun",
        evidence=["`evaluation/sg1_cr29_lab6.md`, `evaluation/sg1_cr29_lab7.md` - generated tables",
                  "`evaluation/sg1_results.json` - 32 logged runs",
                  "`module_sg1/weekly_work/lab{6,7,8}_*/README.md` - per-lab write-ups"],
    ),
    dict(
        tag="SG-2", folder="module_sg2", name="Face Quality, Alignment & Preprocessing",
        members="Muhammad Ibraheem (414115), Haleema Kausar",
        role="Decides which detected faces are worth recognising, and straightens the ones "
             "that are so the recogniser always sees eyes in the same place.",
        primary="**Config E** - use SG-1's 5 landmarks, align by 5-point similarity "
                "transform, then a **second upright refinement pass**; CLAHE lighting "
                "correction; output 112x112 BGR.",
        primary_why="Best on every alignment metric, measured on 154 damage variants of 11 "
                    "real student faces: residual tilt **18.35 deg -> 1.76 deg**, landmark "
                    "error 38.5% -> 6.5% NME, consistency 0.259 -> 0.816. The second pass "
                    "costs **0.08 ms**.",
        backup="**Config D** - the same 5-point alignment with a single pass.",
        backup_why="0.47 ms instead of 0.55 ms and about 4 deg worse residual tilt. It is the "
                   "fallback if Jetson profiling shows the refinement pass is unaffordable, "
                   "since on a strongly tilted face the refinement re-runs the landmark "
                   "detector and can cost 15-20 ms.",
        rejected="**Config A** (crop and resize only, the Week 4 baseline): 20.55 deg residual "
                 "tilt and no landmarks. **Config B** (Haar eye detector): finds eyes on only "
                 "93% of faces and is 7x slower than D. **Config C** (re-running YuNet inside "
                 "the box): identical to D to three decimals for **16x the time** - which is "
                 "the concrete argument for keeping landmarks in the frozen interface instead "
                 "of each module re-detecting them.",
        results=[
            ("Residual tilt after alignment", "1.76 deg (baseline 18.35 deg)"),
            ("Landmark error (NME)", "6.5% (baseline 38.5%)"),
            ("Consistency, rotated vs clean", "0.816 (baseline 0.259)"),
            ("Accept rate on real classroom faces", "**2.5% at Week 5 defaults**, 45.5% relaxed"),
        ],
        run=["python3 module_sg2/test_sg2_interface.py",
             "python3 module_sg2/get_test_faces.py --enrollment",
             "python3 module_sg2/run_experiment.py --images test_data",
             "python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4"],
        run_note="The first command is the interface gate test and needs no model. The others "
                 "build the test set from our own enrolment photos and reproduce the "
                 "five-config comparison and the threshold sweep.",
        reqs=REQS,
        latency_rows=[
            ("Per face, typical", "0.55 ms", "~2.5 ms", "-"),
            ("Per face, strongly tilted (refinement re-runs)", "15-20 ms", "not measured", "-"),
            ("In the full pipeline, 2560x1440 (~27 faces/frame)", "12.97 ms", "60.24 ms", "-"),
            ("In the live demo, 640x480 camera", "-", "2.1 ms", "30.0 (camera-limited)"),
        ],
        latency_note="SG-2 is **8% of the pipeline on the Jetson** - cheap next to detection "
                     "and recognition. Its cost is not the problem; its *thresholds* are. At "
                     "the Week 5 defaults it rejects 97% of real detections, 57% of them for "
                     "extreme yaw, which caps what the whole system can achieve no matter how "
                     "fast it runs.",
        shows="- a tilted face going in and an upright 112x112 crop coming out\n"
              "- the gate test: every output key, correct shape when accepted, reasons when "
              "rejected, no crash on a broken box\n"
              "- the threshold table on real classroom faces, and the finding that yaw rather "
              "than face size is the binding constraint",
        record="python3 module_sg2/demo.py --image <a photo> --rotate 30\n"
               "# screen-record that window, then evaluation/sg2_cr29_thresholds.md",
        owner="Ibraheem / Haleema",
        evidence=["`evaluation/sg2_cr29_thresholds.md` - threshold sweep on 314 real faces",
                  "`module_sg2/results/` - the five-config comparison output",
                  "`module_sg2/interface/SG2_V1_INTERFACE.md` - the contract"],
    ),
    dict(
        tag="SG-3", folder="module_sg3", name="Student Face Recognition",
        members="Mudassar Shakeel (454982), Taha Mahmood (454573)",
        role="Turns an aligned 112x112 face into a student ID or `UNKNOWN`. The module that "
             "decides whether a stranger can ever be marked present.",
        primary="**SFace** (OpenCV Zoo, 128-d embedding), **cosine similarity**, threshold "
                "**0.65**, with the gallery **enrolled from the classroom camera**.",
        primary_why="The threshold is the lowest value at which **no held-out stranger is ever "
                    "accepted** (enrolled students score 0.598, real strangers 0.514). It is "
                    "deliberately not the value that maximises accuracy: because attendance "
                    "aggregates over hundreds of frames, time amplifies the noise as well as "
                    "the signal, so a stranger with an 8.8% per-frame false-accept rate is "
                    "still certain to be marked present. Camera enrolment is primary because "
                    "phone portraits score 0.33 against classroom crops - the level of a "
                    "deliberately *wrong* match - while camera-enrolled crops score 0.60.",
        backup="**SFace, cosine 0.60**, and **buffalo_s** (InsightFace `w600k_mbf.onnx` through "
               "onnxruntime) as an alternative model.",
        backup_why="0.60 is the fallback if SG-4 and SG-5 show the voting cannot absorb the "
                   "reject rate that 0.65 implies. buffalo_s is documented and wired but not "
                   "calibrated - its feasibility is established, its threshold is not, and it "
                   "carries a non-commercial research licence.",
        rejected="**cosine 0.363**, the OpenCV Zoo tutorial default: a 30-36% false-accept "
                 "rate, which disqualifies it for attendance. **Normalised L2** at the "
                 "equivalent radius: measured *identical* to cosine, confirming it is "
                 "decision-equivalent rather than an improvement. **Raw-pixel matching** (the "
                 "Lab 4 baseline): works on mock data only.",
        results=[
            ("False accept rate at 0.65, held-out people", "**0.0%**"),
            ("Wrong-identity errors", "**0** at every threshold tested"),
            ("Rank-1, camera-enrolled gallery", "61-76%"),
            ("Portrait gallery vs classroom crops", "0.33 - the level of a wrong match"),
        ],
        run=["cd module_sg3/week5_sface && python3 -m unittest discover -s tests -v",
             "python3 datasets/tools/build_named_gallery.py",
             "python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180",
             "cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py"],
        run_note="The unit tests need no model or data. The gallery builders need the photos "
                 "or the recording; the open-set experiment reproduces the threshold choice.",
        reqs=REQS_SG3,
        latency_rows=[
            ("Per face (embedding + gallery search)", "7.1 ms", "~24 ms", "-"),
            ("In the full pipeline, 2560x1440", "103.64 ms", "348.45 ms", "-"),
            ("In the live demo, 640x480 camera", "-", "0.9 ms", "30.0 (camera-limited)"),
            ("In the live demo, 1280x720 camera", "-", "4.6 ms", "10.0 (camera-limited)"),
        ],
        latency_note="SG-3 is **46% of the pipeline on the Jetson** - as expensive as "
                     "detection. The per-frame figure is low in the live demo only because "
                     "recognition is throttled to once per track per 2 seconds, which is "
                     "exactly what SG-4's tracking is for. Like SG-1 this is CPU-only; a "
                     "CUDA or TensorRT path is the main lever.",
        shows="- the unit tests passing\n"
              "- a gallery being built from our own photos, and the separation report it prints\n"
              "- the open-set experiment: enrolled students against held-out strangers, and "
              "why the threshold has to sit where the false-accept rate is zero\n"
              "- the domain-gap measurement: portraits score like wrong matches, camera crops "
              "do not",
        record="cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py\n"
               "# screen-record that run and results/open_set/result.json",
        owner="Mudassar / Taha",
        evidence=["`module_sg3/week5_sface/results/open_set/`, `.../camera_enrolment/`, `.../aggregation/`",
                  "`module_sg3/weekly_work/*/README.md` - four experiment write-ups",
                  "`module_sg3/week5_sface/models/manifest.json` - models pinned by SHA-256"],
    ),
    dict(
        tag="SG-4", folder="module_sg4", name="Multi-Person Tracking & Identity Association",
        members="Shehryar Khan (425520), Muhammad Hussain (457358)",
        role="Links boxes across frames so one person keeps one track ID, identity votes "
             "accumulate over time, and recognition does not have to run on every face in "
             "every frame.",
        primary="**IoU tracker** (greedy overlap matching), `iou_threshold=0.3`, "
                "**`max_missed=15`**, with identity by highest total vote confidence.",
        primary_why="Best on every metric measured on 1631 real detections: **2 ID switches**, "
                    "1.05 tracks per seat, 95.1% of seats held by a single track, 0.75 ms per "
                    "frame. The decisive parameter is `max_missed`: raising it from 5 to 15 "
                    "frames cut switches from 6 to 2 for 0.03 ms, because SG-1 loses a face "
                    "whenever a student turns their head and a short memory kills the track.",
        backup="**SORT** - a constant-velocity Kalman filter with globally optimal Hungarian "
               "assignment - implemented and available via `--tracker sort`.",
        backup_why="Kept for the condition under which it should win: a moving camera, or "
                   "measuring arrivals and departures rather than mid-lecture, where people "
                   "actually walk. It is the backup rather than the primary because we "
                   "measured it losing here - see below.",
        rejected="**SORT as the primary** (10-14 ID switches) and **SORT + ByteTrack "
                 "two-stage association** (12). This was the surprise: seated students have no "
                 "motion, so a constant-velocity filter estimates velocity from detector "
                 "jitter and then predicts movement that never happens, pushing the predicted "
                 "box off the real face. A negative result we kept rather than hid.",
        results=[
            ("ID switches (1631 real detections, 60 frames)", "**2** (SORT: 10-14)"),
            ("Tracks per seat (ideal 1.00)", "1.05"),
            ("Seats held by a single track", "95.1%"),
            ("Detections assigned to a track", "100%"),
        ],
        run=["python3 module_sg4/test_sg4.py",
             "python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \\\n"
             "    --start 1200 --frames 60 --stride 5"],
        run_note="The gate test needs no data. The evaluation runs SG-1 over real video and "
                 "scores six tracker configurations against a seat-position reference.",
        reqs=REQS_SG4,
        latency_rows=[
            ("Standalone, 27 faces per frame", "0.75 ms", "~2 ms", "-"),
            ("In the full pipeline, 2560x1440", "1.01 ms", "2.33 ms", "-"),
            ("SORT, for comparison", "1.65-11.03 ms", "not measured", "-"),
        ],
        latency_note="SG-4 is **0.3% of the pipeline on the Jetson** - the cheapest stage by "
                     "two orders of magnitude, and nothing here needs optimising. Its value is "
                     "the opposite of cost: by carrying identity across frames it lets SG-3 "
                     "run once per track every two seconds instead of on every face, which is "
                     "what makes the live demo real time at all.",
        shows="- the gate test: five people tracked, zero ID switches\n"
              "- the six-tracker comparison on real detections, and the seat-cluster reference\n"
              "- the negative result: why SORT loses on seated students",
        record="python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \\\n"
               "    --start 1200 --frames 60 --stride 5\n"
               "# screen-record that run and evaluation/sg4_cr29_lab6.md",
        owner="Shehryar / Hussain",
        evidence=["`evaluation/sg4_cr29_lab6.md` - six-tracker comparison table",
                  "`evaluation/sg4_results.json` - logged runs",
                  "`module_sg4/weekly_work/*/README.md` - write-ups"],
    ),
    dict(
        tag="SG-5", folder="module_sg5", name="Attendance Decision & Validation",
        members="Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)",
        role="Turns a stream of identity observations into one attendance record per enrolled "
             "student, and records when each student arrived and left. Exists because "
             "recognition accuracy and attendance accuracy are not the same thing.",
        primary="**`vote_60`** - a 60% majority vote over a 5-second evidence window, "
                "requiring at least 3 observations above confidence 0.70, with a mean "
                "confidence of at least 0.75.",
        primary_why="Chosen by a rule written down **before** looking at the results - "
                    "minimise `5 x false attendance + missed attendance` on development data "
                    "only. It gives **4 false attendances against the baseline's 8** at 95.0% "
                    "accuracy, over 120 labelled sessions with a seed-separated holdout. The "
                    "5:1 weight follows the project's own success criterion that a false "
                    "Present is the error that defeats the system.",
        backup="**`count_n2`** - present after 2 confident observations.",
        backup_why="Better headline accuracy (96.67% against 95.00%) and six times faster to "
                   "confirm (0.39 s against 2.33 s), but it **doubles false attendances**. It "
                   "is the fallback if the team decides, after seeing real data, that missed "
                   "attendance is the costlier error.",
        rejected="The three **persistence** configurations: identical error counts to "
                 "`count_n5_strict` but 1.6-3.5 s slower to confirm, so the extra waiting "
                 "bought nothing. **`vote_90_strict`**: 8 more missed students for no "
                 "reduction in false attendances.",
        results=[
            ("False attendances (development / holdout)", "**4 / 2** (baseline 8 / 4)"),
            ("Precision / recall / accuracy", "92.86% / 72.22% / 95.00%"),
            ("Mean confirmation delay", "2.33 s"),
            ("Unit tests", "28 / 28 passing, standard library only"),
        ],
        run=["cd module_sg5 && python3 -m sg5_attendance generate --output data",
             "cd module_sg5 && python3 -m sg5_attendance evaluate",
             "cd module_sg5 && python3 -m unittest discover -s tests -v",
             "python3 module_sg5/session_log.py"],
        run_note="**No packages to install** - SG-5 uses the Python standard library only. "
                 "`generate` recreates the 120 labelled sessions from fixed seeds (hash "
                 "verified), `evaluate` compares all nine rule configurations, and "
                 "`session_log.py` self-tests the arrival/departure logic.",
        reqs=REQS_SG5,
        latency_rows=[
            ("Per frame, in the full pipeline, 2560x1440", "0.13 ms", "0.27 ms", "-"),
            ("Nine-configuration evaluation, 120 sessions", "~3 s total", "not measured", "-"),
            ("Whole 70-minute lecture to a session report", "3 min 19 s", "not measured", "-"),
        ],
        latency_note="SG-5 is **0.04% of the pipeline on the Jetson** - by far the cheapest "
                     "stage, and it will never be a performance concern. Its risk is "
                     "correctness, not speed: every attendance result so far is measured on "
                     "synthetic sessions, because no lecture has a manual roll call to check "
                     "against.",
        shows="- `demo` on one session: a student confirmed Present on repeated evidence, and "
              "a brief false match that is correctly *not* confirmed\n"
              "- `evaluate`: nine rules over 120 labelled sessions and the selection rule\n"
              "- the session report: who was present, when they arrived, when they left\n"
              "- the honest part: all of this is synthetic until a roll call exists",
        record="cd module_sg5 && python3 -m sg5_attendance demo\n"
               "cd module_sg5 && python3 -m sg5_attendance evaluate\n"
               "# screen-record both, then results/week5/week5_report.md",
        owner="Omer / Mahad",
        evidence=["`module_sg5/results/week5/week5_report.md` - the generated comparison",
                  "`module_sg5/configs/experiments/` - the nine configurations",
                  "`module_sg5/data/` - 120 labelled sessions with SHA-256 manifest"],
    ),
    dict(
        tag="SG-6", folder="embedded_sg6", name="Embedded Deployment & System Integration",
        members="Malik Muhammad Rizwan, Ghulam Muhammad Khan",
        role="Keeps one reproducible environment across the laptop and the Jetson, checks "
             "every module still works after merging, and measures what the system costs on "
             "the target hardware.",
        primary="**Sampled pipeline on the Jetson Orin Nano**: detection every 3rd frame, "
                "recognition at most once per track per 2 seconds, tracking and the attendance "
                "decision on every frame; USB camera at 640x480 via V4L2.",
        primary_why="It is the configuration that actually keeps up. Measured on the board on "
                    "27 Oct: **30 FPS live at 640x480**, limited by the camera rather than the "
                    "computation, at 7.7 W and 52 C. Running every stage on every frame instead "
                    "gives 0.8 FPS on 2560x1440 video.",
        backup="**Recorded-video processing** with `--every N` sampling, and the laptop as the "
               "development host.",
        backup_why="A lecture does not need 30 decisions a second - about one sample per second "
                   "is plenty for attendance. Sampling walks a 70-minute recording in about 3 "
                   "minutes and produces the same session report, which is the fallback if "
                   "live throughput is ever insufficient.",
        rejected="**Shrinking the detector input to buy FPS.** It is the obvious lever and we "
                 "rejected it on SG-1's evidence: recall collapses from 0.976 to 0.289 at "
                 "1280 px, so it would buy speed with most of the system's accuracy. The "
                 "correct lever is the GPU, which is currently unavailable (blocker 1).",
        results=[
            ("Jetson boots, stack documented", "Ubuntu 24.04.5, L4T R39.2.1, Python 3.12.3, OpenCV 4.11.0"),
            ("Integration checks on the Jetson", "**9 / 9 passing**; gate tests 7 / 7"),
            ("Live camera pipeline", "**30.0 FPS at 640x480**, 48% CPU, 7.7 W"),
            ("Whole pipeline on 2560x1440 video", "0.8 FPS (laptop 2.7 FPS)"),
        ],
        run=["python3 run_all_gate_tests.py",
             "python3 embedded_sg6/check_integration.py",
             "python3 embedded_sg6/jetson_benchmark.py \\\n"
             "    --model module_sg1/models/face_detection_yunet_2023mar.onnx \\\n"
             "    --width 2560 --height 1440 --frames 100 --warmup 20",
             "python3 integration/live_demo.py --camera 0 \\\n"
             "    --gallery module_sg3/week5_sface/galleries/class.json"],
        run_note="On the Jetson, activate the project environment first: "
                 "`source ~/venv-g2a1/bin/activate`. The system OpenCV 4.6 is too old for the "
                 "YuNet model and will fail.",
        reqs=REQS + "psutil>=5.9          # process memory in the benchmark harness\n",
        latency_rows=[
            ("Whole pipeline, 2560x1440 recorded video", "222 ms (2.7 FPS)", "757 ms (0.8 FPS)", "0.8"),
            ("Live camera, 640x480", "-", "33 ms", "**30.0**"),
            ("Live camera, 1280x720", "-", "100 ms", "10.0 (YUYV fallback)"),
            ("Detector benchmark, 2560x1440", "87.47 ms", "311.50 ms", "3.2"),
        ],
        latency_note="**Jetson is 2.9-4.1x slower than the laptop, and all of it is CPU.** The "
                     "Orin GPU is completely unused: no CUDA toolkit is installed and this "
                     "OpenCV has no CUDA backend, so the CUDA and FP16 benchmark rows were "
                     "skipped rather than failed. Installing the toolkit and a GPU inference "
                     "path is the single highest-value action left, and it is blocker 1 in the "
                     "Jetson readings. Detection and recognition are ~46% each; tracking and "
                     "the decision together are 0.34%.",
        shows="- the board booting and `nvpmodel`, `tegrastats`, `lsblk` identifying the platform\n"
              "- 9/9 integration checks passing **on the Jetson**\n"
              "- the live demo running on the USB camera at 30 FPS with the attendance panel\n"
              "- the blockers, honestly: no GPU path, 1 GB memory headroom, camera at 10 fps "
              "above 640x480 because MJPG is not requested",
        record="python3 integration/live_demo.py --camera 0 \\\n"
               "    --gallery module_sg3/week5_sface/galleries/class.json \\\n"
               "    --save demo_video.mp4 --max_frames 600\n"
               "# or screen-record the window during a live run on the Jetson",
        owner="Rizwan / Ghulam",
        evidence=["`documentation/G2A1_Jetson_Readings.pdf` - the 27 Oct measurements",
                  "`embedded_sg6/results/` - benchmark CSV/Markdown and system info",
                  "`embedded_sg6/INTEGRATION_ISSUES.md` - issues with owners and status"],
    ),
]


def readme(sg):
    results = "\n".join(f"| {k} | {v} |" for k, v in sg["results"])
    run = "\n\n".join(f"```bash\n{c}\n```" for c in sg["run"])
    evidence = "\n".join(f"- {e}" for e in sg["evidence"])
    return f"""# {sg['tag']} - {sg['name']}
## Midterm evaluation README

**Group:** G2-A1 Automatic Class Attendance Monitoring &middot; **Sub-group:** {sg['tag']}
**Members:** {sg['members']}
**Course:** CS-477 Computer Vision &middot; SEECS CV Face-Off 2026
**Target platform:** NVIDIA Jetson Orin Nano 8GB &middot; **Submitted:** {TODAY}

---

## 1. What this module does

{sg['role']}

## 2. Selected algorithm

### Primary
{sg['primary']}

**Why:** {sg['primary_why']}

### Backup / alternative
{sg['backup']}

**Why:** {sg['backup_why']}

### Considered and rejected
{sg['rejected']}

## 3. Measured results

| Metric | Value |
|---|---|
{results}

Latency and FPS, including the Jetson readings, are in [`latency.md`](latency.md).

## 4. How to run

{run}

{sg['run_note']}

Packages: [`code/requirements.txt`](code/requirements.txt). Full instructions in
[`code/RUN.md`](code/RUN.md), and `code/run.sh` executes the checks above in order.

## 5. Evidence in the repository

{evidence}

## 6. Known limitations

Stated in full in the module's `WEEK8_MIDTERM.md` and the per-lab write-ups under
`weekly_work/`. The project-wide gaps that affect every sub-group are: **no roster**
(identities are folder names or seat numbers, with no consent recorded), **no manual
roll call** for any lecture (so end-to-end attendance accuracy has no ground truth),
and **no GPU path on the Jetson** (every reading is CPU-only).

{AI_DISCLOSURE}

---

*This README is generated by `documentation/make_midterm_submissions.py` so that the six
sub-group submissions stay consistent. Edit the generator, not this file.*
"""


def latency(sg):
    rows = "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in sg["latency_rows"])
    return f"""# {sg['tag']} - latency and FPS

**{sg['name']}** &middot; G2-A1 &middot; submitted {TODAY}

Share this file with the other sub-groups: the per-stage numbers below are what the team
uses to decide where optimisation effort goes.

## Measurements

| What is timed | Laptop (dev host) | Jetson Orin Nano | FPS |
|---|---|---|---|
{rows}

{sg['latency_note']}

## Where these numbers come from

| Source | What it covers |
|---|---|
| `documentation/G2A1_Jetson_Readings.pdf` | the Jetson column - measured 27 Oct 2026 on the team's board |
| `embedded_sg6/WEEK8_MIDTERM.md` section 3b | the laptop column |
| `embedded_sg6/results/` | raw benchmark CSV / Markdown and system info |

**Measurement conditions, Jetson:** L4T R39.2.1, Ubuntu 24.04.5, Python 3.12.3, OpenCV
4.11.0, power mode MAXN_SUPER, **CPU only** (no CUDA toolkit installed), `jetson_clocks`
**not** applied, desktop session running with about 6.2 GB of 7.3 GB RAM already in use.
Benchmarks use 100 frames after 20 warm-up frames. Expect better figures headless with
clocks locked - **re-measure before quoting a final number**.

**Measurement conditions, laptop:** MacBook (arm64), OpenCV 4.14, CPU only.

> The raw Jetson output files (`embedded_sg6/results/jetson_20261027/`) were produced on
> the board's own clone and are **not yet in this repository**. Pushing them is an open
> action for SG-6 so that every number here is traceable to a file.

## Whole-system context

| Stage | Jetson ms/frame | Share | Laptop ms/frame |
|---|---|---|---|
| SG-1 detect | 345.94 | 46% | 104.55 |
| SG-2 quality / align | 60.24 | 8% | 12.97 |
| SG-3 recognise | 348.45 | 46% | 103.64 |
| SG-4 track | 2.33 | 0.3% | 1.01 |
| SG-5 decide | 0.27 | 0.04% | 0.13 |
| **Total** | **757 (0.8 FPS)** | | **222 (2.7 FPS)** |

Live on the Jetson's USB camera at 640x480 the same pipeline runs at **30 FPS**, limited
by the camera rather than the computation, because detection runs every 3rd frame and
recognition at most once per track per 2 seconds.
"""


def run_md(sg):
    run = "\n\n".join(f"```bash\n{c}\n```" for c in sg["run"])
    return f"""# {sg['tag']} - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r {sg['folder']}/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

{run}

{sg['run_note']}

## 4. Or run everything at once

```bash
./{sg['folder']}/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `{sg['folder']}/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
"""


def run_sh(sg):
    # Each command runs in its own subshell: several of them start with `cd module_sgN`,
    # and without the subshell that cd persists and every later command runs from the
    # wrong directory.
    body = "\n".join(f'echo "--- {c.splitlines()[0]} ..."\n(\n{c}\n)\n'
                      for c in sg["run"])
    return f"""#!/usr/bin/env bash
# {sg['tag']} - {sg['name']}
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== {sg['tag']} {sg['name']} ==="
echo "repo: $(pwd)"
echo

{body}
echo
echo "=== {sg['tag']} done ==="
"""


def build():
    made = []
    for sg in SUBGROUPS:
        base = os.path.join(ROOT, sg["folder"], "midterm")
        made.append(write(os.path.join(base, "README_mid_evaluation.md"), readme(sg)))
        made.append(write(os.path.join(base, "latency.md"), latency(sg)))
        made.append(write(os.path.join(base, "code", "requirements.txt"), sg["reqs"]))
        made.append(write(os.path.join(base, "code", "RUN.md"), run_md(sg)))
        made.append(write(os.path.join(base, "code", "run.sh"), run_sh(sg), executable=True))
        made.append(write(os.path.join(base, "demo_link.md"),
                          f"# {sg['tag']} - demo video\n\n" +
                          DEMO_RECIPE.format(record=sg["record"], shows=sg["shows"],
                                             owner=sg["owner"])))
        print(f"  {sg['tag']:<5} {sg['folder']}/midterm/  "
              f"(README_mid_evaluation.md, latency.md, code/, demo_link.md)")

    # ------------------------------------------------------------------ emails
    rows = []
    for sg in SUBGROUPS:
        n = sg["tag"].split("-")[1]
        rows.append(f"""### {sg['tag']} - {sg['name']}

**To:** unawaz.msee25seecs@seecs.edu.pk
**Subject:** `CS-477 Midterm Demo - Group 2 - SG-{n}`
**Attachment:** `demo_video.mp4` (see `{sg['folder']}/midterm/demo_link.md` for how to record it)

```
Dear Sir,

Please find attached the midterm demonstration video for our sub-group.

Group number:     G2-A1 (Group 2, Project A1 - Automatic Class Attendance Monitoring)
Sub-group:        {sg['tag']} - {sg['name']}
Members:          {sg['members']}

The video shows {sg['name'].lower()} running on our own classroom data.
Code, the midterm README and the measured latency/FPS are in the team repository
under {sg['folder']}/midterm/.

Regards,
{sg['members']}
```
""")
    write(os.path.join(ROOT, "documentation", "midterm_demo_emails.md"),
          "# Post-midterm demo emails - one per sub-group\n\n"
          f"Generated {TODAY}. The advisory asks for **one email per sub-group**, sent to "
          "unawaz.msee25seecs@seecs.edu.pk, naming all members, the group number and the "
          "sub-group number, with the demo video attached.\n\n"
          "**Each pair sends its own email** - do not send all six from one person; the "
          "advisory says one per sub-group.\n\n"
          "Record the video first: each sub-group's `midterm/demo_link.md` has the exact "
          "command and what the video should show. Videos are **not committed** - they show "
          "identifiable classmates and `*.mp4` is gitignored.\n\n"
          "---\n\n" + "\n---\n\n".join(rows))
    print("\n  documentation/midterm_demo_emails.md  (6 drafts)")
    return made


if __name__ == "__main__":
    print("Building post-midterm submission folders...\n")
    files = build()
    print(f"\n{len(files) + 1} files written.")
