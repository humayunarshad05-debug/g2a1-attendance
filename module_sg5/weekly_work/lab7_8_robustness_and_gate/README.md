# Labs 7-8 — Robustness and Integration Gate 1 (SG-5)

## Lab 7 — Robustness: what breaks the decision, and what the module refuses to do

### Failure analysis of the selected rule
The generated report lists the cases `vote_60` gets wrong on development data.

| Failure | Count | Cause | Can SG-5 fix it? |
|---|---|---|---|
| False attendance | 4 | an identity claimed **repeatedly and confidently** for someone absent | **No.** Any evidence rule that accepts repeated confident evidence accepts this. It has to be prevented by SG-3's threshold and SG-4's association |
| Missed attendance | 20 | brief visits, low-confidence observations, fragmented tracks | Partly - a lower vote ratio or fewer required observations trades it against false attendance |

That the false-attendance count is **identical (4) across six different configurations in
three rule families** is the strongest evidence that it is not a tuning problem. It is
the floor imposed by the input.

### Deliberate refusals
These are design decisions, each of which could have been an invisible bug:

* **State has hard limits** - 100,000 fresh observation IDs, 1,024 active tracks, 256
  samples per track. Hitting one raises an explicit error instead of silently dropping
  evidence, because silently dropping evidence in an attendance system means someone is
  marked Absent and nobody knows why.
* **Unknown people are never forced into an enrolled ID.** `UNKNOWN` propagates.
* **PRESENT is latched** and emitted once per student per session; re-entry does not
  produce a second record.
* **A confirmed PRESENT is not revoked** by later conflicting evidence. Arguable, and
  documented as such: the conflict should be investigated upstream, not papered over by
  flipping a record.
* **Confidence is averaged, not multiplied.** Multiplying would treat the scores as
  independent probabilities, which they are not.
* **Datasets are hash-verified before every evaluation**, so a corrupted or edited
  dataset fails loudly rather than quietly changing the results.

### Robustness still untested
* Behaviour under a real, uncalibrated confidence distribution from SG-3.
* Sessions longer than the synthetic archetypes.
* Restart recovery - session state is in memory, and a crash loses the session.
* Concurrency - one engine per session, with synchronisation left to the caller.

## Lab 8 — Integration Gate 1

SG-5 now runs at the end of the real pipeline, on real SG-4 tracks derived from real
SG-1 detections and real SG-3 recognition:

```bash
python integration/run_pipeline.py --video "Class Dataset/CR # 29 ... .mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json
```

### Result
```
SG-5 decide: 0.13 ms per frame
Unknown/unenrolled tracks seen: 69
S01..S07: Absent (confident frames=0)
```

* **No contract violations.** `validate_sg5()` passed: exactly one record per enrolled
  student, no invented students, valid statuses and evidence fields.
* **0.13 ms per frame** - the cheapest stage in the system.
* **69 tracks arrived carrying no identity evidence, and SG-5 marked nobody Present.**

That last line is the gate's real result for this module. Faced with a large amount of
input and no evidence in it, the module produced **zero false attendance**. It did not
invent a Present from track presence, from box count, or from anything other than
confirmed identity evidence - which is precisely the behaviour the whole module exists
to guarantee, and the one that would be easiest to get wrong.

### What this gate did NOT establish
* **Nothing about attendance accuracy.** Every student is Absent because SG-3 cannot yet
  recognise faces from this camera (see `module_sg3/weekly_work/lab8_integration_gate/`),
  so there was no evidence to decide on. A module that marks everyone Absent is correct
  here and would be useless in general; the two cases are indistinguishable from this run
  alone.
* **Nothing about the rule comparison.** `vote_60` was selected on synthetic data and
  remains selected on synthetic data.
* The pipeline currently uses SG-5's simpler Lab 3/4 `AttendanceDecider`
  (`module_sg5/attendance.py`), not the nine-configuration engine. Wiring
  `sg5_attendance` into `run_pipeline.py` is the obvious next integration step and has
  not been done.

### What would make this a real measurement
A **manual roll call for one recorded lecture**. That single artefact turns every
synthetic number in this module into a real one, and it is the evidence the 40-mark
integrated-system score depends on. It costs one person one lecture.
