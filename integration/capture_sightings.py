"""
capture_sightings.py - run the pipeline over a video and photograph every
recognised face, then collect the evidence into a PDF.

    python integration/capture_sightings.py --video "CR # 29 ....mp4" \
        --every 25 --gallery module_sg3/week5_sface/galleries/class.json

For each frame it runs SG-1 detect -> SG-2 quality/align -> SG-3 recognise.
Whenever SG-3 returns a name, it writes:
  * a crop of that face,
  * the whole frame with the face boxed (so you can see where in the room),
  * a row in sightings.json (name, frame, timestamp, confidence, box).

Output goes to integration/output/sightings/ (gitignored, because these are
photographs of real people).  Nothing here changes the pipeline itself.
"""
import argparse
import json
import os
import sys
import time

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "integration"))
for sub in ["module_sg1", "module_sg2", "module_sg3", "module_sg4", "module_sg5", "interfaces"]:
    sys.path.insert(0, os.path.join(ROOT, sub))

from detector import FaceDetector                     # noqa: E402
from sg2_quality_align import FaceQualityAligner      # noqa: E402
from run_pipeline import as_sg2_detection, sg2_to_v1  # noqa: E402


def safe(name):
    return "".join(c if c.isalnum() else "_" for c in name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--gallery", default=os.path.join(
        ROOT, "module_sg3", "week5_sface", "galleries", "class.json"))
    ap.add_argument("--sg3_config", default=os.path.join(
        ROOT, "module_sg3", "week5_sface", "configs", "sface_strict.json"))
    ap.add_argument("--every", type=int, default=25)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--score", type=float, default=0.5)
    ap.add_argument("--min_conf", type=float, default=0.0,
                    help="extra floor on top of SG-3's own threshold")
    ap.add_argument("--out", default=os.path.join(ROOT, "integration", "output", "sightings"))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.join(args.out, "crops"), exist_ok=True)
    os.makedirs(os.path.join(args.out, "frames"), exist_ok=True)

    detector = FaceDetector("yunet", score_threshold=args.score)
    aligner = FaceQualityAligner(None)
    sys.path.insert(0, os.path.join(ROOT, "module_sg3", "week5_sface"))
    from sg3.team_adapter import TeamFaceRecognizer     # noqa: E402
    recognizer = TeamFaceRecognizer(args.sg3_config, args.gallery)

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit("Could not open " + args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    start = int(args.start * fps)

    sightings = []
    n_frames = n_faces = n_accepted = 0
    t_start = time.perf_counter()
    i = 0
    while True:
        if args.max_frames and i >= args.max_frames:
            break
        src = start + i * max(1, args.every)
        if total_frames and src >= total_frames:
            break
        cap.set(cv2.CAP_PROP_POS_FRAMES, src)
        ok, frame = cap.read()
        if not ok:
            break
        ts = round(src / fps, 2)
        det = detector.process(frame, src, ts)
        n_frames += 1
        hits_this_frame = []
        for face in det["faces"]:
            n_faces += 1
            q = sg2_to_v1(aligner.process(frame, as_sg2_detection(face), frame_id=src))
            if not q["accepted"]:
                continue
            n_accepted += 1
            r = recognizer.process(face["face_id"], q["aligned_face"])
            sid, conf = r["student_id"], float(r["confidence"])
            # SG-3 returns the literal "UNKNOWN" when the best match is below
            # its own threshold - that is not a sighting of anybody.
            if not sid or sid == "UNKNOWN" or conf < args.min_conf:
                continue
            x, y, w, h = [int(v) for v in face["box"]]
            pad = int(0.35 * max(w, h))
            H, W = frame.shape[:2]
            x0, y0 = max(0, x - pad), max(0, y - pad)
            x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
            tag = f"{safe(sid)}_f{src}_{len(sightings)}"
            crop_path = os.path.join(args.out, "crops", tag + ".jpg")
            cv2.imwrite(crop_path, frame[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 92])
            hits_this_frame.append((sid, conf, (x, y, w, h), tag))
            sightings.append({"student_id": sid, "confidence": round(conf, 4),
                              "frame": src, "timestamp": ts,
                              "box": [x, y, w, h],
                              "quality_score": round(q["quality_score"], 3),
                              "crop": os.path.relpath(crop_path, args.out),
                              "frame_image": f"frames/{tag}.jpg"})
        for sid, conf, (x, y, w, h), tag in hits_this_frame:
            ctx = frame.copy()
            cv2.rectangle(ctx, (x, y), (x + w, y + h), (0, 220, 0), 4)
            label = f"{sid} {conf:.2f}"
            cv2.putText(ctx, label, (x, max(28, y - 12)), cv2.FONT_HERSHEY_SIMPLEX,
                        1.0, (0, 0, 0), 6, cv2.LINE_AA)
            cv2.putText(ctx, label, (x, max(28, y - 12)), cv2.FONT_HERSHEY_SIMPLEX,
                        1.0, (0, 220, 0), 2, cv2.LINE_AA)
            scale = 960.0 / ctx.shape[1]
            ctx = cv2.resize(ctx, (960, int(ctx.shape[0] * scale)))
            cv2.imwrite(os.path.join(args.out, "frames", tag + ".jpg"), ctx,
                        [cv2.IMWRITE_JPEG_QUALITY, 85])
        i += 1
        if n_frames % 100 == 0:
            el = time.perf_counter() - t_start
            print(f"  {n_frames} frames ({ts/60:.1f} min of video), "
                  f"{len(sightings)} sightings, {el:.0f}s elapsed", flush=True)
    cap.release()

    meta = {"video": os.path.basename(args.video),
            "sampled_every": args.every, "fps": fps,
            "frames_processed": n_frames,
            "faces_detected": n_faces,
            "faces_passed_sg2": n_accepted,
            "sightings": len(sightings),
            "sg3_threshold": json.load(open(args.sg3_config))["threshold"],
            "gallery": os.path.basename(args.gallery),
            "seconds": round(time.perf_counter() - t_start, 1)}
    with open(os.path.join(args.out, "sightings.json"), "w") as fh:
        json.dump({"meta": meta, "sightings": sightings}, fh, indent=1)
    print(json.dumps(meta, indent=1))
    print(f"Saved {len(sightings)} sightings to {args.out}")


if __name__ == "__main__":
    main()
