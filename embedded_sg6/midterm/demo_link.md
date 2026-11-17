# SG-6 - demo video

## Demo video

The video is **not committed**: it shows identifiable classmates, and everything under
`*.mp4` is gitignored for that reason. Record it, keep it out of the repository, and
attach it to the sub-group email (see `documentation/midterm_demo_emails.md`).

### Record it

```bash
python3 integration/live_demo.py --camera 0 \
    --gallery module_sg3/week5_sface/galleries/class.json \
    --save demo_video.mp4 --max_frames 600
# or screen-record the window during a live run on the Jetson
```

That writes an annotated MP4 showing the module working on our own data. Keep it under
about 2 minutes; the evaluation asks for a short demo, not a full lecture.

### What the video should show
- the board booting and `nvpmodel`, `tegrastats`, `lsblk` identifying the platform
- 9/9 integration checks passing **on the Jetson**
- the live demo running on the USB camera at 30 FPS with the attendance panel
- the blockers, honestly: no GPU path, 1 GB memory headroom, camera at 10 fps above 640x480 because MJPG is not requested

### Where the file is
Put it next to this file as `demo_video.mp4` (gitignored), or if the team stores it on
Drive, replace this file's last line with the link.

**Current status:** not yet recorded. Owner: Rizwan / Ghulam.
