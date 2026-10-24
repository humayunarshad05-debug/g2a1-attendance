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
| 5 | [`lab5_yunet_experiment/`](lab5_yunet_experiment/README.md) | Second detector (YuNet) + live-camera / single-image demo tools | ✅ Done (closed out by Lab 6 on real data) |
| 6 | [`lab6_quantitative_comparison/`](lab6_quantitative_comparison/README.md) | Haar vs YuNet vs SCRFD on **real** classroom data, + threshold and input-resolution sweeps | ✅ Done |
| 7 | [`lab7_robustness/`](lab7_robustness/README.md) | Tiled inference against the small-face failure mode; kept as the backup path, not shipped | ✅ Done |
| 8 | [`lab8_integration_gate/`](lab8_integration_gate/README.md) | Real SG-1 output drives the whole pipeline on real video (**Integration Gate 1**) | ✅ Done |
| 9-10 | Jetson deployment & profiling | with SG-6; `compare_sg1.py --suite jetson` is the shortlist | ❌ Not started (blocked on SG-6) |
| 11-14 | Integration Gate 2 → Face-Off | — | ❌ Not started |

Only labs with completed work (1-8) have folders here so far. New `labN_*/`
folders should be added as each week's work finishes.

## Where SG-1 stands at the midterm (Week 8)
**Shipped configuration: YuNet, `score_threshold=0.5`, native camera resolution.**
On 83 hand-checked faces from our own lecture recording: **precision 0.964, recall 0.976,
F1 0.970, small-face (<40 px) recall 1.000, 72 ms/frame** on a laptop CPU.
Backup candidate: SCRFD-10GF tiled 2x2 (F1 0.969, 10x slower, resolution-independent).
Baseline it replaced: Haar, recall 0.108.
See [`../WEEK8_MIDTERM.md`](../WEEK8_MIDTERM.md) for the demo script and rubric mapping.
