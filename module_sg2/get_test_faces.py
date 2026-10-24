"""
get_test_faces.py  -  assemble the face images SG2's experiments run on.

Two sources, in order of preference:

  --enrollment   OUR OWN enrollment photos (datasets/raw/enrollment/images), cropped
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

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENROLL = os.path.join(ROOT, "datasets", "raw", "enrollment", "images")
OUT = os.path.join(HERE, "test_data")
SAMPLES = [
    ("sample_t1.jpg", "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/lena.jpg"),
    ("sample_t2.jpg", "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg"),
]


def from_enrollment(n, margin=0.35):
    sys.path.insert(0, HERE)
    from mock_sg1 import from_yunet
    if not os.path.isdir(ENROLL):
        raise SystemExit(f"{ENROLL} not found\n"
                         "  build it first: python datasets/tools/prepare_enrollment.py "
                         "--input 'Class Dataset' --out datasets/raw/enrollment")
    names = sorted(f for f in os.listdir(ENROLL) if f.lower().endswith((".jpg", ".png")))[:n]
    kept = 0
    for name in names:
        img = cv2.imread(os.path.join(ENROLL, name))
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
