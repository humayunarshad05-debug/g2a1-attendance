"""
make_sighting_pdf.py - turn integration/output/sightings/ into one PDF.

    python integration/make_sighting_pdf.py

Reads sightings.json (written by capture_sightings.py) and lays out, for every
face the system put a name to: the cropped face, the whole frame with that face
boxed, the name, the time in the lecture and SG-3's match score.
"""
import argparse
import json
import os
from collections import defaultdict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

W, H = A4
M = 18 * mm
INK = colors.HexColor("#111418")
MUTED = colors.HexColor("#6B7280")
ACCENT = colors.HexColor("#1F7A3A")


def mmss(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


def draw_image(c, path, x, y, box_w, box_h):
    """Draw an image fitted inside the box, centred, and return its drawn height."""
    if not os.path.exists(path):
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(x, y + box_h / 2, "image missing")
        return
    img = ImageReader(path)
    iw, ih = img.getSize()
    s = min(box_w / iw, box_h / ih)
    dw, dh = iw * s, ih * s
    c.drawImage(img, x + (box_w - dw) / 2, y + (box_h - dh) / 2, dw, dh)
    c.setStrokeColor(colors.HexColor("#D5DAD7"))
    c.setLineWidth(0.6)
    c.rect(x + (box_w - dw) / 2, y + (box_h - dh) / 2, dw, dh)


def header(c, title, sub=None):
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(M, H - M, title)
    if sub:
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 9)
        c.drawRightString(W - M, H - M, sub)
    c.setStrokeColor(colors.HexColor("#D5DAD7"))
    c.setLineWidth(0.8)
    c.line(M, H - M - 5 * mm, W - M, H - M - 5 * mm)


def footer(c, page):
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    c.drawString(M, M - 6 * mm, "G2A1 attendance pipeline - automated face sightings, unverified")
    c.drawRightString(W - M, M - 6 * mm, f"page {page}")


