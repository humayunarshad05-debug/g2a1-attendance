"""
extract_frames.py  -  turn a long classroom recording into a small, labellable test set.

Why not just grab the first N frames? A lecture is 70 minutes long and almost
nothing changes from one frame to the next. Neighbouring frames are nearly
duplicates, so labelling 30 of them would give us 30x the work for ~1 frame of
new information. We therefore sample frames SPREAD OVER THE WHOLE session, so
the test set covers people arriving, settling, leaving, and the light changing.

Frames are written at the camera's native resolution (never upscaled): the whole
point of the back-row problem is that faces are small, and downscaling here
would destroy the evidence before SG-1 ever sees it. Resolution experiments
happen inside the detector (--resize), not in the dataset.

Run (from the repo root):
    python datasets/tools/extract_frames.py \
        --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
        --out datasets/raw/cr29_2026-10-06 --count 12

Writes:
    <out>/frames/frame_0000.png ...   the images to label
    <out>/frames_manifest.json        where each frame came from (video frame index +
                                      timestamp), so any result can be traced back
"""
import argparse
import json
import os

import cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True, help="session folder, e.g. datasets/raw/cr29_2026-10-06")
    ap.add_argument("--count", type=int, default=12, help="how many frames to label")
    ap.add_argument("--skip_start", type=float, default=0.05,
                    help="ignore this fraction at the start (camera/people settling)")
    ap.add_argument("--skip_end", type=float, default=0.05, help="ignore this fraction at the end")
    ap.add_argument("--max_side", type=int, default=0,
                    help="0 = keep native resolution (recommended). Only set this if disk is tight.")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Could not open {args.video}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"{args.video}\n  {w}x{h}, {fps:.2f} fps, {total} frames ({total / fps / 60:.1f} min)")

    lo, hi = int(total * args.skip_start), int(total * (1 - args.skip_end))
    step = max(1, (hi - lo) // max(1, args.count))
    picks = [lo + i * step for i in range(args.count)]

    frames_dir = os.path.join(args.out, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    manifest = {"source_video": os.path.basename(args.video), "video_fps": round(fps, 3),
                "video_size": [w, h], "video_frames": total, "frames": []}

    for i, src_idx in enumerate(picks):
        cap.set(cv2.CAP_PROP_POS_FRAMES, src_idx)
        ok, frame = cap.read()
        if not ok:
            print(f"  WARNING: could not read video frame {src_idx}, skipped")
            continue
        if args.max_side and max(frame.shape[:2]) > args.max_side:
            s = args.max_side / max(frame.shape[:2])
            frame = cv2.resize(frame, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        name = f"frame_{i:04d}.png"
        cv2.imwrite(os.path.join(frames_dir, name), frame)
        t = src_idx / fps
        manifest["frames"].append({"frame_id": i, "file": name, "source_frame": src_idx,
                                   "source_time_s": round(t, 2),
                                   "source_time": f"{int(t // 60):02d}:{t % 60:04.1f}",
                                   "size": [frame.shape[1], frame.shape[0]]})
        print(f"  frame_id {i:3d}  <- video frame {src_idx:7d}  t={t / 60:5.2f} min  {name}")
    cap.release()

    with open(os.path.join(args.out, "frames_manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
    print(f"\n{len(manifest['frames'])} frames -> {frames_dir}")
    print("Next: label them.  python datasets/tools/preannotate.py --session " + args.out)


if __name__ == "__main__":
    main()
