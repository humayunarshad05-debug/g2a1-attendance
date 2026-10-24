"""
make_demo_images.py  -  annotated before/after images for the demo and the report.

    python module_sg1/make_demo_images.py --frame datasets/raw/cr29_2026-10-06/frames/frame_0003.png \
        --gt datasets/raw/cr29_2026-10-06/gt.json --frame_id 3

Writes, next to the frame in a `demo/` folder:
    <stem>_haar.jpg / _yunet.jpg / _scrfd.jpg   one detector each, boxes + landmarks
    <stem>_compare.jpg                          all three stacked, with a score caption

PRIVACY: these images show identifiable classmates, so they are written under
datasets/raw/ which is gitignored. Show them on screen at the demo; do not commit
them, and do not put them in a slide deck that leaves the team.
"""
import argparse
import json
import os
import sys
import time

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from detector import FaceDetector  # noqa: E402

MODES = [("Haar (Week 4 baseline)", dict(mode="haar")),
         ("YuNet @0.5 (chosen)", dict(mode="yunet", score_threshold=0.5)),
         ("SCRFD-10GF @0.5", dict(mode="scrfd", score_threshold=0.5))]


def annotate(img, faces, gt_boxes, title, ms):
    vis = img.copy()
    for g in gt_boxes:                                    # ground truth = thin grey
        x, y, w, h = g
        cv2.rectangle(vis, (x, y), (x + w, y + h), (160, 160, 160), 2)
    for f in faces:                                       # detections = green
        x, y, w, h = f["box"]
        cv2.rectangle(vis, (x, y), (x + w, y + h), (60, 220, 60), 3)
        for px, py in (f["landmarks"] or []):
            cv2.circle(vis, (int(px), int(py)), 2, (40, 40, 230), -1)
    bar = f"{title}   {len(faces)} detections / {len(gt_boxes)} ground-truth faces   {ms:.0f} ms"
    cv2.rectangle(vis, (0, 0), (vis.shape[1], 54), (0, 0, 0), -1)
    cv2.putText(vis, bar, (14, 36), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2, cv2.LINE_AA)
    return vis


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True)
    ap.add_argument("--gt", default=None)
    ap.add_argument("--frame_id", type=int, default=0)
    ap.add_argument("--width", type=int, default=1600, help="width of each saved image")
    a = ap.parse_args()

    img = cv2.imread(a.frame)
    if img is None:
        raise SystemExit(f"could not read {a.frame}")
    gt_boxes = []
    if a.gt:
        for rec in json.load(open(a.gt)):
            if rec["frame_id"] == a.frame_id:
                gt_boxes = [p["box"] for p in rec["people"] if not p.get("ignore")]

    out_dir = os.path.join(os.path.dirname(os.path.dirname(a.frame)), "demo")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.frame))[0]

    panels = []
    for title, kw in MODES:
        try:
            det = FaceDetector(**kw)
        except Exception as e:
            print(f"  skip {title}: {e}")
            continue
        t0 = time.perf_counter()
        faces = det.process(img, a.frame_id, 0.0)["faces"]
        ms = (time.perf_counter() - t0) * 1000
        vis = annotate(img, faces, gt_boxes, title, ms)
        s = a.width / vis.shape[1]
        vis = cv2.resize(vis, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        name = kw["mode"]
        cv2.imwrite(os.path.join(out_dir, f"{stem}_{name}.jpg"), vis, [cv2.IMWRITE_JPEG_QUALITY, 90])
        panels.append(vis)
        print(f"  {title:24s} {len(faces):3d} detections  {ms:6.0f} ms -> {stem}_{name}.jpg")

    if panels:
        stacked = cv2.vconcat(panels)
        path = os.path.join(out_dir, f"{stem}_compare.jpg")
        cv2.imwrite(path, stacked, [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(f"\ngrey = ground truth, green = detection, red dots = landmarks\n-> {path}")
    print("These images show identifiable people: gitignored on purpose, do not commit.")


if __name__ == "__main__":
    main()
