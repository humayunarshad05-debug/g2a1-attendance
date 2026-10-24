"""
eval_sg4.py  -  SG-4 tracking measured on our own lecture recording.

The ground-truth problem, and how we get around it
--------------------------------------------------
Proper tracking metrics (ID switches, IDF1, MOTA) need a human to label which box is
which person in every frame. Nobody has done that for our recording, and doing it by
hand for 30 people is days of work.

But a lecture has a property a street scene does not: **people sit still**. Over a
30-second window a student's face stays within a face-width of where it was. So we
build the reference by clustering detections by POSITION: one cluster = one seat =
one person. Everything is then measurable:

    ID switches     how often the track_id covering a seat changes
    fragmentation   how many different track_ids a single seat collected
    ghost tracks    tracks that never settle on any seat
    coverage        share of detections that ended up in a track at all

This is a PROXY, and its assumptions are stated where the numbers are reported:
it breaks if someone changes seat (that becomes two "people") or if two students sit
closer together than half a face width (they merge into one). For a seated lecture
over a short window both are rare, and every tracker is scored against exactly the
same reference, so the COMPARISON between trackers is sound even where the absolute
numbers are approximate. Hand-labelled tracks are still required before Lab 13.

Run (from the repo root):
    python module_sg4/eval_sg4.py --video "Class Dataset/CR # 29 ... .mp4" \
        --start 1200 --frames 60 --stride 5
"""
import argparse
import json
import os
import sys
import time
from collections import defaultdict

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
from detector import FaceDetector      # noqa: E402
from tracker import IoUTracker, SortTracker, iou  # noqa: E402

CONFIGS = [
    ("IoU greedy (Week 4 baseline)", lambda: IoUTracker(iou_threshold=0.3, max_missed=5)),
    ("IoU greedy, iou=0.1", lambda: IoUTracker(iou_threshold=0.1, max_missed=5)),
    ("IoU greedy, max_missed=15", lambda: IoUTracker(iou_threshold=0.3, max_missed=15)),
    ("SORT (Kalman + Hungarian)", lambda: SortTracker(iou_threshold=0.3, max_missed=5)),
    ("SORT, max_missed=15", lambda: SortTracker(iou_threshold=0.3, max_missed=15)),
    ("SORT + ByteTrack 2-stage", lambda: SortTracker(iou_threshold=0.3, max_missed=15, byte_two_stage=True)),
]


def centre(box):
    return np.array([box[0] + box[2] / 2.0, box[1] + box[3] / 2.0])


def seat_clusters(frames, tol_ratio=0.6):
    """One cluster per seat. frames = [[det, ...], ...]; returns cluster id per detection."""
    widths = [d["box"][2] for f in frames for d in f]
    tol = tol_ratio * float(np.median(widths)) if widths else 30.0
    centres, counts, labels = [], [], []
    for dets in frames:
        row = []
        for d in dets:
            c = centre(d["box"])
            best, best_dist = None, tol
            for i, cc in enumerate(centres):
                dist = float(np.linalg.norm(c - cc))
                if dist < best_dist:
                    best, best_dist = i, dist
            if best is None:
                centres.append(c)
                counts.append(1)
                best = len(centres) - 1
            else:                                   # running mean keeps the seat centred
                counts[best] += 1
                centres[best] = centres[best] + (c - centres[best]) / counts[best]
            row.append(best)
        labels.append(row)
    return labels, centres, counts, tol


