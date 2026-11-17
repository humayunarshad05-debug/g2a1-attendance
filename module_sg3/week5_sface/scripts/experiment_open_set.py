"""
experiment_open_set.py  -  with the whole room enrolled, can strangers still be rejected?

The previous run (`experiment_camera_enrolment.py`) enrolled 11 of ~30 seats and found
that people who were NOT enrolled still got names: their best match averaged 0.475, and
at a usable threshold more than a third of them were handed a student's identity. The
obvious objection is that most of the room was missing from the gallery, so the right
answer was never there to be found.

This tests that objection properly, with a real open-set protocol:

    1. cluster the room into seats over a LONG enrolment window, so nearly every
       student gets enough good crops
    2. deliberately HOLD OUT a fraction of seats - they are never enrolled, and they
       are the strangers
    3. build the gallery from the remaining seats' enrolment-window crops
    4. test on a LATER window: enrolled seats should be identified, held-out seats
       should come back UNKNOWN

That gives both error rates on the same frames, which is what an attendance system has
to trade off: a missed student is an annoyance, a stranger given a name is a false
Present and the thing the project forbids.

    python3 scripts/experiment_open_set.py --enrol_at 300 --enrol_window 600 \
        --test_at 2400 --holdout 0.3

Caveats, unchanged from the earlier runs: seat position is a proxy for identity, so a
student who changes seat enrols twice and a pair sitting closer than the clustering
tolerance merges into one. Both show up as degraded numbers rather than silent errors.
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


def collect(cap, fps, start_s, window_s, n_frames, detector, aligner, embedder):
    """Sample a window and return (centre, embedding, face_width) for every good crop."""
    from sg3.core import unit
    stride = max(1, int(window_s * fps / n_frames))
    out = []
    for i in range(n_frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(start_s * fps) + i * stride)
        ok, img = cap.read()
        if not ok:
            break
        for f in detector.process(img, i, 0.0)["faces"]:
            d = dict(f)
            d["bbox"] = d.pop("box")
            crop = aligner.process(img, d).get("normalized_face")
            if crop is None:
                continue
            x, y, w, h = f["box"]
            out.append((np.array([x + w / 2.0, y + h / 2.0]),
                        np.array(unit(embedder.embed(crop)), dtype=np.float32), float(min(w, h))))
    return out


def seats_of(samples, tol_ratio=0.6):
    tol = tol_ratio * float(np.median([s[2] for s in samples])) if samples else 25.0
    centres, counts, labels = [], [], []
    for c, _, _ in samples:
        best, best_d = None, tol
        for i, cc in enumerate(centres):
            d = float(np.linalg.norm(c - cc))
            if d < best_d:
                best, best_d = i, d
        if best is None:
            centres.append(c.copy())
            counts.append(1)
            best = len(centres) - 1
        else:
            counts[best] += 1
            centres[best] = centres[best] + (c - centres[best]) / counts[best]
        labels.append(best)
    return labels, tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=os.path.join(ROOT, "integration", "myclassdata.mp4"))
    ap.add_argument("--enrol_at", type=float, default=300.0)
    ap.add_argument("--enrol_window", type=float, default=600.0, help="seconds to enrol over")
    ap.add_argument("--enrol_frames", type=int, default=90)
    ap.add_argument("--test_at", type=float, default=2400.0)
    ap.add_argument("--test_window", type=float, default=600.0)
    ap.add_argument("--test_frames", type=int, default=40)
    ap.add_argument("--min_crops", type=int, default=3, help="crops needed to enrol a seat")
    ap.add_argument("--holdout", type=float, default=0.3, help="share of seats kept OUT")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--config", default=os.path.join(SG3, "configs", "sface_cosine.json"))
    ap.add_argument("--out", default=os.path.join(SG3, "results", "open_set"))
    a = ap.parse_args()

    from detector import FaceDetector
    from sg2_quality_align import FaceQualityAligner
    from sg3.backends import Embedder
    from sg3.core import unit

    cfg = json.load(open(a.config))
    cfg["model_path"] = os.path.join(SG3, cfg["model_path"])
    embedder = Embedder(cfg)
    detector = FaceDetector("yunet", score_threshold=0.5)
    # strict for enrolment (best crops only), relaxed for the test (what the live
    # pipeline actually passes through)
    strict = FaceQualityAligner({"min_face_size": 24, "max_yaw_dev": 0.30, "min_blur": 30.0,
                                 "min_contrast": 15.0, "refine_passes": 2})
    relaxed = FaceQualityAligner(os.path.join(ROOT, "module_sg1", "weekly_work",
                                              "lab8_integration_gate", "sg2_relaxed.json"))

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"could not open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    print(f"enrol  {a.enrol_at/60:.0f}-{(a.enrol_at+a.enrol_window)/60:.0f} min "
          f"({a.enrol_frames} frames, SG-2 strict)")
    print(f"test   {a.test_at/60:.0f}-{(a.test_at+a.test_window)/60:.0f} min "
          f"({a.test_frames} frames, SG-2 relaxed)\n")

    enrol = collect(cap, fps, a.enrol_at, a.enrol_window, a.enrol_frames, detector, strict, embedder)
    test = collect(cap, fps, a.test_at, a.test_window, a.test_frames, detector, relaxed, embedder)
    cap.release()
    print(f"  {len(enrol)} enrolment crops, {len(test)} test crops")

    labels, tol = seats_of(enrol + test)
    n_e = len(enrol)
    by_seat_enrol, by_seat_test = {}, {}
    for i, lab in enumerate(labels):
        (by_seat_enrol if i < n_e else by_seat_test).setdefault(lab, []).append((enrol + test)[i][1])

    usable = sorted(s for s in by_seat_enrol
                    if len(by_seat_enrol[s]) >= a.min_crops and len(by_seat_test.get(s, [])) >= 2)
    print(f"  {len(set(labels))} seats (tolerance {tol:.0f} px), "
          f"{len(usable)} with >= {a.min_crops} enrolment crops and >= 2 test crops")
    if len(usable) < 8:
        raise SystemExit("too few usable seats; widen --enrol_window or lower --min_crops")

    rng = random.Random(a.seed)
    held = set(rng.sample(usable, max(1, int(round(len(usable) * a.holdout)))))
    enrolled = [s for s in usable if s not in held]
    print(f"  ENROLLED {len(enrolled)} seats   HELD OUT (strangers) {len(held)} seats\n")

    G = np.stack([np.array(unit(np.mean(np.stack(by_seat_enrol[s]), axis=0)), dtype=np.float32)
                  for s in enrolled])

    known_top, known_right, known_n = [], 0, 0
    for i, s in enumerate(enrolled):
        for v in by_seat_test[s]:
            sims = G @ v
            known_top.append(float(np.max(sims)))
            known_right += int(np.argmax(sims) == i)
            known_n += 1
    stranger_top = [float(np.max(G @ v)) for s in held for v in by_seat_test[s]]

    k, st = np.array(known_top), np.array(stranger_top)
    print(f"  enrolled students : {known_n} test crops, top score mean {k.mean():.3f}, "
          f"rank-1 {100*known_right/max(1,known_n):.1f}%")
    print(f"  strangers         : {len(st)} test crops, top score mean {st.mean():.3f}")
    print(f"  separation        : {k.mean() - st.mean():.3f}\n")

    print(f"  {'threshold':>9} {'students identified':>20} {'strangers given a name':>24}")
    rows = []
    for t in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70):
        # a student counts as identified only if accepted AND matched to the right seat
        ident = sum(1 for i, s in enumerate(enrolled) for v in by_seat_test[s]
                    if (G @ v).max() >= t and int(np.argmax(G @ v)) == i) / max(1, known_n)
        far = float((st >= t).mean())
        rows.append({"threshold": t, "identified": round(ident, 3), "far": round(far, 3)})
        print(f"  {t:>9.2f} {f'{100*ident:.1f}%':>20} {f'{100*far:.1f}%':>24}")

    safe = [r for r in rows if r["far"] <= 0.05]
    pick = max(safe, key=lambda r: r["identified"]) if safe else None
    print()
    if pick:
        print(f"  BEST SAFE OPERATING POINT: {pick['threshold']:.2f} -> "
              f"{100*pick['identified']:.0f}% of students identified, "
              f"{100*pick['far']:.1f}% of strangers given a name")
    else:
        print("  NO threshold in the swept range keeps strangers below 5%")

    os.makedirs(a.out, exist_ok=True)
    json.dump({"enrol_window": [a.enrol_at, a.enrol_at + a.enrol_window],
               "test_window": [a.test_at, a.test_at + a.test_window],
               "seats_enrolled": len(enrolled), "seats_held_out": len(held),
               "known_crops": known_n, "stranger_crops": len(st),
               "known_top_mean": round(float(k.mean()), 3),
               "stranger_top_mean": round(float(st.mean()), 3),
               "rank1": round(known_right / max(1, known_n), 3),
               "sweep": rows, "best_safe": pick,
               "caveats": ["seat position is a proxy for identity",
                           "one lecture, one room, one camera",
                           "held-out seats are strangers only in the sense of not being "
                           "enrolled; they are in the same room under the same lighting, "
                           "which is the hardest case for rejection"]},
              open(os.path.join(a.out, "result.json"), "w"), indent=1)
    print(f"\n-> {os.path.relpath(os.path.join(a.out, 'result.json'), ROOT)}")


if __name__ == "__main__":
    main()
