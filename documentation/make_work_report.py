"""
make_work_report.py  -  "what each sub-group has done", as one PDF.

A complete account of the work per sub-group: the lab roadmap, every experiment with
its headline number, the decision it led to, what is still open, and the commands that
reproduce it.

This is the companion to G2A1_Midterm_Stage1_Evidence.pdf. That one answers the
examiner's question ("where are the marks"); this one answers the team's ("what has
actually been done"). Same facts, different shape.

    python3 documentation/make_work_report.py
"""
import os
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "documentation", "G2A1_Work_By_Subgroup.pdf")

INK = colors.HexColor("#1a1a1a")
MUTED = colors.HexColor("#5b6670")
RULE = colors.HexColor("#c8cdd2")
BAND = colors.HexColor("#eef1f3")
ACCENT = colors.HexColor("#17405e")
GOOD = colors.HexColor("#1a6b3c")
WARN = colors.HexColor("#8a5a00")
BAD = colors.HexColor("#9b1c1c")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20,
                    leading=24, textColor=INK, alignment=TA_LEFT, spaceAfter=2)
SG = ParagraphStyle("SG", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14,
                    leading=17, textColor=ACCENT, spaceBefore=4, spaceAfter=2)
H2 = ParagraphStyle("H2", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=12,
                    leading=15, textColor=INK, spaceBefore=12, spaceAfter=4)
H3 = ParagraphStyle("H3", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=9.5,
                    leading=12, textColor=INK, spaceBefore=7, spaceAfter=2)
BODY = ParagraphStyle("BODY", parent=ss["BodyText"], fontName="Helvetica", fontSize=9,
                      leading=12.5, textColor=INK, spaceAfter=4)
SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=8, leading=10.5, textColor=MUTED)
CODE = ParagraphStyle("CODE", parent=BODY, fontName="Courier", fontSize=7.4, leading=9.8,
                      textColor=colors.HexColor("#243b53"), backColor=colors.HexColor("#f4f6f8"),
                      borderPadding=4, spaceBefore=2, spaceAfter=4)
CELL = ParagraphStyle("CELL", parent=BODY, fontSize=8, leading=10.5, spaceAfter=0)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")


def p(t, s=BODY):
    return Paragraph(t, s)


def table(rows, widths, header=True, align=None):
    data = [[c if isinstance(c, Paragraph) else p(str(c), CELLB if header and i == 0 else CELL)
             for c in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
          ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), BAND), ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED)]
    for col, a in (align or {}).items():
        st.append(("ALIGN", (col, 0), (col, -1), a))
    t.setStyle(TableStyle(st))
    return t


def labs(done_through, extra=None):
    """Lab roadmap row: 1-8 done, 9+ blocked."""
    rows = [["Lab", "Deliverable", "Status"]]
    names = {1: "Problem & system definition", 2: "Research & candidate algorithms",
             3: "Interface & experiment design (Phase-I gate)", 4: "Baseline prototype",
             5: "Alternative / parameter experiments", 6: "Quantitative comparison",
             7: "Improved module & robustness", 8: "Integration Gate 1",
             9: "Jetson module deployment", 10: "Jetson profiling & optimisation"}
    for n in range(1, 11):
        if n <= done_through:
            st = f"<font color='{GOOD}'>done</font>"
        elif n >= 9:
            st = f"<font color='{BAD}'>blocked - no Jetson</font>"
        else:
            st = f"<font color='{WARN}'>partial</font>"
        rows.append([str(n), names[n] + (f" - {extra[n]}" if extra and n in extra else ""),
                     p(st, CELL)])
    return table(rows, [10 * mm, 125 * mm, 36 * mm])


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, A4[1] - 12 * mm,
                      "G2-A1 Automatic Class Attendance Monitoring - work by sub-group")
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, f"page {doc.page}")
    canvas.setStrokeColor(RULE)
    canvas.line(20 * mm, A4[1] - 14 * mm, A4[0] - 20 * mm, A4[1] - 14 * mm)
    canvas.restoreState()


