# SG-1 - latency and FPS

**Classroom Face Detection** &middot; G2-A1 &middot; submitted 2026-11-17

Share this file with the other sub-groups: the per-stage numbers below are what the team
uses to decide where optimisation effort goes.

## Measurements

| What is timed | Laptop (dev host) | Jetson Orin Nano | FPS |
|---|---|---|---|
| Detector, 640x480 | 6.50 ms | 26.81 ms | 37.3 |
| Detector, 1280x720 | 17.39 ms | 64.46 ms | 15.5 |
| Detector, 1920x1080 | 48.18 ms | 140.51 ms | 7.1 |
| Detector, 2560x1440 (our camera) | 87.47 ms | 311.50 ms | 3.2 |
| In the full pipeline, 2560x1440 | 104.55 ms | 345.94 ms | - |
| In the live demo, 640x480 camera | - | 27.7 ms | 30.0 (camera-limited) |

SG-1 is **46% of the whole pipeline's time on the Jetson** and the single biggest optimisation target. The Jetson figures are CPU-only: the Orin GPU is unused because no CUDA toolkit is installed, which is blocker 1 in the Jetson readings. Expect these to improve substantially once a CUDA or TensorRT path exists.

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
