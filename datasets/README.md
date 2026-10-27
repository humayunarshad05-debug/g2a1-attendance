# Datasets

**Do NOT commit large datasets or anyone's face to GitHub** (guide rule, and the law of not
being the group that leaked 52 classmates' photos). Keep only download instructions, label
files and small samples here. Everything under `datasets/raw/` is gitignored, as is
`Class Dataset/`.

| Dataset | Used by | What for | Where |
|---|---|---|---|
| Mock cartoon data | everyone | interface testing only (NOT accuracy claims) | `python interfaces/make_mock_data.py` |
| **`cr29_2026-10-06`** (our lecture recording) | SG-1, SG-4, SG-6 | **real** detection/tracking test data | `Class Dataset/CR # 29 ... .mp4`, 70 min, 2560x1440, 25 fps |
| **Our enrollment photos** | SG-2, SG-3 | the gallery of registered students | `Class Dataset/IMG_*.HEIC`, 52 portraits, 4032x3024 |
| WIDER FACE | SG-1 | public benchmark with many small faces | official WIDER FACE website |
| LFW | SG-2, SG-3 | face verification / effect of alignment | official LFW website |

---

## A. Building the detection test set (SG-1, SG-4)

Four commands, run from the repo root. Steps 1, 2 and 4 are automatic; **step 3 is human work
and is the only part that makes the numbers trustworthy.**

```bash
# 1. sample frames spread across the whole lecture (not 30 consecutive near-duplicates)
python datasets/tools/extract_frames.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --out datasets/raw/cr29_2026-10-06 --count 12

# 2. propose candidate boxes with an ensemble of detectors at low thresholds
python datasets/tools/preannotate.py --session datasets/raw/cr29_2026-10-06

# 3. render review sheets, then CHECK THEM BY EYE and write your decisions
python datasets/tools/review_sheet.py --session datasets/raw/cr29_2026-10-06 --frames 1,3,5

# 4. apply the review -> gt.json in the format eval_sg1.py expects
python datasets/tools/build_gt.py --session datasets/raw/cr29_2026-10-06 \
    --review datasets/raw/cr29_2026-10-06/review.json
```

### Step 3 in detail: how to review
`review_sheet.py` writes, per frame, an `_overview.jpg` (whole frame, every candidate
numbered; **green = several detectors agreed, red = only one did, so look twice**) and four
`_qN.jpg` quadrant crops at **native resolution** with a labelled 100-px grid. Shrinking a
2560x1440 frame to fit a screen turns a back-row face into a smudge, which is where
annotation mistakes come from - so judge from the quadrants, not the overview.

Write decisions into `review.json`:

```json
{"frame_0003.png": {
   "drop":   ["c4", "c13"],
   "ignore": ["c31"],
   "add":    [[1812, 640, 44, 52]],
   "note":   "c4 = empty chair back; c13 = duplicate of c9; c31 = back of a head"}}
```

| List | Meaning |
|---|---|
| `drop` | not a face at all (a chair, an arm, a water bottle), **or** the worse of two boxes on one face |
| `ignore` | honest annotators would disagree - see the protocol below |
| `add` | a face no detector proposed; read `[x, y, w, h]` off the quadrant's grid |

### Annotation protocol (agree this once, write it down, follow it)
1. **A face counts** if at least one eye and part of the nose/mouth region is visible -
   roughly, if a human could tell who it is. This matches what the system must do: a face
   SG-3 cannot recognise is not a face SG-1 needs to find.
2. **The back of a head is not a face.** Neither is an ear alone.
3. **Ambiguous -> `ignore`, never a guess.** Head turned so far only a cheek shows, head
   bowed into shadow, face behind another head. Ignore regions are scored like WIDER FACE's:
   a detection landing there is **neither** a hit nor a false positive, and they are left out
   of the recall denominator. One judgement call then cannot swing a comparison.
4. **One box per face**, around the visible face only - not the hair, not the neck.
5. **Occluded faces still count** if rule 1 holds; box the whole face, including the hidden
   part, as you estimate it.

### The honesty problem with pre-annotation - read before quoting any number
Ground truth seeded by detectors is **biased towards those detectors**. A face that no
detector in the ensemble proposed can only enter the ground truth if a human notices it
unaided. That inflates recall for every detector in the ensemble, most of all the strongest.
So:
* Recall figures measured this way are **upper bounds**, and they are not a fair
  detector-vs-detector comparison unless the human sweep was genuinely thorough.
