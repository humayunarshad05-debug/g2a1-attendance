"""
build_camera_gallery.py  -  enrol students from the classroom camera itself.

Why
---
Measured (`module_sg3/weekly_work/camera_enrolment_experiment/`): phone portraits score
0.33 against classroom crops, which is the level of a *wrong* match, while crops
enrolled from the camera score 0.555 against 0.331 for impostors, with 74% rank-1. The
enrolment photographs are the wrong kind of picture for this camera.

This builds the gallery from the camera. Crops have no name attached, so enrolment is
by **seat**: a face in the same place through a lecture is one student. Each seat
becomes an identity (`SEAT_01`, ...) and a face crop per seat is written out, so a human
can put names to them in one pass - which is the only step that needs a human at all.

    # 1. enrol from a window of the lecture, and get a sheet to label
    python3 datasets/tools/build_camera_gallery.py --video integration/myclassdata.mp4 \
        --enrol_at 600 --window 180

    # 2. open seat_faces/ and fill names.csv, then rebuild with real names
    python3 datasets/tools/build_camera_gallery.py --video integration/myclassdata.mp4 \
        --enrol_at 600 --window 180 --names datasets/raw/camera_gallery/names.csv

Limits: seat position is a proxy for identity. Someone who changes seat enrols twice
under two IDs; two students closer than the clustering tolerance merge into one. Both
are visible on the label sheet, which is the point of producing it.

PRIVACY: crops and the gallery are faces and face embeddings. Everything lands under
gitignored paths. Do not commit them.
"""
import argparse
import csv
import json
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SG3 = os.path.join(ROOT, "module_sg3", "week5_sface")
sys.path.insert(0, os.path.join(ROOT, "module_sg1"))
sys.path.insert(0, os.path.join(ROOT, "module_sg2"))
sys.path.insert(0, SG3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=os.path.join(ROOT, "integration", "myclassdata.mp4"))
    ap.add_argument("--enrol_at", type=float, default=600.0, help="seconds: start of the window")
    ap.add_argument("--window", type=float, default=180.0, help="seconds of lecture to enrol from")
    ap.add_argument("--frames", type=int, default=30, help="frames sampled from that window")
    ap.add_argument("--min_crops", type=int, default=4,
                    help="a seat needs this many good crops to be enrolled")
    ap.add_argument("--names", default=None, help="CSV seat_id,name to produce a named gallery")
    ap.add_argument("--out", default=os.path.join(ROOT, "datasets", "raw", "camera_gallery"))
    ap.add_argument("--gallery", default=os.path.join(SG3, "galleries", "camera.json"))
    ap.add_argument("--config", default=os.path.join(SG3, "configs", "sface_cosine.json"))
    a = ap.parse_args()

    from detector import FaceDetector
    from sg2_quality_align import FaceQualityAligner
    from sg3.backends import Embedder
    from sg3.core import build_gallery, unit

    cfg = json.load(open(a.config))
    cfg["model_path"] = os.path.join(SG3, cfg["model_path"])
    embedder = Embedder(cfg)
    detector = FaceDetector("yunet", score_threshold=0.5)
    # Enrolment wants the BEST crops, not all of them: a blurry, half-turned face makes
    # the averaged embedding worse. So unlike the live pipeline this keeps SG-2 strict.
    aligner = FaceQualityAligner({"min_face_size": 24, "max_yaw_dev": 0.30, "min_blur": 30.0,
                                  "min_contrast": 15.0, "refine_passes": 2})

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"could not open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    stride = max(1, int(a.window * fps / a.frames))
    print(f"enrolling from {a.enrol_at/60:.1f}-{(a.enrol_at+a.window)/60:.1f} min "
          f"({a.frames} frames, SG-2 strict)\n")

    seats, centres, counts = [], [], []        # seats[i] = list of (embedding, crop)
    tol = None
    for i in range(a.frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.enrol_at * fps) + i * stride)
        ok, img = cap.read()
        if not ok:
            break
        faces = detector.process(img, i, 0.0)["faces"]
        if tol is None and faces:
            tol = 0.6 * float(np.median([f["box"][2] for f in faces]))
        for f in faces:
            d = dict(f)
            d["bbox"] = d.pop("box")
            r = aligner.process(img, d)
            crop = r.get("normalized_face")
            if crop is None:
                continue
            x, y, w, h = f["box"]
            c = np.array([x + w / 2.0, y + h / 2.0])
            best, best_d = None, tol or 25.0
            for j, cc in enumerate(centres):
                dist = float(np.linalg.norm(c - cc))
                if dist < best_d:
                    best, best_d = j, dist
            if best is None:
                centres.append(c)
                counts.append(1)
                seats.append([])
                best = len(centres) - 1
            else:
                counts[best] += 1
                centres[best] = centres[best] + (c - centres[best]) / counts[best]
            seats[best].append((np.array(unit(embedder.embed(crop)), dtype=np.float32), crop))
    cap.release()

    good = [i for i, s in enumerate(seats) if len(s) >= a.min_crops]
    print(f"  {len(seats)} seats seen, {len(good)} with >= {a.min_crops} good crops\n")
    if not good:
        raise SystemExit("no seat had enough usable crops - try a longer --window")

    # optional name map from a previous run
    name_of = {}
    if a.names:
        with open(a.names, newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get("name", "").strip():
                    name_of[row["seat_id"].strip()] = row["name"].strip()
        print(f"  {len(name_of)} seats named from {os.path.basename(a.names)}\n")

    os.makedirs(os.path.join(a.out, "seat_faces"), exist_ok=True)
    samples, rows = [], []
    for n, idx in enumerate(good, 1):
        seat_id = f"SEAT_{n:02d}"
        ident = name_of.get(seat_id, seat_id)
        crops = seats[idx]
        for emb, _ in crops:
            samples.append((ident, emb.tolist()))
        # the sharpest crop is the one a human will recognise fastest
        sheet = max(crops, key=lambda ec: cv2.Laplacian(ec[1], cv2.CV_64F).var())[1]
        cv2.imwrite(os.path.join(a.out, "seat_faces", f"{seat_id}.png"),
                    cv2.resize(sheet, (224, 224), interpolation=cv2.INTER_CUBIC))
        rows.append({"seat_id": seat_id, "name": name_of.get(seat_id, ""),
                     "crops": len(crops),
                     "x": int(centres[idx][0]), "y": int(centres[idx][1])})
        print(f"  {seat_id}  {len(crops):3d} crops  at ({rows[-1]['x']:4d},{rows[-1]['y']:4d})"
              f"  {name_of.get(seat_id, '')}")

    names_csv = os.path.join(a.out, "names.csv")
    if not a.names or not os.path.exists(names_csv):
        with open(names_csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["seat_id", "name", "crops", "x", "y"])
            w.writeheader()
            w.writerows(rows)

    gallery = build_gallery(samples, embedder.fingerprint, embedder.alignment)
    os.makedirs(os.path.dirname(a.gallery), exist_ok=True)
    json.dump(gallery, open(a.gallery, "w"), indent=1)

    # a contact sheet makes naming 25 people a two-minute job instead of a chore
    faces = [cv2.imread(os.path.join(a.out, "seat_faces", f"{r['seat_id']}.png")) for r in rows]
    cols = 6
    tiles = []
    for i in range(0, len(faces), cols):
        row = faces[i:i + cols]
        for j, im in enumerate(row):
            cv2.rectangle(im, (0, 0), (223, 223), (40, 40, 40), 2)
            cv2.rectangle(im, (0, 196), (223, 223), (0, 0, 0), -1)
            cv2.putText(im, rows[i + j]["seat_id"], (8, 216), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, (255, 255, 255), 1, cv2.LINE_AA)
        while len(row) < cols:
            row.append(np.zeros_like(faces[0]))
        tiles.append(cv2.hconcat(row))
    cv2.imwrite(os.path.join(a.out, "label_sheet.png"), cv2.vconcat(tiles))

    print(f"\n{len(good)} identities from {len(samples)} crops -> "
          f"{os.path.relpath(a.gallery, ROOT)}")
    print(f"label sheet  -> {os.path.relpath(os.path.join(a.out, 'label_sheet.png'), ROOT)}")
    print(f"names file   -> {os.path.relpath(names_csv, ROOT)}")
    if not name_of:
        print("\nNext: open the label sheet, write a name next to each SEAT_xx in names.csv,")
        print("      then rerun this with --names to get a gallery with real names.")
    print(f"\nRun it:\n  python3 integration/live_demo.py --video {os.path.relpath(a.video, ROOT)} "
          f"--gallery {os.path.relpath(a.gallery, ROOT)} --sg3_config "
          f"module_sg3/week5_sface/configs/sface_cosine.json")


if __name__ == "__main__":
    main()
