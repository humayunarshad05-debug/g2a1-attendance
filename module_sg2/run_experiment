"""Week 5 controlled experiment for SG2.

IDEA (simple version): take clean face photos, then damage them ON PURPOSE in known ways
(rotate, blur, darken, shrink...). Because WE made the damage, we know the right answer
("this face is good" / "this face is bad", "this face is rotated 30 degrees").
Then we run every SG2 configuration on exactly the same images and count how often it is right.

Each source face produces these variants (label = what SG2 SHOULD do):
    clean              GOOD   untouched
    rot-30 rot-15 rot+15 rot+30 rot+45   GOOD   tilted head -> must be rotated back, not rejected
    mild_blur          GOOD   slight blur (sigma 1)
    mild_dark          GOOD   room a bit darker (x0.6)
    blur_s3, blur_s6   BAD    strong motion/focus blur
    tiny               BAD    face only ~22 px wide (student very far away)
    dark               BAD    almost black (x0.15)
    overexposed        BAD    washed out
    low_contrast       BAD    flat/grey

Measured per configuration:
    good_accept_%   good faces accepted          (high = few false rejections)
    bad_reject_%    bad faces rejected           (high = junk does not reach SG3)
    balanced_acc_%  average of the two
    roll_err_deg    after alignment, how tilted are the eyes still? (0 = perfect; uses true landmarks)
    nme_%           landmark error vs the standard 112x112 template (lower = better aligned)
    consistency     similarity (NCC) between the processed rotated face and the processed clean
                    face of the same person (1.0 = identical; shows rotation is undone for SG3)
    lm_found_%      how often SG2 found eyes/landmarks
    ms_per_face     processing time on this computer

Usage:
    python run_experiment.py --images test_data            (folder of photos with faces)
    python run_experiment.py --images test_data --max-faces 200
Writes results/week5_results.md, results/week5_results.csv, results/per_variant.csv,
results/blur_threshold_sweep.csv and results/examples.jpg
"""
import argparse
import csv
import glob
import json
import math
import os

import cv2
import numpy as np

from sg2_quality_align import ARCFACE_TEMPLATE_112, FaceQualityAligner, transform_points

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

VARIANTS = [  # (name, label_is_good)
    ("clean", True), ("rot-30", True), ("rot-15", True), ("rot+15", True), ("rot+30", True),
    ("rot+45", True), ("mild_blur", True), ("mild_dark", True),
    ("blur_s3", False), ("blur_s6", False), ("tiny", False), ("dark", False),
    ("overexposed", False), ("low_contrast", False)]


def sg1_detect_landmarks(det, img, bbox):
    """Realistic SG1: run the detector on the (damaged) image and take the face nearest the true box."""
    det.setInputSize((img.shape[1], img.shape[0]))
    _, faces = det.detect(img)
    x, y, w, h = bbox
    best, bd = None, (0.5 * max(w, h)) ** 2
    for f in faces if faces is not None else []:
        d = (f[0] + f[2] / 2 - x - w / 2) ** 2 + (f[1] + f[3] / 2 - y - h / 2) ** 2
        if d < bd:
            best, bd = f, d
    return None if best is None else best[4:14].reshape(5, 2).tolist()


def yaw_dev(lm):
    e = lm[1] - lm[0]
    return abs(float((lm[2] - lm[0]) @ e) / float(e @ e) - 0.5)


def find_seed_faces(images_dir, max_faces, min_size=60, max_yaw=0.15):
    """Use YuNet (mock SG1) to find clear faces + 5 true landmarks in the source photos."""
    model = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")
    det = cv2.FaceDetectorYN.create(model, "", (320, 320), 0.85, 0.3, 50)
    seeds = []
    files = sorted(sum([glob.glob(os.path.join(images_dir, e)) for e in ("*.jpg", "*.jpeg", "*.png")], []))
    for f in files:
        img = cv2.imread(f)
        if img is None:
            continue
        det.setInputSize((img.shape[1], img.shape[0]))
        _, faces = det.detect(img)
        for fc in faces if faces is not None else []:
            if min(fc[2], fc[3]) < min_size or yaw_dev(fc[4:14].reshape(5, 2)) > max_yaw:
                continue  # only clear, roughly frontal faces can be trusted as "GOOD" sources
            seeds.append({"file": os.path.basename(f), "img": img,
                          "bbox": fc[:4].astype(np.float64), "lm": fc[4:14].reshape(5, 2).astype(np.float64)})
            if len(seeds) >= max_faces:
                return seeds
    return seeds


