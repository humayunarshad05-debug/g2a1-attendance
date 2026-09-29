"""
make_mock_data.py  -  creates FAKE (mock) test data for the whole team.

WHY: The guide says no pair should wait for another pair. So we create fake
inputs/outputs for EVERY module now. Each pair can test their code against
these files, even if the pair before them has not finished yet.

RUN (from the repo root):
    python interfaces/make_mock_data.py

It creates interfaces/mock/ with:
    frames/frame_000.png ...     fake classroom video frames (cartoon faces)
    mock_video.avi               the same frames as a video file
    ground_truth.json            the TRUE answer for every frame
    sg1_output.json              what SG-1 (detection) should output
    sg2_output.json + sg2_faces/ what SG-2 (quality/alignment) should output
    sg3_output.json              what SG-3 (recognition) should output
    sg4_output.json              what SG-4 (tracking) should output
    enrollment/                  enrollment photos of the registered students
    expected_attendance.json     the correct final attendance (what SG-5 should decide)

The fake scene is designed to contain the tricky cases a real classroom has:
    S001     - enrolled, clearly visible whole video          -> should be Present
    S002     - enrolled, but BLURRY in frames 10-14             -> should still be Present
    S003     - enrolled, only appears for 2 frames (a glimpse)  -> should be Absent (not enough evidence)
    S004     - enrolled, never appears                          -> should be Absent
    VISITOR  - NOT enrolled (a stranger)                        -> must NEVER be marked as a student
    BACKROW  - a tiny face far away                             -> should be rejected by SG-2 (too small)
"""
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "mock")
W, H = 640, 480
FPS = 10
N_FRAMES = 30
BACKGROUND = 185  # grey wall

# Colours are in BGR order (OpenCV's default).
PEOPLE = [
    dict(pid="S001", skin=(90, 150, 210), hair=(20, 20, 60), start=(130, 200), vel=(2, 0), size=90, frames=range(0, 30)),
    dict(pid="S002", skin=(70, 120, 170), hair=(30, 110, 30), start=(330, 210), vel=(0, 1), size=86, frames=range(0, 30),
         blur_frames=range(10, 15)),
    dict(pid="VISITOR", skin=(150, 190, 235), hair=(170, 170, 170), start=(510, 230), vel=(-1, 0), size=82, frames=range(5, 25)),
    dict(pid="S003", skin=(100, 140, 190), hair=(160, 60, 20), start=(240, 360), vel=(0, 0), size=80, frames=range(12, 14)),
    dict(pid="BACKROW", skin=(95, 145, 205), hair=(40, 40, 40), start=(580, 70), vel=(0, 0), size=26, frames=range(0, 30)),
]
ENROLLED = {
    "S001": dict(skin=(90, 150, 210), hair=(20, 20, 60)),
    "S002": dict(skin=(70, 120, 170), hair=(30, 110, 30)),
    "S003": dict(skin=(100, 140, 190), hair=(160, 60, 20)),
    "S004": dict(skin=(60, 100, 220), hair=(120, 30, 110)),
}
EXPECTED = {"S001": "Present", "S002": "Present", "S003": "Absent", "S004": "Absent"}


