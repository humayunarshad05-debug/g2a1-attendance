# SG-2 V1 Interface

**Status:** V1, in use. Any change needs SG-1's and SG-3's agreement and a dated row in
the change log at the bottom.

SG-2 sits between detection and recognition:

```
SG-1 detection ──► [SG-2 quality check → landmarks → align → normalise] ──► SG-3 recognition
                              └── reject, with reasons ──► nothing goes downstream
```

## Input

The full frame plus **one** SG-1 detection.

| Field | Type | Notes |
|---|---|---|
| `frame` | numpy `uint8`, BGR, `(H, W, 3)` | the whole frame, not a crop - SG-2 needs context around the box to re-find landmarks |
| `bbox` | `[x, y, w, h]` ints, pixels | top-left origin, `w, h > 0`. Clipped to the frame by SG-2 |
| `confidence` | float 0-1 | optional; used only if `min_det_conf > 0` |
| `landmarks` | 5 x `[x, y]` or `None` | left eye, right eye, nose, left mouth, right mouth, where "left" = smaller x **in the image** |
| `face_id` | int | passed straight through to the output |

```python
sg2.process(frame, {"face_id": 0, "bbox": [85, 146, 90, 108],
                    "confidence": 0.95, "landmarks": [[110,188],[146,188],[128,203],[114,221],[142,221]]})
```

### Known mismatch with the team contract — read this
The team's frozen contract (`interfaces/INTERFACES.md`) calls this field **`box`**, and
this module calls it **`bbox`**. The same applies to the output: the team contract says
`aligned_face` / `reject_reason` (one of six values), this module says `normalized_face` /
`reject_reasons` (a list, eleven values). The pipeline bridges both directions in
`integration/run_pipeline.py` (`as_sg2_detection` / `sg2_to_v1`), and `module_sg2/mock_sg1.py`
has `as_v1()` / `from_v1()`.

This is logged as **integration issue 6** and still needs a team decision: either SG-2
renames its fields, or the frozen contract is amended to carry the extra reject reasons.
Do not quietly rename one side.

## Output

One dict per face, always - a rejected face still returns a dict, never `None`, never a crash.

| Field | Type | Notes |
|---|---|---|
| `frame_id`, `face_id` | int or `None` | echoed from the input |
| `bbox` | `[x, y, w, h]` floats | the box after clipping to the frame |
| `accepted` | bool | `True` means SG-3 should run on this face |
| `reject_reasons` | list of str | empty when accepted; see the table below |
| `quality` | dict | `face_size`, `blur`, `brightness`, `contrast`, `yaw_dev`, `roll_deg`, `landmarks_found`, `score` (0-1) |
| `alignment` | dict | `landmark_method`, `align_method`, `rotation_applied_deg`, `landmarks`, `matrix` |
| `normalized_face` | `uint8` BGR `(112, 112, 3)` or `None` | `None` when rejected, unless `keep_rejected_faces` is set |
| `processing_ms` | float | this face only |

### Reject reasons

| Reason | Meaning | Threshold |
|---|---|---|
| `too_small` | shorter side of the box below the minimum | `min_face_size` |
| `too_blurry` | Laplacian variance on the aligned face too low | `min_blur` |
| `low_contrast` | grey-level standard deviation too low | `min_contrast` |
| `too_dark` / `too_bright` | mean grey outside the band | `min_brightness`, `max_brightness` |
| `extreme_pose_yaw` | nose too far off centre between the eyes | `max_yaw_dev` |
| `extreme_roll` | head tilted past what alignment should be trusted to fix | `max_abs_roll` |
| `no_landmarks` | no eyes found, and landmarks were required | `require_landmarks` |
| `low_detection_confidence` | SG-1's own score too low | `min_det_conf` |
| `invalid_bbox` | box missing, malformed, or less than 2 px inside the frame | - |
| `invalid_frame` | frame is `None` or not a 3-channel image | - |

A face can fail several checks at once, so the list may hold more than one reason, and
counts of reasons add up to more than the number of rejected faces.

## Guarantees

1. `process()` never raises on bad input; it returns `accepted: False` with `invalid_bbox`
   or `invalid_frame`.
2. `process_frame(frame, [])` returns `[]`.
3. When `accepted` is `True`, `normalized_face` is exactly `(112, 112, 3)` `uint8` BGR.
4. When `accepted` is `False`, `reject_reasons` is non-empty.
5. The output is JSON-serialisable through `to_json()` (the image is written separately
   as a PNG and referenced by path).
6. Thresholds of `0` mean "do not reject on this criterion" and are safe - the quality
   score guards the division.

`test_sg2_interface.py` checks every one of these against `interface/example_input.json`.

## Configuration

All thresholds live in `configs/*.json`; `configs/selected.json` is the one in use.
`DEFAULT_CONFIG` in `sg2_quality_align.py` lists every key with its default.

**The defaults were tuned on portrait photographs and reject 97.5% of real classroom
faces** (`evaluation/sg2_cr29_thresholds.md`). Picking a setting for deployment is a
joint SG-2/SG-3 decision, not a default.

## Change log

| Date | Version | Change | Agreed by |
|---|---|---|---|
| 2026-10-08 | V1 | First written down alongside the Week 5 experiment | SG-2 |
| 2026-10-24 | V1 | Reconstructed after the file was lost in the upload; mismatch with the team contract documented as integration issue 6; zero-threshold division guarded | SG-2, pending SG-1/SG-3 sign-off |
