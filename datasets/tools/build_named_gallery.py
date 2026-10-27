"""
build_named_gallery.py  -  turn the named photo folders into an SG-3 gallery.

Input layout (what `Class Dataset/` now looks like):

    Class Dataset/
        Hamayun Arshad/   IMG_4755.HEIC  IMG_4756.HEIC
        M Ibraheem/       IMG_4729.HEIC  ...
        001/              IMG_4705.HEIC          <- folder name is the identity

One folder per student, its name is the identity, 1-4 photos inside. That replaces
the guesswork of `identity_groups.json`, where identities had to be inferred from
embedding similarity and checked by eye.

    python datasets/tools/build_named_gallery.py
    python datasets/tools/build_named_gallery.py --source "Class Dataset" --out galleries/class.json

What it does per photo: HEIC -> JPEG (macOS `sips`, or pillow-heif), SG-1 detects,
**the largest face is kept** (some photos have someone in the background), SG-2 aligns
it to 112x112, SG-3 embeds it. Per identity the embeddings are averaged, which is why
more photos per student is better - 4 photos of one person average out pose and
lighting in a way one photo cannot.

PRIVACY: these are photographs of identifiable classmates and the gallery holds their
face embeddings, which are personal data too. Everything written here lands under
gitignored paths. Do not commit galleries, crops or the roster that maps a folder name
to a person.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SG3 = os.path.join(ROOT, "module_sg3", "week5_sface")
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
sys.path.insert(0, os.path.join(ROOT, "module_sg2"))
sys.path.insert(0, SG3)

IMAGE_EXT = (".heic", ".heif", ".jpg", ".jpeg", ".png")


def load_image(path, tmpdir):
    """Read any of our formats as BGR. HEIC needs a converter."""
    if path.lower().endswith((".heic", ".heif")):
        dst = os.path.join(tmpdir, os.path.basename(path) + ".jpg")
        if shutil.which("sips"):
            subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1600", path, "--out", dst],
                           check=True, capture_output=True)
        else:
            try:
                from PIL import Image
                import pillow_heif
                pillow_heif.register_heif_opener()
            except ImportError as e:
                raise SystemExit("HEIC needs macOS `sips` or:  pip install pillow pillow-heif") from e
            im = Image.open(path)
            im.thumbnail((1600, 1600))
            im.convert("RGB").save(dst, "JPEG", quality=92)
        return cv2.imread(dst)
    return cv2.imread(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=os.path.join(ROOT, "Class Dataset"))
    ap.add_argument("--crops", default=os.path.join(ROOT, "datasets", "raw", "enrollment_named"),
                    help="where the aligned 112x112 crops are written (gitignored)")
    ap.add_argument("--out", default=os.path.join(SG3, "galleries", "class.json"))
    ap.add_argument("--config", default=os.path.join(SG3, "configs", "sface_strict.json"))
    ap.add_argument("--score", type=float, default=0.5, help="SG-1 detection threshold")
    args = ap.parse_args()

    from detector import FaceDetector
    from sg2_quality_align import FaceQualityAligner
    from sg3.backends import Embedder
    from sg3.core import build_gallery

    detector = FaceDetector("yunet", score_threshold=args.score)
    # Enrolment photos are close, well-lit portraits, so quality gating has nothing to
    # do here; a rejection would only lose a student. The gate matters on classroom
    # frames, which is SG-2's own experiment.
    aligner = FaceQualityAligner({"min_face_size": 1, "max_yaw_dev": 1.0, "min_blur": 0.0,
                                  "min_contrast": 0.0, "min_brightness": 0.0,
                                  "max_brightness": 255.0, "max_abs_roll": 90.0,
                                  "refine_passes": 2, "keep_rejected_faces": True})
    cfg = json.load(open(args.config))
    cfg["model_path"] = os.path.join(SG3, cfg["model_path"])
    embedder = Embedder(cfg)

    people = sorted(d for d in os.listdir(args.source)
                    if os.path.isdir(os.path.join(args.source, d)) and not d.startswith("."))
    if not people:
        raise SystemExit(f"no per-student folders in {args.source}")
    print(f"{len(people)} identities in {args.source}\n")

    os.makedirs(args.crops, exist_ok=True)
    # The crops folder is a derived artefact, so it must mirror the source exactly.
    # Without this, renaming "001" to a real name leaves the old folder behind for
    # ever: the gallery is still right (it is built from this run's samples, not from
    # the folder), but anyone enrolling straight from the crops directory would pick
    # up identities that no longer exist.
    stale = [d for d in sorted(os.listdir(args.crops))
             if os.path.isdir(os.path.join(args.crops, d)) and d not in people]
    for d in stale:
        shutil.rmtree(os.path.join(args.crops, d))
    if stale:
        print(f"  removed {len(stale)} crop folder(s) with no matching source: "
              f"{', '.join(stale)}\n")

    samples, report, skipped = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for person in people:
            folder = os.path.join(args.source, person)
            photos = sorted(f for f in os.listdir(folder) if f.lower().endswith(IMAGE_EXT))
            kept = 0
            out_dir = os.path.join(args.crops, person)
            os.makedirs(out_dir, exist_ok=True)
            for photo in photos:
                img = load_image(os.path.join(folder, photo), tmp)
                if img is None:
                    skipped.append(f"{person}/{photo}: unreadable")
                    continue
                faces = detector.process(img, 0, 0.0)["faces"]
                if not faces:
                    skipped.append(f"{person}/{photo}: no face found")
                    continue
                # several faces = someone in the background; the subject is the biggest
                face = max(faces, key=lambda f: f["box"][2] * f["box"][3])
                det = dict(face)
                det["bbox"] = det.pop("box")
                crop = aligner.process(img, det).get("normalized_face")
                if crop is None:
                    skipped.append(f"{person}/{photo}: alignment failed")
                    continue
                cv2.imwrite(os.path.join(out_dir, os.path.splitext(photo)[0] + ".png"), crop)
                samples.append((person, embedder.embed(crop)))
                kept += 1
            report.append((person, len(photos), kept))
            flag = "" if kept else "   <-- NOT ENROLLED"
            print(f"  {person:<24} {kept}/{len(photos)} photos enrolled{flag}")

    enrolled = sorted({sid for sid, _ in samples})
    gallery = build_gallery(samples, embedder.fingerprint, embedder.alignment)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(gallery, open(args.out, "w"), indent=1)

    print(f"\n{len(enrolled)} students enrolled from {len(samples)} photos -> "
          f"{os.path.relpath(args.out, ROOT)}")
    thin = [p for p, _, k in report if 0 < k < 2]
    if thin:
        print(f"only ONE usable photo for: {', '.join(thin)}")
        print("  (averaging two or more captures is what makes a gallery robust)")
    if skipped:
        print(f"\n{len(skipped)} photos skipped:")
        for s in skipped[:10]:
            print("   ", s)

    # How separable are these people, before any video is involved? If two students'
    # averaged embeddings are already close, no threshold can tell them apart later.
    G = np.stack([np.array(e["embedding"], dtype=np.float32) for e in gallery["identities"]])
    G /= np.linalg.norm(G, axis=1, keepdims=True)
    S = G @ G.T
    np.fill_diagonal(S, -1)
    names = [e["student_id"] for e in gallery["identities"]]
    pairs = sorted(((float(S[i, j]), names[i], names[j])
                    for i in range(len(names)) for j in range(i + 1, len(names))), reverse=True)
    print(f"\ngallery separation: mean similarity between different students "
          f"{S[S > -1].mean():.3f}")
    print("closest pairs (watch these for confusions):")
    for s, a, b in pairs[:5]:
        print(f"   {s:.3f}  {a}  vs  {b}")
    print(f"\nUse it:\n  python3 integration/live_demo.py --video <file> "
          f"--gallery {os.path.relpath(args.out, ROOT)}")


if __name__ == "__main__":
    main()
