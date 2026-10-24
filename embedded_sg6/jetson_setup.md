# Jetson Setup (shared environment for all subgroups)

Follow these steps **in order** on a fresh Jetson. Anyone following them should
end up with the same environment, so results from different subgroups can be
compared. Record every version in the table at the bottom.

## 1. Check the board and JetPack version

```bash
cat /proc/device-tree/model          # board, e.g. "NVIDIA Jetson Orin Nano Developer Kit"
cat /etc/nv_tegra_release            # L4T version (tells you the JetPack version)
python3 --version
```

## 2. Fix the power mode (important for fair FPS numbers)

Jetson speed depends on its power mode. Always benchmark in the **same** mode.

```bash
sudo nvpmodel -q                     # show current power mode
sudo nvpmodel -m 0                   # set maximum-performance mode (mode 0 on most boards)
sudo jetson_clocks                   # lock clocks at maximum for benchmarking
```

Write down the mode you used; it goes into every results table.

## 3. Check OpenCV and CUDA

JetPack ships its own OpenCV. **Do not run `pip install opencv-python` on the
Jetson**: the pip version has no CUDA support and hides the system one.

```bash
python3 -c "import cv2; print(cv2.__version__); print('CUDA devices:', cv2.cuda.getCudaEnabledDeviceCount())"
```

- `CUDA devices: 1` → OpenCV can use the GPU; the CUDA benchmarks will run.
- `CUDA devices: 0` → this OpenCV build has no CUDA. The benchmark still runs on
  CPU and reports the GPU rows as skipped. Record this in the issue log; GPU
  support needs an OpenCV build with CUDA (or an alternative runtime such as
  ONNX Runtime GPU), to be decided by the team.

## 4. Get the code

```bash
git clone https://github.com/humayunarshad05-debug/g2a1-attendance.git
cd g2a1-attendance
git checkout integration             # the shared, tested branch
```

## 5. Python environment

`--system-site-packages` keeps JetPack's CUDA-enabled OpenCV visible inside the
virtual environment.

```bash
python3 -m venv --system-site-packages ~/venv-g2a1
source ~/venv-g2a1/bin/activate
pip install -r embedded_sg6/requirements.txt
pip install -r module_sg2/requirements.txt   # repeat for each module you run
pip freeze > embedded_sg6/env_lock_jetson.txt
```

Commit `env_lock_jetson.txt` so the exact package versions are versioned.

## 6. Models

```bash
cd module_sg2 && python3 download_models.py && cd ..
```

## 7. Run the checks

```bash
# all subgroup tests + status table
python3 embedded_sg6/check_integration.py

# CPU vs GPU benchmark of the YuNet detector
python3 embedded_sg6/jetson_benchmark.py \
    --model module_sg2/models/face_detection_yunet_2023mar.onnx \
    --frames 300 --out embedded_sg6/results
```

While a test runs you can watch CPU, GPU and memory live in a second terminal:

```bash
sudo tegrastats
```

## 8. Recorded environment (fill in)

| Item | Value |
|---|---|
| Board | |
| L4T / JetPack | |
| Power mode (`nvpmodel -q`) | |
| `jetson_clocks` applied | yes / no |
| Python | |
| OpenCV (+ CUDA yes/no) | |
| Repo commit tested | |
| Date | |
