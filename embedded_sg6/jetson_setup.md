# Jetson Orin Nano 8GB: Setup Checklist (SG-6)

> Versions change. Check what is actually installed on YOUR board and write it in the table at the bottom.

## 1. Before touching the board (can do now)
- [ ] Find out from the lab staff: is JetPack already installed? Which version? Who else uses the board?
- [ ] Find out: USB webcam or CSI camera?
- [ ] Get SSH access so the team doesn't need a monitor on it

## 2. On the board
```bash
cat /etc/nv_tegra_release          # L4T version (tells you the JetPack version)
python3 --version                  # JetPack 6 = Ubuntu 22.04 with Python 3.10
sudo nvpmodel -q                   # current power mode (record it for every benchmark!)
sudo pip3 install jetson-stats     # gives the 'jtop' monitor (reboot / re-login after)
jtop                               # live CPU/GPU/RAM view;  or: tegrastats
```

## 3. Get our code running
```bash
git clone <our repo>  && cd <repo>
pip3 install numpy                 # OpenCV usually comes with JetPack: python3 -c "import cv2; print(cv2.__version__)"
python3 run_all_gate_tests.py      # everything must say PASS on the Jetson too
python3 integration/run_pipeline.py --camera 0 --max_frames 300
```
Note: installing `opencv-python` from pip on the Jetson can replace NVIDIA's build. Check first with the command above before installing anything.

## 4. Camera test
```bash
ls /dev/video*                     # USB camera shows up here
python3 -c "import cv2; c=cv2.VideoCapture(0); print(c.read()[0])"   # True = works
```

## 5. Later (Labs 9-10)
- ONNX Runtime with GPU support for Jetson (NVIDIA provides Jetson-specific builds)
- Convert models to TensorRT: `/usr/src/tensorrt/bin/trtexec --onnx=model.onnx --fp16 --saveEngine=model.engine`
- Record FPS / latency / memory for every change in `evaluation/`

## Record of our environment
| Item | Value |
|---|---|
| JetPack / L4T version | |
| Python version | |
| OpenCV version (CUDA yes/no) | |
| Camera | |
| Power mode | |
