
import argparse
import json
import os

import cv2
import numpy as np

from mock_sg1 import MockSG1
from sg2_quality_align import FaceQualityAligner, to_json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "results", "demo")


def rotate_image(img, deg):
    """Rotate the whole image around its centre WITHOUT cutting corners (canvas grows)."""
    if abs(deg) < 1e-3:
        return img
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
    M[0, 2] += nw / 2 - w / 2
    M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(img, M, (nw, nh), borderMode=cv2.BORDER_CONSTANT)


def draw(frame, results, sg2):
    vis = frame.copy()
    tiles = []
    for r in results:
        if r["bbox"] is None:
            continue
        x, y, w, h = [int(v) for v in r["bbox"]]
        col = (0, 200, 0) if r["accepted"] else (0, 0, 255)
        cv2.rectangle(vis, (x, y), (x + w, y + h), col, 2)
        q = r["quality"]
        label = "OK" if r["accepted"] else ",".join(r["reject_reasons"])
        roll = q.get("roll_deg")
        label2 = f"blur {q['blur']:.0f} roll {roll if roll is not None else '-'}"
        cv2.putText(vis, label, (x, max(12, y - 18)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1)
        cv2.putText(vis, label2, (x, max(24, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1)
        lms = r["alignment"].get("landmarks")
        for p in lms or []:
            cv2.circle(vis, (int(p[0]), int(p[1])), 2, (255, 200, 0), -1)
        face = r["normalized_face"]
        if face is None:  # rejected: show a grey tile with the reason
            face = np.full((sg2.cfg["output_size"],) * 2 + (3,), 60, np.uint8)
        tile = cv2.copyMakeBorder(face, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=col)
        tiles.append(tile)
    if tiles:
        strip = np.hstack(tiles[:12])
        if strip.shape[1] > vis.shape[1]:
            s = vis.shape[1] / strip.shape[1]
            strip = cv2.resize(strip, None, fx=s, fy=s)
        pad = np.zeros((strip.shape[0], vis.shape[1], 3), np.uint8)
        pad[:, :strip.shape[1]] = strip
        vis = np.vstack([vis, pad])
    return vis


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image")
    ap.add_argument("--video")
    ap.add_argument("--camera", type=int)
    ap.add_argument("--config", default=os.path.join(HERE, "configs", "selected.json"))
    ap.add_argument("--rotate", type=float, default=0.0, help="rotate input by this many degrees")
    ap.add_argument("--no-sg1-landmarks", action="store_true",
                    help="give SG2 only boxes (SG2 must find eyes itself)")
    ap.add_argument("--save-json", action="store_true")
    ap.add_argument("--no-window", action="store_true", help="for Jetson over SSH / no screen")
    a = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    sg1 = MockSG1(give_landmarks=not a.no_sg1_landmarks)
    cfg = a.config if os.path.exists(a.config) else None
    sg2 = FaceQualityAligner(cfg)
    sg2.cfg["keep_rejected_faces"] = True  # demo only: show rejected crops too

    if a.image:
        frame = rotate_image(cv2.imread(a.image), a.rotate)
        res = sg2.process_frame(frame, sg1.detect(frame), frame_id=0)
        vis = draw(frame, res, sg2)
        name = os.path.splitext(os.path.basename(a.image))[0] + f"_rot{int(a.rotate)}"
        cv2.imwrite(os.path.join(OUT_DIR, name + "_vis.jpg"), vis)
        for r in res:
            print(f"face {r['face_id']}: accepted={r['accepted']} reasons={r['reject_reasons']} "
                  f"roll={r['quality'].get('roll_deg')} blur={r['quality'].get('blur')} "
                  f"method={r['alignment'].get('landmark_method')} {r['processing_ms']} ms")
        if a.save_json:
            js = [to_json(r, os.path.join(OUT_DIR, f"{name}_face{r['face_id']}.png")) for r in res]
            with open(os.path.join(OUT_DIR, name + ".json"), "w") as f:
                json.dump(js, f, indent=2)
        print("saved to", OUT_DIR)
        if not a.no_window:
            cv2.imshow("SG2", vis)
            cv2.waitKey(0)
        return

    cap = cv2.VideoCapture(a.camera if a.camera is not None else a.video)
    rot, blur, fid = a.rotate, False, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = rotate_image(frame, rot)
        if blur:
            frame = cv2.GaussianBlur(frame, (0, 0), 4)
        res = sg2.process_frame(frame, sg1.detect(frame), frame_id=fid)
        vis = draw(frame, res, sg2)
        cv2.putText(vis, f"input rotation {rot:+.0f} deg  blur {'ON' if blur else 'off'}",
                    (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        if a.save_json:
            with open(os.path.join(OUT_DIR, "video_results.jsonl"), "a") as f:
                for r in res:
                    f.write(json.dumps(to_json(r)) + "\n")
        if a.no_window:
            if fid % 30 == 0:
                print(fid, [(r["face_id"], r["accepted"]) for r in res])
        else:
            cv2.imshow("SG2 (r/l rotate, b blur, 0 reset, q quit)", vis)
            k = cv2.waitKey(1) & 0xFF
            if k == ord("q"):
                break
            if k == ord("r"):
                rot += 15
            if k == ord("l"):
                rot -= 15
            if k == ord("0"):
                rot = 0
            if k == ord("b"):
                blur = not blur
        fid += 1
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
