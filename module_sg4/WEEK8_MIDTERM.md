# SG-4 — Week 8 Midterm (Stage 1) Report & Demo Script
**Module:** Multi-Person Tracking & Identity Association · **Members:** Shehryar Khan (425520), Muhammad Hussain (457358)
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

---

## 1. One-paragraph summary
SG-4 links boxes across frames so that one person keeps one track ID, and so identity
votes can be collected over time instead of trusting a single frame. Against **1631 real
detections over 60 frames** of our own lecture, the Week 4 IoU baseline gives **6 ID
switches and 1.15 tracks per seat**; a single parameter change - holding a lost track for
15 frames instead of 5 - takes that to **2 switches and 1.05 tracks per seat at 0.75 ms
per frame**. We also implemented SORT (Kalman + Hungarian) and a ByteTrack-style
two-stage association, expecting them to win, and **they lost**: SORT more than doubles
the switches. The reason is specific to this problem and worth the marks it should earn:
students sit still, so a motion model has no motion to predict and spends its time
chasing detector jitter.

## 2. Status against the 14-lab roadmap
| Lab | Deliverable | Status |
|---|---|---|
| 1-3 | Problem, candidates, frozen interface + gate test | Done |
| 4 | **Baseline on real data** (IoU tracker, measured) | **Done** |
| 5 | **Alternatives implemented** (SORT, ByteTrack two-stage) | **Done** |
| 6 | **Quantitative comparison, 6 configurations** | **Done** |
| 7 | Robustness / parameter tuning | **Done** (max_missed study) |
| 8 | **Integration Gate 1** | **Done** |
| 9-10 | Jetson deployment & profiling | Blocked on SG-6 |
| 11-14 | Integration Gate 2 → Face-Off | Not started |

## 3. Evidence for rubric component A (15 marks)

### A1. Working prototype (7)
```bash
python module_sg4/test_sg4.py                      # Lab 3 gate test, no data needed
python module_sg4/eval_sg4.py \
    --video "Class Dataset/CR # 29 ... .mp4" --start 1200 --frames 60 --stride 5
python integration/run_pipeline.py --video ... --tracker iou     # inside the pipeline
```

### A2. Primary selection and backup, with evidence (4)
| | Primary | Backup |
|---|---|---|
| Method | **IoU greedy, `iou_threshold=0.3`, `max_missed=15`** | SORT (Kalman + Hungarian), `max_missed=15` |
| ID switches | **2** | 10 |
| Tracks per seat (ideal 1.00) | **1.05** | 1.22 |
| Seats held by a single track | **95.1%** | 82.9% |
| Tracks created (ideal 41) | **37** | 45 |
| ms/frame | **0.75** | 1.65 |
| Why the backup exists | - | if the camera is ever moved, or students walk around (arrival/departure), a motion model should start paying for itself. It does not in a seated lecture |

Rejected: **SORT without the longer memory** (14 switches, 11 ms/frame);
**SORT + ByteTrack two-stage** (12 switches - the second association pass recovers
low-confidence back-row faces, but those are also the least stable boxes, so it adds
switches here).

### A3. V1 contract and reproducibility (2)
Output is unchanged since Lab 3 and still passes `interfaces/validate.py`:
`{frame_id, timestamp, track_id, box, student_id, identity_confidence}`. All three
trackers share the identical identity-voting rule, so the comparison isolates
association. Runs are logged to `evaluation/sg4_results.json`.

### A4. Preliminary results and limitations (2)
Section 5, and `weekly_work/`.

## 4. Demo script (6 minutes)

| Time | Do | Say |
|---|---|---|
| 0:00 | `python module_sg4/test_sg4.py` | "Interface gate: five people tracked through mock data, zero ID switches, output matches the frozen contract." |
| 1:00 | `python module_sg4/eval_sg4.py --video ... --frames 60` | "Sixty real frames, 1631 real detections from SG-1. No mock data." |
| 2:30 | Explain the reference | "Nobody hand-labelled tracks, so we use the fact that students sit still: cluster detections by position, one cluster is one seat is one person. 41 seats found, 26 occupied for most of the window." |
| 3:30 | Open `evaluation/sg4_cr29_lab6.md` | "Baseline: 6 switches. Remember a lost track for 15 frames instead of 5: 2 switches, 95% of seats held by a single track, still under a millisecond." |
| 4:30 | Point at the SORT rows | "We implemented SORT and ByteTrack expecting them to win. They lose - SORT doubles the switches. Students don't move, so the Kalman filter estimates velocity from detector noise and then predicts motion that never happens." |
| 5:30 | Honesty slide | "Twelve seconds of one lecture, and a position-based reference rather than hand-labelled tracks." |

### Be ready to explain (both members)
* **What an ID switch costs the system.** It splits one person's evidence across two
  tracks, so neither accumulates enough votes and SG-5 marks them Absent.
* **What a Kalman filter does** and why it did not help here: it predicts the next box
  from estimated velocity. Seated students have no velocity, so it fits noise.
* **Why the Hungarian algorithm is better in principle than greedy matching** - it
  minimises total assignment cost rather than locking in the best single pair first - and
  why that advantage does not show up when boxes barely overlap between frames anyway.
* **What `max_missed` does** and why raising it helped most: SG-1 misses a face for a
  frame or two (yaw, occlusion); with a short memory the track dies and the person
  returns as a stranger with no voting history.
* **Why the reference is a proxy**, what it assumes (people stay seated), and when it
  breaks (someone changes seat; two students closer than half a face width).

## 5. Known limitations — say these first
1. **The reference is seat position, not hand-labelled tracks.** It is sound for a seated
   lecture over a short window and identical for every tracker compared, so the ranking
   holds; the absolute switch counts are approximate. Hand-labelling is required before
   Lab 13.
2. **12 seconds of one lecture**, sampled every 5 video frames, mid-session. No arrivals,
   no departures, nobody standing - which is exactly where a motion model would help.
3. **41 seat clusters but only ~30 people.** Some clusters are detector false positives
   or a person counted twice after moving; `tracks spanning seats = 5` in every row is
   the symptom.
4. **Identity voting is untested on real identities.** All detections entered the tracker
   with `student_id = None`, because SG-3's measurement shows recognition does not yet
   transfer to the classroom camera. Voting is exercised only on mock data.
5. **No IDF1/MOTA.** Those need the hand-labelled reference.
6. **No Jetson numbers.** 0.75 ms/frame on a laptop CPU - SG-4 is the cheapest module in
   the pipeline by two orders of magnitude.

## 6. What SG-4 needs from the rest of the team
| From | What | Why it blocks us |
|---|---|---|
| **SG-3** | Recognition that works on classroom crops | Identity voting - the actual purpose of this module - cannot be tested until identities arrive |
| **SG-5** | How many confident frames a Present needs | Decides whether 2 switches per 12 seconds is acceptable or needs more work |
| **Team** | A hand-labelled clip (even 20 frames) | Turns our proxy metrics into real ID switches and IDF1 |
| **SG-6** | Jetson timings | Expected to be negligible, but unconfirmed |

## 7. Files
| Path | What |
|---|---|
| `tracker.py` | `IoUTracker` (baseline), `SortTracker` (Kalman + Hungarian, optional ByteTrack two-stage), shared identity voting |
| `eval_sg4.py` | real-video evaluation with the seat-cluster reference |
| `test_sg4.py` | Lab 3 interface gate test |
| `weekly_work/lab{6,7,8}_*/` | per-lab write-ups |
| `evaluation/sg4_cr29_lab6.md`, `evaluation/sg4_results.json` | logged results |
