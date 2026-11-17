# SG-4 - demo video

## Demo video

The video is **not committed**: it shows identifiable classmates, and everything under
`*.mp4` is gitignored for that reason. Record it, keep it out of the repository, and
attach it to the sub-group email (see `documentation/midterm_demo_emails.md`).

### Record it

```bash
python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \
    --start 1200 --frames 60 --stride 5
# screen-record that run and evaluation/sg4_cr29_lab6.md
```

That writes an annotated MP4 showing the module working on our own data. Keep it under
about 2 minutes; the evaluation asks for a short demo, not a full lecture.

### What the video should show
- the gate test: five people tracked, zero ID switches
- the six-tracker comparison on real detections, and the seat-cluster reference
- the negative result: why SORT loses on seated students

### Where the file is
Put it next to this file as `demo_video.mp4` (gitignored), or if the team stores it on
Drive, replace this file's last line with the link.

**Current status:** not yet recorded. Owner: Shehryar / Hussain.
