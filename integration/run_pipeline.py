"""
run_pipeline.py  -  the WHOLE system, end to end (owned by SG-6).

    Camera/Video -> SG-1 detect -> SG-2 quality/align -> SG-3 recognize
                 -> SG-4 track -> SG-5 attendance decision -> attendance.json

USAGE (from the repo root):
    python integration/run_pipeline.py                      # mock data (default)
    python integration/run_pipeline.py --video myclass.mp4  # real video
    python integration/run_pipeline.py --camera 0           # live camera (Jetson / laptop)

    # Lab 8 integration gate: real SG-1 output (not mock) into SG-2 and onward,
    # using the detector SG-1 chose on evidence in Lab 6 (see module_sg1/README.md)
    python integration/run_pipeline.py --video "Class Dataset/....mp4" \
        --detector yunet --score 0.5 --every 250 --max_frames 12

It also measures how long every module takes (milliseconds per frame) and the
overall FPS. These numbers are what SG-6 reports in Labs 9-10 on the Jetson.
"""
import argparse
import glob
import json
import os
import sys
import time

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ["module_sg1", "module_sg2", "module_sg3", "module_sg4", "module_sg5", "interfaces"]:
    sys.path.insert(0, os.path.join(ROOT, sub))

from detector import FaceDetector            # noqa: E402
from sg2_quality_align import FaceQualityAligner  # noqa: E402
from recognizer import FaceRecognizer        # noqa: E402
from tracker import IoUTracker, SortTracker  # noqa: E402
from attendance import AttendanceDecider     # noqa: E402
import validate as V                         # noqa: E402

MOCK = os.path.join(ROOT, "interfaces", "mock")

# ----------------------------------------------------------------- SG-2 adapter
# SG-2's module uses its own field names ("bbox", "normalized_face") and a longer
# list of reject reasons than the frozen V1 contract in interfaces/INTERFACES.md.
# SG-6 translates here so neither side has to bend: the frozen contract (and
# interfaces/validate.py) stays authoritative for the pipeline, while SG-2 keeps
# the extra detail its own experiments need. Logged as integration issue 6.
SG2_REASON_TO_V1 = {
    "invalid_frame": "invalid_box",
    "invalid_bbox": "invalid_box",
    "low_detection_confidence": "invalid_box",
    "too_small": "too_small",
    "too_blurry": "blurry",
    "low_contrast": "blurry",
    "too_dark": "too_dark",
    "too_bright": "too_bright",
    "extreme_pose_yaw": "turned_away",
    "extreme_roll": "turned_away",
    "no_landmarks": "turned_away",
}


def as_sg2_detection(face):
    """Frozen V1 face dict (SG-1) -> the input SG-2's module expects ('bbox', not 'box')."""
    d = dict(face)
    d["bbox"] = d.pop("box", None)
    return d


def sg2_to_v1(res):
    """SG-2's native result -> the frozen V1 SG-2 output that validate_sg2() checks."""
    reasons = res.get("reject_reasons") or []
    v1_reason = None
    if not res["accepted"]:
        mapped = [SG2_REASON_TO_V1.get(r, "invalid_box") for r in reasons]
        v1_reason = mapped[0] if mapped else "invalid_box"
    details = dict(res.get("quality") or {})
    details["sg2_reject_reasons"] = reasons          # full detail kept, nothing lost
    details["alignment"] = res.get("alignment", {})
    return {"face_id": res.get("face_id"),
            "accepted": bool(res["accepted"]),
            "reject_reason": v1_reason,
            "quality_score": float(details.get("score") or 0.0),
            "quality_details": details,
            "aligned_face": res.get("normalized_face")}


def frame_source(args):
    """Yields (frame_id, timestamp, frame) from mock images, a video file or a camera."""
    if args.video is None and args.camera is None:
        fps = json.load(open(os.path.join(MOCK, "scene_info.json")))["fps"]
        for i, path in enumerate(sorted(glob.glob(os.path.join(MOCK, "frames", "*.png")))):
            yield i, round(i / fps, 3), cv2.imread(path)
        return
    cap = cv2.VideoCapture(args.video if args.video else args.camera)
    if not cap.isOpened():
        raise SystemExit("Could not open video/camera")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    start = int(args.start * fps)
    i = 0
    while True:
        if args.max_frames and i >= args.max_frames:
            break
        src = start + i * max(1, args.every)
        if args.every > 1 or start:
            # --every N: a lecture changes slowly, so consecutive frames are near
            # duplicates. SEEK to each sample instead of decoding everything in
            # between - on a 70-minute recording that is the difference between
            # a 10-second demo and a 10-minute one. (A camera cannot seek, but a
            # camera has no backlog to skip either.)
            cap.set(cv2.CAP_PROP_POS_FRAMES, src)
        ok, frame = cap.read()
        if not ok:
            break
        yield i, round(src / fps, 3), frame
        i += 1
    cap.release()


