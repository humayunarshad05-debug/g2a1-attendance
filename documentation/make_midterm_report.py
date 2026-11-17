"""
make_midterm_report.py  -  build the Stage 1 midterm evidence PDF.

Maps what each sub-group has actually done onto the marking guidance in
"CS477 Midterm Project Evaluation" (Week 8, 30 marks):

    A. Subgroup Algorithm Selection & Working Demonstration   15, per sub-group
    B. GitHub Repository & Project Management                 10, team-wide
    C. Jetson Orin Nano & Camera Setup Readiness               5, team-wide

Every number in the document comes from a committed result file or a command in
this repository; nothing is estimated. Where evidence does not exist - the Jetson
above all - the document says so rather than filling the gap, because the rubric
says unsupported claims do not substitute for working evidence.

    python3 documentation/make_midterm_report.py
"""
import os
import subprocess
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "documentation", "G2A1_Midterm_Stage1_Evidence.pdf")

INK = colors.HexColor("#1a1a1a")
MUTED = colors.HexColor("#5b6670")
RULE = colors.HexColor("#c8cdd2")
BAND = colors.HexColor("#eef1f3")
GOOD = colors.HexColor("#1a6b3c")
WARN = colors.HexColor("#8a5a00")
BAD = colors.HexColor("#9b1c1c")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20,
                    leading=24, textColor=INK, alignment=TA_LEFT, spaceAfter=2)
H2 = ParagraphStyle("H2", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=13,
                    leading=16, textColor=INK, spaceBefore=14, spaceAfter=5)
H3 = ParagraphStyle("H3", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=10.5,
                    leading=13, textColor=INK, spaceBefore=9, spaceAfter=3)
BODY = ParagraphStyle("BODY", parent=ss["BodyText"], fontName="Helvetica", fontSize=9,
                      leading=12.5, textColor=INK, spaceAfter=4)
SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=8, leading=10.5, textColor=MUTED)
CODE = ParagraphStyle("CODE", parent=BODY, fontName="Courier", fontSize=7.6, leading=10,
                      textColor=colors.HexColor("#243b53"), backColor=colors.HexColor("#f4f6f8"),
                      borderPadding=4, spaceBefore=3, spaceAfter=5)
CELL = ParagraphStyle("CELL", parent=BODY, fontSize=8, leading=10.5, spaceAfter=0)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")


def p(text, style=BODY):
    return Paragraph(text, style)


def table(rows, widths, header=True, align=None):
    data = [[c if isinstance(c, Paragraph) else p(str(c), CELLB if header and i == 0 else CELL)
             for c in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 4),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("LEFTPADDING", (0, 0), (-1, -1), 5),
             ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), BAND),
                  ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED)]
    if align:
        for col, a in align.items():
            style.append(("ALIGN", (col, 0), (col, -1), a))
    t.setStyle(TableStyle(style))
    return t


def criteria_block(items):
    """items = [(criterion, marks, status, evidence)]"""
    rows = [["Criterion", "Marks", "Evidence in this repository"]]
    for crit, marks, status, ev in items:
        colour = {"done": GOOD, "partial": WARN, "missing": BAD}[status]
        rows.append([p(f"<b>{crit}</b><br/><font color='{colour}'>{status.upper()}</font>", CELL),
                     p(str(marks), CELL), p(ev, CELL)])
    return table(rows, [52 * mm, 13 * mm, 106 * mm], align={1: "CENTRE"})


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, A4[1] - 12 * mm,
                      "G2-A1 Automatic Class Attendance Monitoring - CS-477 Midterm Stage 1 evidence")
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, f"page {doc.page}")
    canvas.setStrokeColor(RULE)
    canvas.line(20 * mm, A4[1] - 14 * mm, A4[0] - 20 * mm, A4[1] - 14 * mm)
    canvas.restoreState()


