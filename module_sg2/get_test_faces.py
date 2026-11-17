"""
get_test_faces.py  -  assemble the face images SG2's experiments run on.

Two sources, in order of preference:

  --enrollment   OUR OWN enrollment photos (Class Dataset/<Name>/), cropped
                 to the face by YuNet. This is the right source: they are the actual
                 people the system must handle, and they need no network.
  --samples      a few public sample photos, for someone who has not got the dataset
                 yet and just wants the experiment to run.

    python get_test_faces.py --enrollment          # -> test_data/
    python get_test_faces.py --enrollment --n 20

PRIVACY: test_data/ holds croppped faces of real classmates. It is gitignored along
with everything else under module_sg2/test_data/ - do not commit it, and delete it
when the experiment is done.
"""
import argparse
import os
import shutil
import sys
import tempfile

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(ROOT, "Class Dataset")      # one folder per student
OUT = os.path.join(HERE, "test_data")
SAMPLES = [
    ("sample_t1.jpg", "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/lena.jpg"),
    ("sample_t2.jpg", "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg"),
]


def from_enrollment(n, margin=0.35):
    sys.path.insert(0, HERE)
    from mock_sg1 import from_yunet
    if not os.path.isdir(SOURCE):
        raise SystemExit(f"{SOURCE} not found - it holds one folder per student")
    # The dataset is one folder per student now, so walk it instead of a flat directory.
    # HEIC needs converting; macOS ships sips, which build_named_gallery.py also uses.
    names = []
    for person in sorted(os.listdir(SOURCE)):
        d = os.path.join(SOURCE, person)
        if os.path.isdir(d):
            names += [os.path.join(person, f) for f in sorted(os.listdir(d))
                      if f.lower().endswith((".jpg", ".png", ".heic", ".heif"))]
    names = names[:n]
    kept = 0
    for name in names:
        src = os.path.join(SOURCE, name)
        if src.lower().endswith((".heic", ".heif")):
            import shutil as _sh, subprocess as _sp, tempfile as _tf
            if not _sh.which("sips"):
                print(f"  skip {name}: HEIC needs macOS sips")
                continue
            tmp = os.path.join(tempfile.gettempdir(), "sg2_" + os.path.basename(name) + ".jpg")
            _sp.run(["sips", "-s", "format", "jpeg", "-Z", "1600", src, "--out", tmp],
                    check=True, capture_output=True)
            src = tmp
        img = cv2.imread(src)
        faces = from_yunet(img)
        if len(faces) != 1:                      # ambiguous source -> skip, do not guess
            print(f"  skip {name}: {len(faces)} faces")
            continue
        x, y, w, h = faces[0]["bbox"]
        mx, my = int(w * margin), int(h * margin)
        x0, y0 = max(0, x - mx), max(0, y - my)
        x1, y1 = min(img.shape[1], x + w + mx), min(img.shape[0], y + h + my)
        cv2.imwrite(os.path.join(OUT, f"face_{kept:03d}.jpg"), img[y0:y1, x0:x1],
                    [cv2.IMWRITE_JPEG_QUALITY, 95])
        kept += 1
    print(f"{kept} faces -> {OUT}")
    return kept


def from_samples():
    import urllib.request
    for name, url in SAMPLES:
        dst = os.path.join(OUT, name)
        if os.path.exists(dst):
            continue
        try:
            with urllib.request.urlopen(url, timeout=30) as r, open(dst, "wb") as f:
                shutil.copyfileobj(r, f)
            print(f"  {name}")
        except Exception as e:
            print(f"  could not fetch {name}: {e}")
    return len(os.listdir(OUT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enrollment", action="store_true", help="use our own enrollment photos (preferred)")
    ap.add_argument("--samples", action="store_true", help="download a couple of public sample photos")
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.samples:
        from_samples()
    else:
        from_enrollment(a.n)
    print("Next:  python run_experiment.py --images test_data")


if __name__ == "__main__":
    main()
