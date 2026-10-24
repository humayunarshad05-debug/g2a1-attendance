"""
preannotate.py  -  propose candidate face boxes so a human only has to CORRECT, not draw.

Hand-drawing ~30 boxes per frame is slow and inconsistent. Instead we run an
ENSEMBLE of detectors at deliberately LOW thresholds (high recall, lots of false
positives) and let the annotator delete the wrong ones and add the missed ones.

    python datasets/tools/preannotate.py --session datasets/raw/cr29_2026-10-06

Writes <session>/candidates.json:
    [{"frame_id": 0, "file": "frame_0000.png",
      "people": [{"pid": "c0", "box": [x,y,w,h], "sources": ["scrfd", "scrfd_tiled"],
                  "confidence": 0.81}, ...]}, ...]

HONESTY WARNING - read this before quoting any number produced downstream.
Ground truth seeded by detectors is biased TOWARDS those detectors: a face that
no configuration proposed can only enter the ground truth if the human annotator
notices it themselves. That inflates recall for every detector in the ensemble,
and most of all for the strongest one. Two rules keep this under control:
  1. The annotator MUST sweep the frame for unboxed faces, not just vet the
     proposals. The review sheets from review_sheet.py exist for exactly this.
  2. The bias must be stated wherever the resulting numbers are reported.
A fully independent ground truth means drawing every box by hand (CVAT/LabelImg)
- slower, and the right thing to do before any final/published claim.
"""
import argparse
import json
import os
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
from detector import FaceDetector, nms  # noqa: E402

# Deliberately generous: we want every plausible face proposed, false positives included.
ENSEMBLE = [
    ("scrfd", dict(mode="scrfd", score_threshold=0.3)),
    ("scrfd_tiled", dict(mode="scrfd", score_threshold=0.3, tiles="2x2")),
    ("yunet", dict(mode="yunet", score_threshold=0.5)),
    ("yunet_tiled", dict(mode="yunet", score_threshold=0.5, tiles="2x2")),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--merge_iou", type=float, default=0.45,
                    help="two proposals overlapping more than this are the same face")
    args = ap.parse_args()

    frames_dir = os.path.join(args.session, "frames")
    files = sorted(f for f in os.listdir(frames_dir) if f.lower().endswith((".png", ".jpg")))
    if not files:
        raise SystemExit(f"no frames in {frames_dir}")

    detectors = []
    for name, kw in ENSEMBLE:
        try:
            detectors.append((name, FaceDetector(**kw)))
        except Exception as e:
            print(f"  skipping {name}: {e}")
    print(f"ensemble: {[n for n, _ in detectors]}")

    out = []
    for i, fn in enumerate(files):
        img = cv2.imread(os.path.join(frames_dir, fn))
        proposals = []
        for name, det in detectors:
            for f in det.process(img, i, 0.0)["faces"]:
                f["source"] = name
                proposals.append(f)
        merged = nms(proposals, iou_thr=args.merge_iou)
        # record which detectors agreed on each kept box - agreement is a useful
        # hint for the annotator (1 source = look twice, 4 sources = almost surely a face)
        people = []
        for k, m in enumerate(sorted(merged, key=lambda d: (d["box"][1], d["box"][0]))):
            srcs = sorted({p["source"] for p in proposals
                           if _iou(p["box"], m["box"]) >= args.merge_iou})
            people.append({"pid": f"c{k}", "box": m["box"], "sources": srcs,
                           "confidence": m["confidence"], "landmarks": m["landmarks"]})
        out.append({"frame_id": i, "file": fn, "people": people})
        print(f"  {fn}: {len(proposals)} proposals -> {len(people)} candidates")

    path = os.path.join(args.session, "candidates.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"\n-> {path}\nNext: python datasets/tools/review_sheet.py --session {args.session}")


def _iou(a, b):
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


if __name__ == "__main__":
    main()
