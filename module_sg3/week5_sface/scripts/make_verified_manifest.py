"""
make_verified_manifest.py  -  the honest version of the real-face experiment.

Why this replaces the first attempt
-----------------------------------
A first attempt assumed one photo = one student, enrolled on a photo and probed with
the SAME photo shrunk. It has been deleted rather than left lying around, because it
produces confidently wrong numbers; what it taught is recorded here and in the Lab 6
write-up. Two things were wrong with that:

  1. Enrolling and probing from one capture measures almost nothing. Any recogniser
     matches an image to itself; the question is whether it matches a DIFFERENT
     capture of the same person.
  2. The assumption was false. Checking the gallery against itself showed pairs of
     "different" students scoring up to 0.90 - because the 52 photos are not one per
     student. Students were photographed twice, frontal and profile. Scored naively,
     a student's own second photo counts as a stranger being accepted, and the false
     accept rate is nonsense.

So identities come from `data/private/identity_groups.json`: candidate pairs proposed
by similarity, then **checked by eye** before being written down. Ambiguous chains are
excluded rather than guessed at.

The experiment
--------------
  enrol   on capture A of each verified student (frontal)
  probe   with capture B (a different photo, usually a profile view), rescaled so the
          face is 112/64/48/40/32/24 px - the range SG-1 measured in our classroom -
          plus blur and tilt at 48 px
  strangers  the single-capture photos, never enrolled, so a false accept is a real
          false accept

    python scripts/make_verified_manifest.py
    python scripts/enroll.py --input data/private/verified/enroll --gallery galleries/verified.json --aligned
    python scripts/experiment.py --configs configs/sface_cosine.json configs/sface_strict.json \
        --galleries galleries/verified.json galleries/verified.json \
        --manifest data/private/verified/manifest.csv --split validation --output results/verified/validation

Limits, stated here so they reach the report: 7 students and 9 strangers is a small
sample, every photo is from one session against one wall, and a portrait shrunk to
32 px is not the same thing as a 32-px face captured through a CCTV sensor. It
isolates face size, which SG-1's measurement says is the decisive variable.
"""
import argparse
import csv
import json
import os
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
SG3 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SG3))
SRC = os.path.join(ROOT, "datasets", "raw", "enrollment", "images")
sys.path.insert(0, os.path.join(ROOT, "module_sg2"))

SIZES = [112, 64, 48, 40, 32, 24]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default=os.path.join(SG3, "data", "private", "identity_groups.json"))
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=os.path.join(SG3, "data", "private", "verified"))
    a = ap.parse_args()

    from sg2_quality_align import FaceQualityAligner
    from mock_sg1 import from_yunet

    # Quality gating is SG-2's experiment, not SG-3's: here we want every probe to
    # reach the recogniser so that a failure is a RECOGNITION failure, not a rejection.
    aligner = FaceQualityAligner({"min_face_size": 1, "max_yaw_dev": 1.0, "min_blur": 0.0,
                                  "min_contrast": 0.0, "min_brightness": 0.0,
                                  "max_brightness": 255.0, "max_abs_roll": 90.0,
                                  "refine_passes": 2, "keep_rejected_faces": True})
    groups = json.load(open(a.groups))
    pid2file = groups["photo_for_each_pseudonym"]
    enroll_dir, probe_dir = os.path.join(a.out, "enroll"), os.path.join(a.out, "probes")
    os.makedirs(enroll_dir, exist_ok=True)
    os.makedirs(probe_dir, exist_ok=True)

    def aligned(path, target_px=None, modifier=None):
        img = cv2.imread(path)
        if img is None:
            return None
        dets = from_yunet(img)
        if len(dets) != 1:
            return None
        if target_px:
            scale = target_px / float(dets[0]["bbox"][2])
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            if modifier is not None:
                img = modifier(img)
            dets = from_yunet(img)
            if len(dets) != 1:
                return None
        return aligner.process(img, dets[0]).get("normalized_face")

    rows, lost = [], []
    # ---- enrolled students: capture A enrols, capture B probes ----------------
    for sid, pids in sorted(groups["verified_same_person"].items()):
        a_path = os.path.join(a.src, pid2file[pids[0]])
        b_path = os.path.join(a.src, pid2file[pids[1]])
        face = aligned(a_path)
        if face is None:
            print(f"  WARNING: could not align enrolment capture for {sid}")
            continue
        d = os.path.join(enroll_dir, sid)
        os.makedirs(d, exist_ok=True)
        cv2.imwrite(os.path.join(d, "captureA.png"), face)
        rows += probes_for(b_path, sid, probe_dir, aligned, lost)

    # ---- strangers: single-capture photos, never enrolled ---------------------
    for i, pid in enumerate(groups["single_capture_only"]):
        rows += probes_for(os.path.join(a.src, pid2file[pid]), "UNKNOWN", probe_dir, aligned, lost,
                           tag=f"X{i + 1:02d}")

    man = os.path.join(a.out, "manifest.csv")
    with open(man, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "student_id", "condition", "split"])
        w.writeheader()
        w.writerows(rows)

    known = sum(r["student_id"] != "UNKNOWN" for r in rows)
    print(f"\nenrolled students: {len(groups['verified_same_person'])}  "
          f"(each enrolled on capture A, probed with capture B)")
    print(f"strangers: {len(groups['single_capture_only'])}")
    print(f"probes: {len(rows)}  ({known} genuine, {len(rows) - known} stranger)")
    if lost:
        print(f"\nlost by the DETECTOR before recognition ran: {len(lost)}")
        for item in lost[:10]:
            print("   ", item)
        print("  These are SG-1 failures and are reported separately from recognition.")
    print(f"\nmanifest -> {man}")


def probes_for(path, label, probe_dir, aligned, lost, tag=None):
    """One probe per size, plus blur and tilt at 48 px."""
    stem = tag or label
    out = []
    for size in SIZES:
        face = aligned(path, target_px=size)
        if face is None:
            lost.append(f"{stem} at {size}px")
            continue
        fn = f"{stem}_{size}px.png"
        cv2.imwrite(os.path.join(probe_dir, fn), face)
        out.append({"path": os.path.join("probes", fn), "student_id": label,
                    "condition": f"size_{size}px", "split": "validation" if size in (112, 48, 32) else "test"})
    for cond, mod in (("blur_48px", lambda im: cv2.GaussianBlur(im, (0, 0), 1.2)),
                      ("tilt20_48px", _tilt20)):
        face = aligned(path, target_px=48, modifier=mod)
        if face is None:
            lost.append(f"{stem} {cond}")
            continue
        fn = f"{stem}_{cond}.png"
        cv2.imwrite(os.path.join(probe_dir, fn), face)
        out.append({"path": os.path.join("probes", fn), "student_id": label,
                    "condition": cond, "split": "test"})
    return out


def _tilt20(img):
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), 20, 1.0)
    return cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REPLICATE)


if __name__ == "__main__":
    main()
