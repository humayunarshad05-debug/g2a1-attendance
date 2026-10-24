"""
build_gt.py  -  apply a human review to the candidate boxes and write the ground truth.

    python datasets/tools/build_gt.py --session datasets/raw/cr29_2026-10-06 \
           --review datasets/raw/cr29_2026-10-06/review.json

Output <session>/gt.json is exactly the format module_sg1/eval_sg1.py expects
(the same one as interfaces/mock/ground_truth.json):

    [{"frame_id": 0, "people": [{"pid": "p0", "box": [x, y, w, h]}, ...]}, ...]

"pid" here is only a label for the box; SG-1 does not know identities. Frames with
no review entry are NOT written, so a half-finished review can never masquerade
as a finished test set.

The review file has three lists per frame:
    "drop"   : pids that are not faces at all (a chair, an arm) or duplicate boxes
    "ignore" : pids where honest annotators would disagree - the back of a head, a
               face turned so far away that no eye is visible, a head bowed into
               shadow. These become {"ignore": true} and are scored like WIDER FACE's
               ignore regions: a detection landing there counts as NEITHER a hit nor a
               false positive, and they are left out of the recall denominator. This
               stops one judgement call from silently deciding a comparison.
    "add"    : [x, y, w, h] boxes for faces the detectors missed entirely
"""
import argparse
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--review", required=True)
    ap.add_argument("--candidates", default="candidates.json")
    ap.add_argument("--out", default="gt.json")
    args = ap.parse_args()

    cands = json.load(open(os.path.join(args.session, args.candidates)))
    review = json.load(open(args.review))

    gt, skipped, n_drop, n_add, n_ign = [], [], 0, 0, 0
    for rec in cands:
        r = review.get(rec["file"])
        if r is None:
            skipped.append(rec["file"])
            continue
        drop, ign = set(r.get("drop", [])), set(r.get("ignore", []))
        known = {p["pid"] for p in rec["people"]}
        unknown = (drop | ign) - known
        if unknown:
            raise SystemExit(f"{rec['file']}: review names unknown pid(s) {sorted(unknown)}")
        if drop & ign:
            raise SystemExit(f"{rec['file']}: pid(s) both dropped and ignored: {sorted(drop & ign)}")
        people = []
        for p in rec["people"]:
            if p["pid"] in drop:
                continue
            entry = {"pid": f"p{len(people)}", "box": [int(v) for v in p["box"]]}
            if p["pid"] in ign:
                entry["ignore"] = True
            people.append(entry)
        for box in r.get("add", []):
            if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
                raise SystemExit(f"{rec['file']}: bad added box {box} (need [x, y, w, h], w/h > 0)")
            people.append({"pid": f"p{len(people)}", "box": [int(v) for v in box]})
        n_drop += len(drop)
        n_add += len(r.get("add", []))
        n_ign += len(ign)
        gt.append({"frame_id": rec["frame_id"], "file": rec["file"], "people": people})
        print(f"  {rec['file']}: {len(rec['people'])} candidates - {len(drop)} dropped "
              f"+ {len(r.get('add', []))} added = {len(people)} boxes "
              f"({len(people) - len(ign)} scored, {len(ign)} ignore)")

    if not gt:
        raise SystemExit("no reviewed frames - nothing written")
    path = os.path.join(args.session, args.out)
    with open(path, "w") as fh:
        json.dump(gt, fh, indent=1)

    boxes = sum(len(g["people"]) for g in gt)
    scored = boxes - n_ign
    print(f"\n{len(gt)} frames, {boxes} boxes = {scored} scored faces ({scored / len(gt):.1f} per frame) "
          f"+ {n_ign} ignore regions")
    print(f"{n_drop} candidates rejected as not-a-face or duplicate, "
          f"{n_add} missed faces added by hand")
    if skipped:
        print(f"NOT reviewed, left out of the ground truth: {', '.join(skipped)}")
    print(f"-> {path}")
    print(f"Check it:  python datasets/tools/review_sheet.py --session {args.session} --boxes {args.out}")


if __name__ == "__main__":
    main()
