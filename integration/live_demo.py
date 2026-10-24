"""
live_demo.py  -  the whole G2-A1 system, running live, with a picture.

    Camera/video -> SG-1 detect -> SG-2 quality/align -> SG-3 recognise
                 -> SG-4 track -> SG-5 decide -> attendance, drawn on screen

    # our lecture recording
    python integration/live_demo.py --video "Class Dataset/CR # 29 ... .mp4"

    # live camera
    python integration/live_demo.py --camera 0

    # record what the demo showed, without opening a window
    python integration/live_demo.py --video <file> --save out.mp4 --no_window

Keys:  SPACE pause   q quit   s screenshot   r reset attendance   p hide/show panel
       [ / ]  detect less / more often        f  fit window to screen

How it reaches real time
------------------------
Running every stage on every frame costs ~222 ms (2.7 FPS): detection ~105 ms and
recognition ~104 ms. Neither is affordable at 25 fps, and neither has to be paid
every frame:

  * DETECTION runs every `--detect_every` frames. Between those frames the previous
    boxes are redrawn. In a lecture nobody moves far in 120 ms - SG-4 measured a
    face staying within a face-width over a 12-second window - so this costs almost
    nothing in accuracy and divides the cost by N.
  * RECOGNITION runs at most once per track per `--recognize_every` seconds. This is
    the reason SG-4 exists: once a face belongs to a track, its identity rides along
    and does not have to be recomputed. 27 faces per frame becomes a handful of
    recognitions per second.
  * TRACKING and the ATTENDANCE DECISION cost 1 ms and 0.1 ms, so they run always.

The HUD shows the real cost of each stage, so the trade-off is visible rather than
hidden. `--detect_size` trades accuracy for speed the other way; SG-1 measured recall
collapsing from 0.976 at native resolution to 0.289 at 1280 px, so it defaults to off.

What the colours mean
---------------------
  green    track confirmed Present by SG-5
  yellow   recognised as a student, not yet enough evidence for Present
  grey     tracked but UNKNOWN - nobody we have enrolled
  dim red  SG-1 found a face and SG-2 rejected it; the reason is printed next to it
"""
import argparse
import json
import os
import sys
import time
from collections import deque

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ["module_sg1", "module_sg2", "module_sg3", "module_sg4", "module_sg5", "interfaces"]:
    sys.path.insert(0, os.path.join(ROOT, sub))

from detector import FaceDetector                      # noqa: E402
from sg2_quality_align import FaceQualityAligner       # noqa: E402
from tracker import IoUTracker, SortTracker            # noqa: E402
from attendance import AttendanceDecider               # noqa: E402

GREEN, YELLOW, GREY, RED, WHITE, BLACK = ((80, 220, 80), (60, 215, 240), (170, 170, 170),
                                          (70, 70, 220), (255, 255, 255), (0, 0, 0))
PANEL_W = 330


# --------------------------------------------------------------------------- SG-2/V1
# SG-2's module uses its own field names; the frozen contract uses others. Same
# adapter as run_pipeline.py - integration issue 6 still needs a team decision.
SG2_REASON_SHORT = {"extreme_pose_yaw": "turned away", "too_small": "too small",
                    "too_blurry": "blurry", "too_dark": "too dark", "too_bright": "too bright",
                    "low_contrast": "flat", "extreme_roll": "tilted",
                    "invalid_bbox": "bad box", "invalid_frame": "bad frame",
                    "no_landmarks": "no eyes", "low_detection_confidence": "weak detection"}


def sg2_input(face):
    d = dict(face)
    d["bbox"] = d.pop("box", None)
    return d


class Stats:
    """Rolling per-stage timings, so the HUD shows what things really cost."""

    def __init__(self, n=30):
        self.t = {k: deque(maxlen=n) for k in ("detect", "align", "recognise", "track", "decide", "frame")}

    def add(self, key, seconds):
        self.t[key].append(seconds * 1000.0)

    def ms(self, key):
        d = self.t[key]
        return sum(d) / len(d) if d else 0.0

    def fps(self):
        m = self.ms("frame")
        return 1000.0 / m if m > 0 else 0.0


