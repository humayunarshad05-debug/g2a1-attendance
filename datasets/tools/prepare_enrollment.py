"""
prepare_enrollment.py  -  turn a folder of phone photos into an enrollment set.

The photos come off an iPhone as HEIC at 4032x3024, which OpenCV cannot read and
which is 10x larger than anything the recognizer needs. This converts them to JPEG,
shrinks them sensibly, and writes a roster template that the team fills in with
student IDs - the one step that cannot be automated, because only a human knows
who is in each picture.

    python datasets/tools/prepare_enrollment.py \
        --input "Class Dataset" --out datasets/raw/enrollment

Then open datasets/raw/enrollment/roster.csv, put the student ID (and consent
status) next to each photo, and run again with --apply to sort the photos into
per-student folders that SG-3's enroll script expects:

    python datasets/tools/prepare_enrollment.py --out datasets/raw/enrollment --apply

CONSENT AND PRIVACY - these are photographs of identifiable classmates.
  * Only include someone who agreed, in writing, to be in the dataset. The roster
    has a consent column; a row without "yes" is skipped by --apply.
  * Everything under datasets/raw/ is gitignored. Do not commit faces, galleries
    or embeddings, and do not upload them anywhere outside the team's agreed place.
  * Use pseudonymous IDs (the registration number is already a pseudonym; a name
    is not). The roster that maps ID -> person stays out of git too.
"""
import argparse
import csv
import os
import shutil
import subprocess

HEIC = (".heic", ".heif")
PLAIN = (".jpg", ".jpeg", ".png")


def convert(src, dst, max_side):
    """HEIC needs a converter. macOS ships `sips`; elsewhere use Pillow+pillow-heif."""
    if src.lower().endswith(HEIC):
        if shutil.which("sips"):
            subprocess.run(["sips", "-s", "format", "jpeg", "-Z", str(max_side), src, "--out", dst],
                           check=True, capture_output=True)
            return "sips"
        try:
            from PIL import Image
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError as e:
            raise SystemExit("HEIC input needs either macOS `sips` or:  "
                             "pip install pillow pillow-heif") from e
        img = Image.open(src)
        img.thumbnail((max_side, max_side))
        img.convert("RGB").save(dst, "JPEG", quality=92)
        return "pillow-heif"
    from PIL import Image
    img = Image.open(src)
    img.thumbnail((max_side, max_side))
    img.convert("RGB").save(dst, "JPEG", quality=92)
    return "pillow"


def check(images_dir):
    """Enrollment fails on a photo with no face or several faces, so find those now
    rather than halfway through enrolling 52 students."""
    import glob
    import sys
    import cv2
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))), "module_sg1"))
    from detector import FaceDetector
    det = FaceDetector("yunet", score_threshold=0.5)
    bad = []
    paths = sorted(glob.glob(os.path.join(images_dir, "*.jpg")))
    for p in paths:
        faces = det.process(cv2.imread(p), 0, 0.0)["faces"]
        if len(faces) != 1:
            bad.append((os.path.basename(p), len(faces)))
    print(f"{len(paths) - len(bad)}/{len(paths)} photos contain exactly one face")
    for name, n in bad:
        print(f"  {name}: {n} faces - {'crop to one person' if n > 1 else 'retake or check the photo'}")
    if bad:
        print("\nFix these before enrolling: SG-3 rejects zero-face and multi-face enrollment images.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="folder of original photos (required unless --apply)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max_side", type=int, default=1600,
                    help="longest side after shrinking; 1600 is plenty for a 112x112 crop")
    ap.add_argument("--apply", action="store_true",
                    help="sort the converted photos into per-student folders using roster.csv")
    ap.add_argument("--check", action="store_true",
                    help="run SG-1 over the converted photos and flag any that do not contain "
                         "exactly one face (SG-3's enrollment refuses those)")
    args = ap.parse_args()

    if args.check:
        check(os.path.join(args.out, "images"))
        return

    images_dir = os.path.join(args.out, "images")
    roster_path = os.path.join(args.out, "roster.csv")

    if not args.apply:
        if not args.input:
            raise SystemExit("--input is required (or pass --apply to use an existing roster.csv)")
        os.makedirs(images_dir, exist_ok=True)
        names = sorted(f for f in os.listdir(args.input)
                       if f.lower().endswith(HEIC + PLAIN))
        if not names:
            raise SystemExit(f"no photos in {args.input}")
        rows, how = [], None
        for n in names:
            dst_name = os.path.splitext(n)[0] + ".jpg"
            dst = os.path.join(images_dir, dst_name)
            if not os.path.exists(dst):
                how = convert(os.path.join(args.input, n), dst, args.max_side)
            rows.append({"photo": dst_name, "student_id": "", "consent": "", "notes": ""})
            print(f"  {n} -> images/{dst_name}")
        print(f"\n{len(rows)} photos converted ({how}) -> {images_dir}")

        if os.path.exists(roster_path):
            print(f"{roster_path} already exists, left untouched")
        else:
            with open(roster_path, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=["photo", "student_id", "consent", "notes"])
                w.writeheader()
                w.writerows(rows)
            print(f"roster template -> {roster_path}")
        print("\nNEXT: fill student_id and consent (yes/no) in roster.csv, then rerun with --apply")
        return

    # ---- --apply: sort into per-student folders -------------------------------
    if not os.path.exists(roster_path):
        raise SystemExit(f"{roster_path} not found - run without --apply first")
    enroll_dir = os.path.join(args.out, "by_student")
    os.makedirs(enroll_dir, exist_ok=True)
    done, skipped = 0, []
    with open(roster_path, newline="") as fh:
        for row in csv.DictReader(fh):
            sid, consent = row["student_id"].strip(), row["consent"].strip().lower()
            if not sid:
                skipped.append((row["photo"], "no student_id"))
                continue
            if consent not in ("yes", "y", "true", "1"):
                skipped.append((row["photo"], f"consent = {row['consent']!r}"))
                continue
            d = os.path.join(enroll_dir, sid)
            os.makedirs(d, exist_ok=True)
            shutil.copy2(os.path.join(images_dir, row["photo"]), os.path.join(d, row["photo"]))
            done += 1
    per = {s: len(os.listdir(os.path.join(enroll_dir, s))) for s in sorted(os.listdir(enroll_dir))
           if os.path.isdir(os.path.join(enroll_dir, s))}
    print(f"{done} photos sorted into {len(per)} student folders -> {enroll_dir}")
    thin = [s for s, n in per.items() if n < 3]
    if thin:
        print(f"WARNING: fewer than 3 photos for {', '.join(thin)} - SG-3 asks for 3-5 per student")
    for p, why in skipped:
        print(f"  skipped {p}: {why}")


if __name__ == "__main__":
    main()
