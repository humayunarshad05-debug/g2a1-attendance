# SG-4 Multi-Person Tracking & Identity Association
**Members:** Shehryar Khan (425520), Muhammad Hussain (457358)

## In plain words
Recognition looks at one frame at a time and can be wrong. **Tracking** connects frames: "the box here in frame 11 is the **same person** as that box in frame 10." Each person gets a **track ID** that stays the same.

This lets us:
- **collect votes** over many frames, so one wrong recognition doesn't matter
- **keep the identity** when a face is briefly blurry or turned (SG-2 rejects it, but the track continues)
- later, **skip re-recognizing** every face every frame, which saves time on the Jetson

---

## Lab 1: Problem & system definition
- **Input (per frame):** boxes (SG-1) + identity guesses (SG-3, or `None` if SG-2 rejected the face)
- **Processing:** match new boxes to existing tracks → update → accumulate identity votes
- **Output:** list of tracks with `track_id`, box, `student_id`, `identity_confidence`
- **Challenges:** people crossing each other, leaving and coming back (**re-entry**), missed detections.
- **Data needs:** classroom videos with people moving; hand-annotated track IDs.
- **Dependencies:** SG-1, SG-3. **Who depends on us:** SG-5.

## Lab 2: Candidate approaches
| Approach | How it works | Good | Bad | Jetson |
|---|---|---|---|---|
| **IoU tracker**, *our baseline* | New box joins the track it overlaps most | Very simple, very fast | Fails on fast motion / crossing | Excellent |
| **SORT** | IoU + **Kalman filter** (predicts where each box moves next) + **Hungarian** matching (best overall assignment) | Handles motion better; still light | No appearance, so it swaps IDs after occlusion | Excellent |
| **ByteTrack** | SORT-like, but also uses low-confidence detections to keep tracks alive | Fewer lost tracks | A bit more complex | Excellent |
| **DeepSORT** | SORT + appearance features (can reuse SG-3 embeddings!) | Best at re-identifying after occlusion | Needs embeddings every frame | Good |

**Baseline:** IoU tracker (coded). **Plan:** compare with SORT/ByteTrack in Labs 5–6.

## Lab 3: Interface, data, metrics, experiment plan
- **Frozen interface:** SG-4 section of `interfaces/INTERFACES.md`
- **Mock input:** `interfaces/mock/sg1_output.json` + `sg3_output.json` (+ `ground_truth.json` for scoring)
- **Mock output we provide to SG-5:** `interfaces/mock/sg4_output.json`
- **Datasets:** own recorded classroom clips (people walking in, sitting, leaving, crossing), annotated with CVAT.
- **Metrics:**
  - **ID switches:** how often a person's track ID changes (lower = better)
  - **IDF1 / MOTA:** standard tracking scores (Python library `py-motmetrics`)
  - **Identity accuracy per track** after voting vs per single frame
  - % of frames where recognition can be skipped; ms per frame
- **Experiment plan:** IoU tracker vs SORT vs ByteTrack; tune `iou_threshold` and `max_missed`; test "recognize every N frames" (N = 1, 5, 10).

## How to run
```bash
python module_sg4/test_sg4.py      # Lab 3 gate test
```

## Current performance (mock data)
Interface ✅. 5 people tracked, **0 ID switches**. S002 keeps the identity through its 5 blurry frames.

## Be ready to explain
- **What is IoU?** Overlap ÷ combined area of two boxes.
- **What does a Kalman filter do?** Predicts where a box will be next from its speed, then corrects with the real measurement.
- **What is an ID switch?** When one real person's track ID changes. Bad, because it splits their evidence.
- **How is identity decided for a track?** The student with the highest total confidence across all recognized frames of that track.
- **What happens when someone disappears for a while?** The track is kept for `max_missed` frames, then deleted.
