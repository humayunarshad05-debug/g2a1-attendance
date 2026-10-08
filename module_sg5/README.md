# SG-5 Attendance Decision & Validation
**Members:** Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)

# SG-5 Attendance Decision & Validation - Labs 1 through 5

This package converts timestamped identity/track observations into one attendance record per enrolled student per session. It includes a runnable baseline, alternative attendance rules, deterministic mock data, measured comparisons, documentation and tests. Runtime and evaluation use the Python standard library only.

**Scope:** SG-5 of Automatic Class Attendance Monitoring. Detection, face preprocessing, recognition, tracking and common Jetson deployment are owned by SG-1/2/3/4/6 respectively.

**Status:** local technical work through Week 5 is implemented. Interface 1.0 is a proposal pending team agreement. GitHub upload, reviewed merging, an actively used team Project board, a real coordination meeting, and individual technical questioning must happen with your team. All bundled attendance experiments are synthetic.

## Start here

Open a terminal in this folder. Use Python 3.10 or newer. The local `python` command was verified as Python 3.11.7. On Windows, `py -3` is an alternative only if your Python is registered with that launcher; on Linux/Jetson, use `python3` if appropriate. No `pip install` is needed.

```text
python -m sg5_attendance demo
python -m sg5_attendance evaluate
python -m unittest discover -s tests -v
python -m examples.sg4_to_sg5
```

The default demo uses the preliminary selected configuration, `configs/recommended.json`, on a present student plus a brief false match to an absent student. It prints live PRESENT decisions and writes JSON and CSV records under `results/demo/`.

Compare the preserved baseline with persistence on exactly the same case:

```text
python -m sg5_attendance demo --config configs/baseline_count.json --output results/local_runs/count
python -m sg5_attendance demo --config configs/persistence_2s.json --output results/local_runs/persistence
```

`evaluate` compares nine configurations across three rule families on 80 development sessions and 40 seed-separated synthetic holdout sessions. It writes `metrics.json`, `metrics.csv`, a selected configuration and `week5_report.md` to `results/week5/`. Attendance metrics reproduce exactly for unchanged source/configurations/data; host processing times vary.

## Files and evidence

| Path | Purpose |
|---|---|
| `sg5_attendance/engine.py` | Core attendance logic and session lifecycle |
| `sg5_attendance/models.py` | Validated observations/configuration |
| `sg5_attendance/io.py` | JSON/JSONL readers and record exports |
| `sg5_attendance/synthetic.py` | Reproducible synthetic fixtures and hashes |
| `sg5_attendance/evaluation.py` | Metrics, controlled comparison and candidate selection |
| `configs/baseline_count.json` | Baseline configuration retained for comparisons |
| `configs/experiments/` | Nine explicitly versioned configurations |
| `configs/recommended.json` | Preliminary candidate chosen on development data |
| `interfaces/` | Proposed V1 JSON schemas and concrete examples |
| `data/` | Anonymized roster, 120 labelled mock sessions and manifest |
| `results/week5/week5_report.md` | Actual synthetic experiment results and failure analysis |
| `results/baseline/` | Baseline demo output, configuration and metrics |
| `baselines/` | Frozen, hash-checked baseline source/configuration snapshot |
| `docs/requirements_matrix.md` | Requirement-to-evidence mapping and external actions |
| `docs/study_guide.md` | Explanation of algorithms, code and likely questions |
| `docs/week5_demo_script.md` | Lab demonstration sequence |
| `project_management/` | Board task list and contribution/coordination templates |

## Attendance policy

The implemented policy is **reliable identification during a declared attendance session**. PENDING is an internal status while the session is open. After explicit closure, unconfirmed students become ABSENT under this policy. PRESENT decisions are latched for the session and are emitted once.

A persistence threshold of one or two seconds measures the time span of identity evidence. It does not establish that a student attended a minimum fraction of the lecture. See `docs/attendance_policy.md` for the rationale for both policies and the requirements for a future duration policy.

## Proposed V1 interface

Input is a globally time-ordered stream of observations containing session ID, fresh recognition observation ID, time in seconds since session start, track ID, student ID/UNKNOWN, normalized confidence, freshness and optional quality validity. Higher confidence must mean stronger evidence; it is not assumed to be a calibrated probability. Unknown persons are never forced into enrolled IDs.

Output is an attendance record containing session/student, status, decision time, full rule configuration, evidence summary and provenance. Coordinates/images are unnecessary for SG-5. Detailed behavior and examples are in `docs/lab3_interface_and_experiment.md` and `interfaces/`.

Replay your own proposed V1 data without truth labels:

```text
python -m sg5_attendance replay --config configs/recommended.json --roster interfaces/examples/roster.json --session interfaces/examples/session.json --observations interfaces/examples/observations.jsonl --output results/local_runs/replay
```

## Current limitations and integration

- All measured attendance results come from synthetic scenario families, not classroom video. The holdout uses new seeds within those same families. Repeated archetypes do not justify statistical significance or a classroom accuracy claim.
- Recognition scores require agreement/calibration with SG-3/4. Confidence aggregation here averages scores; it does not multiply probabilities.
- Persistent confident upstream misidentification can cause false attendance. Brief visits, low-confidence observations and fragmented tracks can cause misses.
- Evidence is kept within a track before confirmation. Confirmed records are deduplicated by student/session, including re-entry. Upstream association remains responsible for coherent track identities.
- A confirmed PRESENT is not automatically revoked after later identity conflict; investigate such errors in upstream association and validation.
- Use one engine per session with a serialized, ordered stream. Concurrent callers must synchronize outside the engine. Session state is in memory; production restart recovery is future integration work.
- State has configured hard limits. Hitting a limit produces an explicit error rather than silently dropping evidence. Defaults retain up to 100,000 fresh observation IDs, 1,024 active tracks and 256 recent samples per track; inactive histories expire. Close sessions appropriately.
- No camera, face model, GPU, liveness implementation or third-party reference code is included. SG-6 Jetson validation is pending and is beyond the SG-5 Week 5 demonstration.

## Regenerate data

```text
python -m sg5_attendance generate --output data
```

The generator uses fixed seeds and writes SHA-256 hashes of roster, observations, sessions and truth. Evaluation verifies those hashes before use. Keep any real personal data outside Git and obtain the team's approved data location before adding references.

Generated text and `.gitattributes` preserve LF line endings so hashes remain reproducible when the module is cloned on Windows or Linux.

## Upload into the common repository

Copy this folder's contents under the team's `module_sg5/` folder. Do not create a competing main-team repository or copy a nested `.git` directory. See `docs/github_readiness.md` for upload, branch, issue/board and merge steps. No GitHub actions or historical commits are claimed by this local package.

Source requirements: semester guide pp. 2, 4-7; Week 5 assessment pp. 1-5 and 7-8. Source verification and research links are listed in `docs/lab2_research.md` and `docs/reference_screening.md`.