def enroll_students(aligner, recognizer):
    """Enrollment: run each registered photo through SG-2, then store it in SG-3's gallery."""
    info = json.load(open(os.path.join(MOCK, "enrollment", "enrollment.json")))
    for e in info:
        img = cv2.imread(os.path.join(MOCK, e["image"]))
        res = sg2_to_v1(aligner.process(
            img, as_sg2_detection({"face_id": 0, "box": e["box"], "landmarks": e["landmarks"]})))
        if res["accepted"]:
            recognizer.enroll(e["student_id"], res["aligned_face"])
        else:
            print(f"  WARNING: enrollment photo for {e['student_id']} rejected "
                  f"({res['reject_reason']}; SG-2 said {res['quality_details']['sg2_reject_reasons']})")
    return [e["student_id"] for e in info]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=None)
    ap.add_argument("--camera", type=int, default=None)
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--every", type=int, default=1, help="use every Nth video frame")
    ap.add_argument("--start", type=float, default=0.0, help="start this many seconds into the video")
    ap.add_argument("--detector", default="yunet", choices=["haar", "yunet", "scrfd"],
                    help="SG-1 mode for video/camera input (mock input always uses mock)")
    ap.add_argument("--score", type=float, default=0.5, help="SG-1 score threshold")
    ap.add_argument("--resize", type=int, default=0, help="SG-1 inference resolution (0 = native)")
    ap.add_argument("--tiles", default=None, help="SG-1 tiled inference, e.g. 2x2")
    ap.add_argument("--sg2_config", default=None,
                    help="SG-2 config JSON (default = SG-2's own defaults)")
    ap.add_argument("--recognizer", default="baseline", choices=["baseline", "sface"],
                    help="baseline = SG-3's Lab 3 raw-pixel matcher (mock data only); "
                         "sface = SG-3's real SFace model, needs --gallery")
    ap.add_argument("--sg3_config", default=os.path.join(
        ROOT, "module_sg3", "week5_sface", "configs", "sface_strict.json"))
    ap.add_argument("--gallery", default=None, help="SG-3 gallery JSON for --recognizer sface")
    ap.add_argument("--tracker", default="iou", choices=["iou", "sort", "byte"],
                    help="SG-4 association; see module_sg4/weekly_work for the comparison")
    ap.add_argument("--check_interfaces", action="store_true", default=True)
    args = ap.parse_args()
    use_mock = args.video is None and args.camera is None

    if use_mock:
        detector = FaceDetector("mock", os.path.join(MOCK, "sg1_output.json"))
    else:
        kw = dict(resize=args.resize, tiles=args.tiles)
        if args.detector in ("yunet", "scrfd"):
            kw["score_threshold"] = args.score
        detector = FaceDetector(args.detector, **kw)
        print(f"SG-1: {args.detector} score={args.score} "
              f"resize={args.resize or 'native'} tiles={args.tiles or 'none'}")
    aligner = FaceQualityAligner(args.sg2_config)
    if args.recognizer == "sface":
        if not args.gallery:
            raise SystemExit("--recognizer sface needs --gallery "
                             "(build one: module_sg3/week5_sface/scripts/enroll.py)")
        sys.path.insert(0, os.path.join(ROOT, "module_sg3", "week5_sface"))
        from sg3.team_adapter import TeamFaceRecognizer      # noqa: E402
        recognizer = TeamFaceRecognizer(args.sg3_config, args.gallery)
        print(f"SG-3: SFace, gallery={os.path.basename(args.gallery)}, "
              f"config={os.path.basename(args.sg3_config)}")
    else:
        recognizer = FaceRecognizer()
    if args.tracker == "iou":
        tracker = IoUTracker()
    else:
        tracker = SortTracker(max_missed=15, byte_two_stage=(args.tracker == "byte"))
    if args.recognizer == "sface":
        enrolled = recognizer.matcher.student_ids() if hasattr(recognizer.matcher, "student_ids") \
            else [e["student_id"] for e in json.load(open(args.gallery))["identities"]]
        print(f"  {len(enrolled)} students already enrolled in the gallery")
    else:
        enrolled = enroll_students(aligner, recognizer)
    decider = AttendanceDecider(enrolled)

    timing = {k: 0.0 for k in ["SG-1 detect", "SG-2 quality", "SG-3 recognize", "SG-4 track", "SG-5 decide"]}
    n_frames, n_faces, n_rejected = 0, 0, 0
    reject_counts = {}      # why SG-2 threw real faces away - the Lab 8 gate question
    t_start = time.perf_counter()

    for frame_id, ts, frame in frame_source(args):
        n_frames += 1
        t0 = time.perf_counter()
        det = detector.process(frame, frame_id, ts)
        t1 = time.perf_counter()
        V.validate_sg1(det)

        detections = []
        t_q = t_r = 0.0
        for face in det["faces"]:
            n_faces += 1
            a = time.perf_counter()
            q = sg2_to_v1(aligner.process(frame, as_sg2_detection(face), frame_id=frame_id))
            b = time.perf_counter()
            V.validate_sg2(q)
            sid, conf = None, 0.0
            if q["accepted"]:
                r = recognizer.process(face["face_id"], q["aligned_face"])
                V.validate_sg3(r)
                sid, conf = r["student_id"], r["confidence"]
            else:
                n_rejected += 1
                for reason in q["quality_details"]["sg2_reject_reasons"] or ["unknown"]:
                    reject_counts[reason] = reject_counts.get(reason, 0) + 1
            c = time.perf_counter()
            t_q += b - a
            t_r += c - b
            detections.append({"face_id": face["face_id"], "box": face["box"],
                               "student_id": sid, "confidence": conf})

        t2 = time.perf_counter()
        tracks = tracker.process(frame_id, ts, detections)
        t3 = time.perf_counter()
        V.validate_sg4(tracks)
        decider.process(tracks)
        t4 = time.perf_counter()

        timing["SG-1 detect"] += t1 - t0
        timing["SG-2 quality"] += t_q
        timing["SG-3 recognize"] += t_r
        timing["SG-4 track"] += t3 - t2
        timing["SG-5 decide"] += t4 - t3

    total = time.perf_counter() - t_start
    records = decider.finalize()
    V.validate_sg5(records, enrolled)

    print("\n=== ATTENDANCE ===")
    for r in records:
        print(f"  {r['student_id']}: {r['status']:8s} (confident frames={r['confident_frames']}, "
              f"seen {r['first_seen']} -> {r['last_seen']} s, tracks={r['evidence_track_ids']})")
    print(f"  Unknown/unenrolled tracks seen: {len(decider.unknown_tracks)}")

    print("\n=== TIMING (average ms per frame) ===")
    for k, v in timing.items():
        print(f"  {k:15s} {1000 * v / max(1, n_frames):7.2f} ms")
    print(f"  Overall: {n_frames} frames in {total:.2f}s = {n_frames / max(total, 1e-9):.1f} FPS "
          f"(this PC; must be re-measured on the Jetson)")
    print(f"  Faces detected: {n_faces}, rejected by SG-2: {n_rejected} "
          f"({100 * n_rejected / max(1, n_faces):.0f}%), accepted: {n_faces - n_rejected}")
    if reject_counts:
        print("  SG-2 reject reasons: " +
              ", ".join(f"{k}={v}" for k, v in sorted(reject_counts.items(), key=lambda kv: -kv[1])))

    if use_mock:
        expected = json.load(open(os.path.join(MOCK, "expected_attendance.json")))
        correct = sum(expected[r["student_id"]] == r["status"] for r in records)
        print(f"\n=== CHECK vs expected_attendance.json: {correct}/{len(records)} correct ===")

    out_dir = os.path.join(ROOT, "integration", "output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "attendance.json"), "w") as fh:
        json.dump(records, fh, indent=1)
    print(f"Saved integration/output/attendance.json")


if __name__ == "__main__":
    main()
