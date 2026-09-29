# G2-A1 Automatic Class Attendance Monitoring
CS-477 Computer Vision · SEECS CV Face-Off 2026 · Target: NVIDIA Jetson Orin Nano 8GB
**Team Lead:** Muhammad Ibraheem

```
Camera → SG-1 Detect → SG-2 Quality/Align → SG-3 Recognize → SG-4 Track → SG-5 Decide → attendance.json
                         all integrated and running on the Jetson by SG-6
```

## Quick start (every member should do this once)
```bash
pip install -r requirements.txt
python run_all_gate_tests.py
```
You should see `PASS` for every module, then the attendance result: **4/4 correct** on mock data.

## What's where
| Folder | Owner | Contents |
|---|---|---|
| `interfaces/` | whole team | **`INTERFACES.md` (frozen V1 contract)**, `validate.py` (automatic checker), `make_mock_data.py` (fake test data) |
| `module_sg1/` | Abbas, Hamayun | face detection (Haar baseline) |
| `module_sg2/` | Ibraheem, Haleema | quality checks + 5-point alignment |
| `module_sg3/` | Mudassar, Taha | recognition with UNKNOWN rejection |
| `module_sg4/` | Shehryar, Hussain | IoU tracker with identity voting |
| `module_sg5/` | Omer, Mahad | attendance decision rules |
| `embedded_sg6/` | Rizwan, Ghulam | Jetson setup guide |
| `integration/` | SG-6 | `run_pipeline.py`, the full system (mock / video / camera) |
| `datasets/` | whole team | dataset list and recording rules (no big files in git!) |
| `evaluation/` | whole team | agreed metrics + results log |
| `documentation/` | lead | system definition, meeting agenda, **Lab 3 checklist**, status board |

Every module folder has a `README.md` with: its **Lab 1** definition, **Lab 2** candidate methods, **Lab 3** interface/data/metrics/experiment plan, how to run, current performance, and **"Be ready to explain"** questions.

## Important honesty notes
- The mock data is **cartoon faces**. It proves the modules **connect correctly** (the Lab 3 gate). It does **not** prove accuracy. Real accuracy is measured from Lab 4 onward on real data.
- The baselines (Haar, raw-pixel recognition, IoU tracker, count rule) are deliberately simple. Labs 4–7 replace/improve them using experiments.

## Git rules (from the project guide)
- `main` = stable, integrated code only (protect it in GitHub settings)
- Each pair works on its own branch and merges by **pull request** reviewed by another member
- Commit often with meaningful messages ("SG-2: tune blur threshold to 120 after test on 200 crops")
- Tag working versions at every gate: `git tag lab3-gate`