# ---------------------------------------------------------------- the content
def subgroup_sections():
    return [
        dict(
            tag="SG-1", name="Classroom Face Detection",
            members="Abbas Rahman (453811), Hamayun Arshad (454460)",
            summary=(
                "Takes a camera frame and returns a box, confidence and 5 landmarks for every face. "
                "Three detector families were compared on <b>83 hand-checked faces from our own lecture "
                "recording</b>. The Week 4 Haar baseline finds 1 face in 10; the shipped configuration "
                "finds 97.6% and is also the fastest option tested."),
            criteria=[
                ("Working prototype, observable correct output", 7, "done",
                 "<font face='Courier' size='7.5'>python3 module_sg1/test_sg1.py</font> (interface gate), "
                 "<font face='Courier' size='7.5'>compare_sg1.py --suite lab6</font> (full comparison table), "
                 "and the live demo drawing boxes on the real recording at 22-48 FPS."),
                ("Primary + backup with comparative evidence", 4, "done",
                 "<b>Primary: YuNet @0.5, native resolution</b> - P 0.964, R 0.976, F1 0.970, "
                 "small-face recall 1.000, 72 ms/frame.<br/>"
                 "<b>Backup: SCRFD-10GF tiled 2x2</b> - F1 0.969 by a different route, 743 ms, and "
                 "resolution-independent, so it is the fallback if the Jetson cannot take full frames "
                 "(YuNet collapses to 0.289 recall at 1280 px).<br/>"
                 "Rejected: Haar (R 0.108, and slowest at 271 ms), SCRFD untiled (R 0.759)."),
                ("V1 contract, reproducibility, module role", 2, "done",
                 "Output shape unchanged since Lab 3 and still passes "
                 "<font face='Courier' size='7.5'>interfaces/validate.py</font>. 32 runs logged to "
                 "<font face='Courier' size='7.5'>evaluation/sg1_results.json</font>; both comparison "
                 "tables are generated files, not typed by hand."),
                ("Preliminary results and known limitations", 2, "done",
                 "<b>Key finding:</b> accuracy is governed by pixels-on-face, not architecture. YuNet goes "
                 "0.060 -> 0.976 recall purely from input resolution, while SCRFD barely moves because it "
                 "letterboxes everything to 640x640.<br/>"
                 "<b>Limitations stated:</b> 3 of 12 frames labelled (83 faces); ground truth was "
                 "detector-seeded and hand-corrected, so recall figures are upper bounds; zero faces "
                 "above 80 px exist in this room; laptop CPU timings."),
            ]),
        dict(
            tag="SG-2", name="Face Quality, Alignment & Preprocessing",
            members="Muhammad Ibraheem (414115), Haleema Kausar",
            summary=(
                "Decides which detected faces are worth recognising and straightens the ones that are. "
                "Five landmark/alignment strategies compared on <b>154 damage variants of 11 real student "
                "faces</b>. Also produced the project's most consequential measurement: at Week 5 "
                "thresholds the module accepts <b>2.5%</b> of real classroom faces."),
            criteria=[
                ("Working prototype, observable correct output", 7, "done",
                 "<font face='Courier' size='7.5'>python3 module_sg2/test_sg2_interface.py</font> passes "
                 "from a clean clone with no model downloaded; "
                 "<font face='Courier' size='7.5'>demo.py --image X --rotate 30</font> shows a tilted face "
                 "going in and an upright 112x112 crop coming out."),
                ("Primary + backup with comparative evidence", 4, "done",
                 "<b>Primary: config E</b> (SG-1 landmarks + 2-pass upright refinement) - residual tilt "
                 "<b>18.35&deg; -> 1.76&deg;</b>, landmark error 38.5% -> 6.5% NME, consistency 0.259 -> 0.816, "
                 "0.55 ms/face.<br/>"
                 "<b>Backup: config D</b> (single pass) - 0.47 ms, 4&deg; worse, for a Jetson that cannot "
                 "afford the second pass.<br/>"
                 "Rejected: A crop-only (20.55&deg;), B Haar eyes (7x slower, finds eyes on 93%), "
                 "C re-running YuNet in the box (identical to D for 16x the time - the argument for "
                 "keeping landmarks in the frozen interface)."),
                ("V1 contract, reproducibility, module role", 2, "partial",
                 "<font face='Courier' size='7.5'>interface/SG2_V1_INTERFACE.md</font> written and enforced "
                 "by the gate test; all thresholds live in "
                 "<font face='Courier' size='7.5'>configs/*.json</font>, not in code. "
                 "<b>Open:</b> this module's field names differ from the frozen team contract "
                 "(<font face='Courier' size='7.5'>bbox/normalized_face/reject_reasons</font> vs "
                 "<font face='Courier' size='7.5'>box/aligned_face/reject_reason</font>); the pipeline "
                 "bridges both ways through an adapter and the team decision is logged as issue 6."),
                ("Preliminary results and known limitations", 2, "done",
                 "<b>Key finding:</b> on 314 real classroom faces the Week 5 defaults accept 2.5%, and "
                 "<b>yaw, not size, is the binding constraint</b> - lowering min_face_size from 40 to 16 "
                 "moves acceptance only 2.5% -> 8.6%, while relaxing yaw reaches 64%. Below 22 px nothing "
                 "changes, because SG-1 produces almost no smaller box.<br/>"
                 "<b>Limitations:</b> 11 source faces; damage is synthetic; no pitch check; 15-20 ms/face "
                 "on strongly tilted faces."),
            ]),
        dict(
            tag="SG-3", name="Student Face Recognition",
            members="Mudassar Shakeel (454982), Taha Mahmood (454573)",
            summary=(
                "Turns an aligned face into a student ID or UNKNOWN. The Week 5 report had every real-face "
                "cell marked <i>Not Verified</i>; all of them are now measured. Four experiments, including "
                "two that <b>overturned this sub-group's own earlier recommendations</b>."),
            criteria=[
                ("Working prototype, observable correct output", 7, "done",
                 "<font face='Courier' size='7.5'>python3 -m unittest discover -s tests</font> (11 tests), "
                 "enrolment and inference CLIs, and real recognition inside the live demo through "
                 "<font face='Courier' size='7.5'>sg3/team_adapter.py</font>, which implements the frozen "
                 "contract."),
                ("Primary + backup with comparative evidence", 4, "done",
                 "<b>Primary: SFace, cosine &ge; 0.65, enrolled from the classroom camera.</b><br/>"
                 "Derived against <b>held-out people</b>: enrolled students score 0.598, real strangers "
                 "0.514, and only 0.65 rejects every stranger.<br/>"
                 "<b>Backup: cosine 0.60</b> if SG-4/SG-5 show the voting cannot absorb the reject rate.<br/>"
                 "Rejected: cosine 0.363 (the upstream tutorial default - 30-36% false accept), and "
                 "normalised L2 (measured identical to cosine, confirming it is decision-equivalent and "
                 "buys nothing)."),
                ("V1 contract, reproducibility, module role", 2, "done",
                 "Models pinned by SHA-256 in "
                 "<font face='Courier' size='7.5'>models/manifest.json</font> and verified on download. "
                 "Galleries are rebuilt by one command from either photo folders or the video itself."),
                ("Preliminary results and known limitations", 2, "done",
                 "<b>Four findings, two of which corrected earlier claims:</b><br/>"
                 "1. The 52 enrolment photos are <b>two captures per student</b>, not one each; scored "
                 "naively a student's own second photo counts as a stranger being accepted.<br/>"
                 "2. <b>Portrait enrolment does not transfer</b> - classroom crops score 0.33, which is the "
                 "level of a deliberately wrong match. Camera enrolment gives 0.555 vs 0.331 impostors and "
                 "76.5% rank-1.<br/>"
                 "3. An earlier 0.50 threshold recommendation was <b>superseded</b>: it used "
                 "within-gallery impostors, the wrong kind of negative. Held-out people require 0.65.<br/>"
                 "4. Widening enrolment pose and max-exemplar matching were tested and are <b>worse</b> "
                 "(usable identification 30.6% -> 0.6%).<br/>"
                 "<b>Limitations:</b> seat position is the identity proxy; 13 enrolled and 5 held out; one "
                 "lecture; and <b>no roster</b>, so every identity is still a seat, not a person."),
            ]),
        dict(
            tag="SG-4", name="Multi-Person Tracking & Identity Association",
            members="Shehryar Khan (425520), Muhammad Hussain (457358)",
            summary=(
                "Links boxes across frames so one person keeps one ID and identity votes accumulate. "
                "Six configurations compared on <b>1631 real detections</b>. The baseline beat both "
                "alternatives, for a reason specific to this problem."),
            criteria=[
                ("Working prototype, observable correct output", 7, "done",
                 "<font face='Courier' size='7.5'>python3 module_sg4/test_sg4.py</font> (gate test, 0 ID "
                 "switches on mock data) and "
                 "<font face='Courier' size='7.5'>eval_sg4.py --video ...</font> scoring six trackers on "
                 "real detections."),
                ("Primary + backup with comparative evidence", 4, "done",
                 "<b>Primary: IoU tracker, iou_threshold 0.3, max_missed 15</b> - <b>2 ID switches</b>, "
                 "1.05 tracks per seat, 95.1% of seats held by a single track, 0.75 ms/frame.<br/>"
                 "<b>Backup: SORT</b> (Kalman + Hungarian), kept for when the camera moves or people walk.<br/>"
                 "Rejected on evidence: SORT (10-14 switches) and SORT + ByteTrack two-stage (12). "
                 "<b>Seated students have no motion</b>, so a constant-velocity filter fits detector jitter "
                 "and predicts movement that never happens."),
                ("V1 contract, reproducibility, module role", 2, "done",
                 "Output unchanged since Lab 3 and passes "
                 "<font face='Courier' size='7.5'>validate_sg4()</font>. All three trackers share the "
                 "identical voting rule so the comparison isolates association; "
                 "<font face='Courier' size='7.5'>last_assignment</font> was added so the evaluator asks "
                 "the tracker what it decided rather than matching boxes back, which would have unfairly "
                 "penalised SORT."),
                ("Preliminary results and known limitations", 2, "done",
                 "<b>Key finding:</b> track memory beats the matching algorithm - raising max_missed from "
                 "5 to 15 frames cut switches 6 -> 2 for 0.03 ms.<br/>"
                 "<b>Limitations:</b> the reference is seat position, not hand-labelled tracks (sound for a "
                 "seated lecture, and identical across all six trackers, so the ranking holds); 12 seconds "
                 "of one lecture; and <b>identity voting is still untested on real identities</b>, because "
                 "recognition only began working on camera-enrolled galleries."),
            ]),
        dict(
            tag="SG-5", name="Attendance Decision & Validation",
            members="Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)",
            summary=(
                "Turns identity observations into attendance. Nine decision rules across three families "
                "compared on 120 labelled sessions, and a new session log that records <b>when each "
                "student arrived and left</b>, not just Present/Absent."),
            criteria=[
                ("Working prototype, observable correct output", 7, "done",
                 "<font face='Courier' size='7.5'>python3 -m sg5_attendance demo / evaluate</font> and "
                 "<b>28/28 unit tests</b>, standard library only. A full 70-minute lecture processes in "
                 "3 min 19 s and produces session.md / .csv / .json."),
                ("Primary + backup with comparative evidence", 4, "done",
                 "<b>Primary: vote_60</b> - majority over a 5 s window; <b>4 false attendances against the "
                 "baseline's 8</b>, 95.0% accuracy, 2.3 s confirmation delay.<br/>"
                 "<b>Backup: count_n2</b> - better headline accuracy (96.67%) and six times faster to "
                 "confirm, but double the false attendances.<br/>"
                 "Selection rule written down in advance: minimise 5x false + missed attendance on "
                 "development data only."),
                ("V1 contract, reproducibility, module role", 2, "done",
                 "Output passes <font face='Courier' size='7.5'>validate_sg5()</font>: one record per "
                 "enrolled student, no invented students. Datasets are generated from fixed seeds and "
                 "SHA-256 verified before every evaluation, so the metrics reproduce exactly."),
                ("Preliminary results and known limitations", 2, "partial",
                 "<b>Key finding:</b> four false attendances is a floor that six configurations in three "
                 "families all hit - they come from persistent confident misidentification and "
                 "<b>cannot be fixed in SG-5</b>, only upstream.<br/>"
                 "<b>Integration Gate 1:</b> handed 69 tracks with no identity evidence, SG-5 marked "
                 "nobody present - the behaviour the module exists to guarantee.<br/>"
                 "<b>Limitations:</b> the rule comparison is <b>entirely synthetic</b>; gap_tolerance is "
                 "uncalibrated (30 s split students into 9-15 spells over a lecture); and no manual roll "
                 "call exists to measure attendance accuracy against."),
            ]),
        dict(
            tag="SG-6", name="Embedded Deployment & System Integration",
            members="Malik Muhammad Rizwan, Ghulam Muhammad Khan",
            summary=(
                "Keeps one reproducible environment, checks every module after merging, and measures "
                "performance. The integration half is done and measured. <b>The Jetson has not been "
                "booted</b>, and this document does not pretend otherwise."),
            criteria=[
                ("Working prototype, observable correct output", 7, "partial",
                 "<font face='Courier' size='7.5'>python3 embedded_sg6/check_integration.py</font> - "
                 "<b>9 checks, 9 passing</b>. This file was referenced by CI for two weeks without "
                 "existing, so every pull request failed on a missing script; writing it is what turned CI "
                 "green.<br/>"
                 "<font face='Courier' size='7.5'>jetson_benchmark.py</font> runs unchanged on the Jetson "
                 "and produced real CPU baselines - but <b>no Jetson run exists</b>."),
                ("Primary + backup with comparative evidence", 4, "partial",
                 "Whole-system profile measured: <b>SG-1 104.6 ms, SG-3 103.6 ms, SG-2 13.0 ms, SG-4 "
                 "1.0 ms, SG-5 0.1 ms</b> - detection and recognition are ~48% each, the last two stages "
                 "are free. Detector latency scales with pixels: 6.5 ms at 640x480 to 87.5 ms at our "
                 "camera's 2560x1440.<br/>"
                 "<b>Consequence for the Jetson:</b> the system cannot simply be given smaller frames, "
                 "because SG-1 measured recall collapsing 0.976 -> 0.289 at 1280 px. Either the Jetson is "
                 "fast at full resolution, or SG-1's tiled fallback is used. CUDA rows are skipped, not "
                 "failed - this host has no GPU."),
                ("V1 contract, reproducibility, module role", 2, "done",
                 "Every module's gate test is run by one command and the status table is generated, not "
                 "maintained by hand. 10 integration issues logged with owners, 8 closed."),
                ("Preliminary results and known limitations", 2, "partial",
                 "<b>Honest statement of the gap:</b> every timing in this project is a laptop CPU. "
                 "JetPack version, power mode, CUDA availability, achievable FPS and memory headroom are "
                 "all unknown. This blocks Labs 9-14 for all six sub-groups."),
            ]),
    ]


