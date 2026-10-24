"""
analyse_by_condition.py  -  break SG-3's results down by face size, and sweep the threshold.

experiment.py gives one number per configuration over the whole probe set. That hides
the thing SG-3 most needs to know: our classroom faces are 23-65 px, so an average over
probes that include clean 112-px portraits flatters every configuration.

Two outputs:
  1. accuracy / FAR / FRR per condition (size_112px ... size_24px, blur, tilt)
  2. a threshold sweep on the VALIDATION split only, so the operating point is chosen
     on evidence instead of copied from an upstream tutorial

    python scripts/analyse_by_condition.py --predictions results/real/validation/00_sface_cosine/predictions.csv
    python scripts/analyse_by_condition.py --predictions ... --out results/real/validation/by_condition.md

Definitions, kept the same as experiment.py so the numbers are comparable:
  a probe whose truth is a student  -> correct if the predicted identity equals it
  a probe whose truth is UNKNOWN    -> correct if it is rejected
  FAR = strangers given a student's name / strangers        (the dangerous error)
  FRR = students rejected as strangers / students           (the annoying error)
"""
import argparse
import csv
import os
from collections import defaultdict


def load(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def metrics(rows, threshold=None):
    """If threshold is given, re-decide every row at that threshold (cosine: higher = closer)."""
    known_total = known_wrong = known_rejected = 0
    unknown_total = unknown_accepted = 0
    for r in rows:
        score = float(r["score"])
        truth = r["truth"]
        if threshold is None:
            accepted = r["status"] == "KNOWN"
        else:
            accepted = score >= threshold
        predicted = r["student_id"] if accepted else "UNKNOWN"
        if truth == "UNKNOWN":
            unknown_total += 1
            unknown_accepted += accepted
        else:
            known_total += 1
            if not accepted:
                known_rejected += 1
            elif predicted != truth:
                known_wrong += 1
    correct = (known_total - known_rejected - known_wrong) + (unknown_total - unknown_accepted)
    total = known_total + unknown_total
    return {"n": total, "n_known": known_total, "n_unknown": unknown_total,
            "accuracy": correct / total if total else None,
            "far": unknown_accepted / unknown_total if unknown_total else None,
            "frr": known_rejected / known_total if known_total else None,
            "wrong_identity": known_wrong}


def fmt(v):
    return "-" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sweep", default="0.30,0.35,0.40,0.45,0.50,0.55,0.60,0.65,0.70,0.75")
    a = ap.parse_args()

    rows = load(a.predictions)
    by_cond = defaultdict(list)
    for r in rows:
        by_cond[r["condition"]].append(r)

    def size_key(c):
        return (0, int(c.split("_")[1].rstrip("px"))) if c.startswith("size_") else (1, c)

    lines = ["# SG-3 recognition by condition", "",
             f"Source: `{os.path.relpath(a.predictions)}` ({len(rows)} probes, "
             f"threshold {rows[0]['threshold']} {rows[0]['metric']})", "",
             "Our classroom faces are 23-65 px wide (SG-1, Lab 6). Rows below 48 px are the",
             "ones that decide whether this system can work at all.", "",
             "| Condition | n | known | unknown | accuracy | FAR | FRR | wrong identity |",
             "|---|---|---|---|---|---|---|---|"]
    for cond in sorted(by_cond, key=size_key, reverse=True):
        m = metrics(by_cond[cond])
        lines.append(f"| {cond} | {m['n']} | {m['n_known']} | {m['n_unknown']} | "
                     f"{fmt(m['accuracy'])} | {fmt(m['far'])} | {fmt(m['frr'])} | {m['wrong_identity']} |")

    lines += ["", "## Threshold sweep (all conditions pooled)", "",
              "Chosen on the validation split only. FAR is the error that matters: a stranger",
              "given a student's name is a false Present, which the project forbids.", "",
              "| threshold | accuracy | FAR | FRR | wrong identity |", "|---|---|---|---|---|"]
    for t in [float(x) for x in a.sweep.split(",")]:
        m = metrics(rows, threshold=t)
        lines.append(f"| {t:.2f} | {fmt(m['accuracy'])} | {fmt(m['far'])} | {fmt(m['frr'])} | "
                     f"{m['wrong_identity']} |")

    # the smallest threshold that keeps FAR at or below 1%, the team's stated goal of
    # "no stranger is ever marked present"
    best = None
    for t in [float(x) for x in a.sweep.split(",")]:
        if (metrics(rows, threshold=t)["far"] or 0) <= 0.01:
            best = t
            break
    lines += ["", f"**Lowest threshold with FAR <= 1%: {best if best else 'none in the swept range'}**",
              "(lower threshold = fewer students wrongly rejected, so we want the lowest one",
              "that still keeps strangers out).", ""]

    text = "\n".join(lines)
    print(text)
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, "w") as fh:
            fh.write(text + "\n")
        print(f"-> {a.out}")


if __name__ == "__main__":
    main()