def open_source(args):
    if args.camera is not None:
        cap = cv2.VideoCapture(args.camera)
        if not cap.isOpened():
            hint = ""
            if sys.platform == "darwin":
                hint = ("\n  On macOS the terminal needs camera permission: System Settings >"
                        "\n  Privacy & Security > Camera, enable your terminal app, then restart it."
                        "\n  The very first run also pops a permission dialog - say yes and rerun.")
            raise SystemExit(f"could not open camera {args.camera}{hint}")
        if args.cam_width:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.cam_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.cam_height)
        return cap, cap.get(cv2.CAP_PROP_FPS) or 30.0, 0
    if not os.path.exists(args.video):
        # Easily the most common mistake: the path is relative to where you RUN the
        # command, not to the script. Say which files we can actually see.
        import glob
        near = sorted(glob.glob("*.mp4") + glob.glob("*/*.mp4") + glob.glob("*/*/*.mp4"))[:8]
        found = ("\n  videos I can see from here:\n    " + "\n    ".join(near)) if near else ""
        raise SystemExit(f"no such file: {args.video}\n"
                         f"  (paths are relative to where you run the command, "
                         f"which is {os.getcwd()}){found}")
    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"{args.video} exists but OpenCV cannot decode it "
                         f"- is it a complete, valid video file?")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if args.start:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(args.start * fps))
    return cap, fps, total


def build_recognizer(args):
    """SG-3: the real SFace model when a gallery is given, otherwise nothing."""
    if not args.gallery:
        return None, []
    sys.path.insert(0, os.path.join(ROOT, "module_sg3", "week5_sface"))
    from sg3.team_adapter import TeamFaceRecognizer      # noqa: E402
    rec = TeamFaceRecognizer(args.sg3_config, args.gallery)
    enrolled = [e["student_id"] for e in json.load(open(args.gallery))["identities"]]
    return rec, enrolled


