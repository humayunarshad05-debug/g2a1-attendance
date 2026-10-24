# Lab 8 — Integration Gate 1 (SG-3)
Deliverable: real recognition, with a real gallery, inside the real pipeline — and the
measurement that came out of it.

## 1. What was wired up
`integration/run_pipeline.py` previously used SG-3's Lab 3 raw-pixel baseline, which only
ever made sense on cartoon mock data. It now takes:

```bash
--recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
--sg3_config module_sg3/week5_sface/configs/sface_strict.json
```

and calls `sg3/team_adapter.py`, which already implemented the frozen V1 contract
(`face_id` + 112x112 BGR in, `student_id`/`UNKNOWN` + confidence out). The baseline is
still selectable with `--recognizer baseline` and is unchanged.

Full run:
```bash
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 ... .mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json
```

## 2. Result: the gate passes
```
SG-3: SFace, gallery=verified.json, config=sface_strict.json
  7 students already enrolled in the gallery
Faces detected: 809, rejected by SG-2: 465 (57%), accepted: 344
SG-3 recognize: 103.64 ms per frame
Unknown/unenrolled tracks seen: 69
S01..S07: Absent
```

* **No contract violations** - `validate_sg3()` ran on all 344 accepted faces.
* **No crashes** on real CCTV crops.
* **SG-3 is now as expensive as SG-1**: 103.64 ms per frame against SG-1's 104.55, or
  about 0.3 ms per accepted face times ~340 faces. For SG-6 this means the Jetson budget
  is no longer dominated by detection alone.
* Every enrolled student came out **Absent**, and 69 tracks were `UNKNOWN`.

## 3. The finding: the gallery does not transfer to the camera
"Everyone absent" has a dull explanation (only 7 of ~45 students are enrolled, so most
of the room is genuinely unknown) and an alarming one (recognition does not work on
CCTV crops at all). We measured which it is.

139 accepted classroom crops were embedded and scored against the 7-person gallery:

| | best-match cosine |
|---|---|
| **classroom crops vs gallery** | mean **0.237**, median 0.236, p95 0.394, **max 0.482** |
| two different people (portrait vs portrait) | mean **0.240** |
| same person, different capture (portrait vs portrait) | mean **0.68 - 0.86** |

**Classroom crops score against the gallery exactly as strangers do.** Not one of 139
crops reached 0.50; at the shipped threshold of 0.60, none would ever be accepted, and
even at the discredited 0.363 default only 7.2% would.

With ~30 people in frame and 7 of 45 students enrolled, roughly 4-5 enrolled students
should have been present in those frames. If recognition transferred at all, we would
expect a handful of scores up near the genuine range. There are none.

**The cause is a domain gap**, not a bug: enrolment photographs are 4032x3024 portraits,
taken a metre away, frontal, in daylight against a white wall. The probes are 22-81 px
faces from an overhead rear-corner CCTV camera, mostly in profile, upsampled to 112x112.
Lab 7 showed SFace copes with *size* - a portrait shrunk to 24 px still matches. It does
not cope with size *and* sensor *and* pose *and* lighting changing at once.

## 4. What follows from this
This is the biggest single obstacle to the project working, and it is not SG-3's alone:

1. **Enrol through the deployment camera.** Capture 3-5 crops per student from the
   classroom camera itself, in the seats they use, and enrol from those. This is the
   standard fix and costs one lecture of effort.
2. **Or move the camera** so that faces resemble enrolment conditions - SG-2's 431
   `extreme_pose_yaw` rejections point the same way.
3. **Then re-measure.** The experiment is already written and takes one command.

Until one of those happens, no end-to-end attendance number from this system means
anything, whatever the detector and tracker do.

## 5. Limitations
* 139 crops from a 12-second window, one lecture.
* Nobody has labelled which classroom faces belong to which enrolled student, so this
  measures the *score distribution*, not accuracy. The distribution is enough to show the
  gap, not enough to quantify what recognition would achieve after it is closed.
* A 7-person gallery. A fuller gallery raises the chance of a spurious high score, which
  would make the picture worse, not better.
