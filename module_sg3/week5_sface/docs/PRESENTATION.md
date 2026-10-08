# SG3 presentation and live-demo script

## Opening (30 seconds)

“Our module converts an aligned face crop into identity evidence for tracking. SFace produces an embedding, the gallery search finds the nearest enrolled student, and a threshold decides KNOWN versus UNKNOWN. Quality-rejected crops are kept separate. Attendance remains the responsibility of later modules.”

## 1. GitHub/interface check (1–2 minutes)

Show `modules/sg3`, separate `enroll.py` and `infer.py`, configurations, tests and the shared interface document. Show actual team branch/commits/PR when available. Explain that this proposed contract still needs reconciliation if the team already froze a different V1.

## 2. Runnable current module (2 minutes)

From `modules/sg3`:

```sh
python scripts/mock_demo.py
python scripts/placeholder_demo.py
```

The first needs only Python. The second needs installed requirements and bundled/downloaded models. Say explicitly: “These inputs are constructed vectors or geometric placeholders. The demo proves code flow and model execution; it does not measure student recognition.” Open `results/placeholder_run/predictions.jsonl`, its comparison table and annotated demo image.

For a face demo after consented enrollment:

```sh
python scripts/demo.py --gallery galleries/sface.json --source 0 --show
```

Show one enrolled and one non-enrolled participant, then explain failures honestly. Do not claim this live spot check replaces held-out evaluation. Use a consented video if the webcam is unavailable.

## 3. Week 5 experiment (3–4 minutes)

Show the synthetic table in `WEEK5_REPORT.md` and the sample-level errors. Explain why the stricter threshold lowers false acceptance but raises rejection, and why equivalent cosine/L2 settings agree. Show the real experiment command and exported metric definitions. Replace the pending table only after measuring real data.

## 4. Analysis and Week 6 decision (2 minutes)

“SFace is our current implementation candidate. The classroom threshold is still uncalibrated. Next we will freeze validation/test data, choose an operating point by false-accept risk, review pose/blur/lighting errors, and measure latency and memory on Orin Nano. buffalo_s is an optional model comparison with its own gallery.”

## 5. Questions both members should answer (1–2 minutes)

- Why is similarity not a probability?
- Why do models require separate galleries and hashes?
- What are the denominators of FAR and FRR, and where do wrong-ID matches go?
- Why is a single KNOWN result not attendance?
- Why must threshold selection use validation rather than test data?
- What do per-face latency, wall FPS and process RSS each include?

## Before presenting

- [ ] Install dependencies and run all tests.
- [ ] Run both demos offline once; have output files open as a fallback.
- [ ] Confirm model checksums and configuration names.
- [ ] Clearly label synthetic results; keep Jetson/real-face claims Not Verified until measured.
- [ ] If using people, enroll only approved data locally and keep it out of Git.
- [ ] Obtain SG2/SG4 agreement on actual V1 contract.
- [ ] Add genuine GitHub/Project board and member-contribution evidence.
- [ ] Record unresolved blockers and the Week 6 plan.
