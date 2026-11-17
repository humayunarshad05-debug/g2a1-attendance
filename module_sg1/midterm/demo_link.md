# SG-1 - demo video

## Demo video

The video is **not committed**: it shows identifiable classmates, and everything under
`*.mp4` is gitignored for that reason. Record it, keep it out of the repository, and
attach it to the sub-group email (see `documentation/midterm_demo_emails.md`).

### Record it

```bash
python3 module_sg1/make_demo_images.py \
    --frame datasets/raw/cr29_2026-10-06/frames/frame_0003.png \
    --gt datasets/raw/cr29_2026-10-06/gt.json --frame_id 3
# then screen-record the comparison image and evaluation/sg1_cr29_lab6.md
```

That writes an annotated MP4 showing the module working on our own data. Keep it under
about 2 minutes; the evaluation asks for a short demo, not a full lecture.

### What the video should show
- the gate test passing (contract honoured)
- boxes drawn on a real classroom frame, with the comparison against Haar
- the resolution sweep, which is the finding: accuracy is governed by pixels-on-face, not by which model you pick

### Where the file is
Put it next to this file as `demo_video.mp4` (gitignored), or if the team stores it on
Drive, replace this file's last line with the link.

**Current status:** not yet recorded. Owner: Abbas / Hamayun.
