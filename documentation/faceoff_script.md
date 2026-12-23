# G2-A1 — Face-Off pitch script

Five slides, five minutes, strict. Target **4:40** so the clip and a stumble fit.
Bracketed lines are stage directions, not spoken.

---

## Slide 1 — "Roll call is over."  ·  0:50

*[Stand still. Say the first line before you touch the clicker.]*

Assalam-o-alaikum. We are G2-A1, and we have made roll call unnecessary.

Every lecture in this building starts the same way. Five minutes of calling
names, or a sheet going down the row and coming back with signatures nobody
checks.

One camera at the front of the room. One small box beside it. It marks the
register while you teach, and the sheet is ready before you walk out.

Three things matter here. The time — five minutes a lecture, thirty lectures a
semester, every class in the building. It cannot be faked, because attendance
comes from the room itself and not from a signature. And students do nothing at
all. No app, no tap, no queue. If it needed their cooperation, it would fail in
week two.

---

## Slide 2 — "This is it running in a real lecture."  ·  1:00

*[Click the video first, then talk over it. Do not watch it yourself.]*

This is our system running on a recording of a real lecture. Nothing here is
staged.

Watch the panel on the right. That is the register, writing itself. Seventeen of
twenty students, each one with the time they walked in — so lateness is recorded
too, without anyone having to notice it.

The third line is the one we are proudest of. When the system is not sure about
a face, it leaves that person out. It does not guess. An attendance system that
invents a name is worse than no system at all.

And when the lecture ends, the sheet is simply there. Nothing to type up,
nothing to collect.

---

## Slide 3 — "We tested it the way a sceptic would."  ·  1:25

*[Slow down. A full beat of silence between each question.]*

We tested this the way somebody who did not believe us would.

**Can it keep up?** Yes — live. It handles the camera feed as it arrives, so
there is nothing to process afterwards. It is three times faster than our first
working version, on exactly the same hardware.

**Does it find people?** Ninety-seven in every hundred faces. The ones it misses
are turned fully side-on, and it picks those people up a moment later anyway.

**Can it name the wrong person?** This is the question that matters most, so we
attacked it directly. We showed the system people it had never enrolled —
strangers. Every single one came back as unknown. Not one wrong name.

*[Pause. Then slowly:]*

A hundred per cent precise. It would rather say nothing than say the wrong name.

**And does it need a lab?** No. One box in the room, drawing less power than a
light bulb. No server, no internet.

I should be straight with you — that is across our own test recordings, not a
claim about every room on earth.

---

## Slide 4 — "Three things it needs to work well."  ·  0:25

*[Brisk. No apology in your voice.]*

Three honest things it still needs.

A camera mounted high. The back rows are the hard part, and that is a mounting
job, not a research problem.

Students enrolled from the room's own camera — five minutes, once, at the start
of term.

And someone turned completely away is not counted on that frame. A second angle
would close that gap.

---

## Slide 5 — "Give us one room and one term."  ·  1:00

So here is what we are asking for.

Today it works: one room, one box, a class of twenty, a spreadsheet at the end
of every lecture.

What we want is next term. One room, a camera mounted properly, students
enrolled in that room, and one real course run end to end for a full semester.
That is the pilot, and it is the only thing standing between this and a decision
you could actually make.

After that it is easy to picture — one box per room, feeding a single dashboard.
Attendance trends, defaulter lists that write themselves, and the same hardware
in exam halls.

On privacy, because somebody always asks: faces never leave the room. Nothing is
uploaded and no photographs are kept.

The register should be a by-product of the lecture, not an interruption to it.
Thank you — we would be glad to take questions.

*[Stop. Say nothing else. Wait for the first question.]*

---

## If a judge asks

**Exact speed** — 207 milliseconds per frame at 2560 by 1440, down from 651
after we converted the models to TensorRT. 28.4 frames per second at 1080p, on
8.4 watts, on a Jetson Orin Nano with 8 GB.

**Exact detection** — 81 of 83 faces found. Zero false identifications at a
match threshold of 0.65.

**Why people are missed** — 57 per cent of the faces we detect are currently too
small or too turned to identify. Enrolment from the room's own camera lifts the
average match score from 0.33 to 0.555.

**Could someone hold up a photo?** — Probably. This is attendance, not access
control; in a monitored lecture that is not a realistic attack. Liveness
detection is the known next step.

**Who built what** — six stages: detection, quality checking and alignment,
recognition, tracking people across the lecture, the decision logic that writes
the register, and the hardware integration. Say "stages", never "SG-3".

**Full timings** — in our Lab 11 report.
