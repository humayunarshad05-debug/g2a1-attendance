"""
compare_sg1.py  -  run a whole experiment suite in one command and write the table.

Lab 6 asks for a quantitative comparison of the candidate detectors on the SAME
data with the SAME metrics; Lab 7 asks whether a deliberate change makes the
module more robust. Doing that by hand means ~20 eval_sg1.py runs and copying
numbers into a document, which is slow and easy to get wrong. This runs the whole
grid and writes the Markdown table.

    python module_sg1/compare_sg1.py --suite lab6 \
        --frames datasets/raw/cr29_2026-10-06/frames \
        --gt     datasets/raw/cr29_2026-10-06/gt.json --tag cr29

Suites:
  lab6   Haar vs YuNet vs SCRFD, score thresholds, and input resolution
  lab7   the small-face fix: tiled inference vs plain full-frame
  jetson the shortlist worth profiling on the Jetson (SG-6, Lab 9-10)

Every run is also appended to evaluation/sg1_results.json by the same code path
eval_sg1.py uses, so single runs and suite runs stay comparable.
"""
import argparse
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from detector import FaceDetector      # noqa: E402
from eval_sg1 import evaluate          # noqa: E402

# name, detector kwargs
SUITES = {
    "lab6": [
        ("Haar (Week 4 baseline)", dict(mode="haar")),
        ("YuNet @0.3", dict(mode="yunet", score_threshold=0.3)),
        ("YuNet @0.5", dict(mode="yunet", score_threshold=0.5)),
        ("YuNet @0.6", dict(mode="yunet", score_threshold=0.6)),
        ("YuNet @0.8", dict(mode="yunet", score_threshold=0.8)),
        ("SCRFD @0.3", dict(mode="scrfd", score_threshold=0.3)),
        ("SCRFD @0.5", dict(mode="scrfd", score_threshold=0.5)),
        ("SCRFD @0.6", dict(mode="scrfd", score_threshold=0.6)),
        ("SCRFD @0.8", dict(mode="scrfd", score_threshold=0.8)),
        ("YuNet @0.5, 960px", dict(mode="yunet", score_threshold=0.5, resize=960)),
        ("YuNet @0.5, 1280px", dict(mode="yunet", score_threshold=0.5, resize=1280)),
        ("YuNet @0.5, 1920px", dict(mode="yunet", score_threshold=0.5, resize=1920)),
        ("SCRFD @0.5, 960px", dict(mode="scrfd", score_threshold=0.5, resize=960)),
        ("SCRFD @0.5, 1280px", dict(mode="scrfd", score_threshold=0.5, resize=1280)),
        ("SCRFD @0.5, 1920px", dict(mode="scrfd", score_threshold=0.5, resize=1920)),
    ],
    "lab7": [
        ("YuNet @0.5 full frame", dict(mode="yunet", score_threshold=0.5)),
        ("YuNet @0.5 tiled 2x2", dict(mode="yunet", score_threshold=0.5, tiles="2x2")),
        ("YuNet @0.5 tiled 3x3", dict(mode="yunet", score_threshold=0.5, tiles="3x3")),
        ("SCRFD @0.5 full frame", dict(mode="scrfd", score_threshold=0.5)),
        ("SCRFD @0.5 tiled 2x2", dict(mode="scrfd", score_threshold=0.5, tiles="2x2")),
        ("SCRFD @0.5 tiled 3x3", dict(mode="scrfd", score_threshold=0.5, tiles="3x3")),
        ("SCRFD @0.3 tiled 2x2", dict(mode="scrfd", score_threshold=0.3, tiles="2x2")),
        ("SCRFD @0.5 tiled 2x2, 1280px", dict(mode="scrfd", score_threshold=0.5, tiles="2x2", resize=1280)),
    ],
    "jetson": [
        ("YuNet @0.5, 1280px", dict(mode="yunet", score_threshold=0.5, resize=1280)),
        ("SCRFD @0.5, 1280px", dict(mode="scrfd", score_threshold=0.5, resize=1280)),
        ("SCRFD @0.5 full frame", dict(mode="scrfd", score_threshold=0.5)),
        ("SCRFD @0.5 tiled 2x2", dict(mode="scrfd", score_threshold=0.5, tiles="2x2")),
    ],
}

