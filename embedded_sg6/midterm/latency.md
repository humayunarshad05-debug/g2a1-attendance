# SG-6 - latency and FPS

**Embedded Deployment & System Integration** &middot; G2-A1 &middot; submitted 2026-11-17

Share this file with the other sub-groups: the per-stage numbers below are what the team
uses to decide where optimisation effort goes.

## Measurements

| What is timed | Laptop (dev host) | Jetson Orin Nano | FPS |
|---|---|---|---|
| Whole pipeline, 2560x1440 recorded video | 222 ms (2.7 FPS) | 757 ms (0.8 FPS) | 0.8 |
| Live camera, 640x480 | - | 33 ms | **30.0** |
| Live camera, 1280x720 | - | 100 ms | 10.0 (YUYV fallback) |
| Detector benchmark, 2560x1440 | 87.47 ms | 311.50 ms | 3.2 |

**Jetson is 2.9-4.1x slower than the laptop, and all of it is CPU.** The Orin GPU is completely unused: no CUDA toolkit is installed and this OpenCV has no CUDA backend, so the CUDA and FP16 benchmark rows were skipped rather than failed. Installing the toolkit and a GPU inference path is the single highest-value action left, and it is blocker 1 in the Jetson readings. Detection and recognition are ~46% each; tracking and the decision together are 0.34%.

## Where these numbers come from

| Source | What it covers |
|---|---|
| `documentation/G2A1_Jetson_Readings.pdf` | the Jetson column - measured 27 Oct 2026 on the team's board |
| `embedded_sg6/WEEK8_MIDTERM.md` section 3b | the laptop column |
| `embedded_sg6/results/` | raw benchmark CSV / Markdown and system info |

**Measurement conditions, Jetson:** L4T R39.2.1, Ubuntu 24.04.5, Python 3.12.3, OpenCV
4.11.0, power mode MAXN_SUPER, **CPU only** (no CUDA toolkit installed), `jetson_clocks`
**not** applied, desktop session running with about 6.2 GB of 7.3 GB RAM already in use.
Benchmarks use 100 frames after 20 warm-up frames. Expect better figures headless with
clocks locked - **re-measure before quoting a final number**.

**Measurement conditions, laptop:** MacBook (arm64), OpenCV 4.14, CPU only.

> The raw Jetson output files (`embedded_sg6/results/jetson_20261027/`) were produced on
> the board's own clone and are **not yet in this repository**. Pushing them is an open
> action for SG-6 so that every number here is traceable to a file.

## Whole-system context

| Stage | Jetson ms/frame | Share | Laptop ms/frame |
|---|---|---|---|
| SG-1 detect | 345.94 | 46% | 104.55 |
| SG-2 quality / align | 60.24 | 8% | 12.97 |
| SG-3 recognise | 348.45 | 46% | 103.64 |
| SG-4 track | 2.33 | 0.3% | 1.01 |
| SG-5 decide | 0.27 | 0.04% | 0.13 |
| **Total** | **757 (0.8 FPS)** | | **222 (2.7 FPS)** |

Live on the Jetson's USB camera at 640x480 the same pipeline runs at **30 FPS**, limited
by the camera rather than the computation, because detection runs every 3rd frame and
recognition at most once per track per 2 seconds.
