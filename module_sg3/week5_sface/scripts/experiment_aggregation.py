"""
experiment_aggregation.py  -  can we recognise the faces that are turned away or blurred?

The complaint this answers: "why are turned and blurry faces not recognised". They ARE
detected - SG-1 finds them and they appear as red boxes - but SG-2 rejects 57% of all
detections for yaw, and the ones that do get through recognise badly. Two ideas, both
testable in the same experiment:

1. **Enrol a wider range of poses.** Enrolment currently uses SG-2 STRICT (max_yaw_dev
   0.30), which keeps only near-frontal crops. If every gallery entry is frontal, a
   profile probe has nothing frontal-shaped to match. Including turned crops in the
   gallery may fix that - or may just add noise.

2. **Stop averaging the gallery.** `build_gallery` averages a student's crops into one
   centroid. Averaging a frontal and a profile embedding gives a vector that resembles
   neither. Keeping each crop as its own exemplar and scoring a probe by its BEST match
   should suit a multi-pose gallery much better.

Four combinations, same held-out open-set protocol as experiment_open_set.py:

    enrol pose    x    gallery aggregation
    strict/wide        mean centroid / max over exemplars

    python3 scripts/experiment_aggregation.py

Reported at the operating point that matters: the share of genuine crops identified
while NO held-out stranger is ever accepted. That is the number attendance lives on,
because time turns any non-zero false-accept rate into a false Present.
"""
import argparse
import json
import os
import random
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SG3 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SG3))
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
sys.path.insert(0, os.path.join(ROOT, "module_sg2"))
sys.path.insert(0, SG3)


def collect(cap, fps, start_s, window_s, n_frames, detector, aligners, embedder):
    """One pass over the window, aligning each face with EVERY aligner given.

    Detection is the expensive part, so the strict and wide variants share it; a face
    appears in the strict list only if the strict gate also accepted it.
    """
    from sg3.core import unit
    stride = max(1, int(window_s * fps / n_frames))
    out = {k: [] for k in aligners}
    for i in range(n_frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(start_s * fps) + i * stride)
        ok, img = cap.read()
        if not ok:
            break
        for f in detector.process(img, i, 0.0)["faces"]:
            x, y, w, h = f["box"]
            centre = np.array([x + w / 2.0, y + h / 2.0])
            for name, al in aligners.items():
                d = dict(f)
                d["bbox"] = d.pop("box")
                crop = al.process(img, d).get("normalized_face")
                if crop is None:
                    continue
                out[name].append((centre, np.array(unit(embedder.embed(crop)), dtype=np.float32),
                                  float(min(w, h))))
    return out


def seats_of(samples, tol_ratio=0.6):
    tol = tol_ratio * float(np.median([s[2] for s in samples])) if samples else 25.0
    centres, counts, labels = [], [], []
    for c, _, _ in samples:
        best, best_d = None, tol
        for i, cc in enumerate(centres):
            dist = float(np.linalg.norm(c - cc))
            if dist < best_d:
                best, best_d = i, dist
        if best is None:
            centres.append(c.copy())
            counts.append(1)
            best = len(centres) - 1
        else:
            counts[best] += 1
            centres[best] = centres[best] + (c - centres[best]) / counts[best]
        labels.append(best)
    return labels, tol


def score(probe, gallery, how):
    """gallery = list per identity of embeddings. Returns a similarity per identity."""
    if how == "mean":
        return np.array([float(np.dot(probe, g["centroid"])) for g in gallery])
    return np.array([float(np.max(g["exemplars"] @ probe)) for g in gallery])


