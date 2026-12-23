# SG-5 - send this email

Everything needed for SG-5's post-midterm demo submission is in this folder.

## The email

| Field | Value |
|---|---|
| **To** | `unawaz.msee25seecs@seecs.edu.pk` |
| **Subject** | `CS-477 Midterm Demo – Group 2 – SG-5` |
| **Body** | paste from [`email_body.txt`](email_body.txt) |
| **Attachments** | `demo_video.mp4` (record it, see below - gitignored, never committed)<br>`G2A1_Lab11_Report_IEEE.pdf` - the latency report, 3 December 2026 |
| **Sent by** | Omer or Mahad - **not** one person sending for all six sub-groups |

The advisory asks for one email per sub-group, naming all members, the group number
and the sub-group number. The body in `email_body.txt` already contains all three.

## The attachment - not recorded yet

SG-5 has no `demo_video.mp4` in this folder. Record it before sending:

```bash
cd module_sg5 && python3 -m sg5_attendance demo
```

```bash
cd module_sg5 && python3 -m sg5_attendance evaluate
```

Screen-record both, then `results/week5/week5_report.md`. Keep it under about two
minutes - the evaluation asks for a short demo, not a full lecture. Save the file
here as `demo_video.mp4`; `*.mp4` is gitignored, so it will not be committed.

### What the video should show

- `demo` on one session: a student confirmed Present on repeated evidence, and a
  brief false match that is correctly **not** confirmed
- `evaluate`: the nine rules over 120 labelled sessions, and the selection rule
- the session report: who was present, when they arrived, when they left
- the honest part: all of it is synthetic until a roll call exists

## Checklist before sending

- [ ] `demo_video.mp4` is recorded and plays
- [ ] It is under 25 MB - Gmail silently converts an oversized attachment to a
      Drive link, which the marker may not be able to open
- [ ] Subject line is exactly `CS-477 Midterm Demo – Group 2 – SG-5`
- [ ] Both members' names and registration numbers are in the body
- [ ] Sent to `unawaz.msee25seecs@seecs.edu.pk`
- [ ] A copy of the video is kept somewhere outside the repository
- [ ] The board item "PM | ALL | Email the demo video" is moved to Done

## Supporting material, if asked

| Question | Where the answer is |
|---|---|
| Why `vote_60`? | `module_sg5/midterm/README_mid_evaluation.md` section 2 |
| Latency / FPS, including Jetson | `module_sg5/midterm/latency.md` |
| How to run it | `module_sg5/midterm/code/RUN.md` |
| The nine-rule comparison | `module_sg5/results/week5/week5_report.md` |
| The 120 labelled sessions | `module_sg5/data/` (SHA-256 manifest) |
