"""
demo_sg2.py  -  VISUAL demo of SG-2 for the lab (Quality + Alignment).

Run (from repo root):
    python interfaces/make_mock_data.py     # only needed once
    python module_sg2/demo_sg2.py

Creates module_sg2/demo_output/sg2_demo.png showing:
  PART A - one mock classroom frame: every face SG-1 found, and SG-2's decision
           (ACCEPTED, or REJECTED + reason) with its measurements.
  PART B - alignment: a TILTED face goes in, a STRAIGHT 112x112 face comes out.
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from quality_align import FaceQualityAligner  # noqa: E402

MOCK = os.path.join(ROOT, "interfaces", "mock")
OUT = os.path.join(HERE, "demo_output")
CELL = 160
FONT = cv2.FONT_HERSHEY_SIMPLEX


def crop(img, box, size=CELL):
    x, y, w, h = [int(v) for v in box]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.shape[1], x + w), min(img.shape[0], y + h)
    return cv2.resize(img[y0:y1, x0:x1], (size, size), interpolation=cv2.INTER_NEAREST)


def label(img, lines, color=(0, 0, 0), start=18, size=0.45):
    for i, t in enumerate(lines):
        cv2.putText(img, t, (6, start + 18 * i), FONT, size, color, 1, cv2.LINE_AA)


def main():
    if not os.path.exists(os.path.join(MOCK, "sg1_output.json")):
        raise SystemExit("Run first:  python interfaces/make_mock_data.py")
    os.makedirs(OUT, exist_ok=True)
    q = FaceQualityAligner()

    # ---------------- PART A: decisions on one frame ----------------
    fid = 12
    frame = cv2.imread(os.path.join(MOCK, "frames", f"frame_{fid:03d}.png"))
    faces = json.load(open(os.path.join(MOCK, "sg1_output.json")))[fid]["faces"]
    rows = []
    print(f"PART A - frame {fid}: {len(faces)} faces from SG-1\n")
    for face in faces:
        res = q.process(frame, face)
        d = res["quality_details"]
        left = crop(frame, face["box"])
        right = (cv2.resize(res["aligned_face"], (CELL, CELL)) if res["accepted"]
                 else np.full((CELL, CELL, 3), 235, np.uint8))
        if not res["accepted"]:
            cv2.line(right, (20, 20), (CELL - 20, CELL - 20), (0, 0, 200), 3)
            cv2.line(right, (CELL - 20, 20), (20, CELL - 20), (0, 0, 200), 3)
        info = np.full((CELL, 330, 3), 255, np.uint8)
        ok = res["accepted"]
        label(info, ["ACCEPTED" if ok else f"REJECTED: {res['reject_reason']}"],
              (0, 140, 0) if ok else (0, 0, 200), size=0.6, start=24)
        label(info, [f"face width : {d['face_width']:.0f} px   (min 40)",
                     f"blur       : {d['blur']:.0f}   (min 100)",
                     f"brightness : {d['brightness']:.0f}   (40-220)",
                     f"yaw ratio  : {d['yaw_ratio']}   (max 0.35)",
                     f"quality    : {res['quality_score']}"], start=56)
        rows.append(np.hstack([left, np.full((CELL, 8, 3), 255, np.uint8), right, info]))
        print(f"  face {face['face_id']}: {'ACCEPTED' if ok else 'REJECTED (' + res['reject_reason'] + ')'}"
              f"  width={d['face_width']:.0f}  blur={d['blur']:.0f}  bright={d['brightness']:.0f}"
              f"  quality={res['quality_score']}")
    header = np.full((40, rows[0].shape[1], 3), 255, np.uint8)
    label(header, ["PART A: SG-1 face crop  |  SG-2 aligned output  |  decision"], size=0.6, start=26)
    part_a = np.vstack([header] + [np.vstack([r, np.full((6, r.shape[1], 3), 255, np.uint8)]) for r in rows])

    # ---------------- PART B: alignment straightens a tilted face ----------------
    e = json.load(open(os.path.join(MOCK, "enrollment", "enrollment.json")))[0]
    img = cv2.imread(os.path.join(MOCK, e["image"]))
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 25, 1.0)            # tilt the head by 25 degrees
    tilted = cv2.warpAffine(img, M, (w, h), borderValue=(185, 185, 185))
    lms = np.hstack([np.array(e["landmarks"], np.float32), np.ones((5, 1), np.float32)]) @ M.T
    tilted_show = tilted.copy()
    for (x, y) in lms:
        cv2.circle(tilted_show, (int(x), int(y)), 4, (0, 200, 0), -1)
    res = q.process(tilted, {"face_id": 0, "box": [30, 30, 160, 160], "landmarks": lms.tolist()})
    aligned = res["aligned_face"]
    ali_show = cv2.resize(aligned, (CELL, CELL))
    s = CELL / 112.0
    from quality_align import ARCFACE_TEMPLATE
    for (x, y) in ARCFACE_TEMPLATE:
        cv2.circle(ali_show, (int(x * s), int(y * s)), 4, (0, 200, 0), -1)
    left = cv2.resize(tilted_show, (CELL, CELL))
    arrow = np.full((CELL, 90, 3), 255, np.uint8)
    cv2.arrowedLine(arrow, (10, CELL // 2), (80, CELL // 2), (0, 0, 0), 3, tipLength=0.3)
    note = np.full((CELL, part_a.shape[1] - 2 * CELL - 90, 3), 255, np.uint8)
    label(note, ["IN: head tilted 25 deg",
                 "green dots = 5 landmarks",
                 "(eyes, nose, mouth)",
                 "",
                 "OUT: rotated + scaled",
                 "to fixed positions,",
                 "112x112, eyes level"], start=24, size=0.5)
    header_b = np.full((40, part_a.shape[1], 3), 255, np.uint8)
    label(header_b, ["PART B: alignment (tilted in -> straight out)"], size=0.6, start=26)
    part_b = np.vstack([header_b, np.hstack([left, arrow, ali_show, note])])

    page = np.vstack([part_a, np.full((20, part_a.shape[1], 3), 255, np.uint8), part_b])
    path = os.path.join(OUT, "sg2_demo.png")
    cv2.imwrite(path, page)
    print(f"\nPART B - tilted face aligned: accepted={res['accepted']}")
    print(f"\nSaved picture: {os.path.relpath(path, ROOT)}   <- open this to show sir")


if __name__ == "__main__":
    main()