def evaluate(make_tracker, frames, labels, n_seats):
    tracker = make_tracker()
    seat_to_tracks = defaultdict(list)      # seat -> [track_id per frame it appeared]
    track_to_seats = defaultdict(set)
    assigned = total = 0
    t0 = time.perf_counter()
    for fi, dets in enumerate(frames):
        tracker.process(fi, fi / 25.0, dets)
        # Ask the tracker directly which detection it put in which track. Matching the
        # OUTPUT boxes back to detections would quietly punish SORT, whose output box is
        # the Kalman estimate rather than the raw detection.
        assignment = getattr(tracker, "last_assignment", {})
        for di, d in enumerate(dets):
            total += 1
            tid = assignment.get(di)
            if tid is None:
                continue
            assigned += 1
            seat = labels[fi][di]
            seat_to_tracks[seat].append(tid)
            track_to_seats[tid].add(seat)
    ms = (time.perf_counter() - t0) * 1000 / max(1, len(frames))

    switches = sum(sum(1 for a, b in zip(v, v[1:]) if a != b) for v in seat_to_tracks.values())
    frag = [len(set(v)) for v in seat_to_tracks.values()]
    ghosts = sum(1 for t, seats in track_to_seats.items() if len(seats) > 1)
    return {
        "id_switches": switches,
        "tracks_per_seat_mean": round(float(np.mean(frag)), 2) if frag else None,
        "seats_with_one_track_%": round(100.0 * sum(f == 1 for f in frag) / len(frag), 1) if frag else None,
        "tracks_spanning_seats": ghosts,
        "tracks_created": tracker.next_id - 1,
        "seats_covered": len(seat_to_tracks),
        "detections_assigned_%": round(100.0 * assigned / max(1, total), 1),
        "ms_per_frame": round(ms, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--start", type=float, default=1200.0, help="seconds into the recording")
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--stride", type=int, default=5, help="video frames between samples")
    ap.add_argument("--score", type=float, default=0.5)
    ap.add_argument("--out", default=os.path.join(ROOT, "evaluation", "sg4_cr29_lab6.md"))
    a = ap.parse_args()

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"could not open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    det = FaceDetector("yunet", score_threshold=a.score)

    frames, start = [], int(a.start * fps)
    print(f"detecting on {a.frames} frames from {a.start / 60:.1f} min, every {a.stride} video frames "
          f"({a.frames * a.stride / fps:.1f} s of lecture)")
    for i in range(a.frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, start + i * a.stride)
        ok, img = cap.read()
        if not ok:
            break
        faces = det.process(img, i, i / fps)["faces"]
        frames.append([{"face_id": f["face_id"], "box": f["box"],
                        "student_id": None, "confidence": f["confidence"]} for f in faces])
    cap.release()
    n_det = sum(len(f) for f in frames)
    print(f"  {len(frames)} frames, {n_det} detections ({n_det / max(1, len(frames)):.1f} per frame)")

    labels, centres, counts, tol = seat_clusters(frames)
    stable = sum(1 for c in counts if c >= 0.5 * len(frames))
    print(f"  reference: {len(centres)} seat clusters (tolerance {tol:.0f} px), "
          f"{stable} occupied in at least half the frames")

    rows = []
    for name, make in CONFIGS:
        r = evaluate(make, frames, labels, len(centres))
        rows.append((name, r))
        print(f"  {name:32s} switches={r['id_switches']:3d}  tracks/seat={r['tracks_per_seat_mean']:<5} "
              f"created={r['tracks_created']:3d}  {r['ms_per_frame']:6.2f} ms")

    cols = ["id_switches", "tracks_per_seat_mean", "seats_with_one_track_%", "tracks_spanning_seats",
            "tracks_created", "seats_covered", "detections_assigned_%", "ms_per_frame"]
    with open(a.out, "w") as fh:
        fh.write("# SG-4 tracking comparison - dataset `cr29`\n\n")
        fh.write(f"Generated by `module_sg4/eval_sg4.py` on {time.strftime('%Y-%m-%d %H:%M')}.\n\n")
        fh.write(f"{len(frames)} frames sampled every {a.stride} video frames from "
                 f"{a.start / 60:.1f} min ({a.frames * a.stride / fps:.1f} s of lecture), "
                 f"{n_det} detections from SG-1 (YuNet @{a.score}, native resolution).\n\n")
        fh.write(f"Reference: **{len(centres)} seat clusters**, {stable} of them occupied in at least "
                 f"half the frames, built by clustering detection centres within {tol:.0f} px. "
                 "This is a proxy for hand-labelled tracks - see the header of `eval_sg4.py` for "
                 "what it assumes and when it breaks.\n\n")
        fh.write("| Tracker | " + " | ".join(c.replace("_", " ") for c in cols) + " |\n")
        fh.write("|---" * (len(cols) + 1) + "|\n")
        for name, r in rows:
            fh.write(f"| {name} | " + " | ".join(str(r[c]) for c in cols) + " |\n")
        fh.write(f"\nLower is better for ID switches, tracks per seat and tracks created "
                 f"(ideal = {len(centres)}, one per seat). Higher is better for the percentages.\n")
    print(f"\ntable -> {os.path.relpath(a.out, ROOT)}")

    log = os.path.join(ROOT, "evaluation", "sg4_results.json")
    runs = json.load(open(log)) if os.path.exists(log) else []
    for name, r in rows:
        runs.append({"dataset": "cr29", "config": name, "frames": len(frames), "detections": n_det,
                     "seats": len(centres), "time": time.strftime("%Y-%m-%d %H:%M"), **r})
    with open(log, "w") as fh:
        json.dump(runs, fh, indent=1)
    print(f"{len(rows)} runs logged -> evaluation/sg4_results.json")


if __name__ == "__main__":
    main()
