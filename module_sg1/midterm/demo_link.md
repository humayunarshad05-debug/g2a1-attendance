# SG-1 - Classroom Face Detection - demo video

**Two final demo videos are committed in this folder.**

| Video | Shows | Length | Size |
|---|---|---|---|
| [`sg1_detection_demo_classroom_FINAL.mp4`](sg1_detection_demo_classroom_FINAL.mp4) | Detection on a full lecture room | 10 s | 11 MB |
| [`sg1_detection_demo_FINAL.mp4`](sg1_detection_demo_FINAL.mp4) | Detection running live on a webcam | 18 s | 20 MB |

### `sg1_detection_demo_classroom_FINAL.mp4` — the classroom run

YuNet detecting every face in one of our own lecture recordings (CR # 29): 25
faces found in a single frame across all rows, each boxed and numbered, with
the ones SG-2 later rejects marked on the spot — `turned away`, `too dark`.
This is the video that shows what the detector actually faces in a real room,
including the small back-row faces that are the hard part of this project.

### `sg1_detection_demo_FINAL.mp4` — the live run

Detection running live on a webcam: a face found and bounded every frame, with
the per-stage timing printed on screen (SG-1 detect 22.5 ms) and the attendance
panel confirming the detection reached the rest of the pipeline.

This recording is shared with SG-2: detection and alignment run in the same
pass over the same frames, so a face cannot be shown being aligned without
first being detected.

---

| | |
|---|---|
| Location | `module_sg1/midterm/` |
| Format | H.264 `.mp4`, both well under GitHub's 100 MB limit |
| Version | Final / updated versions for the `v1.0-final` submission |
| Also attached to | the [`v1.0-final` release](https://github.com/humayunarshad05-debug/g2a1-attendance/releases/tag/v1.0-final) under the same filenames |

The complete end-to-end demo for the whole project is at
[`deliverables/end_to_end_demo.mp4`](../../deliverables/end_to_end_demo.mp4).
Every deliverable is indexed in the [root README](../../README.md).
