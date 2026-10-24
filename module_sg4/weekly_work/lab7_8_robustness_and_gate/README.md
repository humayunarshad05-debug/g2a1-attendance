# Labs 7-8 — Robustness and Integration Gate 1 (SG-4)

## Lab 7 — Robustness: which parameter actually matters

Three parameters were swept on the same 1631 real detections (full table in
[`evaluation/sg4_cr29_lab6.md`](../../../evaluation/sg4_cr29_lab6.md)):

| Parameter | Change | Effect on ID switches | Cost |
|---|---|---|---|
| `max_missed` | 5 → 15 frames | **6 → 2** | +0.03 ms/frame |
| `iou_threshold` | 0.3 → 0.1 | 6 → 5 | none measurable |
| association | greedy → Hungarian + Kalman | 6 → **14** (worse) | +10 ms/frame |

**Track memory is the parameter that matters.** Everything else is noise beside it.

The mechanism is worth stating because it ties three modules together: SG-1 loses a face
for a frame or two whenever a student turns their head (SG-2 measured 431 of 809 faces
failing the yaw check in the same recording). With `max_missed=5` the track dies during
that gap and the person returns as a brand-new track with an empty vote history - so the
evidence SG-5 needs is split in half. Holding the track for 15 frames (0.6 s at 25 fps,
or 3 s at our 5-frame sampling) bridges the gap.

**Where this stops working:** `max_missed` cannot grow indefinitely. A track held too
long will capture the *next* person to sit in that seat. At 15 frames the risk is
negligible for a lecture; for a session where people come and go it needs re-measuring.
That limit has not been tested, because our clip has no arrivals or departures.

## Lab 8 — Integration Gate 1

SG-4 now runs inside the pipeline on real upstream data, selectable per run:

```bash
python integration/run_pipeline.py --video "Class Dataset/CR # 29 ... .mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json \
    --tracker iou          # or: sort, byte
```

### Result
```
SG-4 track: 1.01 ms per frame
Unknown/unenrolled tracks seen: 69
```

* **No contract violations.** `validate_sg4()` ran on every frame: `track_id` unique
  within a frame, boxes valid, `student_id` always a string, confidence in 0-1.
* **No crashes** across 30 frames and 344 accepted faces.
* **1.01 ms per frame** - SG-4 is the cheapest module in the pipeline by two orders of
  magnitude (SG-1 is 104 ms, SG-3 is 103 ms). Whatever SG-6 has to optimise on the
  Jetson, it is not this.
* **69 tracks, all `UNKNOWN`.** Not an SG-4 failure: SG-3 measured that the
  portrait-enrolled gallery does not transfer to CCTV crops, so no identity votes ever
  arrive. The voting code path is therefore **still only exercised on mock data**, and
  that is the honest limit of this gate for SG-4.

### What this gate established
1. The module survives real upstream output and honours its contract.
2. Its cost is negligible.
3. **The part of SG-4 that matters most - accumulating identity votes so that one wrong
   recognition cannot decide attendance - remains untested on real data**, and will stay
   untested until SG-3 can recognise classroom faces. That dependency is the single thing
   to fix for SG-4 to progress past Lab 8.

### Limitations
* 30 sampled frames from one 12-second window.
* Identity voting untested on real identities (above).
* Laptop CPU timings.
