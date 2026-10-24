# Lab 8 — Integration Gate 1 (SG-2)
Deliverable: SG-2 runs inside the real pipeline, on real SG-1 output, feeding real SG-3.

## 1. What had to be fixed before the gate could run
SG-2's Week 5 upload arrived damaged, and the module could not be imported from a fresh
clone. Logged as integration issues 1-4 and now closed:

| # | Problem | Fix |
|---|---|---|
| 1 | `sg2_quality_align.py.py` (double extension) | renamed |
| 2 | `configs/` arrived as one file called `config` - the six JSONs concatenated | split back into `configs/A..E*.json` + `selected.json` |
| 3 | `run_experiment` and `download_models` uploaded without `.py` | renamed |
| 4 | `interface/`, `mock_sg1.py`, `get_test_faces.py`, `requirements.txt` never pushed | rewritten: the interface spec, its test fixture, an SG-1 stand-in, a test-set builder that uses **our own** enrollment photos, and a dependency list |

`python module_sg2/test_sg2_interface.py` now passes from a clean checkout with no model
downloaded.

## 2. The gate
```bash
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 ... .mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json
```

Real frames → real YuNet detections → **SG-2** → real SFace recognition → tracking →
attendance. No mock data anywhere in the chain.

## 3. Result: the gate passes, and SG-2 is the bottleneck

```
Faces detected: 809, rejected by SG-2: 465 (57%), accepted: 344
SG-2 reject reasons: extreme_pose_yaw=431, too_dark=54, too_blurry=6, too_small=1
SG-2 quality: 12.97 ms per frame
```

* **No contract violations.** `validate_sg2()` runs on every face of every frame and
  never raised, including on faces SG-1 clipped to the frame edge.
* **No crashes** over 809 real faces at 2560x1440.
* **12.97 ms per frame** for ~27 faces, so roughly **0.5 ms per face** - in line with the
  bench measurement, and small next to SG-1's 104 ms and SG-3's 103 ms.
* With the **Week 5 defaults** the same run rejects **97%** (`extreme_pose_yaw=244`,
  `too_small=177`); with the proposed relaxed configuration it rejects 57% and
  `too_small` all but disappears (177 → 1).

## 4. What this gate actually established
1. The module is **sound**: it survives real input, honours its contract, and is fast.
2. The module is **mis-tuned**, and by a factor that decides whether the system works at
   all: at Week 5 defaults the whole system can mark at most 3% of visible students
   present, no matter how good detection and recognition are.
3. The remaining 431 `extreme_pose_yaw` rejections are **not SG-2's to fix**. An overhead
   rear-corner camera sees the tops of heads. That is SG-6's camera placement.
4. The pipeline currently talks to SG-2 through an **adapter**
   (`as_sg2_detection`/`sg2_to_v1` in `run_pipeline.py`) because this module's field names
   differ from the frozen contract. It works, and it should not be permanent - integration
   issue 6 needs a team decision.

## 5. Limitations
* 30 sampled frames from one 12-second window. A smoke test of the integration, not a
  measurement of the system.
* Attendance output is still meaningless: only 7 students are enrolled, pseudonymously,
  and SG-3 measured that portrait-enrolled galleries do not transfer to CCTV crops.
* Timings are a laptop CPU.
