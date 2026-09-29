# G2-A1 Frozen V1 Interface Contract

**Status:** DRAFT V1, to be agreed at the team meeting, then FROZEN for Lab 3.
**Rule (from the project guide):** after freezing, a change needs team agreement and must be recorded in the change log at the bottom.
**Automatic check:** `interfaces/validate.py` tests every rule below. Each pair's `test_sgX.py` uses it.

---

## Shared conventions (apply to everyone)

| Thing | Convention |
|---|---|
| Language | Python 3.10+ (the Jetson's JetPack 6 ships Python 3.10) |
| Image format | numpy array, `uint8`, **BGR** colour order (OpenCV default), shape `(height, width, 3)` |
| Box | `[x, y, w, h]` in **pixels** of the original frame. `(x, y)` = top-left corner. `w, h > 0` |
| Landmarks | 5 points `[[x,y], ...]` in frame pixels, in this order: **left eye, right eye, nose tip, left mouth corner, right mouth corner** ("left" = smaller x in the image). May be `None` |
| Confidence / scores | always a float from **0.0 to 1.0** (higher = more sure) |
| Time | `frame_id` = integer counting from 0. `timestamp` = seconds since video start (float) |
| Unknown person | the exact string `"UNKNOWN"` |
| Empty output | return an empty list `[]`, **never crash** and never return `None` in place of a list |
| Aligned face size | **112 x 112** pixels (standard size for ArcFace-type recognizers) |

---

## SG-1 → Face Detection
**Input:** frame (image), `frame_id`, `timestamp`
**Output (one per frame):**
```json
{
  "frame_id": 12,
  "timestamp": 1.2,
  "faces": [
    {"face_id": 0, "box": [85, 146, 90, 108], "confidence": 0.95,
     "landmarks": [[110,188],[146,188],[128,203],[114,221],[142,221]]}
  ]
}
```
- `face_id` is unique **within one frame** only (0, 1, 2, ...).
- No faces → `"faces": []`.
- `landmarks` may be `None` if the detector can't produce them (SG-2 then falls back to crop+resize). **Request to SG-1: choose a detector that gives 5 landmarks** (YuNet, RetinaFace, SCRFD all do).

## SG-2 → Quality & Alignment
**Input:** the full frame + ONE face dict from SG-1
**Output (one per face):**
```json
{"face_id": 0, "accepted": true, "reject_reason": null, "quality_score": 0.81,
 "quality_details": {"face_width": 90, "blur": 677.2, "brightness": 134.4, "yaw_ratio": 0.0},
 "aligned_face": "<numpy 112x112x3 uint8 BGR>"}
```
- `reject_reason` is `null` when accepted, otherwise one of: `too_small`, `blurry`, `too_dark`, `too_bright`, `turned_away`, `invalid_box`.
- `aligned_face` is `None` when rejected.
- `quality_details` is free-form (for debugging/evaluation); other modules must not depend on it.
- In **saved mock files** (JSON can't hold images) the image is stored as a PNG and referenced as `aligned_face_path`.

## SG-3 → Face Recognition
**Input:** `face_id` + one aligned face (112x112x3 BGR) from SG-2
**Output (one per face):**
```json
{"face_id": 0, "student_id": "454982", "confidence": 0.93}
```
- `student_id` = enrolled ID, or `"UNKNOWN"` if the best match is below the threshold.
- `confidence` = similarity to the closest enrolled student (0..1).
- Rejected faces from SG-2 are NOT sent to SG-3.

## SG-4 → Tracking
**Input (per frame):** list of `{"face_id", "box", "student_id" or None, "confidence"}`
(`box` from SG-1; `student_id`/`confidence` from SG-3; `None` if SG-2 rejected that face)
**Output (per frame, list of tracks visible now):**
```json
[{"frame_id": 12, "timestamp": 1.2, "track_id": 7, "box": [85,146,90,108],
  "student_id": "454982", "identity_confidence": 0.88}]
```
- `track_id` stays the SAME for the same person across frames (that's the whole point).
- `student_id` is the track's accumulated identity, `"UNKNOWN"` until evidence exists.

## SG-5 → Attendance Decision
**Input:** SG-4 outputs frame by frame + list of enrolled student IDs
**Output (once, at the end of the attendance window, one record per enrolled student):**
```json
[{"student_id": "454982", "status": "Present", "first_seen": 0.0, "last_seen": 2.9,
  "confident_frames": 30, "evidence_track_ids": [1]}]
```
- `status` is `"Present"` or `"Absent"`. Unknown people never appear here.
- Saved by the pipeline to `integration/output/attendance.json`.

## SG-6 → Integration
- Every module is a Python **class** with a `process(...)` method returning the dicts above.
- Runner: `integration/run_pipeline.py` (mock data, `--video file`, or `--camera N`).
- SG-6 measures ms per module and overall FPS.

---

## Change log
| Date | Version | Change | Agreed by |
|---|---|---|---|
| (fill in) | V1 | Initial frozen contract | whole team |