def make_variant(seed, name):
    """Returns (image, bbox, true_landmarks) for one damaged version of a seed face."""
    img, (x, y, w, h), lm = seed["img"], seed["bbox"], seed["lm"]
    cx, cy = x + w / 2, y + h / 2
    if name.startswith("rot"):
        deg = float(name[3:])
        M = cv2.getRotationMatrix2D((cx, cy), deg, 1.0)
        out = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)
        return out, (x, y, w, h), transform_points(M, lm)   # detector box stays roughly the same
    if name == "tiny":
        s = 22.0 / w
        out = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        return out, (x * s, y * s, w * s, h * s), lm * s
    out = img.astype(np.float32)
    if name == "mild_blur":
        out = cv2.GaussianBlur(out, (0, 0), 1.0)
    elif name == "blur_s3":
        out = cv2.GaussianBlur(out, (0, 0), 3.0 * w / 112)
    elif name == "blur_s6":
        out = cv2.GaussianBlur(out, (0, 0), 6.0 * w / 112)
    elif name == "mild_dark":
        out = out * 0.6
    elif name == "dark":
        out = out * 0.15
    elif name == "overexposed":
        out = out * 2.2 + 90
    elif name == "low_contrast":
        out = 128 + (out - out.mean()) * 0.12
    return np.clip(out, 0, 255).astype(np.uint8), (x, y, w, h), lm


def ncc(a, b):
    a = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    b = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(np.float32)
    S = a.shape[0]
    c0, c1 = int(S * 0.15), int(S * 0.85)
    a, b = a[c0:c1, c0:c1].ravel(), b[c0:c1, c0:c1].ravel()
    a, b = a - a.mean(), b - b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def run_config(cfg_path, seeds, give_true_landmarks):
    """give_true_landmarks=True means SG1 passes its own 5 landmarks (detected on the same image)."""
    sg2 = FaceQualityAligner(cfg_path)
    sg1 = cv2.FaceDetectorYN.create(os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx"),
                                    "", (320, 320), 0.5, 0.3, 50)
    sg2.cfg["keep_rejected_faces"] = True
    S = sg2.cfg["output_size"]
    tmpl = ARCFACE_TEMPLATE_112 * (S / 112.0)
    rows = []
    for si, seed in enumerate(seeds):
        clean_face = None
        for vname, good in VARIANTS:
            img, bbox, lm = make_variant(seed, vname)
            det = {"face_id": si, "bbox": list(bbox), "confidence": 0.99}
            if give_true_landmarks:
                lms = sg1_detect_landmarks(sg1, img, bbox)
                if lms is not None:
                    det["landmarks"] = lms
            r = sg2.process(img, det)
            M = np.array(r["alignment"]["matrix"])
            mapped = transform_points(M, lm)              # where the TRUE landmarks ended up
            roll_err = abs(math.degrees(math.atan2(mapped[1, 1] - mapped[0, 1], mapped[1, 0] - mapped[0, 0])))
            iod = np.linalg.norm(tmpl[0] - tmpl[1])
            nme = float(np.mean(np.linalg.norm(mapped - tmpl, axis=1)) / iod * 100)
            if vname == "clean":
                clean_face = r["normalized_face"]
            cons = ncc(r["normalized_face"], clean_face) if (vname.startswith("rot") and clean_face is not None) else None
            q = r["quality"]
            rows.append({"seed": si, "variant": vname, "good": good, "accepted": r["accepted"],
                         "reasons": "|".join(r["reject_reasons"]), "roll_err": roll_err, "nme": nme,
                         "consistency": cons, "lm_found": q["landmarks_found"],
                         "lm_method": r["alignment"]["landmark_method"], "ms": r["processing_ms"],
                         "q": q, "face": r["normalized_face"]})
    return sg2, rows


def summarize(name, rows):
    good = [r for r in rows if r["good"]]
    bad = [r for r in rows if not r["good"]]
    ga = 100 * np.mean([r["accepted"] for r in good])
    br = 100 * np.mean([not r["accepted"] for r in bad])
    rot = [r for r in good if r["variant"] != "clean"]
    cons = [r["consistency"] for r in rows if r["consistency"] is not None]
    return {"config": name, "good_accept_%": round(ga, 1), "bad_reject_%": round(br, 1),
            "balanced_acc_%": round((ga + br) / 2, 1),
            "roll_err_deg": round(float(np.mean([r["roll_err"] for r in good])), 2),
            "roll_err_rotated_deg": round(float(np.mean([r["roll_err"] for r in rot])), 2),
            "nme_%": round(float(np.mean([r["nme"] for r in good])), 1),
            "consistency": round(float(np.mean(cons)), 3) if cons else None,
            "lm_found_%": round(100 * np.mean([r["lm_found"] for r in good]), 1),
            "ms_per_face": round(float(np.median([r["ms"] for r in rows[1:]])), 2)}


def blur_sweep(sg2, rows, thresholds):
    out = []
    for t in thresholds:
        sg2.cfg["min_blur"] = t
        acc = [len(sg2.decide(r["q"])) == 0 for r in rows]
        good = [a for a, r in zip(acc, rows) if r["good"]]
        blurbad = [a for a, r in zip(acc, rows) if r["variant"] in ("blur_s3", "blur_s6")]
        allbad = [a for a, r in zip(acc, rows) if not r["good"]]
        out.append({"min_blur": t, "good_accept_%": round(100 * np.mean(good), 1),
                    "blurry_reject_%": round(100 * (1 - np.mean(blurbad)), 1),
                    "all_bad_reject_%": round(100 * (1 - np.mean(allbad)), 1)})
    return out


