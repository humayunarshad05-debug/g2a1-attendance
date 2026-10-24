# SG6 — Integration and platform report (Weeks 5-8)

Blanks below are blanks on purpose. Where a measurement does not exist, this report says
so rather than guessing, and says what it would take to get it.

## Task
Verify the common Git/Jetson integration environment, run a representative upstream
module on the Jetson, and compare CPU and GPU execution.

## Environment

**Jetson: NOT VERIFIED — the board has not been booted.**

| | |
|---|---|
| Board | ______ |
| L4T / JetPack | ______ |
| Power mode / `jetson_clocks` | ______ |
| Python | ______ |
| OpenCV (CUDA: yes/no) | ______ |
| Package versions | `env_lock_jetson.txt` — not yet created |

Step-by-step setup is in `JETSON_SETUP.md` and has not been executed.

**Development host (where every number in this project comes from):**
macOS, Python 3.9.6, OpenCV 4.14.0 **without CUDA**, onnxruntime 1.19.2 (CPU).
Recorded in `results/system_info_*.json`.

## Module on the host
YuNet — the detector SG-1 selected in Lab 6, and the model SG-2 also uses for landmarks —
through `jetson_benchmark.py`, synthetic frames, 20 warm-up frames.

| Backend | Resolution | Mean latency (ms) | p50 (ms) | p95 (ms) | FPS | GPU util |
|---|---|---|---|---|---|---|
| CPU | 640x480 | 6.50 | 6.35 | 7.25 | 153.8 | n/a |
| CPU | 1280x720 | 17.39 | 17.08 | 18.21 | 57.5 | n/a |
| CPU | 1920x1080 | 48.18 | 47.27 | 52.60 | 20.8 | n/a |
| CPU | **2560x1440** (our camera) | **87.47** | 83.84 | 102.07 | **11.4** | n/a |
| CUDA FP32 | — | **skipped** | | | | no CUDA, no GPU on this host |
| CUDA FP16 | — | **skipped** | | | | no CUDA, no GPU on this host |

Observations:
* Latency tracks pixel count almost linearly; p95 sits within 17% of the mean, so timing
  is stable and a mean is a fair summary.
* **The system cannot simply be given smaller frames to go faster.** SG-1 measured recall
  collapsing from 0.976 at native resolution to 0.289 at 1280 px, because our faces are
  22-81 px. Either the Jetson is fast at 2560x1440, or SG-1's tiled-SCRFD fallback is
  used, which is resolution-independent but ~10x the cost.
* The CUDA rows are **skipped, not failed**. On the Jetson they are the entire point of
  this table, and they are the first thing to fill in.

## Whole system (Integration Gate 1, real recording, 30 sampled frames)

| Stage | ms/frame | share |
|---|---|---|
| SG-1 detect (YuNet, native) | 104.55 | 48% |
| SG-3 recognise (SFace) | 103.64 | 48% |
| SG-2 quality + align | 12.97 | 6% |
| SG-4 track | 1.01 | 0.5% |
| SG-5 decide | 0.13 | 0.1% |
| **End to end** | **~222** | **2.7 FPS** |

Detection and recognition each account for about half the budget; the last two stages are
free. Optimisation effort on the Jetson belongs entirely to SG-1 and SG-3.

## Integration status
All sub-group modules were checked with `python3 embedded_sg6/check_integration.py`:
**9 checks, 9 passed, 0 failed.** Tables: `INTEGRATION_STATUS.md` (human) and
`INTEGRATION_STATUS_AUTO.md` (generated).

Every pull request into `integration` and `main` runs the same check through
`.github/workflows/integration-check.yml`. That workflow has been failing since it was
added, because the script it calls did not exist until now (issue 7).

## Integration issues
**10 logged, 8 closed, 2 open.**

The two open ones:
* **Issue 6** — SG-2's field names do not match the frozen V1 contract
  (`bbox`/`normalized_face`/`reject_reasons` against `box`/`aligned_face`/`reject_reason`).
  Bridged by an adapter in `run_pipeline.py`; needs a team decision, not a workaround.
* **Issue 10** — enrolment photographs do not transfer to the classroom camera. The most
  damaging open item in the project.

## System-level note
Detector or recogniser speed alone is not attendance-system performance. Each downstream
sub-group can work against mock upstream input (`module_sg2/mock_sg1.py`,
`interfaces/mock/`), so nobody waits for anybody — but the converse is also true: a module
that only ever sees mock input has not been tested. Three of the five modules now run on
real data; SG-5 is still synthetic-only.
