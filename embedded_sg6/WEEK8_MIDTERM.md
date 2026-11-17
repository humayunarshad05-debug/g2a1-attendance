# SG-6 — Week 8 Midterm (Stage 1) Report
**Module:** Embedded Deployment & System Integration · **Members:** Malik Muhammad Rizwan, Ghulam Muhammad Khan
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

> **Superseded on 27 Oct 2026.** This document records the state at the Week 8
> midterm, when the Jetson had not been booted. It has since been booted and
> measured: see `documentation/G2A1_Jetson_Readings.pdf`. Rubric component C is
> now met; the remaining Jetson blocker is that there is no GPU path (no CUDA
> toolkit), so all readings are CPU-only. The rest of this document stands.


---

## 1. Read this first: the Jetson has not been touched

**There are no Jetson measurements in this project.** Not slow ones, not partial ones -
none. Every timing anywhere in this repository is a laptop CPU. The board has not been
booted, so JetPack version, power mode, CUDA availability, achievable FPS and memory
headroom are all unknown.

This matters beyond SG-6's own marks:
* It is **rubric component C (5 marks)** in its own right.
* **Labs 9-14 cannot start** for any sub-group, because every one of them is "deploy and
  profile on the Jetson".
* SG-1 and SG-3 each cost ~104 ms per frame on a laptop. Whether the system runs at 1 FPS
  or 10 FPS on the target hardware is currently a guess, and that number decides the
  design.

What exists instead is everything that can be prepared without the board: a reproducible
setup guide, a benchmark harness that runs unchanged on the Jetson, an automated
integration check, and real CPU baselines to compare against.

## 2. Status
| Lab | Deliverable | Status |
|---|---|---|
| 1-3 | Environment, workflow, interfaces | Done |
| 5 | Integration scaffolding (setup guide, benchmark, issue log) | Done |
| 6-7 | **Automated integration check, CPU baselines, issue triage** | **Done** |
| 8 | **Integration Gate 1 - whole system on real video** | **Done** |
| 9 | Jetson module deployment | **NOT STARTED - no board** |
| 10 | Jetson profiling & optimisation | **NOT STARTED - no board** |
| 11-14 | Integration Gate 2 → Face-Off | Not started |

## 3. What was delivered

### 3a. The integration check that CI was missing
`.github/workflows/integration-check.yml` has been calling
`embedded_sg6/check_integration.py` on every pull request for two weeks. **That file did
not exist**, so CI failed on every PR - the opposite of what a CI gate is for.

It exists now. It runs each pair's own gate test, then the whole pipeline, and writes
`INTEGRATION_STATUS_AUTO.md`:

```bash
python3 embedded_sg6/check_integration.py          # 9 checks
python3 embedded_sg6/check_integration.py --quick  # skip the slower suites
```

Current result: **9 passed, 0 failed, 0 skipped.** A check that needs something
deliberately kept out of git (a model, the recording, student photos) reports SKIP rather
than FAIL, so a fresh clone is green; a module whose code is broken reports FAIL and the
exit code turns CI red.

### 3b. Real CPU baselines, so Jetson numbers have something to beat
`embedded_sg6/jetson_benchmark.py` runs unchanged on the Jetson. On this laptop
(YuNet, the detector SG-1 selected, synthetic frames, 20 warm-up):

| Resolution | mean latency | p50 | p95 | FPS |
|---|---|---|---|---|
| 640x480 | 6.50 ms | 6.35 | 7.25 | 153.8 |
| 1280x720 | 17.39 ms | 17.08 | 18.21 | 57.5 |
| 1920x1080 | 48.18 ms | 47.27 | 52.60 | 20.8 |
| **2560x1440 (our camera)** | **87.47 ms** | 83.84 | 102.07 | **11.4** |

CUDA and CUDA-FP16 rows were **skipped, not failed**: this OpenCV has no CUDA and there
is no GPU. On the Jetson those rows are the entire point.

Two things follow for planning. Detection cost scales roughly with pixel count, and
SG-1's Lab 6 measurement says recall collapses below native resolution (0.976 → 0.289 at
1280 px). **The Jetson has to be fast at 2560x1440, or the system needs the tiled SCRFD
fallback** - it cannot simply be given smaller frames.

### 3c. Whole-system measurement (Integration Gate 1)
30 sampled frames of our own lecture, every module real:

| Stage | ms/frame | share |
|---|---|---|
| SG-1 detect | 104.55 | 48% |
| **SG-3 recognise** | **103.64** | **48%** |
| SG-2 quality | 12.97 | 6% |
| SG-4 track | 1.01 | 0.5% |
| SG-5 decide | 0.13 | 0.1% |
| **total** | ~222 ms | **2.7 FPS** |

**Recognition is now as expensive as detection.** Until SFace was wired in, SG-1 was 90%
of the budget; the system is now two heavy stages, and both need profiling. SG-4 and SG-5
together cost half a percent and can be ignored for optimisation.

### 3d. Issue triage
`INTEGRATION_ISSUES.md` - six issues, four closed this week (SG-2's upload damage), one
open and in progress (the SG-2/V1 contract mismatch, now bridged by an adapter), one
closed earlier. Every one names who owns it.

## 4. The three things SG-6 must do next, in order
1. **Boot the Jetson and run one command.** `python3 embedded_sg6/jetson_benchmark.py
   --workload synthetic` produces a row with no models and no dataset. Even that single
   row ends the "no measurements exist" problem.
2. **Record the environment** - JetPack/L4T, power mode, `jetson_clocks`, Python, OpenCV,
   whether OpenCV has CUDA - into `JETSON_SETUP.md` and `env_lock_jetson.txt`. If OpenCV
   has no CUDA, that is itself a finding and an integration issue.
3. **Decide camera placement.** SG-2 measured 431 of 809 real faces failing the yaw check
   because the camera looks at the tops of heads, and SG-3 measured that enrollment
   portraits do not transfer to this camera at all. Both point at the same fix, and it is
   SG-6's call.

## 5. Honest limitations
* No Jetson data of any kind.
* All timings are one laptop, synthetic frames for the benchmark, 30 sampled frames for
  the pipeline measurement.
* `check_integration.py` verifies that modules *run and honour their contracts*. It does
  not verify that their answers are correct - that is each pair's own evaluation.
* The integration status table is only as current as the last run.

## 6. Files
| Path | What |
|---|---|
| `check_integration.py` | runs every module's tests, writes `INTEGRATION_STATUS_AUTO.md` |
| `jetson_benchmark.py` | CPU vs CUDA vs FP16 latency/FPS/memory; runs unchanged on the Jetson |
| `JETSON_SETUP.md` | reproducible setup, environment table (**blank - needs the board**) |
| `INTEGRATION_WORKFLOW.md` | branches, pull requests, frozen interfaces |
| `INTEGRATION_STATUS.md` | weekly status, filled from real runs |
| `INTEGRATION_ISSUES.md` | every integration problem and its owner |
| `results/` | benchmark CSV/Markdown + system info JSON |
