# Evaluation: agreed metrics (one table for the whole team)

| Module | Main metric(s) | Secondary | Speed |
|---|---|---|---|
| SG-1 Detection | Recall @ IoU≥0.5 (esp. small faces) | Precision | ms/frame |
| SG-2 Quality | Recognition accuracy with vs without SG-2 | Reject precision/recall vs human labels, % rejected | ms/face |
| SG-3 Recognition | Rank-1 accuracy; False-accept rate of unknowns | False-reject rate, threshold curve | ms/face |
| SG-4 Tracking | ID switches, IDF1 | MOTA, per-track identity accuracy | ms/frame |
| SG-5 Decision | False Present rate | Missed Present rate, precision/recall | n/a |
| SG-6 System | End-to-end FPS on Jetson | per-module latency, memory, power mode | n/a |
| **Whole system** | **Attendance accuracy vs manual roll call** | False/missed present | FPS on Jetson |

Every experiment must answer (guide section 3.5): **What did we try? What did we measure? What did we learn? What decision follows?**

## Results log (fill in from Lab 4 onward)
| Date | Module | Method / setting | Data | Result | Decision |
|---|---|---|---|---|---|
