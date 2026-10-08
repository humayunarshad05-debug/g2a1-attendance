"""
eval_sg1.py  -  SG-1 quantitative evaluation (Labs 4-6).

Measures, against labelled ground truth:
  precision, recall, F1  @ IoU >= 0.5   (at the detector's operating threshold)
  AP@0.5                 (area under precision-recall curve; threshold-independent)
  recall by face size    (small < 40 px, medium 40-80, large > 80) -> classroom back rows
  false positives / frame, landmark availability, mean ms per frame (this machine)

Ground truth format (same as interfaces/mock/ground_truth.json):
  [{"frame_id": 0, "people": [{"pid": "S001", "box": [x, y, w, h]}, ...]}, ...]
Frames: a folder of images sorted by name, frame i = i-th file.

Run (from repo root):
  python module_sg1/eval_sg1.py --mode haar
  python module_sg1/eval_sg1.py --mode yunet
  python module_sg1/eval_sg1.py --mode yunet --frames datasets/raw/room1/frames --gt datasets/raw/room1/gt.json --tag room1
Results are appended to evaluation/sg1_results.json so every run is logged and comparable.
"""
import argparse
import glob
import json
import os
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from detector import FaceDetector  # noqa: E402

MOCK = os.path.join(ROOT, "interfaces", "mock")
SIZE_BINS = [("small(<40)", 0, 40), ("medium(40-80)", 40, 80), ("large(>80)", 80, 10 ** 9)]


def iou(a, b):
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def match_frame(dets, gts, thr):
    """Greedy matching, most confident detection first (standard VOC/COCO style).
    Returns list of (confidence, is_true_positive) and the set of matched GT indices."""
    used, results = set(), []
    for d in sorted(dets, key=lambda d: -d["confidence"]):
        best, best_j = thr, None
        for j, g in enumerate(gts):
            if j in used:
                continue
            s = iou(d["box"], g["box"])
            if s >= best:
                best, best_j = s, j
        if best_j is not None:
            used.add(best_j)
        results.append((d["confidence"], best_j is not None))
    return results, used


def average_precision(scored, n_gt):
    """VOC all-point interpolated AP from (confidence, is_tp) pairs."""
    if n_gt == 0 or not scored:
        return 0.0
    scored = sorted(scored, key=lambda s: -s[0])
    tp = np.cumsum([s[1] for s in scored])
    fp = np.cumsum([not s[1] for s in scored])
    rec = tp / n_gt
    prec = tp / np.maximum(tp + fp, 1e-9)
    mrec = np.concatenate([[0], rec, [1]])
    mpre = np.concatenate([[0], prec, [0]])
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    idx = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))


def evaluate(det, frame_paths, gt, iou_thr=0.5, warmup=2):
    gt_by_frame = {g["frame_id"]: g["people"] for g in gt}
    scored, n_gt, n_tp, n_det, n_lm = [], 0, 0, 0, 0
    bins = {name: [0, 0] for name, _, _ in SIZE_BINS}       # [hit, total]
    times = []
    for i, p in enumerate(frame_paths):
        img = cv2.imread(p)
        t0 = time.perf_counter()
        out = det.process(img, i, 0.0)
        dt = time.perf_counter() - t0
        if i >= warmup:
            times.append(dt)
        gts = gt_by_frame.get(i, [])
        res, used = match_frame(out["faces"], gts, iou_thr)
        scored += res
        n_gt += len(gts)
        n_det += len(out["faces"])
        n_tp += sum(r[1] for r in res)
        n_lm += sum(f.get("landmarks") is not None for f in out["faces"])
        for j, g in enumerate(gts):
            for name, lo, hi in SIZE_BINS:
                if lo <= g["box"][2] < hi:
                    bins[name][1] += 1
                    bins[name][0] += j in used
    prec = n_tp / n_det if n_det else 0.0
    rec = n_tp / n_gt if n_gt else 0.0
    return {
        "frames": len(frame_paths), "gt_faces": n_gt, "detections": n_det, "true_positives": n_tp,
        "precision": round(prec, 3), "recall": round(rec, 3),
        "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0,
        "ap50": round(average_precision(scored, n_gt), 3),
        "fp_per_frame": round((n_det - n_tp) / max(1, len(frame_paths)), 3),
        "recall_by_size": {k: (round(h / t, 3) if t else None) for k, (h, t) in bins.items()},
        "gt_count_by_size": {k: t for k, (_, t) in bins.items()},
        "landmark_rate": round(n_lm / n_det, 3) if n_det else None,
        "ms_per_frame": round(1000 * float(np.mean(times)), 2) if times else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="haar", choices=["mock", "haar", "yunet"])
    ap.add_argument("--frames", default=os.path.join(MOCK, "frames"))
    ap.add_argument("--gt", default=os.path.join(MOCK, "ground_truth.json"))
    ap.add_argument("--model", default=None, help="YuNet .onnx path")
    ap.add_argument("--score", type=float, default=0.6, help="YuNet score threshold")
    ap.add_argument("--min_face", type=int, default=20)
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--tag", default="mock", help="dataset name for the results log")
    ap.add_argument("--no_log", action="store_true")
    a = ap.parse_args()

    kw = dict(min_face=a.min_face)
    if a.mode == "mock":
        kw["mock_file"] = os.path.join(MOCK, "sg1_output.json")
    if a.mode == "yunet":
        kw["score_threshold"] = a.score
        if a.model:
            kw["model_path"] = a.model
    det = FaceDetector(a.mode, **kw)

    paths = sorted(glob.glob(os.path.join(a.frames, "*.png")) + glob.glob(os.path.join(a.frames, "*.jpg")))
    if not paths:
        raise SystemExit(f"No frames in {a.frames} (mock data: python interfaces/make_mock_data.py)")
    with open(a.gt) as fh:
        gt = json.load(fh)

    r = evaluate(det, paths, gt, a.iou)
    r = {"dataset": a.tag, "mode": a.mode, "params": {"min_face": a.min_face, "score": a.score if a.mode == "yunet" else None,
         "iou": a.iou}, "time": time.strftime("%Y-%m-%d %H:%M"), **r}

    print(f"\nSG-1 evaluation  mode={a.mode}  dataset={a.tag}  ({r['frames']} frames, {r['gt_faces']} GT faces)")
    for k in ["precision", "recall", "f1", "ap50", "fp_per_frame", "landmark_rate", "ms_per_frame"]:
        print(f"  {k:14s} {r[k]}")
    for k, v in r["recall_by_size"].items():
        print(f"  recall {k:14s} {v}   (n={r['gt_count_by_size'][k]})")

    if not a.no_log:
        log = os.path.join(ROOT, "evaluation", "sg1_results.json")
        runs = json.load(open(log)) if os.path.exists(log) else []
        runs.append(r)
        with open(log, "w") as fh:
            json.dump(runs, fh, indent=1)
        print(f"  logged -> {os.path.relpath(log, ROOT)}")


if __name__ == "__main__":
    main()