def evaluate(enrol_by_seat, test_by_seat, enrolled, held, how):
    from sg3.core import unit
    gal = []
    for s in enrolled:
        E = np.stack(enrol_by_seat[s])
        gal.append({"centroid": np.array(unit(np.mean(E, axis=0)), dtype=np.float32),
                    "exemplars": E})
    known_right, known_n, known_top = 0, 0, []
    for i, s in enumerate(enrolled):
        for v in test_by_seat[s]:
            sims = score(v, gal, how)
            known_top.append((float(np.max(sims)), int(np.argmax(sims)) == i))
            known_right += int(np.argmax(sims) == i)
            known_n += 1
    stranger = [float(np.max(score(v, gal, how))) for s in held for v in test_by_seat.get(s, [])]
    if not stranger or not known_top:
        return None
    st = np.array(stranger)
    best = None
    for t in np.arange(0.30, 0.95, 0.01):
        far = float((st >= t).mean())
        ident = sum(1 for sc, right in known_top if sc >= t and right) / known_n
        if far == 0.0:
            best = {"threshold": round(float(t), 2), "identified": round(ident, 3)}
            break
    return {"rank1": round(known_right / known_n, 3), "known_crops": known_n,
            "stranger_crops": len(st), "known_mean": round(float(np.mean([s for s, _ in known_top])), 3),
            "stranger_mean": round(float(st.mean()), 3), "zero_far_point": best}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=os.path.join(ROOT, "integration", "myclassdata.mp4"))
    ap.add_argument("--enrol_at", type=float, default=300.0)
    ap.add_argument("--enrol_window", type=float, default=600.0)
    ap.add_argument("--enrol_frames", type=int, default=90)
    ap.add_argument("--test_at", type=float, default=2400.0)
    ap.add_argument("--test_window", type=float, default=600.0)
    ap.add_argument("--test_frames", type=int, default=40)
    ap.add_argument("--min_crops", type=int, default=3)
    ap.add_argument("--holdout", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--config", default=os.path.join(SG3, "configs", "sface_cosine.json"))
    ap.add_argument("--out", default=os.path.join(SG3, "results", "aggregation"))
    a = ap.parse_args()

    from detector import FaceDetector
    from sg2_quality_align import FaceQualityAligner
    from sg3.backends import Embedder

    cfg = json.load(open(a.config))
    cfg["model_path"] = os.path.join(SG3, cfg["model_path"])
    embedder = Embedder(cfg)
    detector = FaceDetector("yunet", score_threshold=0.5)

    strict = FaceQualityAligner({"min_face_size": 24, "max_yaw_dev": 0.30, "min_blur": 30.0,
                                 "min_contrast": 15.0, "refine_passes": 2})
    wide = FaceQualityAligner({"min_face_size": 20, "max_yaw_dev": 0.60, "min_blur": 10.0,
                               "min_contrast": 8.0, "refine_passes": 2})
    relaxed = FaceQualityAligner(os.path.join(ROOT, "module_sg1", "weekly_work",
                                              "lab8_integration_gate", "sg2_relaxed.json"))

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"could not open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    print(f"enrol {a.enrol_at/60:.0f}-{(a.enrol_at+a.enrol_window)/60:.0f} min, "
          f"test {a.test_at/60:.0f}-{(a.test_at+a.test_window)/60:.0f} min\n")

    enrol = collect(cap, fps, a.enrol_at, a.enrol_window, a.enrol_frames, detector,
                    {"strict": strict, "wide": wide}, embedder)
    test = collect(cap, fps, a.test_at, a.test_window, a.test_frames, detector,
                   {"relaxed": relaxed}, embedder)["relaxed"]
    cap.release()
    print(f"  enrolment crops: strict {len(enrol['strict'])}, wide {len(enrol['wide'])}")
    print(f"  test crops (SG-2 relaxed, as the live pipeline runs): {len(test)}\n")

    results = {}
    for pose in ("strict", "wide"):
        labels, tol = seats_of(enrol[pose] + test)
        n_e = len(enrol[pose])
        by_e, by_t = {}, {}
        for i, lab in enumerate(labels):
            (by_e if i < n_e else by_t).setdefault(lab, []).append((enrol[pose] + test)[i][1])
        usable = sorted(s for s in by_e if len(by_e[s]) >= a.min_crops and len(by_t.get(s, [])) >= 2)
        rng = random.Random(a.seed)
        held = set(rng.sample(usable, max(1, int(round(len(usable) * a.holdout)))))
        enrolled = [s for s in usable if s not in held]
        for how in ("mean", "max"):
            r = evaluate(by_e, by_t, enrolled, held, how)
            if r:
                r["seats_enrolled"] = len(enrolled)
                r["seats_held_out"] = len(held)
                results[f"{pose}+{how}"] = r

    print(f"  {'enrolment / matching':<24}{'rank-1':>8}{'genuine':>9}{'stranger':>10}"
          f"{'zero-FAR threshold':>20}{'identified there':>18}")
    for k, r in results.items():
        z = r["zero_far_point"]
        rank = "%.1f%%" % (100 * r["rank1"])
        thr = ("%.2f" % z["threshold"]) if z else "none"
        ident = ("%.1f%%" % (100 * z["identified"])) if z else "-"
        print(f"  {k:<24}{rank:>8}{r['known_mean']:>9}{r['stranger_mean']:>10}"
              f"{thr:>20}{ident:>18}")

    best = max((k for k in results if results[k]["zero_far_point"]),
               key=lambda k: results[k]["zero_far_point"]["identified"], default=None)
    if best:
        z = results[best]["zero_far_point"]
        print(f"\n  BEST: {best} -> {100*z['identified']:.1f}% of genuine crops identified "
              f"with no stranger ever accepted (threshold {z['threshold']:.2f})")
        base = results.get("strict+mean", {}).get("zero_far_point")
        if base:
            print(f"  current setup (strict+mean): {100*base['identified']:.1f}% "
                  f"at threshold {base['threshold']:.2f}")

    os.makedirs(a.out, exist_ok=True)
    json.dump({"results": results, "best": best,
               "note": "zero-FAR point = the lowest threshold at which no held-out "
                       "stranger is accepted; attendance needs that because time turns "
                       "any non-zero false-accept rate into a false Present"},
              open(os.path.join(a.out, "result.json"), "w"), indent=1)
    print(f"\n-> {os.path.relpath(os.path.join(a.out, 'result.json'), ROOT)}")


if __name__ == "__main__":
    main()
