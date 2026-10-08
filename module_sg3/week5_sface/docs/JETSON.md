# Jetson Orin Nano 8GB deployment plan

**Not Verified on physical Jetson hardware.** Default SFace execution is CPU via OpenCV; no CUDA/TensorRT acceleration or real-time guarantee is claimed. Windows timing is not a substitute for a Jetson measurement.

1. Have SG6 install a JetPack release supported by the actual Orin Nano board. Record JetPack/L4T, Ubuntu, Python, OpenCV, RAM/swap, power mode and cooling. Check [NVIDIA JetPack](https://developer.nvidia.com/embedded/jetpack) for the matching SDK; do not assume x86 CUDA wheels work on aarch64.
2. Prefer an environment using SG6's verified OpenCV build. It must expose `cv2.FaceDetectorYN` and `cv2.FaceRecognizerSF` and support the bundled YuNet model. A JetPack system OpenCV version may be too old. Check before installing another OpenCV.

```sh
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -c "import cv2; print(cv2.__version__); print(hasattr(cv2,'FaceRecognizerSF'), hasattr(cv2,'FaceDetectorYN'))"
python -m pip install psutil==7.0.0
```

3. Use a compatible NumPy supplied with the selected OpenCV, or install a matching version in the isolated environment. The desktop requirements pin tested Windows dependencies; they are not a guaranteed Jetson lock file. If OpenCV 4.11 wheels exist for your Python/aarch64 platform, test in an isolated environment; otherwise SG6 should build OpenCV 4.11 with Python bindings or provide its validated build. Keep distro and pip cv2 installations from shadowing one another.
4. Transfer project and models, run core tests, placeholder smoke demo, then approved real enrollment and the identical held-out experiment manifest. Save `python -m pip freeze`, `cv2.getBuildInformation()`, model hashes and config alongside results.
5. Monitor the device in another terminal while the experiment runs:

```sh
tegrastats --interval 1000 --logfile tegrastats.log
```

Stop that monitor after the run. Record memory/temperature/power over time; RSS in the experiment is only a process snapshot. Do not change clocks/power mode without recording the change. Benchmark at actual classroom gallery size and concurrent SG1–SG6 load.

Optional buffalo_s: CPU ONNX Runtime must support your Python/aarch64 environment. CUDA requires an NVIDIA-compatible ONNX Runtime build for the installed JetPack/CUDA/cuDNN, not an assumed generic pip GPU wheel. Keep `providers` explicit and verify actual session providers. TensorRT conversion, GPU profiling and accelerated SFace are future SG6 work.

Record: hardware ______; JetPack ______; Python/OpenCV ______; mode ______; gallery size ______; N known/unknown ______; mean/p95 latency ______; wall FPS ______; RSS/tegrastats RAM ______; thermal state ______. All blank measurements remain Not Verified.