def draw_face(canvas, box, colour, label, sub=None, scale=1.0, thick=2):
    x, y, w, h = [int(v * scale) for v in box]
    cv2.rectangle(canvas, (x, y), (x + w, y + h), colour, thick)
    if label:
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(canvas, (x, y - th - 7), (x + tw + 6, y), colour, -1)
        cv2.putText(canvas, label, (x + 3, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BLACK, 1, cv2.LINE_AA)
    if sub:
        cv2.putText(canvas, sub, (x, y + h + 13), cv2.FONT_HERSHEY_SIMPLEX, 0.4, colour, 1, cv2.LINE_AA)


def draw_panel(canvas, x0, records, stats, info, show_panel):
    """Right-hand column: attendance roster and what the system is costing."""
    h = canvas.shape[0]
    cv2.rectangle(canvas, (x0, 0), (canvas.shape[1], h), (24, 24, 24), -1)
    cv2.line(canvas, (x0, 0), (x0, h), (70, 70, 70), 1)
    y = 26
    cv2.putText(canvas, "G2-A1 ATTENDANCE", (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 1, cv2.LINE_AA)
    y += 24
    cv2.putText(canvas, info["source"][:34] + ("..." if len(info["source"]) > 34 else ""), (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.38, GREY, 1, cv2.LINE_AA)

    y += 28
    present = sum(r["status"] == "Present" for r in records)
    cv2.putText(canvas, f"Present {present}/{len(records)}", (x0 + 12, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, GREEN if present else GREY, 1, cv2.LINE_AA)
    y += 10
    cv2.line(canvas, (x0 + 12, y), (canvas.shape[1] - 12, y), (70, 70, 70), 1)

    if show_panel:
        y += 20
        for r in records[:16]:
            ok = r["status"] == "Present"
            cv2.putText(canvas, f"{r['student_id']:<8}", (x0 + 12, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, WHITE if ok else GREY, 1, cv2.LINE_AA)
            cv2.putText(canvas, r["status"], (x0 + 95, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, GREEN if ok else GREY, 1, cv2.LINE_AA)
            cv2.putText(canvas, f"{r['confident_frames']}f", (x0 + 180, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, GREY, 1, cv2.LINE_AA)
            y += 19
        if len(records) > 16:
            cv2.putText(canvas, f"... +{len(records) - 16} more", (x0 + 12, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, GREY, 1, cv2.LINE_AA)
            y += 19

    y = h - 182
    cv2.line(canvas, (x0 + 12, y), (canvas.shape[1] - 12, y), (70, 70, 70), 1)
    y += 22
    cv2.putText(canvas, f"{stats.fps():5.1f} FPS", (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, GREEN if stats.fps() >= 15 else YELLOW, 1, cv2.LINE_AA)
    y += 22
    for name, key in (("SG-1 detect", "detect"), ("SG-2 align", "align"),
                      ("SG-3 recognise", "recognise"), ("SG-4 track", "track"),
                      ("SG-5 decide", "decide")):
        cv2.putText(canvas, name, (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, GREY, 1, cv2.LINE_AA)
        cv2.putText(canvas, f"{stats.ms(key):6.1f} ms", (x0 + 200, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, WHITE, 1, cv2.LINE_AA)
        y += 17
    y += 6
    cv2.putText(canvas, f"faces {info['faces']}  ok {info['accepted']}  tracks {info['tracks']}",
                (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.38, GREY, 1, cv2.LINE_AA)
    y += 16
    cv2.putText(canvas, f"detect every {info['detect_every']}f   {info['clock']}",
                (x0 + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.38, GREY, 1, cv2.LINE_AA)


def main():
    ap = argparse.ArgumentParser(description="G2-A1 live attendance demo")
    src = ap.add_argument_group("source")
    src.add_argument("--video")
    src.add_argument("--camera", type=int)
    src.add_argument("--start", type=float, default=0.0, help="seconds into the video")
    src.add_argument("--cam_width", type=int, default=1280)
    src.add_argument("--cam_height", type=int, default=720)
    sg = ap.add_argument_group("pipeline")
    sg.add_argument("--detector", default="yunet", choices=["haar", "yunet", "scrfd"])
    sg.add_argument("--score", type=float, default=0.5)
    sg.add_argument("--detect_size", type=int, default=0,
                    help="detector input long side; 0 = native (SG-1 Lab 6: smaller loses small faces)")
    sg.add_argument("--detect_every", type=int, default=3, help="run SG-1 every N frames")
    sg.add_argument("--recognize_every", type=float, default=2.0,
                    help="seconds before a track is recognised again")
    sg.add_argument("--sg2_config",
                    default=os.path.join(ROOT, "module_sg1", "weekly_work",
                                         "lab8_integration_gate", "sg2_relaxed.json"))
    sg.add_argument("--gallery", default=None, help="SG-3 gallery; without it nothing is recognised")
    sg.add_argument("--sg3_config", default=os.path.join(ROOT, "module_sg3", "week5_sface",
                                                         "configs", "sface_strict.json"))
    sg.add_argument("--tracker", default="iou", choices=["iou", "sort", "byte"])
    sg.add_argument("--min_frames", type=int, default=10, help="SG-5: confident frames for Present")
    sg.add_argument("--min_duration", type=float, default=1.0, help="SG-5: seconds of evidence")
    out = ap.add_argument_group("output")
    out.add_argument("--display_width", type=int, default=1280)
    out.add_argument("--save", default=None, help="write the annotated view to this .mp4")
    out.add_argument("--no_window", action="store_true", help="headless (for testing / recording)")
    out.add_argument("--max_frames", type=int, default=0)
    out.add_argument("--realtime", action="store_true",
                     help="drop frames to keep pace with the video's own clock")
    args = ap.parse_args()
    if args.video is None and args.camera is None:
        raise SystemExit("give either --video FILE or --camera N")

    cap, src_fps, total = open_source(args)
    detector = FaceDetector(args.detector, score_threshold=args.score, resize=args.detect_size) \
        if args.detector != "haar" else FaceDetector("haar", resize=args.detect_size)
    aligner = FaceQualityAligner(args.sg2_config)
    recognizer, enrolled = build_recognizer(args)
    tracker = {"iou": lambda: IoUTracker(max_missed=15),
               "sort": lambda: SortTracker(max_missed=15),
               "byte": lambda: SortTracker(max_missed=15, byte_two_stage=True)}[args.tracker]()
    decider = AttendanceDecider(enrolled, min_confident_frames=args.min_frames,
                                min_duration_s=args.min_duration)

    source_name = os.path.basename(args.video) if args.video else f"camera {args.camera}"
    print(f"source     : {source_name}  ({src_fps:.1f} fps"
          f"{f', {total} frames' if total else ''})")
    print(f"SG-1       : {args.detector} @{args.score} "
          f"{'native' if not args.detect_size else str(args.detect_size) + 'px'}, every {args.detect_every} frames")
    print(f"SG-2       : {os.path.basename(args.sg2_config)}")
    print(f"SG-3       : {'SFace, ' + str(len(enrolled)) + ' enrolled' if recognizer else 'OFF (no --gallery)'}")
    print(f"SG-4/SG-5  : {args.tracker} tracker, Present after {args.min_frames} frames "
          f"over {args.min_duration}s\n")

    stats, writer, canvas = Stats(), None, None
    last_faces, last_tracks, last_reject = [], [], {}
    reject_by_track = {}
    recognised_at = {}
    frame_idx = n_faces = n_accepted = 0
    show_panel, paused = True, False
    wall0 = time.perf_counter()

    while True:
        if args.max_frames and frame_idx >= args.max_frames:
            break
        if not paused:
            t_frame = time.perf_counter()
            ok, frame = cap.read()
            if not ok:
                break
            stamp = frame_idx / src_fps

            # ---------------------------------------------------- analysis frames
            if frame_idx % max(1, args.detect_every) == 0:
                t0 = time.perf_counter()
                det = detector.process(frame, frame_idx, stamp)
                stats.add("detect", time.perf_counter() - t0)

                t0, accepted, reject = time.perf_counter(), {}, {}
                for f in det["faces"]:
                    r = aligner.process(frame, sg2_input(f), frame_id=frame_idx)
                    if r["accepted"]:
                        accepted[f["face_id"]] = r["normalized_face"]
                    else:
                        reasons = r["reject_reasons"] or ["?"]
                        reject[f["face_id"]] = SG2_REASON_SHORT.get(reasons[0], reasons[0])
                stats.add("align", time.perf_counter() - t0)

                # SG-4 first: tracking is what hands out the ids that let us decide
                # which of these faces still need recognising at all.
                t0 = time.perf_counter()
                tracks = tracker.process(frame_idx, stamp,
                                         [{"face_id": f["face_id"], "box": f["box"],
                                           "student_id": None, "confidence": f["confidence"]}
                                          for f in det["faces"]])
                stats.add("track", time.perf_counter() - t0)
                assignment = getattr(tracker, "last_assignment", {})

                t0 = 0.0
                if recognizer:
                    t0 = time.perf_counter()
                    for di, f in enumerate(det["faces"]):
                        tid = assignment.get(di)
                        if tid is None or f["face_id"] not in accepted:
                            continue
                        due = stamp - recognised_at.get(tid, -1e9) >= args.recognize_every
                        if not due:
                            continue
                        res = recognizer.process(f["face_id"], accepted[f["face_id"]])
                        tracker.add_identity(tid, res["student_id"], res["confidence"])
                        recognised_at[tid] = stamp
                    stats.add("recognise", time.perf_counter() - t0)
                    # The votes we just added change each track's accumulated identity,
                    # and `tracks` was built before them. Recompute it from the tracker's
                    # own voting rule rather than waiting a frame to show the name.
                    for t in tracks:
                        tr = tracker.tracks.get(t["track_id"])
                        if tr is not None:
                            t["student_id"], t["identity_confidence"] = tracker._identity(tr)

                t0 = time.perf_counter()
                decider.process(tracks)
                stats.add("decide", time.perf_counter() - t0)

                # Attach each rejection to the TRACK it belongs to, so the drawing can
                # show one box per person with the reason underneath, instead of a track
                # box and a rejection box stacked on the same face.
                reject_by_track = {}
                for di, f in enumerate(det["faces"]):
                    tid = assignment.get(di)
                    if tid is not None and f["face_id"] in reject:
                        reject_by_track[tid] = reject[f["face_id"]]
                n_faces, n_accepted = len(det["faces"]), len(accepted)
                last_faces, last_tracks, last_reject = det["faces"], tracks, reject_by_track
            # between analysis frames we simply redraw: in a lecture nothing has moved

            records = decider.finalize()
            present_ids = {r["student_id"] for r in records if r["status"] == "Present"}

            # ------------------------------------------------------------- drawing
            scale = args.display_width / frame.shape[1]
            canvas = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            canvas = cv2.copyMakeBorder(canvas, 0, 0, 0, PANEL_W, cv2.BORDER_CONSTANT, value=(24, 24, 24))

            for t in last_tracks:
                sid, tid = t["student_id"], t["track_id"]
                why = last_reject.get(tid)
                if sid in present_ids:
                    colour, label = GREEN, f"{sid} PRESENT"
                elif sid and sid != "UNKNOWN":
                    colour, label = YELLOW, f"{sid} {t['identity_confidence']:.2f}"
                elif why:
                    colour, label = RED, f"#{tid}"       # SG-2 threw this face away
                else:
                    colour, label = GREY, f"#{tid}"      # tracked, recognised as nobody
                draw_face(canvas, t["box"], colour, label, sub=why,
                          scale=scale, thick=1 if why else 2)

            clock = (f"{int(stamp // 60):02d}:{stamp % 60:04.1f}" if args.video
                     else time.strftime("%H:%M:%S"))
            draw_panel(canvas, args.display_width, records, stats,
                       {"source": source_name, "faces": n_faces, "accepted": n_accepted,
                        "tracks": len(last_tracks), "detect_every": args.detect_every,
                        "clock": clock}, show_panel)
            if total:
                pw = int(args.display_width * frame_idx / total)
                cv2.rectangle(canvas, (0, canvas.shape[0] - 4), (pw, canvas.shape[0]), GREEN, -1)

            if args.save:
                if writer is None:
                    writer = cv2.VideoWriter(args.save, cv2.VideoWriter_fourcc(*"mp4v"),
                                             src_fps / max(1, args.detect_every if args.realtime else 1),
                                             (canvas.shape[1], canvas.shape[0]))
                writer.write(canvas)

            stats.add("frame", time.perf_counter() - t_frame)
            frame_idx += 1
            if args.realtime and args.video:
                behind = (frame_idx / src_fps) - (time.perf_counter() - wall0)
                if behind < -0.5:          # we are lagging: skip ahead instead of drifting
                    skip = int(-behind * src_fps)
                    for _ in range(skip):
                        cap.read()
                    frame_idx += skip
                elif behind > 0:
                    time.sleep(min(behind, 0.05))

        if not args.no_window and canvas is not None:
            cv2.imshow("G2-A1 Attendance", canvas)
            k = cv2.waitKey(1) & 0xFF
            if k == ord("q") or k == 27:
                break
            elif k == ord(" "):
                paused = not paused
            elif k == ord("p"):
                show_panel = not show_panel
            elif k == ord("r"):
                decider = AttendanceDecider(enrolled, min_confident_frames=args.min_frames,
                                            min_duration_s=args.min_duration)
                print("attendance reset")
            elif k == ord("s"):
                name = f"demo_{time.strftime('%H%M%S')}.png"
                cv2.imwrite(name, canvas)
                print("saved", name)
            elif k == ord("["):
                args.detect_every = min(30, args.detect_every + 1)
            elif k == ord("]"):
                args.detect_every = max(1, args.detect_every - 1)

    cap.release()
    if writer:
        writer.release()
        print(f"\nwrote {args.save}")
    if not args.no_window:
        cv2.destroyAllWindows()

    records = decider.finalize()
    print(f"\n=== ATTENDANCE after {frame_idx} frames ===")
    for r in records:
        print(f"  {r['student_id']:<8} {r['status']:<8} "
              f"({r['confident_frames']} confident frames, tracks {r['evidence_track_ids']})")
    print(f"  unknown tracks: {len(decider.unknown_tracks)}")
    print(f"\n{stats.fps():.1f} FPS  |  " +
          "  ".join(f"{k} {stats.ms(k):.1f}ms" for k in
                    ("detect", "align", "recognise", "track", "decide")))
    out_dir = os.path.join(ROOT, "integration", "output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "attendance_live.json"), "w") as fh:
        json.dump(records, fh, indent=1)
    print("saved integration/output/attendance_live.json")


if __name__ == "__main__":
    main()
