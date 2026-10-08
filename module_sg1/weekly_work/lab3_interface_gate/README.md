# Lab 3 — Interface & Experiment Design (SG-1)
**PHASE-I EXIT GATE:** Mock Input → Module → Correct Interface Output.

## What was frozen
SG-1's section of `interfaces/INTERFACES.md`:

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
- `face_id` unique **within one frame** only.
- No faces → `"faces": []`, **never** `None`, **never crash**.
- `landmarks` = 5 points (left eye, right eye, nose, left mouth, right mouth) or
  `None` if the detector can't produce them.

## Mock data
`interfaces/make_mock_data.py` generates `interfaces/mock/frames/*.png` +
`mock_video.avi`; SG-1's mock answers are written to `interfaces/mock/sg1_output.json`
so SG-2 could start developing immediately without waiting on real SG-1 code.

## Gate test (`test_sg1.py`, included in this folder)
Checks, against `interfaces/validate.py`:
1. Mock mode produces interface-valid output on every mock frame.
2. The real Haar baseline produces interface-valid output.
3. An all-black frame returns `faces == []` — never a crash.
4. The YuNet output parser (`FaceDetector.parse_yunet`) produces correctly
   ordered landmarks (left = smaller x), clips boxes to the frame, and returns
   `[]` for `None` detections — tested without needing the model file, so it
   runs in CI/anyone's machine.

## Metrics agreed for Labs 4+
- **Precision** = of the boxes we drew, how many are real faces
- **Recall** = of the real faces, how many we found (most important for attendance)
- Match counts as correct at **IoU ≥ 0.5**
- **Recall on small faces** (width < 40 px) reported separately — back-row problem
- **Speed:** ms/frame (PC now, Jetson from Lab 9)

## Result
`python module_sg1/test_sg1.py` → **PASS**.

*(Code snapshot: `test_sg1.py` in this folder = the gate test as it stood at Lab 3.)*