* Say so wherever the numbers appear (see `module_sg1/weekly_work/lab6_*/README.md`).
* Before any final or published claim, label a set **from scratch** in CVAT or LabelImg with
  no detector in the loop, and compare the two. Our `gt.json` is the fast path for Labs 6-8,
  not the Lab 13 blind-validation set.

### Current state of `cr29_2026-10-06`
| | |
|---|---|
| Frames extracted | 12, spread 3.5 - 61 min across the lecture |
| Frames labelled | **3** (`frame_0001`, `frame_0003`, `frame_0005`) |
| Scored faces | 83 (27.7 per frame) + 4 ignore regions |
| Face sizes | small <40 px: 50, medium 40-80: 33, large >80: 0 |
| Reviewer | agent-assisted pass: every single-source candidate and every overlapping pair checked at 2x-8x zoom, plus a quadrant sweep for misses. 16 candidates rejected, 0 missed faces found. |
| **Still to do** | the SG-1 pair re-checks those 3 frames independently, then labels frames 0, 2, 4, 6-11 the same way. 12 labelled frames ~= 330 faces is a usable Lab 6 test set; 3 frames is a pilot. |

Every face in this room is 23-65 px wide. **There is not a single face over 80 px**, so the
"large face" column of every result table is empty by construction - worth remembering before
reading too much into a metric that is averaged over size bins.

---

## B. Building the enrollment set (SG-3)

`Class Dataset/` is **one folder per student, named after them**, with 1-4 photos inside:

```
Class Dataset/
    Hamayun Arshad/   IMG_4755.HEIC  IMG_4756.HEIC
    M Ibraheem/       IMG_4729.HEIC  ...
```

One command turns that into a gallery:

```bash
python3 datasets/tools/build_named_gallery.py
```

It converts HEIC, takes the largest face per photo (several have someone in the
background), aligns to 112x112 through SG-2, averages the embeddings per student and
writes `module_sg3/week5_sface/galleries/class.json`. It also reports which students
have only one usable photo, and which pairs sit closest in embedding space.

**Re-run it after any rename, addition or deletion.** The crops under
`datasets/raw/enrollment_named/` and the gallery are both derived artefacts; the tool
prunes crop folders whose source folder has gone.

Current state: **22 students, 51 photos.** Five have a single usable photo
(Hashir Arif, Sherayar, Taha Mehmood, Tayyaba Naveed, Umar Muktar) and will be the
weakest entries - averaging two or more captures is what makes a gallery robust.

### Enrolling from the camera instead
Measured (`module_sg3/weekly_work/camera_enrolment_experiment/`): phone portraits score
0.33 against classroom crops, the level of a *wrong* match, while crops enrolled from the
camera score 0.60. For the deployment gallery use:

```bash
python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180
```

It enrols by seat and writes a label sheet so a human can put names to `SEAT_01 ...`
in one pass.

### Consent and privacy
* Only include someone who **agreed, in writing**, and tell them what it is for.
* Use the registration number rather than a name wherever the mapping is stored.
* Galleries and embeddings are personal data too - they stay out of git with the photos.
* Keep the repository private regardless.

## Rules for our own recordings
- Record **only with permission**, and say what it is for.
- Store recordings outside the repo; log here where they are and what is in each clip.
- Keep some clips **untouched until Lab 13** (held-out blind validation). The 70-minute
  recording is long enough to split: Labs 6-12 use the first half, Lab 13 uses frames from
  the second half that nobody has looked at.

## Recording log
| File | Date | Duration | People | Conditions | Stored at |
|---|---|---|---|---|---|
| `CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4` | 2026-10-06 | 70.1 min, 2560x1440 @25fps | ~30 students | overhead rear-corner CCTV, daylight + fluorescent, students arriving/leaving, many faces turned away from the camera | `Class Dataset/` (gitignored, 1.7 GB) |
| `IMG_4699 - IMG_4809.HEIC` (52 files) | 2026-10-19 | still photos, 4032x3024 | 52 students, one per photo | frontal, seated, whiteboard background, even light | `Class Dataset/` (gitignored) |