def md_table(dicts):
    keys = list(dicts[0].keys())
    lines = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    for d in dicts:
        lines.append("| " + " | ".join(str(d[k]) for k in keys) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default=os.path.join(HERE, "test_data"))
    ap.add_argument("--max-faces", type=int, default=150)
    a = ap.parse_args()
    os.makedirs(RES, exist_ok=True)

    seeds = find_seed_faces(a.images, a.max_faces)
    print(f"{len(seeds)} source faces x {len(VARIANTS)} variants = {len(seeds) * len(VARIANTS)} test faces")
    if not seeds:
        print("No clear faces found. Put photos in", a.images, "or run get_test_faces.py")
        return

    configs = [  # (label, config file, does SG1 give landmarks?)
        ("A_baseline_crop_only", "configs/A_baseline_crop_only.json", False),
        ("B_haar_eyes_align", "configs/B_haar_eyes_align.json", False),
        ("C_yunet_roi_align", "configs/C_yunet_roi_align.json", False),
        ("D_sg1_landmarks_align", "configs/D_sg1_landmarks_align.json", True),
        ("E_sg1_landmarks_refined", "configs/E_sg1_landmarks_refined.json", True),
    ]
    summaries, per_variant, all_rows = [], [], {}
    for label, path, give in configs:
        sg2, rows = run_config(os.path.join(HERE, path), seeds, give)
        all_rows[label] = (sg2, rows)
        s = {k: (float(v) if isinstance(v, np.floating) else v) for k, v in summarize(label, rows).items()}
        summaries.append(s)
        print(s)
        pv = {"config": label}
        for vname, _ in VARIANTS:
            pv[vname] = round(100 * np.mean([r["accepted"] for r in rows if r["variant"] == vname]), 0)
        per_variant.append(pv)

    # selection rule: alignment must really work (rotated faces left < 5 deg tilted on average);
    # among those, best balanced accuracy, then lowest landmark error, then fastest
    ok = [s for s in summaries if s["roll_err_rotated_deg"] < 5.0] or summaries
    best = sorted(ok, key=lambda s: (-s["balanced_acc_%"], s["nme_%"], s["ms_per_face"]))[0]["config"]
    sg2b, rowsb = all_rows[best]
    sweep = blur_sweep(sg2b, rowsb, [20, 40, 60, 80, 120, 160])

    # reject-reason counts for the best config
    reasons = {}
    for r in rowsb:
        for x in filter(None, r["reasons"].split("|")):
            reasons[x] = reasons.get(x, 0) + 1

    for fname, data in [("week5_results.csv", summaries), ("per_variant.csv", per_variant),
                        ("blur_threshold_sweep.csv", sweep)]:
        with open(os.path.join(RES, fname), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    with open(os.path.join(RES, "week5_results.md"), "w") as f:
        f.write("# SG2 Week 5 Results\n\n")
        f.write(f"Source faces: {len(seeds)} | variants per face: {len(VARIANTS)} | "
                f"total test faces per config: {len(seeds) * len(VARIANTS)}\n\n")
        f.write("## Configuration comparison (same images, same thresholds)\n\n" + md_table(summaries) + "\n\n")
        f.write("## Accept rate (%) per variant (GOOD variants should be ~100, BAD ~0)\n\n" + md_table(per_variant) + "\n\n")
        f.write(f"## Blur threshold sweep (config {best})\n\n" + md_table(sweep) + "\n\n")
        f.write(f"## Reject reasons ({best})\n\n```\n{json.dumps(reasons, indent=2)}\n```\n\n")
        f.write(f"Selected (rule: rotated-face residual roll < 5 deg, then best balanced accuracy, "
                f"then lowest NME, then fastest): **{best}**\n")

    # example sheet: one seed, every variant, baseline vs best
    seed0 = [r for r in all_rows["A_baseline_crop_only"][1] if r["seed"] == 0]
    seedb = [r for r in rowsb if r["seed"] == 0]
    def strip(rs):
        tiles = []
        for r in rs:
            t = cv2.resize(r["face"], (96, 96))
            col = (0, 200, 0) if r["accepted"] else (0, 0, 255)
            t = cv2.copyMakeBorder(t, 3, 16, 3, 3, cv2.BORDER_CONSTANT, value=col)
            cv2.putText(t, r["variant"], (3, t.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 255), 1)
            tiles.append(t)
        return np.hstack(tiles)
    cv2.imwrite(os.path.join(RES, "examples.jpg"), np.vstack([strip(seed0), strip(seedb)]))
    print("\nBest:", best, "\nWrote results to", RES)


if __name__ == "__main__":
    main()