def build():
    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=20 * mm, bottomMargin=18 * mm,
                            title="G2-A1 Midterm Stage 1 Evidence",
                            author="G2-A1 Automatic Class Attendance Monitoring")
    s = []

    # ---------------------------------------------------------------- cover
    s.append(p("Midterm Stage 1 - Evidence by Sub-group", H1))
    s.append(p("G2-A1 Automatic Class Attendance Monitoring &middot; CS-477 Computer Vision &middot; "
               "SEECS CV Face-Off 2026", BODY))
    s.append(p(f"Team lead: Muhammad Ibraheem &middot; Target: NVIDIA Jetson Orin Nano 8GB &middot; "
               f"Generated {date.today().isoformat()}", SMALL))
    s.append(Spacer(1, 8))
    s.append(p("How to read this document", H2))
    s.append(p(
        "Each sub-group is mapped onto the four Component A criteria from the marking guidance, with the "
        "evidence that supports it and the command that reproduces it. Components B and C are team-wide "
        "and come after. <b>Every figure comes from a committed result file or a command in this "
        "repository.</b> Where evidence does not exist, the document says so - the rubric is explicit "
        "that unsupported claims do not substitute for working evidence, and the Jetson is the clearest "
        "example.", BODY))
    s.append(Spacer(1, 4))
    s.append(p("Where the project stands", H2))
    s.append(table([
        ["Sub-group", "Module", "Reached", "Headline result on our own data"],
        ["SG-1", "Detection", "Lab 8", "YuNet @0.5 native: P 0.964 / R 0.976 / F1 0.970, 72 ms"],
        ["SG-2", "Quality & alignment", "Lab 8", "Config E: tilt 18.4&deg; -> 1.8&deg;; defaults accept 2.5% of real faces"],
        ["SG-3", "Recognition", "Lab 8+", "Camera enrolment 0.598 vs 0.514 strangers; threshold 0.65"],
        ["SG-4", "Tracking", "Lab 8", "IoU + max_missed 15: 2 ID switches, 0.75 ms"],
        ["SG-5", "Attendance decision", "Lab 8", "vote_60: 4 false attendances vs baseline 8"],
        ["SG-6", "Jetson & integration", "Lab 8", "9/9 integration checks; <b>no Jetson measurements</b>"],
    ], [18 * mm, 34 * mm, 16 * mm, 103 * mm]))
    s.append(Spacer(1, 6))
    s.append(p("All six modules run end to end on the real lecture recording, honour the frozen V1 "
               "contract, and pass the automated integration check. The live demonstration runs the "
               "complete pipeline at 22-48 FPS on 2560x1440 video or a webcam.", BODY))

    s.append(PageBreak())

    # -------------------------------------------------------- component A
    s.append(p("Component A - Algorithm Selection & Working Demonstration", H2))
    s.append(p("15 marks per sub-group, assessed sub-group-wise. Either member may be asked to explain "
               "the algorithm, interface, code, results or their contribution.", SMALL))

    for sg in subgroup_sections():
        s.append(Spacer(1, 6))
        s.append(KeepTogether([p(f"{sg['tag']} &middot; {sg['name']}", H3),
                               p(sg["members"], SMALL),
                               p(sg["summary"], BODY),
                               Spacer(1, 3)]))
        s.append(criteria_block(sg["criteria"]))

    s.append(PageBreak())

    # -------------------------------------------------------- component B
    s.append(p("Component B - GitHub Repository & Project Management", H2))
    s.append(p("10 marks, team-wide infrastructure, with sub-group ownership verified.", SMALL))
    s.append(criteria_block([
        ("One organised repository, module structure, meaningful sub-group commits", 3, "done",
         "Six module folders plus <font face='Courier' size='7.5'>interfaces/</font>, "
         "<font face='Courier' size='7.5'>integration/</font>, "
         "<font face='Courier' size='7.5'>datasets/</font>, "
         "<font face='Courier' size='7.5'>evaluation/</font> and "
         "<font face='Courier' size='7.5'>documentation/</font>. Feature branches merged by reviewed "
         "pull request (PR #1, PR #11); commit messages record what changed and why."),
        ("Project board with owners, statuses, progress and blockers", 3, "partial",
         "16 Week 8 issues created and labelled by sub-group, four tagged CRITICAL "
         "(<font face='Courier' size='7.5'>label:W8</font>). "
         "<font face='Courier' size='7.5'>documentation/week8_project_board.csv</font> carries owners and "
         "notes for 32 items. <b>Open:</b> the issues still need adding to the board view, by enabling "
         "the board's Auto-add workflow."),
        ("Module README, dependencies, run instructions, evidence links", 2, "done",
         "Every module has a README, a <font face='Courier' size='7.5'>WEEK8_MIDTERM.md</font> with a "
         "timed demo script and 'be ready to explain' list, and per-lab write-ups under "
         "<font face='Courier' size='7.5'>weekly_work/</font>. "
         "<font face='Courier' size='7.5'>datasets/README.md</font> documents how both datasets were "
         "built, with the annotation protocol and consent rules."),
        ("Documented coordination: meeting record, decisions, interface tracking", 2, "partial",
         "<font face='Courier' size='7.5'>embedded_sg6/INTEGRATION_ISSUES.md</font> - 10 issues with "
         "owners and status, 8 closed - is the interface and dependency tracker, and "
         "<font face='Courier' size='7.5'>documentation/status_board.md</font> records status and "
         "blockers per sub-group. <b>Open: no meeting minutes.</b> The agenda exists in "
         "<font face='Courier' size='7.5'>team_meeting_agenda.md</font>; the minutes section is empty."),
    ]))

    s.append(Spacer(1, 8))
    s.append(p("Component C - Jetson Orin Nano & Camera Setup Readiness", H2))
    s.append(p("5 marks, team-wide. Measures platform readiness, not completion of Jetson deployment.", SMALL))
    s.append(criteria_block([
        ("Jetson Orin Nano 8GB boots; environment/storage configuration identified", 2, "missing",
         "<b>The board has not been booted.</b> "
         "<font face='Courier' size='7.5'>embedded_sg6/JETSON_SETUP.md</font> documents the setup step by "
         "step and the environment table is written out, but every field is blank because no run has "
         "happened. This is stated rather than filled in."),
        ("Core development stack readiness documented", 1, "partial",
         "The host stack is pinned and recorded (Python 3.9.6, OpenCV 4.14.0 without CUDA, onnxruntime "
         "1.19.2, numpy, scipy) in "
         "<font face='Courier' size='7.5'>embedded_sg6/results/system_info_*.json</font>, and the Jetson "
         "equivalent is specified in the setup guide. "
         "<font face='Courier' size='7.5'>env_lock_jetson.txt</font> does not exist yet."),
        ("Camera connection or tested video-acquisition path; blockers recorded", 2, "partial",
         "<b>Both paths demonstrated on the development host:</b> live webcam "
         "(<font face='Courier' size='7.5'>live_demo.py --camera 0</font>, detection and tracking "
         "running at 37 FPS) and the recorded-video path (70-minute lecture processed end to end). The "
         "rubric is explicit that a prerecorded fallback does not by itself prove live camera integration "
         "<i>on the Jetson</i>. Blockers and next actions are recorded in "
         "<font face='Courier' size='7.5'>INTEGRATION_ISSUES.md</font> and the status board."),
    ]))

    s.append(PageBreak())

    # -------------------------------------------------------- honest gaps
    s.append(p("What is not done, stated plainly", H2))
    s.append(p("The marking guidance says unsupported claims and screenshots do not substitute for "
               "working evidence. These are the gaps a reader should know about before asking.", BODY))
    s.append(table([
        ["Gap", "Consequence", "Smallest action that closes it"],
        ["<b>No Jetson measurements of any kind</b>",
         "Component C; blocks Labs 9-14 for all six sub-groups",
         "Boot the board and run one benchmark command"],
        ["<b>No roster: no names against faces</b>",
         "Every identity in the project is a seat or a pseudonym",
         "Fill <font face='Courier' size='7.5'>roster.csv</font> with IDs and written consent"],
        ["<b>No manual roll call for any lecture</b>",
         "Attendance accuracy - the 40-mark system metric - has no ground truth at all",
         "One member, one lecture"],
        ["<b>Enrolment photos do not transfer to the camera</b>",
         "Portrait-enrolled recognition matches at the level of a wrong match",
         "Re-enrol 3-5 crops per student from the classroom camera (measured to work)"],
        ["<b>No meeting minutes</b>",
         "Component B coordination criterion",
         "Hold and minute one meeting; the agenda is already written"],
        ["<b>SG-5's rule comparison is synthetic</b>",
         "No attendance rule has been validated on real data",
         "Replay a real session once a roll call exists"],
    ], [50 * mm, 62 * mm, 59 * mm]))

    s.append(Spacer(1, 8))
    s.append(p("Reproducing everything in this document", H2))
    s.append(p("From a clean clone, with the models downloaded as each module's README describes:", BODY))
    s.append(p("python3 run_all_gate_tests.py                      # 7/7 - every module + pipeline<br/>"
               "python3 embedded_sg6/check_integration.py         # 9/9 - the check CI runs<br/>"
               "python3 module_sg1/compare_sg1.py --suite lab6 \\<br/>"
               "    --frames datasets/raw/cr29_2026-10-06/frames \\<br/>"
               "    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29<br/>"
               "python3 module_sg2/sweep_classroom.py --video &lt;lecture.mp4&gt;<br/>"
               "python3 module_sg4/eval_sg4.py --video &lt;lecture.mp4&gt; --frames 60<br/>"
               "cd module_sg5 &amp;&amp; python3 -m sg5_attendance evaluate<br/>"
               "cd module_sg3/week5_sface &amp;&amp; python3 scripts/experiment_open_set.py<br/>"
               "python3 integration/live_demo.py --video &lt;lecture.mp4&gt; \\<br/>"
               "    --gallery module_sg3/week5_sface/galleries/camera.json \\<br/>"
               "    --sg3_config module_sg3/week5_sface/configs/sface_camera_065.json", CODE))
    s.append(p("Face photographs, recordings, galleries and embeddings are personal data and are "
               "deliberately kept out of version control; the commands above regenerate every derived "
               "artefact from them.", SMALL))

    doc.build(s, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"-> {os.path.relpath(OUT, ROOT)}")
    try:
        pages = len(__import__("pypdf").PdfReader(OUT).pages)
        print(f"   {pages} pages, {os.path.getsize(OUT) / 1024:.0f} KB")
    except Exception:
        pass


if __name__ == "__main__":
    build()
