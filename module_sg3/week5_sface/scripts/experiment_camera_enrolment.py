"""
experiment_camera_enrolment.py  -  does enrolling from the classroom camera fix recognition?

The question
------------
SG-3 measured that our phone-portrait gallery does not transfer to the classroom
camera: real crops score 0.336 against it while two DIFFERENT people score ~0.24 and a
genuine pair scores 0.68-0.86. The standing recommendation (integration issue 10) is
"enrol through the deployment camera instead". That is a recommendation, not a
measurement, and this script turns it into one.

How you can measure it without knowing anyone's name
----------------------------------------------------
Recognition only needs to know whether two crops are the SAME PERSON, not who they are.
In a lecture, seat position supplies that: a face at the same place ten minutes apart is
the same student. So:

    1. sample frames from an EARLY window and a LATE window, minutes apart
    2. cluster every detection by position -> one cluster = one seat = one person
    3. keep seats that appear in both windows
    4. build a gallery from the EARLY crops and probe with the LATE crops
    5. genuine = probe vs its own seat, impostor = probe vs every other seat

Enrolment and probe crops are then minutes apart, from different frames, with different
pose and expression - the same separation the portrait experiment had, but both sides
now come from the deployment camera.

    python scripts/experiment_camera_enrolment.py --video ../../integration/myclassdata.mp4

Limits, stated up front: seat position is a proxy for identity and breaks if someone
changes seat (that becomes two "people", which only makes the measured separation
pessimistic) or if two students sit closer than the clustering tolerance (which inflates
impostor scores). It also cannot tell you WHO anyone is - that still needs the roster.
What it can tell you is whether a camera-enrolled gallery separates people at all.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SG3 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SG3))
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
sys.path.insert(0, os.path.join(ROOT, "module_sg2"))
sys.path.insert(0, SG3)


def sample(cap, fps, start_s, n, stride_frames, detector, aligner, embedder):
    """Return [(centre_xy, embedding)] for every alignable face in n sampled frames."""
    from sg3.core import unit
    out = []
    for i in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(start_s * fps) + i * stride_frames)
        ok, img = cap.read()
        if not ok:
            break
        for f in detector.process(img, i, 0.0)["faces"]:
            d = dict(f)
            d["bbox"] = d.pop("box")
            r = aligner.process(img, d)
            crop = r.get("normalized_face")
            if crop is None:
                continue
            x, y, w, h = f["box"]
            out.append((np.array([x + w / 2.0, y + h / 2.0]),
                        np.array(unit(embedder.embed(crop)), dtype=np.float32),
                        float(min(w, h))))
    return out


def cluster_seats(samples, tol_ratio=0.6):
    """One cluster per seat, by position. Returns a seat index per sample."""
    widths = [s[2] for s in samples]
    tol = tol_ratio * float(np.median(widths)) if widths else 30.0
    centres, counts, labels = [], [], []
    for centre, _, _ in samples:
        best, best_d = None, tol
        for i, c in enumerate(centres):
            d = float(np.linalg.norm(centre - c))
            if d < best_d:
                best, best_d = i, d
        if best is None:
            centres.append(centre.copy())
            counts.append(1)
            best = len(centres) - 1
        else:
            counts[best] += 1
            centres[best] = centres[best] + (centre - centres[best]) / counts[best]
        labels.append(best)
    return labels, tol


def stats(genuine, impostor):
    g, i = np.array(genuine), np.array(impostor)
    return {"n_genuine": len(g), "n_impostor": len(i),
            "genuine_mean": round(float(g.mean()), 3) if len(g) else None,
            "genuine_p10": round(float(np.percentile(g, 10)), 3) if len(g) else None,
            "impostor_mean": round(float(i.mean()), 3) if len(i) else None,
            "impostor_p90": round(float(np.percentile(i, 90)), 3) if len(i) else None,
            "separation": round(float(g.mean() - i.mean()), 3) if len(g) and len(i) else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=os.path.join(ROOT, "integration", "myclassdata.mp4"))
    ap.add_argument("--enrol_at", type=float, default=600.0, help="seconds: enrolment window")
    ap.add_argument("--probe_at", type=float, default=1500.0, help="seconds: probe window")
    ap.add_argument("--frames", type=int, default=25, help="frames sampled per window")
    ap.add_argument("--stride", type=int, default=25, help="video frames between samples")
    ap.add_argument("--portrait_gallery",
                    default=os.path.join(SG3, "galleries", "class.json"))
    ap.add_argument("--config", default=os.path.join(SG3, "configs", "sface_cosine.json"))
    ap.add_argument("--out", default=os.path.join(SG3, "results", "camera_enrolment"))
    a = ap.parse_args()

    from detector import FaceDetector
    from sg2_quality_align import FaceQualityAligner
    from sg3.backends import Embedder
    from sg3.core import unit

    cfg = json.load(open(a.config))
    cfg["model_path"] = os.path.join(SG3, cfg["model_path"])
    embedder = Embedder(cfg)
    detector = FaceDetector("yunet", score_threshold=0.5)
    aligner = FaceQualityAligner(os.path.join(ROOT, "module_sg1", "weekly_work",
                                              "lab8_integration_gate", "sg2_relaxed.json"))

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"could not open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    print(f"{os.path.basename(a.video)}  enrol at {a.enrol_at/60:.1f} min, "
          f"probe at {a.probe_at/60:.1f} min ({abs(a.probe_at-a.enrol_at)/60:.0f} min apart)\n")

    early = sample(cap, fps, a.enrol_at, a.frames, a.stride, detector, aligner, embedder)
    late = sample(cap, fps, a.probe_at, a.frames, a.stride, detector, aligner, embedder)
    cap.release()
    print(f"  {len(early)} alignable faces in the enrolment window")
    print(f"  {len(late)} alignable faces in the probe window")

    labels, tol = cluster_seats(early + late)
    n_early = len(early)
    seats_early, seats_late = {}, {}
    for idx, lab in enumerate(labels):
        (seats_early if idx < n_early else seats_late).setdefault(lab, []).append(
            (early + late)[idx][1])
    shared = sorted(s for s in seats_early if s in seats_late
                    and len(seats_early[s]) >= 3 and len(seats_late[s]) >= 3)
    print(f"  {len(set(labels))} seat clusters (tolerance {tol:.0f} px), "
          f"{len(shared)} occupied in BOTH windows with >=3 crops each\n")
    if len(shared) < 5:
        raise SystemExit("too few seats persist between the windows to measure anything; "
                         "try windows closer together with --probe_at")

    # ---- gallery built from the EARLY crops of each seat ----------------------
    G = np.stack([np.array(unit(np.mean(np.stack(seats_early[s]), axis=0)), dtype=np.float32)
                  for s in shared])

    cam_genuine, cam_impostor = [], []
    rank1 = total = 0
    for i, s in enumerate(shared):
        for v in seats_late[s]:
            sims = G @ v
            cam_genuine.append(float(sims[i]))
            cam_impostor += [float(x) for j, x in enumerate(sims) if j != i]
            rank1 += int(np.argmax(sims) == i)
            total += 1

    # ---- the same probe crops against the PORTRAIT gallery --------------------
    port = json.load(open(a.portrait_gallery))["identities"]
    P = np.stack([np.array(unit(e["embedding"]), dtype=np.float32) for e in port])
    port_best = [float(np.max(P @ v)) for s in shared for v in seats_late[s]]

    cam, imp = stats(cam_genuine, cam_impostor), None
    print("=" * 74)
    print("SAME PROBE CROPS, TWO GALLERIES".center(74))
    print("=" * 74)
    print(f"{'':34}{'camera-enrolled':>19}{'portrait-enrolled':>20}")
    print(f"{'genuine (same person) mean':34}{cam['genuine_mean']:>19}"
          f"{'n/a - no labels':>20}")
    print(f"{'impostor (different person) mean':34}{cam['impostor_mean']:>19}{'':>20}")
    print(f"{'separation (genuine - impostor)':34}{cam['separation']:>19}{'':>20}")
    print(f"{'best match for a probe, mean':34}"
          f"{round(float(np.mean(cam_genuine)), 3):>19}"
          f"{round(float(np.mean(port_best)), 3):>20}")
    print(f"{'rank-1 (right person, 1 of %d)' % len(shared):34}"
          f"{f'{100.0 * rank1 / total:.1f}%':>19}{'n/a':>20}")
    print("=" * 74)
    print("\nSG-3's reference, measured on real faces (portrait vs portrait):")
    print("   genuine pair 0.68 - 0.86     two different people ~0.24")

    # Where should the threshold sit for a camera-enrolled gallery? The portrait-tuned
    # values are meaningless here, so derive it from these two distributions.
    g, im = np.array(cam_genuine), np.array(cam_impostor)
    print("\nOperating point for a CAMERA-enrolled gallery")
    print(f"  {'threshold':>9} {'accept genuine':>15} {'accept impostor':>16}")
    rows = []
    for t in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65):
        tpr, far = float((g >= t).mean()), float((im >= t).mean())
        rows.append({"threshold": t, "genuine_accepted": round(tpr, 3), "far": round(far, 3)})
        print(f"  {t:>9.2f} {f'{100*tpr:.1f}%':>15} {f'{100*far:.1f}%':>16}")
    best_t = min((r for r in rows if r["far"] <= 0.05), key=lambda r: r["threshold"],
                 default=None)
    if best_t:
        print(f"  -> lowest threshold with false-accept <= 5%: {best_t['threshold']:.2f} "
              f"(keeps {100*best_t['genuine_accepted']:.0f}% of genuine matches)")

    verdict = ("camera enrolment CLOSES the gap" if cam["genuine_mean"] and cam["genuine_mean"] >= 0.60
               else "camera enrolment HELPS but is still short of the genuine range"
               if cam["genuine_mean"] and cam["genuine_mean"] >= 0.45
               else "camera enrolment does NOT fix it on this data")
    print(f"\nVERDICT: {verdict}")
    print(f"  camera-enrolled genuine mean {cam['genuine_mean']} vs "
          f"portrait best-match mean {np.mean(port_best):.3f}")

    os.makedirs(a.out, exist_ok=True)
    result = {"video": os.path.basename(a.video), "enrol_at_s": a.enrol_at,
              "probe_at_s": a.probe_at, "minutes_apart": abs(a.probe_at - a.enrol_at) / 60,
              "seats_compared": len(shared), "probe_crops": total,
              "camera_enrolled": cam, "rank1": round(rank1 / total, 3),
              "portrait_best_match_mean": round(float(np.mean(port_best)), 3),
              "reference": {"genuine_portrait_pair": [0.68, 0.86], "different_people": 0.24},
              "verdict": verdict, "threshold_sweep": rows,
              "suggested_threshold": best_t["threshold"] if best_t else None,
              "caveats": ["seat position is a proxy for identity",
                          "a student who changes seat becomes two people (pessimistic)",
                          "two students closer than the clustering tolerance merge (optimistic)",
                          "this cannot say WHO anyone is - that still needs the roster"]}
    with open(os.path.join(a.out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1)
    print(f"\n-> {os.path.relpath(os.path.join(a.out, 'result.json'), ROOT)}")


if __name__ == "__main__":
    main()
