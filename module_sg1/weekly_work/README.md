# SG-1 Weekly Work Log
**Members:** Abbas Rahman (453811), Hamayun Arshad (454460)

This folder is a **lab-by-lab snapshot** of SG-1's deliverables, matching the
14-lab roadmap in the project guide (`CS477_SEECS_CV_FaceOff_2026_Project_Guide`, §5).
The files copied into each `labN_*/` folder are what was actually submitted/working
that week. The **live, current code stays in `module_sg1/` itself** (that's what
`integration/run_pipeline.py` imports) — folders here are frozen copies for
grading/reference, not the code that runs.

| Lab | Folder | Deliverable | Status |
|---|---|---|---|
| 1 | [`lab1_problem_definition/`](lab1_problem_definition/README.md) | Problem & system definition | ✅ Done |
| 2 | [`lab2_candidate_algorithms/`](lab2_candidate_algorithms/README.md) | Research + 2-3 candidate detectors + baseline choice | ✅ Done |
| 3 | [`lab3_interface_gate/`](lab3_interface_gate/README.md) | Frozen V1 interface, mock data, gate test (**Phase-I Exit Gate**) | ✅ Done |
| 4 | [`lab4_baseline_haar/`](lab4_baseline_haar/README.md) | Working Haar baseline + first logged metrics | ✅ Done |
| 5 | [`lab5_yunet_experiment/`](lab5_yunet_experiment/README.md) | Second detector (YuNet) + live-camera / single-image demo tools | 🟡 Started (still needs real data, not just mock) |
| 6 | Quantitative Comparison | Haar vs YuNet vs SCRFD table on **real** data | ❌ Not started |
| 7 | Improved Module & Robustness | Tune selected method, test failure cases | ❌ Not started |
| 8 | Integration Gate 1 | Feed SG-2 from real SG-1 output, not mock mode | ❌ Not started |
| 9-14 | Jetson deployment → Face-Off | — | ❌ Not started |

Only labs with completed work (1-5) have folders here so far. New `labN_*/`
folders should be added as each week's work finishes.
