"""
threshold_sweep.py - score every face ONCE, then report what each threshold
would have decided.

    python integration/threshold_sweep.py --video "CR # 28 ....mp4" \
        --gallery module_sg3/week5_sface/galleries/group1.json

One pass over the video runs SG-1 detect -> SG-2 quality/align -> SG-3 embed,
and records, for every accepted face, the best-matching student and the
runner-up.  Thresholds are then just filters over that table, so comparing
0.40 / 0.45 / ... / 0.70 costs nothing extra - instead of one 20-minute run
per threshold.

It also reports the MARGIN rule (best must beat the runner-up by some amount),
which is the fix for two students whose gallery entries sit close together.

Writes scores.json (every observation) next to the summary it prints.
"""
import argparse
import json
import os
import sys
import time
from collections import defaultdict

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "integration"))
for sub in ["module_sg1", "module_sg2", "module_sg3", "interfaces"]:
    sys.path.insert(0, os.path.join(ROOT, sub))
sys.path.insert(0, os.path.join(ROOT, "module_sg3", "week5_sface"))

from detector import FaceDetector                       # noqa: E402
from sg2_quality_align import FaceQualityAligner        # noqa: E402
from run_pipeline import as_sg2_detection, sg2_to_v1    # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--gallery", required=True)
    ap.add_argument("--sg3_config", default=os.path.join(
        ROOT, "module_sg3", "week5_sface", "configs", "sface_strict.json"))
    ap.add_argument("--every", type=int, default=25)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--score", type=float, default=0.5, help="SG-1 detection confidence")
    ap.add_argument("--thresholds", default="0.40,0.45,0.50,0.55,0.60,0.65,0.70")
    ap.add_argument("--margins", default="0.00,0.05,0.10")
    ap.add_argument("--out", default=os.path.join(ROOT, "integration", "output", "scores.json"))
    args = ap.parse_args()

    from sg3.core import read_json
    from sg3.backends import Embedder
    cfg = read_json(args.sg3_config)
    cfg["model_path"] = os.path.join(ROOT, "module_sg3", "week5_sface", "models",
                                     os.path.basename(cfg["model_path"]))
    embedder = Embedder(cfg)
    gal = json.load(open(args.gallery))
    names = [i["student_id"] for i in gal["identities"]]
    G = np.array([i["embedding"] for i in gal["identities"]], dtype=np.float64)
    G /= np.linalg.norm(G, axis=1, keepdims=True)

    detector = FaceDetector("yunet", score_threshold=args.score)
    aligner = FaceQualityAligner(None)

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit("Could not open " + args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    start = int(args.start * fps)

    obs = []                       # one row per face that reached SG-3
    n_frames = n_faces = 0
    t0 = time.perf_counter()
    i = 0
    while True:
        if args.max_frames and i >= args.max_frames:
            break
        src = start + i * max(1, args.every)
        if total and src >= total:
            break
        cap.set(cv2.CAP_PROP_POS_FRAMES, src)
        ok, frame = cap.read()
        if not ok:
            break
        ts = round(src / fps, 2)
        n_frames += 1
        for face in detector.process(frame, src, ts)["faces"]:
            n_faces += 1
            q = sg2_to_v1(aligner.process(frame, as_sg2_detection(face), frame_id=src))
            if not q["accepted"]:
                continue
            v = np.asarray(embedder.embed(q["aligned_face"]), dtype=np.float64)
            v /= np.linalg.norm(v)
            sims = G @ v
            order = np.argsort(-sims)
            obs.append({"frame": src, "timestamp": ts,
                        "best": names[order[0]], "best_score": float(sims[order[0]]),
                        "runner_up": names[order[1]] if len(order) > 1 else None,
                        "runner_up_score": float(sims[order[1]]) if len(order) > 1 else -1.0,
                        "box": [int(x) for x in face["box"]]})
        i += 1
        if n_frames % 200 == 0:
            print(f"  {n_frames} frames ({ts/60:.1f} min), {len(obs)} scored faces, "
                  f"{time.perf_counter()-t0:.0f}s", flush=True)
    cap.release()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    meta = {"video": os.path.basename(args.video), "gallery": os.path.basename(args.gallery),
            "identities": len(names), "every": args.every,
            "frames": n_frames, "faces_detected": n_faces, "faces_scored": len(obs),
            "seconds": round(time.perf_counter() - t0, 1)}
    json.dump({"meta": meta, "observations": obs}, open(args.out, "w"))

    # ------------------------------------------------------------------ report
    thr = [float(t) for t in args.thresholds.split(",")]
    mar = [float(m) for m in args.margins.split(",")]
    print(f"\n{meta['frames']} frames, {meta['faces_detected']} faces detected, "
          f"{meta['faces_scored']} reached recognition "
          f"({100*meta['faces_scored']/max(1,meta['faces_detected']):.0f}%)\n")
    print(f"{'threshold':>9} {'margin':>7} {'named':>7} {'people':>7}   who")
    for m in mar:
        for t in thr:
            hits = [o for o in obs
                    if o["best_score"] >= t and o["best_score"] - o["runner_up_score"] >= m]
            per = defaultdict(int)
            for o in hits:
                per[o["best"]] += 1
            top = ", ".join(f"{k} ({v})" for k, v in
                            sorted(per.items(), key=lambda kv: -kv[1])[:4])
            print(f"{t:>9.2f} {m:>7.2f} {len(hits):>7} {len(per):>7}   {top}"
                  + (" ..." if len(per) > 4 else ""))
        print()
    if obs:
        b = np.array([o["best_score"] for o in obs])
        d = np.array([o["best_score"] - o["runner_up_score"] for o in obs])
        print(f"best-match score : mean {b.mean():.3f}  median {np.median(b):.3f}  max {b.max():.3f}")
        print(f"margin over 2nd  : mean {d.mean():.3f}  median {np.median(d):.3f}  max {d.max():.3f}")
    print(f"\nsaved {args.out}  ({len(obs)} observations) - re-filter it any time, no re-run needed")


if __name__ == "__main__":
    main()