def draw_face(img, cx, cy, s, skin, hair):
    """Draw a simple cartoon face. Returns its box [x,y,w,h] and 5 landmarks."""
    ax, ay = int(s * 0.5), int(s * 0.6)
    cv2.ellipse(img, (cx, cy), (ax, ay), 0, 0, 360, skin, -1)
    cv2.ellipse(img, (cx, cy - int(s * 0.25)), (ax, int(s * 0.35)), 0, 180, 360, hair, -1)
    le = (cx - int(s * 0.2), cy - int(s * 0.08))   # left eye (smaller x)
    re = (cx + int(s * 0.2), cy - int(s * 0.08))   # right eye
    nose = (cx, cy + int(s * 0.1))
    lm = (cx - int(s * 0.16), cy + int(s * 0.3))   # left mouth corner
    rm = (cx + int(s * 0.16), cy + int(s * 0.3))   # right mouth corner
    r = max(2, int(s * 0.06))
    cv2.circle(img, le, r, (20, 20, 20), -1)
    cv2.circle(img, re, r, (20, 20, 20), -1)
    cv2.circle(img, nose, max(1, r // 2), (40, 60, 120), -1)
    cv2.line(img, lm, rm, (30, 30, 150), max(1, s // 30))
    box = [cx - ax, cy - ay, 2 * ax, 2 * ay]
    landmarks = [list(le), list(re), list(nose), list(lm), list(rm)]
    return box, landmarks


def crop_resize(img, box, size=112):
    x, y, w, h = box
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.shape[1], x + w), min(img.shape[0], y + h)
    return cv2.resize(img[y0:y1, x0:x1], (size, size))


def main():
    for sub in ["frames", "sg2_faces", "enrollment"]:
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)

    ground_truth, sg1, sg2, sg3, sg4 = [], [], [], [], []
    track_ids = {p["pid"]: i + 1 for i, p in enumerate(PEOPLE)}
    video = cv2.VideoWriter(os.path.join(OUT, "mock_video.avi"),
                            cv2.VideoWriter_fourcc(*"MJPG"), FPS, (W, H))

    for f in range(N_FRAMES):
        t = round(f / FPS, 3)
        img = np.full((H, W, 3), BACKGROUND, np.uint8)
        cv2.rectangle(img, (0, 420), (W, H), (60, 90, 120), -1)  # a desk
        faces_gt = []
        for p in PEOPLE:
            if f not in p["frames"]:
                continue
            cx = p["start"][0] + p["vel"][0] * f
            cy = p["start"][1] + p["vel"][1] * f
            box, lms = draw_face(img, cx, cy, p["size"], p["skin"], p["hair"])
            blurred = f in p.get("blur_frames", [])
            if blurred:
                x, y, w, h = box
                pad = 10
                y0, y1, x0, x1 = max(0, y - pad), y + h + pad, max(0, x - pad), x + w + pad
                img[y0:y1, x0:x1] = cv2.GaussianBlur(img[y0:y1, x0:x1], (31, 31), 9)
            faces_gt.append(dict(pid=p["pid"], box=box, landmarks=lms, blurred=blurred, size=p["size"]))

        cv2.imwrite(os.path.join(OUT, "frames", f"frame_{f:03d}.png"), img)
        video.write(img)
        ground_truth.append(dict(frame_id=f, timestamp=t,
                                 people=[dict(pid=g["pid"], box=g["box"]) for g in faces_gt]))

        # ---- SG-1 mock output: face boxes + confidence + landmarks
        sg1_faces = []
        for i, g in enumerate(faces_gt):
            sg1_faces.append(dict(face_id=i, box=g["box"],
                                  confidence=0.55 if g["size"] < 40 else 0.95,
                                  landmarks=g["landmarks"]))
        sg1.append(dict(frame_id=f, timestamp=t, faces=sg1_faces))

        for i, g in enumerate(faces_gt):
            # ---- SG-2 mock output: accept/reject + aligned face (saved as a file)
            if g["size"] < 40:
                acc, reason, q = False, "too_small", 0.1
            elif g["blurred"]:
                acc, reason, q = False, "blurry", 0.2
            else:
                acc, reason, q = True, None, 0.9
            path = None
            if acc:
                path = f"sg2_faces/f{f:03d}_face{i}.png"
                cv2.imwrite(os.path.join(OUT, path), crop_resize(img, g["box"]))
            sg2.append(dict(frame_id=f, timestamp=t, face_id=i, accepted=acc, reject_reason=reason,
                            quality_score=q, aligned_face_path=path))

            # ---- SG-3 mock output: identity for accepted faces only
            known = g["pid"] in ENROLLED
            if acc:
                sg3.append(dict(frame_id=f, timestamp=t, face_id=i,
                                student_id=g["pid"] if known else "UNKNOWN",
                                confidence=0.9 if known else 0.35))

            # ---- SG-4 mock output: one persistent track per person
            sg4.append(dict(frame_id=f, timestamp=t, track_id=track_ids[g["pid"]], box=g["box"],
                            student_id=g["pid"] if known else "UNKNOWN",
                            identity_confidence=0.9 if known else 0.0))
    video.release()

    # ---- Enrollment photos (one clear photo per registered student)
    enroll = []
    for sid, c in ENROLLED.items():
        img = np.full((220, 220, 3), BACKGROUND, np.uint8)
        box, lms = draw_face(img, 110, 110, 120, c["skin"], c["hair"])
        name = f"enrollment/{sid}.png"
        cv2.imwrite(os.path.join(OUT, name), img)
        enroll.append(dict(student_id=sid, image=name, box=box, landmarks=lms))

    def dump(name, obj):
        with open(os.path.join(OUT, name), "w") as fh:
            json.dump(obj, fh, indent=1)

    dump("ground_truth.json", ground_truth)
    dump("sg1_output.json", sg1)
    dump("sg2_output.json", sg2)
    dump("sg3_output.json", sg3)
    dump("sg4_output.json", sg4)
    dump("enrollment/enrollment.json", enroll)
    dump("expected_attendance.json", EXPECTED)
    dump("scene_info.json", dict(width=W, height=H, fps=FPS, n_frames=N_FRAMES,
                                 enrolled=list(ENROLLED),
                                 note="Cartoon mock data for interface testing only. NOT for accuracy claims."))
    print(f"Mock data written to {OUT}  ({N_FRAMES} frames, {len(ENROLLED)} enrolled students)")


if __name__ == "__main__":
    main()