def main():
    ap = argparse.ArgumentParser()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--dir", default=os.path.join(root, "integration", "output", "sightings"))
    ap.add_argument("--pdf", default=os.path.join(root, "integration", "output",
                                                  "sightings_report.pdf"))
    ap.add_argument("--per_student", type=int, default=12,
                    help="most sightings to show per student (highest score first)")
    args = ap.parse_args()

    data = json.load(open(os.path.join(args.dir, "sightings.json")))
    meta, sights = data["meta"], data["sightings"]
    by_student = defaultdict(list)
    for s in sights:
        by_student[s["student_id"]].append(s)
    order = sorted(by_student, key=lambda k: (-len(by_student[k]), k))

    c = canvas.Canvas(args.pdf, pagesize=A4)
    c.setTitle("Face sightings - CS-477 Group 2 attendance pipeline")
    page = 1

    # ---------------------------------------------------------------- cover
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(M, H - 40 * mm, "Who the system saw")
    c.setFont("Helvetica", 11)
    c.setFillColor(MUTED)
    c.drawString(M, H - 48 * mm, "Every face the pipeline put a name to, with the picture it decided on")

    y = H - 70 * mm
    rows = [
        ("Recording", meta["video"]),
        ("Sampling", f"every {meta['sampled_every']}th frame at {meta['fps']:.0f} fps "
                     f"({meta['frames_processed']} frames processed)"),
        ("Faces detected (SG-1)", f"{meta['faces_detected']:,}"),
        ("Passed the quality gate (SG-2)", f"{meta['faces_passed_sg2']:,} "
         f"({100 * meta['faces_passed_sg2'] / max(1, meta['faces_detected']):.0f}%)"),
        ("Named by recognition (SG-3)", f"{meta['sightings']:,} sightings of "
         f"{len(by_student)} different students"),
        ("Gallery", f"{meta['gallery']}, match threshold {meta['sg3_threshold']}"),
        ("Processing time", f"{meta['seconds'] / 60:.1f} minutes"),
    ]
    c.setFont("Helvetica", 10)
    for k, v in rows:
        c.setFillColor(MUTED)
        c.drawString(M, y, k)
        c.setFillColor(INK)
        c.drawString(M + 62 * mm, y, str(v))
        y -= 7 * mm

    y -= 6 * mm
    c.setFillColor(colors.HexColor("#FDF3F1"))
    c.rect(M, y - 30 * mm, W - 2 * M, 32 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#9A3B23"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(M + 5 * mm, y - 6 * mm, "This is not an attendance record")
    c.setFont("Helvetica", 9)
    c.setFillColor(INK)
    for i, line in enumerate([
        "The gallery was enrolled from phone portraits, not from this camera, so match scores sit",
        "close to the level two different people score. A name below means the system's best match",
        "crossed its threshold - it does not mean the person was identified correctly.",
        "Treat each page as a photograph to check by eye, not as a confirmed presence.",
    ]):
        c.drawString(M + 5 * mm, y - 12 * mm - i * 4.6 * mm, line)
    footer(c, page)
    c.showPage()
    page += 1

    # ------------------------------------------------------------- summary
    header(c, "Summary", meta["video"])
    y = H - M - 16 * mm
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(MUTED)
    for lbl, x in [("Student", M), ("Sightings", M + 70 * mm), ("First", M + 100 * mm),
                   ("Last", M + 120 * mm), ("Best score", M + 142 * mm)]:
        c.drawString(x, y, lbl)
    y -= 5 * mm
    c.setStrokeColor(colors.HexColor("#D5DAD7"))
    c.line(M, y, W - M, y)
    y -= 6 * mm
    c.setFont("Helvetica", 10)
    for sid in order:
        g = by_student[sid]
        c.setFillColor(INK)
        c.drawString(M, y, sid)
        c.drawString(M + 70 * mm, y, str(len(g)))
        c.drawString(M + 100 * mm, y, mmss(min(s["timestamp"] for s in g)))
        c.drawString(M + 120 * mm, y, mmss(max(s["timestamp"] for s in g)))
        best = max(s["confidence"] for s in g)
        c.setFillColor(ACCENT if best >= 0.65 else MUTED)
        c.drawString(M + 142 * mm, y, f"{best:.3f}")
        y -= 6.5 * mm
        if y < M + 12 * mm:
            footer(c, page); c.showPage(); page += 1
            header(c, "Summary (continued)")
            y = H - M - 16 * mm
    footer(c, page)
    c.showPage()
    page += 1

    # ------------------------------------------------- one block per sighting
    for sid in order:
        g = sorted(by_student[sid], key=lambda s: -s["confidence"])
        shown = g[:args.per_student]
        header(c, sid, f"{len(g)} sighting{'s' if len(g) != 1 else ''}"
                       + (f", showing the {len(shown)} strongest" if len(g) > len(shown) else ""))
        y = H - M - 12 * mm
        block = 46 * mm
        for s in shown:
            if y - block < M + 8 * mm:
                footer(c, page); c.showPage(); page += 1
                header(c, sid + " (continued)")
                y = H - M - 12 * mm
            top = y - block
            draw_image(c, os.path.join(args.dir, s["crop"]), M, top + 4 * mm, 34 * mm, 38 * mm)
            draw_image(c, os.path.join(args.dir, s["frame_image"]),
                       M + 40 * mm, top + 4 * mm, 92 * mm, 38 * mm)
            tx = M + 136 * mm
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(tx, top + 36 * mm, mmss(s["timestamp"]))
            c.setFont("Helvetica", 8.5)
            c.setFillColor(MUTED)
            c.drawString(tx, top + 30 * mm, f"frame {s['frame']}")
            c.drawString(tx, top + 25 * mm, f"t = {s['timestamp']:.1f} s")
            c.setFillColor(ACCENT if s["confidence"] >= 0.65 else colors.HexColor("#B45309"))
            c.setFont("Helvetica-Bold", 9)
            c.drawString(tx, top + 18 * mm, f"match {s['confidence']:.3f}")
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 8.5)
            c.drawString(tx, top + 13 * mm, f"quality {s['quality_score']:.2f}")
            c.setStrokeColor(colors.HexColor("#E8ECE9"))
            c.line(M, top + 1 * mm, W - M, top + 1 * mm)
            y = top
        footer(c, page)
        c.showPage()
        page += 1

    c.save()
    print(f"Wrote {args.pdf}  ({page - 1} pages, {len(sights)} sightings, "
          f"{len(by_student)} students)")


if __name__ == "__main__":
    main()
