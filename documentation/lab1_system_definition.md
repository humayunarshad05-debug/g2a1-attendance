# G2-A1 System Definition (Lab 1, team level)

## The problem
Taking attendance by hand wastes lecture time and can be faked (proxy attendance). We build a camera system that marks attendance automatically and **only when there is reliable, repeated visual evidence**, and never marks strangers as students.

## Whole system: Input → Processing → Output
**Input:** classroom camera video + list of enrolled students (with enrollment photos)
**Processing:** detect faces → check quality & align → recognize → track over time → decide attendance
**Output:** attendance record (Present/Absent per student + evidence), running on the Jetson Orin Nano 8GB

```mermaid
flowchart LR
    CAM[Camera] --> SG1[SG-1 Face Detection<br/>boxes + landmarks]
    SG1 --> SG2[SG-2 Quality & Alignment<br/>accept/reject + 112x112 face]
    SG2 -->|accepted faces| SG3[SG-3 Recognition<br/>student ID / UNKNOWN]
    SG1 -->|boxes| SG4[SG-4 Tracking<br/>persistent track IDs]
    SG3 -->|identity votes| SG4
    SG4 --> SG5[SG-5 Attendance Decision<br/>Present / Absent + evidence]
    SG5 --> REC[(attendance.json)]
    SG6[SG-6 Jetson + Integration] -.runs everything.-> SG1 & SG2 & SG3 & SG4 & SG5
```

## Roles
| SG | Module | Members | Main risk |
|---|---|---|---|
| SG-1 | Face Detection | Abbas Rahman, Hamayun Arshad | small back-row faces missed |
| SG-2 | Quality & Alignment | Muhammad Ibraheem (**Team Lead**), Haleema Kausar | rejecting too many / too few faces |
| SG-3 | Recognition | Mudassar Shakeel, Taha Mahmood | strangers accepted as students |
| SG-4 | Tracking | Shehryar Khan, Muhammad Hussain | ID switches; **pair did not answer survey** |
| SG-5 | Attendance Decision | Muhammad Omer Mukhtar, Mahad Ahmed | false Present |
| SG-6 | Jetson & Integration | Malik Muhammad Rizwan, Ghulam Muhammad Khan | no Jetson system = grade cap; **pair did not answer survey** |

## Data needs
Public datasets (WIDER FACE, LFW), our own recorded classroom clips (with permission), enrollment photos from volunteers, manual roll call as ground truth. See `datasets/README.md`.

## System-level success criteria
1. Runs end-to-end on the Jetson from a live camera
2. **False Present ≈ 0** (no one marked who wasn't there; no stranger ever marked)
3. Missed Present as low as possible
4. Real-time enough for a classroom (target FPS agreed with SG-6 after Jetson tests)
