"""
review_sheet.py  -  render images a human can actually check the candidate boxes on.

A 2560x1440 classroom frame shrunk to fit a screen turns a back-row face into a
20-pixel smudge, which is precisely where annotation mistakes come from. This
tool writes, per frame:

  <session>/review/frame_XXXX_overview.jpg   whole frame, every candidate numbered
  <session>/review/frame_XXXX_qN.jpg         the 4 quadrants at NATIVE resolution,
                                             with a labelled 100-px coordinate grid

The grid is what makes additions possible without a GUI: read the corner of a
missed face off the grid and write it into the review file as [x, y, w, h] in
FULL-FRAME pixels (the quadrant's offset is printed in its title bar).

Review file (you create it, one entry per frame):
    {"frame_0003.png": {"drop": ["c7", "c22"],
                        "add": [[1812, 640, 44, 52]],
                        "note": "c7 = clock on the wall, c22 = bag strap"}}

Then:  python datasets/tools/build_gt.py --session <session> --review <review.json>
"""
import argparse
import json
import os

import cv2

GREEN, RED, GREY, WHITE = (60, 220, 60), (40, 40, 230), (170, 170, 170), (255, 255, 255)


def draw_box(img, box, pid, colour, thick=2, off=(0, 0)):
    x, y, w, h = [int(v) for v in box]
    x, y = x - off[0], y - off[1]
    cv2.rectangle(img, (x, y), (x + w, y + h), colour, thick)
    cv2.putText(img, pid, (x, max(12, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1, cv2.LINE_AA)


def grid(img, off, step=100):
    """Labelled coordinate grid in FULL-FRAME pixels, so boxes can be read off by eye."""
    h, w = img.shape[:2]
    x0 = (off[0] // step + 1) * step
    for gx in range(x0, off[0] + w, step):
        cv2.line(img, (gx - off[0], 0), (gx - off[0], h), GREY, 1)
        cv2.putText(img, str(gx), (gx - off[0] + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, GREY, 1)
    y0 = (off[1] // step + 1) * step
    for gy in range(y0, off[1] + h, step):
        cv2.line(img, (0, gy - off[1]), (w, gy - off[1]), GREY, 1)
        cv2.putText(img, str(gy), (2, gy - off[1] - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, GREY, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--boxes", default="candidates.json",
                    help="candidates.json (default) or gt.json to proof-read finished labels")
    ap.add_argument("--frames", default="", help="comma-separated frame ids; default all")
    ap.add_argument("--quadrants", type=int, default=2, help="N x N crops per frame (2 = quarters)")
    ap.add_argument("--overview_width", type=int, default=1800)
    args = ap.parse_args()

    data = json.load(open(os.path.join(args.session, args.boxes)))
    wanted = {int(v) for v in args.frames.split(",")} if args.frames else None
    out_dir = os.path.join(args.session, "review")
    os.makedirs(out_dir, exist_ok=True)

    for rec in data:
        if wanted is not None and rec["frame_id"] not in wanted:
            continue
        img = cv2.imread(os.path.join(args.session, "frames", rec["file"]))
        H, W = img.shape[:2]
        stem = os.path.splitext(rec["file"])[0]

        vis = img.copy()
        for p in rec["people"]:
            n_src = len(p.get("sources", []) or [1])
            draw_box(vis, p["box"], p["pid"], GREEN if n_src > 1 else RED, 3)
        s = args.overview_width / W
        cv2.imwrite(os.path.join(out_dir, f"{stem}_overview.jpg"),
                    cv2.resize(vis, None, fx=s, fy=s, interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_JPEG_QUALITY, 88])

        n = args.quadrants
        for r in range(n):
            for c in range(n):
                x0, y0 = c * W // n, r * H // n
                x1, y1 = (c + 1) * W // n, (r + 1) * H // n
                crop = img[y0:y1, x0:x1].copy()
                grid(crop, (x0, y0))
                for p in rec["people"]:
                    bx, by, bw, bh = p["box"]
                    if bx + bw > x0 and bx < x1 and by + bh > y0 and by < y1:
                        draw_box(crop, p["box"], p["pid"], GREEN, 2, off=(x0, y0))
                bar = crop.copy()
                cv2.rectangle(bar, (0, 0), (crop.shape[1], 22), (0, 0, 0), -1)
                cv2.addWeighted(bar, 0.55, crop, 0.45, 0, crop)
                cv2.putText(crop, f"{rec['file']}  quadrant offset x={x0} y={y0}  (grid = full-frame px)",
                            (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
                cv2.imwrite(os.path.join(out_dir, f"{stem}_q{r * n + c}.jpg"), crop,
                            [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"  {rec['file']}: {len(rec['people'])} boxes -> overview + {n * n} quadrants")

    template = {r["file"]: {"drop": [], "add": [], "note": ""} for r in data
                if wanted is None or r["frame_id"] in wanted}
    tpath = os.path.join(args.session, "review_template.json")
    if not os.path.exists(tpath):
        with open(tpath, "w") as fh:
            json.dump(template, fh, indent=1)
        print(f"\nblank review file -> {tpath}")
    print(f"review images -> {out_dir}")


if __name__ == "__main__":
    main()
