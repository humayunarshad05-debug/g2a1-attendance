# Build verification — 2026-10-08

Executed locally: Windows 11, AMD64, Python 3.12.14, OpenCV 4.11.0, NumPy 2.2.6, psutil 7.0.0. CPU inference. Host CPU model and power state were not controlled; these are execution checks, not comparative hardware benchmarks.

- 10 unit/integration tests passed, including threshold boundaries, cosine/L2 equivalence, invalid embeddings, model/alignment mismatches, metric denominators, quality rejection and valid/invalid crop handling.
- Three mock configurations ran with six deliberately constructed 3D vectors (four known, two unknown).
- SFace and YuNet models downloaded from pinned OpenCV Zoo revision 47534e27c9851bb1128ccc0102f1145e27f23f98 and verified against upstream LFS SHA256. Model files and third-party licenses are bundled for offline use after dependency setup.
- SFace enrolled two geometric placeholder identities; JSONL inference processed three crops; the experiment ran all three SFace configurations on the identical three-image set after five warmups per configuration.
- Aligned-image folder demo ran, exported an annotated image and JSONL.
- YuNet detector path ran on a geometric placeholder and returned zero detections. This verifies load/API execution, not detection quality or real-face alignment.

| Configuration | Placeholder crops | Mean SG3 ms | p95 ms | End RSS MiB |
|---|---:|---:|---:|---:|
| 00_sface_cosine | 3 | 14.586 | 15.226 | 129.7 |
| 01_sface_strict | 3 | 13.239 | 13.742 | 132.8 |
| 02_sface_l2 | 3 | 11.242 | 11.797 | 133.9 |

Only three geometric crops were timed; the sample size is too small for performance conclusions. Accuracy-like values in their raw files are retained for pipeline checking and must not be cited as face-recognition accuracy. Timing differences across equivalent metric configurations reflect a tiny uncontrolled run, not proven speed benefits.

See `build_test_log.txt` and `modules/sg3/results/`. Webcam acquisition, real student-face recognition, buffalo_s execution, and physical Jetson operation remain **Not Verified**. The implementation and runnable commands are provided for those follow-up checks. No GitHub remote, commit history, Project board, or actual team V1 compatibility was verified.

Additional execution checks: one-command `placeholder_demo.py` passed; a four-frame generated geometric MJPEG video passed the video input path with `--aligned`. Webcam and real-face video remain untested.
