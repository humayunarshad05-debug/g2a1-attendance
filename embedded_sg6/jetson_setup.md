"""
SG6 - Jetson benchmark: run an upstream module and compare CPU vs GPU.

Measures, for each backend:
  - latency per frame (mean, median, 95th percentile) in ms
  - throughput (FPS)
  - process memory (RSS) and, on Jetson, system RAM from tegrastats

Default workload: YuNet face detector (the same model SG1/SG2 use).

Examples
--------
  # Compare CPU vs CUDA vs CUDA-FP16 on 300 synthetic 640x480 frames
  python3 jetson_benchmark.py --model ../module_sg2/models/face_detection_yunet_2023mar.onnx

  # Use real images instead of synthetic frames
  python3 jetson_benchmark.py --model <path.onnx> --images ../test_data/lfw

  # Use the camera
  python3 jetson_benchmark.py --model <path.onnx> --camera 0

  # Check the benchmark itself without a model (any machine)
  python3 jetson_benchmark.py --workload synthetic
"""
import argparse
import csv
import json
import os
import platform
import re
import statistics
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

try:
    import psutil
except ImportError:  # psutil is optional
    psutil = None


# ---------------------------------------------------------------- system info
def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def run_cmd(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def cuda_device_count():
    try:
        return cv2.cuda.getCudaEnabledDeviceCount()
    except (AttributeError, cv2.error):
        return 0


def system_info():
    build = cv2.getBuildInformation()
    m = re.search(r"NVIDIA CUDA:\s*(.+)", build)
    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "machine": platform.machine(),
        "os": platform.platform(),
        "python": platform.python_version(),
        "opencv": cv2.__version__,
        "opencv_cuda_build": m.group(1).strip() if m else "NO",
        "cuda_devices_visible": cuda_device_count(),
        "jetson_l4t_release": read_text("/etc/nv_tegra_release"),
        "jetson_model": read_text("/proc/device-tree/model"),
        "nvpmodel": run_cmd(["nvpmodel", "-q"]),
    }


