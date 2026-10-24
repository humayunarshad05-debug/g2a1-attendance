# Labs 4-6 — Baseline, Alternatives and Quantitative Comparison (SG-4)
Deliverable: the IoU baseline measured on real data, two alternatives implemented, and
all of them compared on identical input with identical metrics.

## 1. The ground-truth problem, and the way round it
Proper tracking metrics - ID switches, IDF1, MOTA - need a human to say which box is
which person in every frame. Nobody has done that for our recording, and for ~30 people
it is days of work.

A lecture has a property a street scene does not: **people sit still**. Over a
12-second window a face stays within a face-width of where it was. So the reference is
built by clustering detection centres by position: **one cluster = one seat = one
person**. From that, everything is measurable - how often the track covering a seat
changes ID, how many different IDs a seat collects, how many tracks never settle.

It is a proxy and it is stated as one wherever the numbers appear. It breaks if someone
changes seat (that becomes two "people") or if two students sit closer than half a face
width (they merge). Both are rare in a seated lecture, and **every tracker is scored
against exactly the same reference**, so the comparison is sound even where the absolute
numbers are approximate.

## 2. What was implemented this week
* **`SortTracker`** - SORT (Bewley et al., 2016): a constant-velocity Kalman filter on
  `[centre x, centre y, area, aspect]` plus globally optimal Hungarian assignment on
  `1 - IoU`. Unmatched tracks are predicted forward instead of dropped.
* **ByteTrack-style two-stage association** (`byte_two_stage=True`): match
  high-confidence detections first, then give leftover tracks a second chance against the
  low-confidence detections that would otherwise be discarded - which in our classroom
  are the back-row faces.
* Both share `IoUTracker`'s identity-voting rule exactly, so the comparison isolates the
  association algorithm.
* Both record `last_assignment` (detection index → track id) so the evaluator can ask the
  tracker what it decided, instead of matching output boxes back to detections - which
  would have quietly punished SORT, whose output box is a Kalman estimate rather than the
  raw detection.

```bash
python module_sg4/eval_sg4.py --video "Class Dataset/CR # 29 ... .mp4" \
    --start 1200 --frames 60 --stride 5
```

## 3. Results
60 frames sampled every 5 video frames from the 20-minute mark (12 s of lecture),
**1631 detections** from SG-1 (YuNet @0.5, native). Reference: **41 seat clusters**,
26 occupied in at least half the frames, tolerance 22 px.
Full table: [`evaluation/sg4_cr29_lab6.md`](../../../evaluation/sg4_cr29_lab6.md)

| Tracker | ID switches | tracks/seat | seats with one track | tracks created | ms/frame |
|---|---|---|---|---|---|
| IoU greedy (Week 4 baseline) | 6 | 1.15 | 90.2% | 41 | 0.72 |
| IoU greedy, `iou=0.1` | 5 | 1.12 | 92.7% | 40 | 0.71 |
| **IoU greedy, `max_missed=15`** | **2** | **1.05** | **95.1%** | **37** | 0.75 |
| SORT (Kalman + Hungarian) | 14 | 1.34 | 78.0% | 50 | 11.03 |
| SORT, `max_missed=15` | 10 | 1.22 | 82.9% | 45 | 1.65 |
| SORT + ByteTrack two-stage | 12 | 1.24 | 80.5% | 46 | 1.65 |

(ideal: 0 switches, 1.00 tracks per seat, 41 tracks created)

## 4. What we learned
* **Track memory matters more than the matching algorithm.** Raising `max_missed` from
  5 to 15 frames cuts switches by two thirds (6 → 2) and costs 0.03 ms. SG-1 loses a face
  for a frame or two whenever someone turns their head; with a short memory the track
  dies and the person comes back as a stranger with no voting history.
* **SORT loses, and the reason is the data, not the implementation.** Students are
  stationary. A constant-velocity filter estimates velocity from detector jitter, then
  predicts motion that never happens, so the predicted box drifts off the real face and
  the match fails. On our sampling (every 5th frame, 0.2 s apart) boxes barely move at
  all, which is the best possible case for plain IoU and the worst for a motion model.
* **ByteTrack's second pass helps SORT slightly (14 → 12 switches) but not enough.** The
  low-confidence detections it recovers are the small back-row faces, which are also the
  least stable boxes, so some of what it rescues it then swaps.
* **`tracks spanning seats = 5` for every configuration**, which says the reference
  itself has about five places where two seats are closer than the clustering tolerance,
  or a person shifted. A known floor on the measurement, identical across rows.
* **Every tracker assigned 100% of detections.** Nothing is dropped; the differences are
  entirely in *which* track a detection joins.

## 5. Decision
**Ship the IoU tracker with `iou_threshold=0.3, max_missed=15`.** Simplest, fastest
(0.75 ms/frame), and best on every metric measured.

**Keep SORT in the module.** Not as dead code: the moment the camera moves, or we start
measuring arrival and departure rather than mid-lecture, people will be walking, and a
motion model should begin to pay for itself. The condition for revisiting is explicit.

## 6. Limitations
* 12 seconds, one lecture, mid-session - no arrivals, departures or standing, which is
  where SORT would be expected to win.
* Seat-position reference rather than hand-labelled tracks (section 1).
* 41 clusters for ~30 people: some are detector false positives, some are a person
  counted twice.
* Identity voting is not exercised - every detection entered with `student_id = None`,
  because SG-3's measurement shows recognition does not yet transfer to this camera. The
  voting path is tested only on mock data.
* Sampling every 5th frame makes association easier than processing every frame would.
  At full frame rate the gaps are smaller still; at a lower rate the baseline would
  degrade faster than SORT. That trade has not been measured.
