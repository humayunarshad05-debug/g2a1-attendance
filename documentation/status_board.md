# Weekly Status Board
GREEN = on track · AMBER = at risk · RED = blocking integration

| Week / Lab | SG-1 | SG-2 | SG-3 | SG-4 | SG-5 | SG-6 | Notes / blockers |
|---|---|---|---|---|---|---|---|
| Lab 3 | | | | ⚠️ AMBER (no survey response) | | ⚠️ AMBER (no survey response) | contact SG-4/SG-6; escalate to instructor if silent |
| Week 5 | ✅ GREEN | ✅ GREEN | 🟡 AMBER (work on an unmerged branch) | 🔴 RED (no commits) | 🔴 RED (no commits) | 🔴 RED (no commits) | 2 of 6 sub-groups merged Week 5 work to `main` |
| **Week 8 (midterm)** | ✅ **GREEN** — Labs 6, 7, 8 done on real data | 🟡 AMBER | 🟡 AMBER | 🔴 RED | 🟡 AMBER | 🔴 **RED** | see below |

## Week 8 detail

| SG | Where it stands | The one thing that would move it |
|---|---|---|
| **SG-1** Detection | Labs 1-8 complete. Ships YuNet @0.5 native: P 0.964 / R 0.976 / F1 0.970 on 83 hand-checked faces from our own lecture. Integration Gate 1 passed. [Midterm report](../module_sg1/WEEK8_MIDTERM.md) | Jetson access (Labs 9-10) — blocked on SG-6 |
| **SG-2** Quality/Align | Week 5 experiment is solid, but the module **rejects 97% of real detected faces** at its current thresholds (measured in Lab 8). Upload was repaired by SG-6 (`configs/`, `interface/`); several helper files are still missing | Decide on `module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json`, then re-tune on real frames with SG-3 |
| **SG-3** Recognition | Large SFace package merged, but every real-face metric is still "Not Verified" — no real enrollment exists | Fill `roster.csv` (ID + consent) for the 52 converted enrollment photos, then enrol and measure |
| **SG-4** Tracking | Still the Lab 3 IoU baseline; no Lab 4-8 work, no commits from the pair | Run the existing tracker on real SG-1 output — the data and the pipeline are now ready for it |
| **SG-5** Decision | Lab 3-4 baseline passes its gate; a larger Week 5 package was uploaded but its `configs/`, `data/` and `docs/` folders were never pushed, and it needs Python ≥3.10 | Push the missing folders, or trim the package to what actually runs |
| **SG-6** Jetson/Integration | **No Jetson measurements exist.** Every table in `WEEK5_SG6_REPORT.md` and `INTEGRATION_STATUS.md` is still blank; `check_integration.py` is referenced by CI but does not exist, so `integration-check.yml` fails on every PR | Boot the Jetson and record one real FPS number. This is rubric component C (5 marks) and it caps the whole project's grade |

## Cross-team blockers (midterm rubric risk)
1. **No Jetson numbers at all** — rubric component C, 5 marks, and Labs 9-14 all depend on it.
2. **No real enrollment** — until `roster.csv` has IDs and consent, no end-to-end attendance
   number can exist for any lecture, so the 40-mark integrated-system score has no evidence.
3. **SG-2's quality gate** — at today's thresholds the system can mark at most 3% of visible
   students present, no matter how good detection and recognition are.
4. **Camera placement** — 166 of 287 real faces fail SG-2's yaw check because the camera looks
   at the tops of heads. A front-of-room camera would change the whole system's numbers.
