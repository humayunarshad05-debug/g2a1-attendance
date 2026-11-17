# Live demo — the whole system, running, with a picture

`integration/live_demo.py` runs every sub-group's module together on a video file or a
camera and draws what each one is doing. It is the thing to show at the midterm.

## First: build the gallery from your named folders

`Class Dataset/` now has one folder per student (`Hamayun Arshad/`, `M Ibraheem/`, ...)
with 1-4 photos inside. Turn that into a gallery once:

```bash
python3 datasets/tools/build_named_gallery.py
```

22 students, 52 photos, averaged per person -> `module_sg3/week5_sface/galleries/class.json`.
It also prints which students have only one usable photo, and which pairs sit closest
together in embedding space (the ones most likely to be confused).

## Then run it

```bash
# our lecture recording, from 10 minutes in
python3 integration/live_demo.py --video integration/myclassdata.mp4 \
    --start 600 --gallery module_sg3/week5_sface/galleries/class.json

# live camera
python integration/live_demo.py --camera 0 --gallery module_sg3/week5_sface/galleries/verified.json

# record the annotated view instead of showing a window
python integration/live_demo.py --video <file> --save demo.mp4 --no_window --max_frames 300
```

Leave `--gallery` off and recognition is skipped: detection, quality, tracking and the
attendance panel still run, which is the fastest way to show the pipeline without
needing a gallery.

| Key | |
|---|---|
| `SPACE` | pause |
| `q` / `Esc` | quit |
| `s` | screenshot |
| `r` | reset attendance |
| `p` | hide/show the roster panel |
| `[` `]` | detect less / more often (watch the FPS change live) |

## Processing a whole lecture

```bash
python3 integration/live_demo.py --video integration/myclassdata.mp4 \
    --every 125 --gap_tolerance 120 \
    --gallery module_sg3/week5_sface/galleries/camera.json \
    --sg3_config module_sg3/week5_sface/configs/sface_camera_065.json --no_window
```

105,000 frames sampled one per 5 seconds, **70 minutes of lecture in about 3 minutes**.
Seeking costs more than decoding, so the FPS figure drops - that is expected, and
irrelevant when the job is a session report rather than a live view.

## The session log: who was here, and when

Every run writes three files to `integration/output/`:

| File | What |
|---|---|
| `session.md` | readable report: arrived, left, spells, minutes, coverage, plus a minute-by-minute occupancy chart |
| `session.csv` | the same table for a spreadsheet |
| `session.json` | full detail including every interval `[start, end]` per student |
| `attendance_live.json` | the frozen V1 Present/Absent record, unchanged |

```
| Student          | Status  | Arrived | Left  | Spells | Minutes | Coverage |
| Fatima Tuz Zahra | Present | 10:00   | 10:35 | 1      | 0.6     | 99%      |
| Abbas Rahman     | Present | 10:02   | 10:12 | 1      | 0.2     | 26%      |
| Mahad            | Present | 10:11   | 10:35 | 1      | 0.4     | 68%      |
```

Times are mm:ss into the recording. **Spells** is how many separate times a student
appears - someone who steps out and comes back has two. A spell ends when a student has
not been recognised for `--gap_tolerance` seconds (default 30), because recognition is
not continuous: faces turn away, SG-2 rejects frames, and each track is only
re-recognised every couple of seconds. Appearances shorter than `--min_spell`
(default 2 s) are dropped as noise.

## What you are looking at

| Colour | Meaning |
|---|---|
| **green** | SG-5 has confirmed this person Present |
| **yellow** | SG-3 recognised a student, SG-5 does not have enough evidence yet |
| **grey** | tracked, but recognised as nobody we enrolled (`UNKNOWN`) |
| **red** | SG-1 found a face and **SG-2 rejected it** — the reason is printed underneath |

The red boxes are the most useful thing on screen. They are the project's central
finding made visible: most faces in this room are rejected as *turned away* before
recognition is ever attempted.

The right-hand panel shows the roster with live Present/Absent and confident-frame
counts, the achieved FPS, and **the real cost of each stage** — so the speed trade-off
is on screen rather than hidden in a report.

## How it reaches real time

Running every stage on every frame costs ~222 ms (2.7 FPS). Measured on the class
recording at 2560x1440, this does it in **~22-25 FPS**, which is the video's own rate:

