# G2-A1 Week 5 integration

The team repository already contains a raw-pixel baseline in `module_sg3/recognizer.py`. This change preserves it and its tests. SFace is an opt-in Week 5 alternative under `module_sg3/week5_sface`; no other subgroup or integration runner is switched automatically.

The shared `interfaces/INTERFACES.md` remains authoritative. Unlike the standalone JSONL transport, it requires `process(face_id, aligned_face)` and returns exactly `face_id` (integer), `student_id` (string, including UNKNOWN), and `confidence` (0..1). Rejected SG2 crops are filtered before SG3.

Use `sg3/team_adapter.py` to translate into that contract:

```python
from pathlib import Path
from module_sg3.week5_sface.sg3.team_adapter import TeamFaceRecognizer
module = Path('module_sg3/week5_sface')
recognizer = TeamFaceRecognizer(module/'configs/sface_cosine.json', module/'galleries/sface.json')
result = recognizer.process(face_id, aligned_face)
```

The adapter retains raw cosine acceptance internally. For the 0..1 confidence field it clamps cosine, matching the baseline convention. L2 is converted back to cosine before clamping. Confidence is similarity, not calibrated probability. Downstream SG4/SG5 thresholds must be evaluated against the new score distribution before selecting SFace in the integrated runner.

The shared SG2 implementation may fall back to crop/resize without landmarks. SFace enrollment uses five-point alignment; verify the same transform and landmark ordering with SG2. A 112x112 array alone does not prove compatible alignment. This branch does not claim end-to-end real-face integration performance.

From repository root, run `python module_sg3/test_sface_adapter.py`. It checks known/unknown, cosine/L2 confidence mapping and the shared V1 validator. Existing gate tests remain unchanged.

Run the standalone module from `module_sg3/week5_sface`. Create a fresh environment, install requirements and run `python scripts/download_models.py`, then `python scripts/placeholder_demo.py`. Models, real student photographs and galleries are not committed. New webcam enrollment saves embeddings only after the participant presses S for the requested samples.

Historical reports in this folder use original package paths `modules/sg3`; here the equivalent module root is `module_sg3/week5_sface`. The original standalone interface documentation is retained as such, not proposed as a replacement for the team contract. Jetson and real-face accuracy remain Not Verified. Windows deployment logs describe the local deployment, not an environment shipped through Git.
