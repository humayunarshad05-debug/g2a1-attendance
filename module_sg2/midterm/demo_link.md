# SG-2 - demo video

## Demo video

The video is **not committed**: it shows identifiable classmates, and everything under
`*.mp4` is gitignored for that reason. Record it, keep it out of the repository, and
attach it to the sub-group email (see `documentation/midterm_demo_emails.md`).

### Record it

```bash
python3 module_sg2/demo.py --image <a photo> --rotate 30
# screen-record that window, then evaluation/sg2_cr29_thresholds.md
```

That writes an annotated MP4 showing the module working on our own data. Keep it under
about 2 minutes; the evaluation asks for a short demo, not a full lecture.

### What the video should show
- a tilted face going in and an upright 112x112 crop coming out
- the gate test: every output key, correct shape when accepted, reasons when rejected, no crash on a broken box
- the threshold table on real classroom faces, and the finding that yaw rather than face size is the binding constraint

### Where the file is
Put it next to this file as `demo_video.mp4` (gitignored), or if the team stores it on
Drive, replace this file's last line with the link.

**Current status:** not yet recorded. Owner: Ibraheem / Haleema.