```
25.5 FPS | detect 85.7ms  align 9.9ms  recognise 9.0ms  track 0.8ms  decide 0.0ms
```

Three decisions, each of which is a real engineering argument, not a trick:

1. **Detection runs every `--detect_every` frames** (default 3). Between them the
   previous boxes are redrawn. SG-4 measured a seated student's face staying inside a
   face-width over a 12-second window, so 120 ms of staleness costs almost nothing —
   and it divides the 86 ms detection cost by three.
2. **Recognition runs at most once per track per `--recognize_every` seconds**
   (default 2). This is the reason SG-4 exists: once a face belongs to a track its
   identity rides along. 27 faces per frame becomes a handful of recognitions per
   second. It uses `tracker.add_identity()`, which feeds the vote back into the track
   after the tracker has handed out ids.
3. **Tracking and the attendance decision run on every frame** — they cost 0.9 ms and
   0.0 ms, so there is nothing to save.

What we did **not** do is shrink the detector's input. `--detect_size` exists, but
SG-1's Lab 6 measurement is that recall collapses from 0.976 at native resolution to
0.289 at 1280 px, because our faces are 22-81 px. Buying FPS that way would cost the
system most of its accuracy, so it is off by default.

## Useful flags

| Flag | Default | Why you would change it |
|---|---|---|
| `--detect_every N` | 3 | 1 for maximum accuracy, 5-10 for a slow machine |
| `--recognize_every S` | 2.0 | lower if people come and go, higher to save time |
| `--detect_size PX` | 0 (native) | only if the Jetson cannot manage native frames — read the warning above |
| `--detector` | yunet | `scrfd` is the Lab 7 fallback; `haar` is the Week 4 baseline, for contrast |
| `--tracker` | iou | `sort` / `byte` — SG-4 measured these as worse on seated students |
| `--sg2_config` | relaxed | SG-2's defaults accept 2.5% of real faces; the relaxed set accepts 45% |
| `--min_frames`, `--min_duration` | 10, 1.0 | SG-5's evidence rule for Present |
| `--realtime` | off | for video, skip frames to stay in sync with the wall clock |
| `--every N` | 1 | sample every Nth video frame. `--every 125` walks a 70-minute lecture in ~3 minutes, one sample per 5 seconds — plenty for an attendance record |
| `--start S` | 0 | seconds into the video. Omit it to start from the beginning |
| `--gap_tolerance S` | 30 | a gap longer than this ends a spell. Raise it for a whole lecture, where students look away for minutes at a time |

## How much to trust the names

Every run ends with a verdict, computed from the actual match scores against SG-3's
measured reference (a genuine match scores 0.68-0.86, two *different* people ~0.24):

```
--- how much to trust these names ---
  UNRELIABLE - do not use this as an attendance record
  mean match 0.325, close to the ~0.24 that two DIFFERENT people score.
  99 of 305 recognition attempts returned a name (32%)
```

This is the current state with portrait enrolment, and it is deliberately loud: a
system that quietly reports unreliable identities as an attendance record produces
exactly the false Present the project forbids. The same verdict is written into
`session.md`.

The named gallery *did* help - mean match against the gallery rose from 0.237 (7
pseudonymous students, one photo each) to 0.336 (22 students, up to 4 photos averaged).
It is still far short of the genuine range. The fix is integration issue 10: enrol
3-5 crops per student **through the classroom camera**, then run this again and watch
the verdict change.

## What this demo honestly shows

It shows **the system running end to end in real time on real data**: detection,
quality gating, recognition, tracking, the attendance decision and the per-stage cost.

It does **not** show working attendance. Every track comes out `UNKNOWN`, because SG-3
measured that our portrait-enrolled gallery does not transfer to this camera (classroom
crops score 0.237 against it; two different people score 0.240). The panel will read
`Present 0/7`, and that is the true state of the project, not a bug in the demo. Fixing
it means re-enrolling through the classroom camera — integration issue 10.

Timings above are a laptop CPU. The same pipeline has since been measured on the
Jetson Orin Nano (27 Oct 2026): **30 FPS live on a USB camera at 640x480**, and
0.8 FPS on 2560x1440 recorded video. See `documentation/G2A1_Jetson_Readings.pdf`.
