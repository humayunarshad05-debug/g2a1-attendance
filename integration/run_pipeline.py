"""
run_pipeline.py  -  the WHOLE system, end to end (owned by SG-6).

    Camera/Video -> SG-1 detect -> SG-2 quality/align -> SG-3 recognize
                 -> SG-4 track -> SG-5 attendance decision -> attendance.json

USAGE (from the repo root):
    python integration/run_pipeline.py                      # mock data (default)
    python integration/run_pipeline.py --video myclass.mp4  # real video, Haar detector
    python integration/run_pipeline.py --camera 0           # live camera (Jetson / laptop)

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
from quality_align import FaceQualityAligner  # noqa: E402
from recognizer import FaceRecognizer        # noqa: E402
from tracker import IoUTracker               # noqa: E402
from attendance import AttendanceDecider     # noqa: E402
import validate as V                         # noqa: E402

MOCK = os.path.join(ROOT, "interfaces", "mock")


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
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok or (args.max_frames and i >= args.max_frames):
            break
        yield i, round(i / fps, 3), frame
        i += 1
    cap.release()


def enroll_students(aligner, recognizer):
    """Enrollment: run each registered photo through SG-2, then store it in SG-3's gallery."""
    info = json.load(open(os.path.join(MOCK, "enrollment", "enrollment.json")))
    for e in info:
        img = cv2.imread(os.path.join(MOCK, e["image"]))
        res = aligner.process(img, {"face_id": 0, "box": e["box"], "landmarks": e["landmarks"]})
        if res["accepted"]:
            recognizer.enroll(e["student_id"], res["aligned_face"])
        else:
            print(f"  WARNING: enrollment photo for {e['student_id']} rejected ({res['reject_reason']})")
    return [e["student_id"] for e in info]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=None)
    ap.add_argument("--camera", type=int, default=None)
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--check_interfaces", action="store_true", default=True)
    args = ap.parse_args()
    use_mock = args.video is None and args.camera is None

    detector = FaceDetector("mock", os.path.join(MOCK, "sg1_output.json")) if use_mock else FaceDetector("haar")
    aligner = FaceQualityAligner()
    recognizer = FaceRecognizer()
    tracker = IoUTracker()
    enrolled = enroll_students(aligner, recognizer)
    decider = AttendanceDecider(enrolled)

    timing = {k: 0.0 for k in ["SG-1 detect", "SG-2 quality", "SG-3 recognize", "SG-4 track", "SG-5 decide"]}
    n_frames, n_faces, n_rejected = 0, 0, 0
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
            q = aligner.process(frame, face)
            b = time.perf_counter()
            V.validate_sg2(q)
            sid, conf = None, 0.0
            if q["accepted"]:
                r = recognizer.process(face["face_id"], q["aligned_face"])
                V.validate_sg3(r)
                sid, conf = r["student_id"], r["confidence"]
            else:
                n_rejected += 1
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
    print(f"  Faces detected: {n_faces}, rejected by SG-2: {n_rejected}")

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
