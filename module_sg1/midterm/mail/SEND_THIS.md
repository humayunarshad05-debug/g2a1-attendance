# SG-1 - send this email

Everything needed for SG-1's post-midterm demo submission is in this folder.

## The email

| Field | Value |
|---|---|
| **To** | `unawaz.msee25seecs@seecs.edu.pk` |
| **Subject** | `CS-477 Midterm Demo – Group 2 – SG-1` |
| **Body** | paste from [`email_body.txt`](email_body.txt) |
| **Attachment** | `demo_video.mp4` from this folder |
| **Sent by** | one of the two SG-1 members - **not** a single person sending for all six sub-groups |

The advisory asks for one email per sub-group, naming all members, the group number
and the sub-group number. The body in `email_body.txt` already contains all three.

## The attachment

`demo_video.mp4` is in this folder (it is **gitignored** - it shows identifiable
classmates, so it must not be committed, only emailed).

If it is missing, or you want to re-record it:

```bash
python3 module_sg1/midterm/mail/make_demo.sh
```

That writes `demo_video.mp4` and `detector_comparison.jpg` here.

## Checklist before sending

- [ ] `demo_video.mp4` opens and plays. `make_demo.sh` sizes it at about 11 MB
      (960 px, 240 sampled frames, 10 s), comfortably under Gmail's 25 MB limit.
      If you re-generate it larger, check the size before attaching - Gmail
      silently converts an oversized attachment to a Drive link, which the
      marker may not be able to open.
- [ ] Subject line is exactly `CS-477 Midterm Demo – Group 2 – SG-1`
- [ ] Both members' names and registration numbers are in the body
- [ ] Sent to `unawaz.msee25seecs@seecs.edu.pk`
- [ ] A copy of the video is kept somewhere outside the repository
- [ ] The board item "PM | ALL | Email the demo video" is moved to Done

## What the video shows

Detection on our own lecture recording: the Haar baseline finding almost nothing,
YuNet finding essentially every face, and the boxes drawn live with the per-stage
timing panel. The still image `detector_comparison.jpg` is the same comparison in
one frame, useful if the video is too large to attach.

## Supporting material, if asked

| Question | Where the answer is |
|---|---|
| Why YuNet? | `module_sg1/midterm/README_mid_evaluation.md` section 2 |
| Latency / FPS, including Jetson | `module_sg1/midterm/latency.md` |
| How to run it | `module_sg1/midterm/code/RUN.md` |
| Full comparison table | `evaluation/sg1_cr29_lab6.md` |