def section(s, tag, name, members, role, built, experiments, decision, open_items, commands,
            lab_through=8, lab_extra=None):
    s.append(KeepTogether([p(f"{tag} &middot; {name}", SG), p(members, SMALL),
                           p(f"<b>Role in the system:</b> {role}", BODY), Spacer(1, 3)]))
    s.append(p("Lab roadmap", H3))
    s.append(labs(lab_through, lab_extra))
    s.append(p("What was built", H3))
    for b in built:
        s.append(p(f"&bull; {b}", BODY))
    s.append(p("Experiments and what they showed", H3))
    s.append(table([["Experiment", "Result", "What it means"]] + experiments,
                   [38 * mm, 54 * mm, 79 * mm]))
    s.append(p("Decision", H3))
    s.append(p(decision, BODY))
    s.append(p("Still open", H3))
    for o in open_items:
        s.append(p(f"&bull; {o}", BODY))
    s.append(p("Run it", H3))
    s.append(p(commands, CODE))
    s.append(PageBreak())


def build():
    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=20 * mm, bottomMargin=18 * mm,
                            title="G2-A1 - Work by Sub-group",
                            author="G2-A1 Automatic Class Attendance Monitoring")
    s = []
    s.append(p("What each sub-group has done", H1))
    s.append(p("G2-A1 Automatic Class Attendance Monitoring &middot; CS-477 Computer Vision &middot; "
               "SEECS CV Face-Off 2026", BODY))
    s.append(p(f"Team lead: Muhammad Ibraheem &middot; Target: NVIDIA Jetson Orin Nano 8GB &middot; "
               f"{date.today().isoformat()}", SMALL))
    s.append(Spacer(1, 10))
    s.append(p("The system", H2))
    s.append(p("Camera &rarr; <b>SG-1</b> detect &rarr; <b>SG-2</b> quality &amp; align &rarr; "
               "<b>SG-3</b> recognise &rarr; <b>SG-4</b> track &rarr; <b>SG-5</b> decide &rarr; "
               "attendance record, with <b>SG-6</b> running all of it on the Jetson.", BODY))
    s.append(p("Every module reaches Lab 8 and runs end to end on our own 70-minute lecture "
               "recording and our own enrolment photographs. The live demonstration processes "
               "2560x1440 video or a webcam at 22-48 FPS and writes a session report showing who "
               "was present, when they arrived and when they left. Labs 9 and 10 are blocked for "
               "every sub-group because the Jetson has not been booted.", BODY))
    s.append(Spacer(1, 6))
    s.append(p("Headline result per sub-group", H2))
    s.append(table([
        ["SG", "Module", "Headline result, measured on our own data"],
        ["1", "Detection", "YuNet @0.5 native: <b>P 0.964 / R 0.976 / F1 0.970</b>, small-face recall 1.000, 72 ms"],
        ["2", "Quality &amp; alignment", "Config E: residual tilt <b>18.4&deg; &rarr; 1.8&deg;</b>; defaults accept only <b>2.5%</b> of real faces"],
        ["3", "Recognition", "Camera enrolment <b>0.598 vs 0.514</b> strangers; threshold 0.65; zero wrong identities"],
        ["4", "Tracking", "IoU + max_missed 15: <b>2 ID switches</b> in 1631 detections, 0.75 ms"],
        ["5", "Attendance decision", "vote_60: <b>4 false attendances</b> against the baseline's 8"],
        ["6", "Jetson &amp; integration", "9/9 integration checks, whole-system profile - <b>no Jetson measurements</b>"],
    ], [10 * mm, 34 * mm, 127 * mm]))
    s.append(Spacer(1, 8))
    s.append(p("Two things worth knowing before reading on", H2))
    s.append(p("<b>1. The camera is the limiting factor, not the algorithms.</b> SG-2 measured that "
               "57% of all detections are rejected because the camera sits in the rear corner and "
               "sees the backs of heads. SG-3 measured that enrolment photographs taken on a phone "
               "score 0.33 against classroom crops - the level of a deliberately wrong match - while "
               "crops enrolled from the camera itself score 0.60. Both point at the same fix.", BODY))
    s.append(p("<b>2. Several results overturned the team's own earlier conclusions.</b> SG-3's "
               "threshold moved twice as better experiments were run, SG-4's SORT implementation "
               "lost to the simpler baseline, and two proposed fixes for turned faces were measured "
               "and rejected. Those reversals are recorded rather than quietly corrected.", BODY))
    s.append(PageBreak())

    section(
        s, "SG-1", "Classroom Face Detection", "Abbas Rahman (453811), Hamayun Arshad (454460)",
        "find every face in a frame and hand downstream modules a box, a confidence and 5 landmarks. "
        "A face missed here can never be marked present.",
        built=[
            "<b>detector.py</b> with four modes - mock, Haar (Week 4 baseline), YuNet, and SCRFD-10GF "
            "through onnxruntime - plus an input-resolution option and tiled inference.",
            "<b>eval_sg1.py</b> - precision, recall, F1, AP@0.5, recall by face size, and "
            "WIDER-FACE-style <b>ignore regions</b> so an ambiguous head cannot swing a comparison.",
            "<b>compare_sg1.py</b> - runs a whole experiment suite and generates the result table, so "
            "no number in a report is typed by hand.",
            "<b>The test set itself</b>: tooling in <font face='Courier' size='7.5'>datasets/tools/</font> "
            "to sample frames, propose boxes with a detector ensemble, review them at native "
            "resolution, and build ground truth - with a written annotation protocol.",
        ],
        experiments=[
            ["Haar vs YuNet vs SCRFD on 83 hand-checked real faces",
             "Haar R 0.108 &middot; YuNet <b>R 0.976</b> &middot; SCRFD R 0.759",
             "The 2001 baseline finds 1 face in 10 and is also the slowest. YuNet wins every column."],
            ["Input resolution sweep",
             "YuNet 0.060 &rarr; <b>0.976</b> recall, 960 px &rarr; native; SCRFD barely moves",
             "<b>The real finding:</b> accuracy is governed by pixels-on-face, not architecture. SCRFD "
             "letterboxes everything to 640x640, so extra input is thrown away before inference."],
            ["Tiled inference (Lab 7)",
             "SCRFD R 0.759 &rarr; <b>0.940</b>, precision 0.913 &rarr; 1.000; no effect on YuNet",
             "Confirms the mechanism. Not shipped: same F1 as plain YuNet for 10x the compute, so it "
             "is kept as the fallback if the Jetson cannot take full frames."],
            ["Integration Gate 1",
             "287 real faces, no contract violations, SG-1 = 90% of pipeline compute",
             "Exposed that SG-2 was rejecting 97% of detected faces - the finding that drove SG-2's "
             "and SG-3's work."],
        ],
        decision="<b>Ship YuNet at score threshold 0.5, native camera resolution.</b> Most accurate "
                 "and fastest option tested. Backup: SCRFD-10GF tiled 2x2, which reaches the same F1 "
                 "by a different route and is resolution-independent. This revised the Week 5 "
                 "recommendation of 0.3, which had been chosen on cartoon mock data.",
        open_items=[
            "Only 3 of 12 extracted frames are labelled (83 faces). The tooling is ready for the rest.",
            "Ground truth was detector-seeded and hand-corrected, so recall figures are upper bounds.",
            "No face in this room exceeds 80 px, so the large-face column of every table is empty.",
            "No WIDER FACE run - the bias-free public comparison, and the obvious next experiment.",
        ],
        commands="python3 module_sg1/test_sg1.py<br/>"
                 "python3 module_sg1/compare_sg1.py --suite lab6 \\<br/>"
                 "    --frames datasets/raw/cr29_2026-10-06/frames \\<br/>"
                 "    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29")

    section(
        s, "SG-2", "Face Quality, Alignment &amp; Preprocessing",
        "Muhammad Ibraheem (414115), Haleema Kausar",
        "decide which detected faces are worth recognising, and straighten the ones that are so the "
        "recogniser sees eyes in the same place every time.",
        built=[
            "<b>sg2_quality_align.py</b> - quality measurement, landmark finding, rotation and scaling "
            "to a 112x112 crop, CLAHE lighting correction, and an explicit reason for every rejection.",
            "<b>Five configurations</b> (A-E) covering no alignment, Haar eye detection, re-running "
            "YuNet inside the box, SG-1's landmarks, and SG-1's landmarks plus a second upright pass.",
            "<b>run_experiment.py</b> - damages clean faces in known ways so the right answer is known, "
            "and <b>sweep_classroom.py</b> - threshold study on real classroom faces.",
            "<b>The V1 interface specification</b> and its test fixture, rebuilt after the Week 5 "
            "upload lost them.",
        ],
        experiments=[
            ["Five-config comparison, 154 variants of 11 real faces",
             "Config E: tilt <b>18.35&deg; &rarr; 1.76&deg;</b>, NME 38.5% &rarr; 6.5%, consistency 0.259 &rarr; 0.816",
             "The second upright pass costs 0.08 ms and halves the remaining tilt."],
            ["Config C vs D",
             "identical to three decimals, D is <b>16x faster</b>",
             "Both align from the same landmarks; D uses the ones SG-1 already sent. A concrete "
             "argument for keeping landmarks in the frozen interface."],
            ["Threshold sweep on 314 real classroom faces",
             "Week 5 defaults accept <b>2.5%</b>; relaxed accept 45%",
             "<b>Yaw, not size, is the binding constraint</b> - lowering the size floor from 40 to 16 px "
             "moves acceptance only 2.5% &rarr; 8.6%. Below 22 px nothing changes at all, because SG-1 "
             "produces almost no smaller box."],
            ["Integration Gate 1",
             "97% rejected at defaults, 57% with the relaxed set; 0.5 ms per face",
             "The module is sound and fast, and mis-tuned by a factor that decides whether the system "
             "works at all."],
        ],
        decision="<b>Ship config E</b> (SG-1 landmarks + 2-pass refinement), now justified on our own "
                 "faces rather than borrowed photographs. Backup: config D, if the Jetson cannot "
                 "afford the second pass. <b>The deployment thresholds are deliberately not decided "
                 "alone</b> - relaxing a quality gate trades recognition accuracy for coverage, and "
                 "the number that settles it is SG-3's.",
        open_items=[
            "The deployment thresholds need agreeing jointly with SG-3.",
            "This module's field names differ from the frozen team contract; the pipeline bridges "
            "them through an adapter and the team decision is logged as integration issue 6.",
            "Only 11 source faces, and the damage applied to them is synthetic.",
            "No pitch (up/down) check - only yaw is measured.",
        ],
        commands="python3 module_sg2/test_sg2_interface.py<br/>"
                 "python3 module_sg2/get_test_faces.py --enrollment<br/>"
                 "python3 module_sg2/run_experiment.py --images test_data<br/>"
                 "python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4")

    section(
        s, "SG-3", "Student Face Recognition", "Mudassar Shakeel (454982), Taha Mahmood (454573)",
        "turn an aligned face into a student ID or UNKNOWN. The module that decides whether a "
        "stranger can ever be marked present.",
        built=[
            "<b>SFace recognition</b> through OpenCV, with enrolment and inference as separate "
            "versioned scripts and models pinned by SHA-256.",
            "<b>build_named_gallery.py</b> - turns the named photo folders into a gallery, averaging "
            "each student's photos and reporting which pairs sit closest in embedding space.",
            "<b>build_camera_gallery.py</b> - enrols from the classroom camera itself, by seat, and "
            "writes a label sheet so a human can put names to the seats in one pass.",
            "<b>Four experiment scripts</b>, each answering one question with held-out data.",
        ],
        experiments=[
            ["Real faces, 7 students + 9 strangers (portraits)",
             "cosine 0.60: <b>FAR 0.0%</b>, zero wrong identities; tutorial default 0.363: FAR 30-36%",
             "The upstream default is unusable for attendance. Found on the way that the 52 photos "
             "are <b>two captures per student</b>, not one each - scored naively, a student's own "
             "second photo counts as a stranger being accepted."],
            ["Portrait gallery vs the classroom camera",
             "classroom crops score <b>0.33</b>; two different people score 0.24",
             "<b>Phone portraits do not transfer.</b> The gallery's best guess carries about as much "
             "information as picking the wrong person on purpose."],
            ["Camera-enrolled gallery, held-out seats",
             "enrolled <b>0.598</b> vs strangers <b>0.514</b>; rank-1 61-76%",
             "Enrolling from the camera works. But real strangers in the same room are much harder "
             "to reject than an earlier within-gallery test suggested."],
            ["Threshold sweep against held-out people",
             "only <b>0.65</b> rejects every stranger, identifying 27% of genuine crops",
             "<b>Supersedes an earlier 0.50 recommendation</b> from this sub-group, which had used "
             "the wrong kind of negative."],
            ["Wider enrolment poses and max-exemplar matching",
             "usable identification <b>30.6% &rarr; 0.6%</b>",
             "Both proposed fixes for turned faces are <b>worse</b>. A gallery of profile crops "
             "matches everyone's profile crops. Kept as a negative result."],
        ],
        decision="<b>SFace, cosine &ge; 0.65, enrolled from the classroom camera.</b> The threshold "
                 "is set where the per-frame false-accept rate is <b>zero</b>, not where accuracy "
                 "peaks - because attendance aggregates over hundreds of frames, and time turns any "
                 "non-zero false-accept rate into a false Present. The cost, discarding three "
                 "quarters of genuine recognitions, is paid back by time: an end-to-end run found "
                 "10 of 11 students from an 11% per-attempt hit rate.",
        open_items=[
            "<b>No roster.</b> Identities are folder names or seat numbers; nobody has matched a face "
            "to a registration number with recorded consent.",
            "13 enrolled seats and 5 held out, from one lecture in one room.",
            "Seat position is the identity proxy throughout the camera experiments.",
            "A per-pose sub-gallery with an explicit pose classifier was never tried.",
        ],
        commands="python3 datasets/tools/build_named_gallery.py<br/>"
                 "python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180<br/>"
                 "cd module_sg3/week5_sface &amp;&amp; python3 scripts/experiment_open_set.py<br/>"
                 "cd module_sg3/week5_sface &amp;&amp; python3 scripts/experiment_aggregation.py")

    section(
        s, "SG-4", "Multi-Person Tracking &amp; Identity Association",
        "Shehryar Khan (425520), Muhammad Hussain (457358)",
        "link boxes across frames so one person keeps one ID, identity votes accumulate, and "
        "recognition does not have to run on every face in every frame.",
        built=[
            "<b>IoU tracker</b> (the Week 4 baseline) and <b>SORT</b> - a constant-velocity Kalman "
            "filter with globally optimal Hungarian assignment - plus a ByteTrack-style two-stage "
            "association, all sharing the identical voting rule so comparisons isolate association.",
            "<b>add_identity()</b> - lets a recognition vote be fed back after the tracker has handed "
            "out IDs, which is what makes throttled recognition possible in the live system.",
            "<b>eval_sg4.py</b> - scores trackers on real detections using seat position as the "
            "identity reference, since nobody has hand-labelled tracks.",
        ],
        experiments=[
            ["Six trackers on 1631 real detections",
             "IoU + max_missed 15: <b>2 ID switches</b>, 1.05 tracks/seat, 0.75 ms",
             "The simple baseline wins."],
            ["SORT and ByteTrack",
             "10-14 switches, up to 11 ms/frame",
             "<b>Seated students have no motion</b>, so a constant-velocity filter fits detector "
             "jitter and predicts movement that never happens. Kept for when the camera moves."],
            ["Parameter sweep",
             "max_missed 5 &rarr; 15 cuts switches <b>6 &rarr; 2</b> for 0.03 ms",
             "Track memory beats the matching algorithm. SG-1 loses a face whenever someone turns "
             "their head; with a short memory the track dies and the person returns with no history."],
            ["Integration Gate 1",
             "1.01 ms/frame, no contract violations",
             "Cheapest module in the system by two orders of magnitude."],
        ],
        decision="<b>Ship the IoU tracker with iou_threshold 0.3 and max_missed 15.</b> Simplest, "
                 "fastest and best on every metric measured. SORT stays in the module with an "
                 "explicit condition for revisiting it: a moving camera, or measuring arrivals and "
                 "departures rather than mid-lecture.",
        open_items=[
            "<b>Identity voting is still untested on real identities</b> - it needs recognition that "
            "works on this camera, which only arrived with camera-enrolled galleries.",
            "The reference is seat position, not hand-labelled tracks. Sound for a seated lecture and "
            "identical across all six trackers, so the ranking holds; absolute counts are approximate.",
            "12 seconds of one lecture, mid-session - no arrivals, departures or standing, which is "
            "exactly where a motion model would be expected to win.",
        ],
        commands="python3 module_sg4/test_sg4.py<br/>"
                 "python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \\<br/>"
                 "    --start 1200 --frames 60 --stride 5")

    section(
        s, "SG-5", "Attendance Decision &amp; Validation",
        "Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)",
        "turn a stream of identity observations into an attendance record. Exists because "
        "recognition accuracy and attendance accuracy are not the same thing.",
        built=[
            "<b>Three rule families</b> - count, persistence and temporal voting - with nine "
            "configurations, 120 labelled synthetic sessions and a seed-separated holdout.",
            "<b>session_log.py</b> - records the <b>intervals</b> each student was visible for, not "
            "just Present/Absent: arrival, departure, number of separate spells, minutes present, "
            "share of the session, and a minute-by-minute occupancy chart.",
            "Reports in three formats (readable, spreadsheet, full JSON) plus the frozen V1 record.",
            "Datasets generated from fixed seeds and SHA-256 verified before every evaluation.",
        ],
        experiments=[
            ["Nine rules over 120 labelled sessions",
             "vote_60: <b>4 false attendances</b> vs the baseline's 8",
             "Selected under a written-down rule: minimise 5x false + missed attendance, on "
             "development data only."],
            ["Error floor across rule families",
             "<b>four false attendances in six configurations</b> across three families",
             "That floor comes from persistent confident misidentification and <b>cannot be fixed "
             "in SG-5</b> - only upstream. The most useful negative result of the lab."],
            ["Integration Gate 1",
             "69 tracks with no identity evidence &rarr; <b>nobody marked present</b>",
             "Exactly the behaviour the module exists to guarantee, and the easiest thing to get "
             "wrong."],
            ["Full lecture end to end",
             "10 of 11 students with arrival and departure times, 70 min in 3 min 19 s",
             "A complete attendance timeline from an 11% per-attempt recognition rate."],
        ],
        decision="<b>Ship vote_60</b> - a majority vote over a 5-second evidence window. Backup: "
                 "count_n2, which has better headline accuracy and confirms six times faster but "
                 "doubles false attendances. Under the project's own criterion - false Present "
                 "&asymp; 0 - that is the wrong trade.",
        open_items=[
            "<b>The rule comparison is entirely synthetic.</b> No attendance rule has been validated "
            "against a real session.",
            "No manual roll call exists for any lecture, so attendance accuracy - the 40-mark system "
            "metric - has no ground truth at all.",
            "The gap tolerance that decides when a student 'left' is uncalibrated; at 30 s a full "
            "lecture split each student into 9-15 spells.",
            "The pipeline still uses the simpler Lab 3/4 decider, not the nine-configuration engine.",
        ],
        commands="cd module_sg5 &amp;&amp; python3 -m sg5_attendance evaluate<br/>"
                 "cd module_sg5 &amp;&amp; python3 -m unittest discover -s tests<br/>"
                 "python3 module_sg5/session_log.py        # self-test of the interval logic")

    section(
        s, "SG-6", "Embedded Deployment &amp; System Integration",
        "Malik Muhammad Rizwan, Ghulam Muhammad Khan",
        "keep one reproducible environment, check every module still works after merging, and "
        "measure performance on the target hardware.",
        built=[
            "<b>check_integration.py</b> - runs every pair's gate test and the whole pipeline, writes "
            "the status table. The CI workflow had been calling this file for two weeks without it "
            "existing, so every pull request failed on a missing script.",
            "<b>jetson_benchmark.py</b> - CPU vs CUDA vs FP16 latency, FPS and memory; runs unchanged "
            "on the Jetson.",
            "<b>live_demo.py</b> - the whole system with a picture, on video or webcam, with "
            "per-stage costs on screen.",
            "An issue log with owners and status, and a generated integration status table.",
        ],
        experiments=[
            ["Automated integration check",
             "<b>9 checks, 9 passing</b>",
             "A missing model reports SKIP rather than FAIL, so a fresh clone stays green while a "
             "broken module turns CI red."],
            ["Detector latency vs resolution",
             "6.5 ms at 640x480 &rarr; <b>87.5 ms at 2560x1440</b>",
             "Latency tracks pixel count. The system cannot simply be given smaller frames, because "
             "SG-1 measured recall collapsing 0.976 &rarr; 0.289 at 1280 px."],
            ["Whole-system profile",
             "SG-1 104.6 ms, SG-3 103.6 ms, SG-2 13.0, SG-4 1.0, SG-5 0.1",
             "Detection and recognition are ~48% each; the last two stages are free. Optimisation "
             "effort belongs entirely to SG-1 and SG-3."],
            ["Real-time demonstration",
             "<b>22-48 FPS</b> on 2560x1440",
             "Reached by detecting every 3rd frame and recognising each track once every two seconds "
             "- which is what tracking is for."],
        ],
        decision="<b>Detect every 3rd frame, recognise each track at most once every 2 seconds, keep "
                 "tracking and the decision on every frame.</b> Deliberately <b>not</b> done: "
                 "shrinking the detector input, which would buy FPS at the cost of most of the "
                 "system's accuracy.",
        open_items=[
            "<b>The Jetson has not been booted.</b> Every timing in this project is a laptop CPU. "
            "JetPack version, power mode, CUDA availability, achievable FPS and memory headroom are "
            "all unknown, and this blocks Labs 9-14 for all six sub-groups.",
            "Camera placement is unresolved and is the root cause of SG-2's 57% yaw rejections and "
            "SG-3's enrolment gap.",
            "No meeting minutes have been recorded.",
        ],
        lab_through=8,
        commands="python3 run_all_gate_tests.py<br/>"
                 "python3 embedded_sg6/check_integration.py<br/>"
                 "python3 embedded_sg6/jetson_benchmark.py --workload synthetic<br/>"
                 "python3 integration/live_demo.py --video integration/myclassdata.mp4 \\<br/>"
                 "    --gallery module_sg3/week5_sface/galleries/class.json")

    # ---------------------------------------------------------------- shared work
    s.append(p("Work that belongs to the whole team", H2))
    s.append(p("The datasets", H3))
    s.append(table([
        ["Dataset", "What it is", "Used by"],
        ["<b>Class Dataset/</b>", "22 folders, one per student, 51 photos", "SG-2 test faces, SG-3 gallery"],
        ["<b>myclassdata.mp4</b>", "70 min, 2560x1440, ~30 students", "SG-1, SG-2, SG-3, SG-4, SG-5, SG-6"],
        ["<b>cr29_2026-10-06</b>", "12 frames, 3 labelled: 83 hand-checked faces + 4 ignore regions",
         "SG-1's accuracy evidence"],
        ["<b>camera_gallery</b>", "11 seats enrolled from the video + label sheet", "SG-3, live demo"],
    ], [34 * mm, 72 * mm, 65 * mm]))
    s.append(p("Face photographs, recordings, galleries and embeddings are personal data and are kept "
               "out of version control. Every derived artefact - crops, galleries, mock data, review "
               "sheets - is rebuilt by one command from the two sources above.", SMALL))

    s.append(p("The three gaps that matter most", H3))
    s.append(table([
        ["Gap", "Consequence", "Smallest action"],
        ["<b>No Jetson measurements</b>", "Blocks Labs 9-14 for all six sub-groups",
         "Boot the board, run one benchmark"],
        ["<b>No roster</b>", "Every identity is a folder name or a seat number",
         "Names + written consent per photo"],
        ["<b>No manual roll call</b>", "Attendance accuracy has no ground truth at all",
         "One member, one lecture"],
    ], [38 * mm, 70 * mm, 63 * mm]))

    doc.build(s, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"-> {os.path.relpath(OUT, ROOT)}")
    try:
        import pypdf
        print(f"   {len(pypdf.PdfReader(OUT).pages)} pages, {os.path.getsize(OUT)/1024:.0f} KB")
    except Exception:
        pass


if __name__ == "__main__":
    build()