COLS = [("precision", "P"), ("recall", "R"), ("f1", "F1"), ("ap50", "AP@0.5")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="lab6", choices=sorted(SUITES))
    ap.add_argument("--frames", required=True)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--tag", required=True, help="dataset name used in the results log")
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--out", default=None, help="Markdown file (default evaluation/sg1_<tag>_<suite>.md)")
    ap.add_argument("--no_log", action="store_true")
    a = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(a.frames, "*.png")) + glob.glob(os.path.join(a.frames, "*.jpg")))
    gt = json.load(open(a.gt))
    # only score frames that actually have ground truth - an unlabelled frame is not a zero
    labelled = {g["frame_id"] for g in gt}
    pairs = [(i, p) for i, p in enumerate(paths) if i in labelled]
    frame_ids, paths = [i for i, _ in pairs], [p for _, p in pairs]
    n_scored = sum(len([q for q in g["people"] if not q.get("ignore")]) for g in gt)
    n_ignore = sum(len([q for q in g["people"] if q.get("ignore")]) for g in gt)
    print(f"{len(paths)} labelled frames, {n_scored} scored faces, {n_ignore} ignore regions\n")

    warmup = 1 if len(paths) < 6 else 2      # tiny test sets cannot spare 2 frames
    rows, log_rows = [], []
    for name, kw in SUITES[a.suite]:
        try:
            det = FaceDetector(**kw)
        except Exception as e:
            print(f"  SKIP {name}: {e}")
            continue
        r = evaluate(det, paths, gt, a.iou, warmup=warmup, frame_ids=frame_ids)
        rows.append((name, kw, r))
        log_rows.append({"dataset": a.tag, "mode": kw["mode"], "config": name,
                         "params": {k: v for k, v in kw.items() if k != "mode"},
                         "time": time.strftime("%Y-%m-%d %H:%M"), **r})
        print(f"  {name:30s} P={r['precision']:.3f} R={r['recall']:.3f} F1={r['f1']:.3f} "
              f"small={r['recall_by_size']['small(<40)']} {r['ms_per_frame']:.0f} ms")

    out = a.out or os.path.join(ROOT, "evaluation", f"sg1_{a.tag}_{a.suite}.md")
    with open(out, "w") as fh:
        fh.write(f"# SG-1 {a.suite} comparison - dataset `{a.tag}`\n\n")
        fh.write(f"Generated by `module_sg1/compare_sg1.py --suite {a.suite}` on "
                 f"{time.strftime('%Y-%m-%d %H:%M')}.\n\n")
        fh.write(f"{len(paths)} labelled frames, **{n_scored} scored faces**, {n_ignore} ignore regions, "
                 f"matching at IoU >= {a.iou}. Timings are this PC, not the Jetson.\n\n")
        fh.write("| Config | " + " | ".join(c[1] for c in COLS) +
                 " | R small<40 | R med 40-80 | R large>80 | FP/frame | landmarks | ms/frame |\n")
        fh.write("|---" * (len(COLS) + 7) + "|\n")
        for name, kw, r in rows:
            rb = r["recall_by_size"]
            fh.write(f"| {name} | " + " | ".join(f"{r[c[0]]:.3f}" for c in COLS) + " | " +
                     " | ".join(_fmt(rb[k]) for k in ("small(<40)", "medium(40-80)", "large(>80)")) +
                     f" | {r['fp_per_frame']:.2f} | {_fmt(r['landmark_rate'])} | {r['ms_per_frame']:.0f} |\n")
        counts = rows[0][2]["gt_count_by_size"] if rows else {}
        fh.write(f"\nGround-truth faces per size bin: " +
                 ", ".join(f"{k} = {v}" for k, v in counts.items()) + "\n")
    print(f"\ntable -> {os.path.relpath(out, ROOT)}")

    if not a.no_log:
        log = os.path.join(ROOT, "evaluation", "sg1_results.json")
        runs = json.load(open(log)) if os.path.exists(log) else []
        runs.extend(log_rows)
        with open(log, "w") as fh:
            json.dump(runs, fh, indent=1)
        print(f"{len(log_rows)} runs logged -> evaluation/sg1_results.json")


def _fmt(v):
    return "-" if v is None else f"{v:.3f}"


if __name__ == "__main__":
    main()