# ---------------------------------------------------------- tegrastats (RAM)
class TegrastatsSampler:
    """Samples Jetson system RAM (shared by CPU and GPU) while a test runs."""

    RAM_RE = re.compile(r"RAM (\d+)/(\d+)MB")
    GPU_RE = re.compile(r"GR3D_FREQ (\d+)%")

    def __init__(self, interval_ms=200):
        self.interval_ms = interval_ms
        self.proc = None
        self.ram, self.gpu = [], []
        self.thread = None

    def start(self):
        try:
            self.proc = subprocess.Popen(
                ["tegrastats", "--interval", str(self.interval_ms)],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError:
            self.proc = None  # not a Jetson, or tegrastats not on PATH
            return
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        for line in self.proc.stdout:
            m = self.RAM_RE.search(line)
            if m:
                self.ram.append(int(m.group(1)))
            g = self.GPU_RE.search(line)
            if g:
                self.gpu.append(int(g.group(1)))

    def stop(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=2)

    def summary(self):
        return {
            "sys_ram_peak_mb": max(self.ram) if self.ram else None,
            "gpu_util_mean_pct": round(statistics.mean(self.gpu), 1) if self.gpu else None,
        }


# ------------------------------------------------------------------- frames
def load_frames(args):
    w, h = args.width, args.height
    if args.camera is not None:
        cap = cv2.VideoCapture(args.camera)
        if not cap.isOpened():
            raise SystemExit(f"Cannot open camera {args.camera}")
        frames = []
        while len(frames) < args.frames:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(cv2.resize(f, (w, h)))
        cap.release()
        return frames, f"camera {args.camera}"
    if args.images:
        paths = sorted(p for p in Path(args.images).rglob("*")
                       if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"})
        if not paths:
            raise SystemExit(f"No images found in {args.images}")
        frames = [cv2.resize(cv2.imread(str(p)), (w, h)) for p in paths[: args.frames]]
        return frames, f"{len(frames)} images from {args.images}"
    rng = np.random.default_rng(0)
    frames = [rng.integers(0, 256, (h, w, 3), dtype=np.uint8) for _ in range(min(args.frames, 50))]
    return frames, "synthetic random frames"


# ---------------------------------------------------------------- workloads
BACKENDS = {
    "cpu": (cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU),
    "cuda": (getattr(cv2.dnn, "DNN_BACKEND_CUDA", -1), getattr(cv2.dnn, "DNN_TARGET_CUDA", -1)),
    "cuda_fp16": (getattr(cv2.dnn, "DNN_BACKEND_CUDA", -1), getattr(cv2.dnn, "DNN_TARGET_CUDA_FP16", -1)),
}


def make_workload(args, backend_name):
    if args.workload == "synthetic":
        # Harness self-test only: a fixed image-processing load, CPU only.
        def run(frame):
            return cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (15, 15), 0)
        return run
    backend, target = BACKENDS[backend_name]
    det = cv2.FaceDetectorYN.create(
        args.model, "", (args.width, args.height),
        score_threshold=0.6, nms_threshold=0.3, top_k=50,
        backend_id=backend, target_id=target)

    def run(frame):
        _, faces = det.detect(frame)
        return faces
    return run


# ---------------------------------------------------------------- benchmark
def rss_mb():
    return psutil.Process().memory_info().rss / 2**20 if psutil else None


def benchmark(args, backend_name, frames):
    run = make_workload(args, backend_name)
    for i in range(args.warmup):            # warm-up: CUDA init, memory allocation
        run(frames[i % len(frames)])
    sampler = TegrastatsSampler()
    sampler.start()
    rss_before = rss_mb()
    lat = []
    n = args.frames
    t_all = time.perf_counter()
    for i in range(n):
        t0 = time.perf_counter()
        run(frames[i % len(frames)])
        lat.append((time.perf_counter() - t0) * 1000.0)
    total_s = time.perf_counter() - t_all
    rss_after = rss_mb()
    sampler.stop()
    lat_sorted = sorted(lat)
    row = {
        "workload": args.workload,
        "backend": backend_name,
        "resolution": f"{args.width}x{args.height}",
        "frames": n,
        "latency_mean_ms": round(statistics.mean(lat), 2),
        "latency_p50_ms": round(statistics.median(lat), 2),
        "latency_p95_ms": round(lat_sorted[int(0.95 * (n - 1))], 2),
        "fps": round(n / total_s, 1),
        "rss_before_mb": round(rss_before, 1) if rss_before else None,
        "rss_after_mb": round(rss_after, 1) if rss_after else None,
    }
    row.update(sampler.summary())
    return row


def to_markdown(rows):
    cols = ["backend", "resolution", "latency_mean_ms", "latency_p50_ms",
            "latency_p95_ms", "fps", "rss_after_mb", "sys_ram_peak_mb", "gpu_util_mean_pct"]
    head = "| " + " | ".join(cols) + " |"
    sep = "|" + "---|" * len(cols)
    body = ["| " + " | ".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + " |"
            for r in rows]
    return "\n".join([head, sep] + body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workload", choices=["yunet", "synthetic"], default="yunet")
    ap.add_argument("--model", help="path to face_detection_yunet_2023mar.onnx")
    ap.add_argument("--backends", default="cpu,cuda,cuda_fp16")
    ap.add_argument("--images", help="folder of test images")
    ap.add_argument("--camera", type=int, help="camera index")
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    if args.workload == "yunet" and not (args.model and os.path.exists(args.model)):
        raise SystemExit("Give --model path to the YuNet .onnx file (run download_models.py first).")

    info = system_info()
    print(json.dumps(info, indent=2))
    frames, source = load_frames(args)
    print(f"\nInput: {source}, {len(frames)} frame(s) cycled for {args.frames} runs\n")

    backends = ["cpu"] if args.workload == "synthetic" else args.backends.split(",")
    rows = []
    for b in backends:
        if b.startswith("cuda") and info["cuda_devices_visible"] == 0:
            print(f"[skip] {b}: OpenCV was not built with CUDA or no GPU is visible")
            continue
        print(f"Running {b} ...")
        try:
            rows.append(benchmark(args, b, frames))
        except cv2.error as e:
            print(f"[fail] {b}: {e}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    (out / f"system_info_{stamp}.json").write_text(json.dumps(info, indent=2))
    if rows:
        with open(out / f"benchmark_{stamp}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        md = to_markdown(rows)
        (out / f"benchmark_{stamp}.md").write_text(md + "\n")
        print("\n" + md)
        print(f"\nSaved to {out.resolve()}")


if __name__ == "__main__":
    main()
