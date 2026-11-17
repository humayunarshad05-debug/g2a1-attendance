# Repository integration status (all subgroups)

Updated by SG6. The test column is produced automatically by
`python3 embedded_sg6/check_integration.py` → `INTEGRATION_STATUS_AUTO.md`; this file
adds the things a script cannot know.

**Last updated: 2026-10-24.** Branch: `sg1/week8-labs-6-8`.
Automated check: **9 passed, 0 failed, 0 skipped.**

| Subgroup | Folder | Merged to `main` | Tests pass (PC) | Tests pass (Jetson) | Runs on real data | Interface honoured | Notes |
|---|---|---|---|---|---|---|---|
| SG1 | `module_sg1` | pending PR | ✅ | ✅ 9/9 on the board | ✅ Labs 6-8 on our recording | ✅ frozen V1, unchanged since Lab 3 | ships YuNet @0.5 native: P 0.964 / R 0.976 |
| SG2 | `module_sg2` | pending PR | ✅ | ✅ 9/9 on the board | ✅ thresholds swept on real faces | ⚠️ **via adapter** - see issue 6 | upload damage repaired (issues 1-4); defaults accept 2.5% of real faces |
| SG3 | `module_sg3` | PR #1 merged (Week 5) + pending PR | ✅ 11 own tests | ✅ 9/9 on the board | ✅ real enrolment + probes | ✅ `team_adapter.py` | cosine 0.60: FAR 0.0%; portrait gallery does **not** transfer to our camera |
| SG4 | `module_sg4` | pending PR | ✅ | ✅ 9/9 on the board | ✅ 1631 real detections | ✅ frozen V1 | IoU + `max_missed=15` beats SORT: 2 ID switches |
| SG5 | `module_sg5` | pending PR | ✅ 28 own tests | ✅ 9/9 on the board | ⚠️ synthetic only | ✅ frozen V1 | package repaired (Python 3.9, missing `configs/`+`data/`) |
| SG6 | `embedded_sg6` | pending PR | ✅ | ✅ **9/9 on the board** | n/a | n/a | Jetson booted and measured 27 Oct; no GPU path yet |

Legend: ✅ done · ⚠️ works with a caveat · ❌ not done

## System-level measurement (Integration Gate 1, 2026-10-24)
Whole pipeline, real video, every module real, 30 sampled frames:

| Stage | ms/frame |
|---|---|
| SG-1 detect | 104.55 |
| SG-3 recognise | 103.64 |
| SG-2 quality | 12.97 |
| SG-4 track | 1.01 |
| SG-5 decide | 0.13 |
| **end to end** | **~2.7 FPS (laptop CPU)** |

## Blockers, most damaging first
1. ~~No Jetson measurements exist.~~ **DONE 27 Oct 2026** - board booted, stack recorded,
   camera path and full pipeline measured (`documentation/G2A1_Jetson_Readings.pdf`).
   **Replaced by:** no GPU path. The Orin GPU is unused - no CUDA toolkit, OpenCV built
   without CUDA - so every reading is the 6 ARM cores, 2.9-4.1x slower than the laptop.
   Installing CUDA + a TensorRT/ONNX-GPU path is now the highest-value action.
2. **Enrollment photos do not transfer to the classroom camera** (SG-3: classroom crops
   score 0.237 against the gallery; two *different* people score 0.240). Until this is
   fixed no end-to-end attendance number means anything.
3. **`roster.csv` is empty** - no registration numbers, no consent recorded. Every
   identity in the project is currently a pseudonym.
4. **Camera placement.** 431 of 809 real faces fail SG-2's yaw check because the camera
   looks at the tops of heads. Same root cause as blocker 2.
5. **No manual roll call** for any recorded lecture - the only way to measure the 40-mark
   system metric.
