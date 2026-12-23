# System Engineering Plan — Group G2-A1
*Automatic Class Attendance Monitoring · CS-477 Computer Vision · SEECS CV Face-Off 2026*

Completed Open Ended Lab (System Engineering) document. Figures are from the Lab 11 report
(`G2A1_Lab11_Report_IEEE.pdf`, 3 December 2026), measured on the NVIDIA Jetson Orin Nano 8 GB.
Items marked ⚠ are not yet recorded or not yet done, and are listed as such rather than guessed.

Diagrams: [hardware connection](diagrams/hardware_connection.svg) ·
[software data flow](diagrams/software_data_flow.svg)


## Open Ended Lab-System Engineering

CS-477 Computer Vision Project


| Team Details |  |
|---|---|
| Project (Attendance / Drowsiness) | Attendance — Project 1: Automatic Class Attendance Monitoring |
| Group number | G2-A1 (Group 2, Project A1) |
| Group leader | Hamayun Arshad (454460) |
| SG-6 members | Malik Muhammad Rizwan, Ghulam Muhammad Khan |
| Date of submission | 7 December 2026 |


## 1. Purpose and Instructions

Each team must research, decide and describe its own system engineering setup for the Final Evaluation. The team must choose its hardware, placement and connections, and justifies each choice.

Fill the Team's Answer column for every item in project's sections.

For each answer, state what you chose, why you chose it, and how you tested it.

Attach evidence where possible: photos of the setup, test results, and links to the sources you consulted.

Keep the completed document in the repository at main/system_engineering_plan.md. SG-6 leads it, with input from all subgroups.

Your answers will be checked against the live setup during the evaluation.


## 2. Common Platform (Both Projects)


| Item | What to Describe | Team's Answer |
|---|---|---|
| Jetson board and OS | Board model, JetPack version, how it was installed | NVIDIA Jetson Orin Nano Engineering Reference Developer Kit Super, 8 GB. 6× Cortex-A78AE @ 1.73 GHz; Orin (Ampere) GPU with 8 SMs; 7.3 GB LPDDR5 shared by CPU and GPU, no swap.<br>OS: Ubuntu 24.04.5, L4T R39.2.1, JetPack 7.2.2.<br>⚠ CONFIRM how JetPack was installed (SDK Manager over USB, or a written SD-card image). `cat /etc/nv_tegra_release` confirms the L4T build but not the install route. |
| Power supply | How the Jetson is powered; voltage/current rating of your supply | ⚠ CONFIRM ON BOARD — the supply rating is recorded nowhere in the repository or the Lab 11 report, so it must be read off the adapter label (e.g. 19 V / 2.37 A barrel jack, or 5 V / 5 A USB-C) rather than guessed here.<br>Evidence that the supply is adequate: under full load at 1920×1080 the board drew 8.4 W measured with tegrastats (Lab 11, Table IX), so the adapter must be comfortably above that. An undersized supply in MAXN_SUPER shows up as throttling or spontaneous reboots under load, neither of which was seen in any run. |
| Storage | microSD or SSD, capacity, backup of the working image | ⚠ CONFIRM ON BOARD — not recorded. Run `lsblk -o NAME,SIZE,TYPE,MOUNTPOINT` and `df -h /`, then state the device (microSD or NVMe SSD) and its capacity.<br>Backup: no backup of the working image exists today. Take one before the evaluation — the environment took significant effort to build (venv with OpenCV 4.11, TensorRT engines, wheels fetched by hand after pip failed on this network), and none of it is reproducible quickly if the card fails. |
| Cooling | How overheating is prevented during a long run | ⚠ CONFIRM which cooler is fitted (stock developer-kit heatsink and fan, or other) and that the fan actually spins at load.<br>Measured evidence that cooling is sufficient for the demo: junction temperature never exceeded 53 °C across the 300-frame live-camera runs at 1920×1080 in MAXN_SUPER (tegrastats at 1 Hz, Lab 11 Table IX), far below the Orin Nano's thermal limit, and no clock throttling was observed.<br>Caveat stated honestly: those runs are minutes long. No multi-hour soak test has been done, so sustained-load behaviour over a full 70-minute lecture is unverified (see section 5). |
| Display | How the output is shown to the evaluator; any adapters needed | ⚠ CONFIRM — not recorded. State the monitor you will bring and the adapter: the Orin Nano developer kit exposes DisplayPort, while most classroom monitors and projectors are HDMI, so a DP→HDMI adapter is normally required and is easy to forget.<br>What is shown: `integration/live_demo.py` opens an OpenCV window with live detection boxes, track IDs, recognised names and a per-stage timing panel. If no display is available the same run works headless with `--no_window --save <file>`, writing an annotated video instead. |
| Network | How the Jetson connects to the network and why | ⚠ CONFIRM — not recorded. For the final evaluation the network matters mainly for reaching the classroom camera stream (section 3.1); wired Ethernet on the camera's subnet is preferable to Wi-Fi, because RTSP over Wi-Fi adds jitter that appears as dropped frames.<br>Known constraint, measured: pip could not reach PyPI reliably on this network, so wheels were fetched with curl and verified by SHA-256 against PyPI, and one interrupted install left two ONNX Runtime versions mixed and had to be cleaned (Lab 11 §VIII-C). Do not plan to install anything on the day. |
| Software stack | Libraries and versions used (Python, OpenCV, CUDA, PyTorch/TensorRT, etc.) | Python 3.12.3; OpenCV 4.11.0; onnxruntime 1.28.0 (CPU); NumPy 2.2.6; SciPy 1.16.3 (needed by SG-4's SORT backup — it was missing from every requirements file and the first Jetson run failed with ModuleNotFoundError). No PyTorch.<br>GPU stack: CUDA 13.2, cuDNN 9.20, TensorRT 11.4.1.<br>Two decisions worth stating. (1) OpenCV comes from a pip wheel inside a project venv, because the board's own OpenCV is 4.6 and cannot run YuNet at all. (2) The GPU path is TensorRT, not CUDA-accelerated OpenCV, because JetPack's OpenCV 4.8 is built without CUDA: `embedded_sg6/build_trt_engines.py` compiles YuNet (four frame sizes), SCRFD and SFace to FP32 engines and `trt_runtime.py` runs them on CUDA managed memory shared by CPU and GPU. (Lab 11 Table II, §VIII.) |
| Start-up method | How the application starts after power-on (auto-start or command) | Manual command rather than auto-start, so the evaluator can see exactly what is run. From the repository root with the venv active:<br>    source ~/venv-g2a1/bin/activate<br>    python3 integration/live_demo.py --camera 0 --backend trt \<br>        --gallery module_sg3/week5_sface/galleries/class.json<br>`--backend trt` switches SG-1 and SG-3 to TensorRT together; omitting it runs the CPU fallback, which produces identical outputs more slowly. The first frame includes TensorRT engine load, so the first reading is not representative.<br>⚠ DECIDE before the evaluation whether to add a systemd unit for auto-start. Nothing is configured today, and a hand-typed command is a realistic place to lose marks. |
| Power mode | Jetson power mode used and its effect on FPS | MAXN_SUPER (`sudo nvpmodel -m 0`), with `jetson_clocks` deliberately NOT applied. Every figure in the Lab 11 report was measured in this mode, so the numbers are comparable.<br>Effect on FPS: the full pipeline reaches 28.4 FPS at 1920×1080 and 30.1 FPS at 1280×720 on the GPU path (the latter is camera-bound, since the camera delivers 30 fps).<br>Caveat recorded in the report: a desktop session was running during all measurements (4.0–6.2 GB in use), so absolute CPU timings vary by up to ~30% between runs. Comparisons are therefore only ever made within a single run. |
| Enclosure and cabling | How the board and cables are fixed and protected | ⚠ CONFIRM — not recorded. State whether the board sits in a case or open on the developer-kit baseplate, and how the power, camera and display leads are strain-relieved.<br>One measured reason this matters: a second process holding `/dev/video0` makes the demo exit (Lab 11 §VIII-C), and a USB camera lead that is nudged loose produces the same symptom mid-demonstration. Tape the camera lead down before the evaluation. |


## 3. Project 1: Automatic Class Attendance Monitoring

The final evaluation provides a live stream from the classroom cameras. Using this stream is given priority; an own camera is optional.


## 3.1 Live-Stream Input


| Item | What to Describe | Team's Answer |
|---|---|---|
| Network connection | How the Jetson will reach the classroom camera stream | ⚠ DECIDE AND TEST — this is the largest untested item in this plan, and it is stated first because it carries the most risk. All Lab 11 work used a recorded file and a local USB camera; the classroom stream has never been consumed end to end.<br>Plan: wired Ethernet from the Jetson onto the same subnet as the classroom camera, so the RTSP pull has no Wi-Fi jitter. This must be rehearsed before the evaluation, not attempted on the day. |
| Reading the stream | Method/library used to receive the stream in your pipeline | `cv2.VideoCapture` with the FFMPEG backend on an RTSP URL. This is the same call `integration/live_demo.py` already uses for video files and for `--camera N`, so only the source string changes and no module below SG-6 is affected.<br>Two settings are needed for live use: `cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)` so the decoder keeps no backlog, and TCP transport (`OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp`) so a lossy link drops cleanly instead of delivering corrupted frames. |
| Stream configuration | Where the stream address is stored; how login details are kept out of GitHub | The stream URL and any credentials are read at start-up from an untracked file or an environment variable, never written as a literal in source.<br>This follows practice already enforced in the repository rather than merely intended: recordings, photographs, crops and galleries are all gitignored, and every report carries pseudonyms (S01, SEAT_04) and aggregate numbers only (Lab 11 §II-A). Credentials must not appear in a commit, a commit message or a results file — a pushed password remains in the history even after it is deleted, so it has to be kept out in the first place. |
| Latency | How you prevent the system falling behind the live feed | Two mechanisms, both implemented and measured.<br>(1) The pipeline is faster than the feed. It runs at 28.4 FPS at 1920×1080 on the GPU path against a 25 fps source, so it cannot accumulate a backlog. On the CPU path at full 2560×1440 it would (7.4 FPS), which is why TensorRT is the chosen configuration and not an optimisation.<br>(2) Work is amortised. `--detect_every` runs SG-1 on every Nth frame and reuses tracks in between, and recognition is throttled to once per track per N seconds. This is what makes real time possible at all, since SG-3 costs one sequential inference per face.<br>For a live RTSP source, keep a single-frame capture buffer so that when a frame is late the newest frame is taken rather than the oldest. |
| Interruptions | What your system does if the stream drops | ⚠ PARTLY IMPLEMENTED — stated plainly. Today a stream or camera that cannot be opened produces a clear `could not open camera N` message and the program exits; it does not reconnect (Lab 11 §VIII-A and §VIII-C).<br>Required before the evaluation: a reconnect loop that re-opens the capture after a read failure and leaves the session log intact, so a dropout does not silently split one student's attendance into two spells.<br>Partial mitigation already present: SG-5 applies a gap tolerance (default 30 s) before ending a spell, so a short dropout is absorbed without changing the attendance record. |
| Resolution and FPS | Stream resolution and the FPS your pipeline achieves on it | Source: the CR-29 classroom camera records 2560×1440 at 25 fps — our reference lecture is 70.1 minutes, 105,080 frames, about 30 students.<br>Measured pipeline throughput (Lab 11 Tables IX and X):<br>• 2560×1440 recording: 20.5 FPS on the GPU path, 7.4 FPS on the CPU path.<br>• 1920×1080 live MJPG camera: 28.4 FPS (GPU) against 15.9 FPS (CPU).<br>• 1280×720 live MJPG: 30.1 FPS (GPU), camera-bound.<br>Resolution cannot be reduced to buy speed: downscaling to 1280 px drops SG-1 recall from 0.976 to 0.289, because the back rows are already only 22–81 px wide. |


## 3.2 Own Camera (Only if Used)


| Item | What to Describe | Team's Answer |
|---|---|---|
| Camera model and type | USB, CSI or IP camera; resolution and FPS | USB UVC webcam, MJPG, up to 1920×1080 at 30 fps. Used for all live-pipeline measurements in Lab 11 Table IX. The classroom stream has priority for the evaluation, so this camera is the fallback input.<br>MJPG is not a detail: requesting YUYV capped 1280×720 at 10.0 FPS, and the same configuration in MJPG reached 29.6 FPS. The capture format must be set explicitly. |
| Position | Where the camera is placed in the classroom and why | For the reference recording the room's fixed camera sits in a rear corner of CR-29, looking down over the class.<br>If our own camera is used it should instead be placed at the front, facing the students, because the rear-corner geometry is the direct cause of the system's single largest loss — see the Coverage row below. This is the clearest system-engineering lesson of the project: the biggest improvement available is physical, not computational. |
| Height and tilt angle | Chosen values and how you decided them | ⚠ TO BE MEASURED if the own camera is used — no height or tilt has been fixed yet.<br>The rule we would apply when setting it: tilt down only as far as is needed to cover the back row. Every additional degree of downward tilt increases the proportion of faces seen from above, and faces seen from above are exactly what SG-2 rejects for pose. |
| Coverage | How you ensure back-row faces are large enough to recognise | Measured on the real recording: faces are 22–81 px wide, median 36 px.<br>Size is adequate. SG-1's chosen detector reaches recall 1.000 on faces under 40 px, and SG-2's minimum size was relaxed from 40 px to 22 px after the Week 5 defaults were found to reject 97.5% of classroom faces as too small.<br>Pose is the binding problem: 57% of real detections (431 of 809) are rejected for yaw, because a rear-corner camera sees the backs of heads. No threshold change recovers these — the information is not in the frame. Fixing it requires moving the camera. (Lab 11 §III-B, §IV-B, §IV-C.) |
| Lighting | How you handle windows, backlight and dim conditions | The reference lecture is mixed daylight and fluorescent, and the system handles it: SG-2 scores and gates explicitly on contrast and brightness, and the Jetson re-run reproduced the laptop accept counts exactly.<br>Measured failure: a hand over an already dark face (brightness 21/255) shifts the box to IoU 0.45, just below the 0.5 match threshold.<br>⚠ If our own camera is used, do not place it so that students are backlit by the windows. |
| Cabling and mounting | How the camera is fixed and connected to the Jetson | ⚠ CONFIRM — not recorded. The camera must be rigidly fixed, not hand-held or balanced.<br>Reason, from our own design: SG-4 uses seat position as its tracking reference and SG-5 accumulates evidence over time, so a camera that shifts mid-session invalidates both at once — tracks break and spells are split, with no error message to show it happened. |


## 3.3 Items Required: Attendance


| Item | Purpose | Quantity |
|---|---|---|
| Jetson Orin Nano 8 GB developer kit (with the prepared microSD/NVMe image) | Runs all six modules; the deployment target for every measurement | 1 |
| Power adapter and mains lead for the Jetson | Powers the board in MAXN_SUPER; measured draw 6.3–8.4 W under load | 1 |
| Classroom camera stream access — plus a USB UVC (MJPG, 1080p30) camera as fallback | Input to SG-1. The stream has priority; the USB camera is the tested fallback | 1 of each |
| Monitor or projector, with a DisplayPort→HDMI adapter and cable | Shows the live demo window and the per-stage timing panel to the evaluator | 1 of each |
| Ethernet cable (and a backup copy of the working disk image) | Reaches the camera subnet without Wi-Fi jitter; the image protects the environment | 1 cable, 1 backup |


## 4. Project 2: Driver Drowsiness Monitoring

The final evaluation requires the team's own camera connected to the Jetson, demonstrated live on a person in a driving position. The system must never be tested on a person who is actually driving.


## 4.1 Camera Placement


| Item | What to Describe | Team's Answer |
|---|---|---|
| Position | Where the camera is placed relative to the driver and why | Not applicable — Group G2-A1 is doing Project 1 (Automatic Class Attendance Monitoring). |
| Distance to face | Chosen distance and its effect on landmark accuracy | Not applicable (Project 1 team). |
| Height and vertical angle | Camera height and tilt relative to the driver's eyes | Not applicable (Project 1 team). |
| Horizontal angle | How far off-centre the camera is and why | Not applicable (Project 1 team). |
| Framing | How much of the frame the face occupies; head movement allowed | Not applicable (Project 1 team). |
| Occlusion | How you avoid the steering wheel, hands or visor blocking the face | Not applicable (Project 1 team). |
| Mounting | How the camera is fixed so it does not move | Not applicable (Project 1 team). |


## 4.2 Camera and Lighting


| Item | What to Describe | Team's Answer |
|---|---|---|
| Camera model and type | USB or CSI; any adapter or cable needed | Not applicable — Group G2-A1 is doing Project 1 (Automatic Class Attendance Monitoring). |
| Resolution and FPS | Chosen values and why they are enough for blink detection | Not applicable (Project 1 team). |
| Low-light operation | How the system works at night or in dim light | Not applicable (Project 1 team). |
| Spectacles and reflections | How glasses, sunglasses and reflections are handled | Not applicable (Project 1 team). |


## 4.3 Power and Demonstration Setup


| Item | What to Describe | Team's Answer |
|---|---|---|
| Demonstration setup | Simulated driver seat or parked vehicle; how it is arranged | Not applicable — Group G2-A1 is doing Project 1 (Automatic Class Attendance Monitoring). |
| Power in the demo | How the Jetson and camera are powered during the demonstration | Not applicable (Project 1 team). |
| Power in a vehicle | How the system would be safely powered from a car | Not applicable (Project 1 team). |


## 4.4 Alert Output


| Item | What to Describe | Team's Answer |
|---|---|---|
| Audible alert | Device used and how it is connected to the Jetson | Not applicable — Group G2-A1 is doing Project 1 (Automatic Class Attendance Monitoring). |
| Visual alert | How the driver state is shown on screen | Not applicable (Project 1 team). |
| Alert log | What is recorded for each alert and where | Not applicable (Project 1 team). |


## 4.5 Items Required: Drowsiness


| Item | Purpose | Quantity |
|---|---|---|
| Not applicable | Not applicable — Group G2-A1 is doing Project 1 (Automatic Class Attendance Monitoring). | — |
| — | — | — |
| — | — | — |
| — | — | — |
| — | — | — |


## 5. Power-On and Recovery Procedure

Describe, step by step, how your system goes from switched off to fully running. The evaluator will follow these steps during the evaluation.


| Step | Action | Expected Result |
|---|---|---|
| 1 | Connect the camera (or the Ethernet lead to the classroom camera subnet), the display and the power adapter, then switch the board on. | The board boots to the Ubuntu 24.04 desktop. No login scripts run the application. |
| 2 | Confirm the power mode:  sudo nvpmodel -q   — if it is not MAXN_SUPER, set it with sudo nvpmodel -m 0 . | MAXN_SUPER reported. Every published FPS figure assumes this mode; a lower mode silently halves the frame rate. |
| 3 | Activate the project environment and check which OpenCV is in use:<br>    source ~/venv-g2a1/bin/activate<br>    python3 -c "import cv2; print(cv2.__version__)" | Prints 4.11.0. If it prints 4.6, the system Python is being used — stop, because that build cannot run YuNet. This is now caught with a clear message rather than a crash inside the detector. |
| 4 | Run the integration check from the repository root:<br>    python3 embedded_sg6/check_integration.py | All 9 checks pass. This confirms every module imports, the models are present and the V1 contract holds, before anything is demonstrated. |
| 5 | Start the live demonstration:<br>    python3 integration/live_demo.py --camera 0 --backend trt \<br>        --gallery module_sg3/week5_sface/galleries/class.json | A window opens showing detection boxes, track IDs, recognised names and a per-stage timing panel. After the first frame (which includes TensorRT engine load) it settles at about 28 FPS at 1920×1080. |
| 6 | In a second terminal, watch the board:<br>    sudo tegrastats | Memory stays below roughly 7 GB and junction temperature below about 55 °C. If free memory approaches zero, close the browser and editor — there is no swap. |


| Item | What to Describe | Team's Answer |
|---|---|---|
| Recovery | What happens if the input or application stops, and how the system recovers | If the application stops: it is restarted with the command in step 5. State is not persisted, so the session log restarts from zero — an attendance run that is interrupted has to be re-run from the beginning.<br>If the input stops: today the program exits with a message and does not reconnect. The reconnect loop is an outstanding item (see section 3.1).<br>Recovery procedures already needed and documented: close any second process holding `/dev/video0` before restarting; launch through the venv, not the system Python; if the camera falls back to YUYV and the frame rate collapses to ~10 FPS, request MJPG explicitly. |
| Continuous run | Longest tested run time without crash or overheating | ⚠ NOT YET TESTED AT LENGTH — stated plainly rather than estimated.<br>The longest measured runs are 300 frames per configuration (Lab 11 Table IX) and a 30-frame full-pipeline comparison (Table X): minutes, not hours. Across those runs junction temperature stayed below 53 °C and memory was stable.<br>A full-lecture (70-minute) soak test should be run before the evaluation. The specific risk is memory rather than heat: 7.3 GB is shared between CPU, GPU, CUDA contexts and the desktop with no swap, the TensorRT runtime adds 430–520 MB per process, and only about 1 GB was free with a desktop, browser and editor open. |


## 6. System Architecture and Connection Diagram

Each team must include two diagrams (hand-drawn and scanned, or digital) and link them below.


| Diagram | What It Must Show | Team's Answer (link or image) |
|---|---|---|
| Hardware connection diagram | Every device (Jetson, camera or stream source, power supply, display, speaker/buzzer, network) and the port or cable it uses | Drawn: documentation/diagrams/hardware_connection.svg (in the repository).<br>It shows the three inputs on the left — the classroom camera over Ethernet (RTSP), the USB UVC camera on USB 3 as fallback, and the power adapter — all entering the Jetson Orin Nano 8 GB, which holds the shared 7.3 GB memory, the microSD/NVMe system image and the TensorRT engines for SG-1 and SG-3, and drives the monitor over DisplayPort with a DP→HDMI adapter.<br>Deliberately absent: there is no speaker or buzzer. The audible-alert device belongs to the drowsiness project, and including one would describe a system we do not have.<br>⚠ Confirm the power-supply rating and the storage device on the board and write them onto the diagram before submission (see section 2). |
| Software data-flow diagram | How a frame moves through all six subgroup modules on the Jetson to the final output, with the data passed between each module | Drawn: documentation/diagrams/software_data_flow.svg (in the repository).<br>It traces one frame through all six modules in order, with the data passed at each boundary and the measured GPU time per frame: video frame (2560×1440, 25 fps) → SG-1 detect faces, giving boxes, confidence and five landmarks (92.7 ms) → SG-2 quality and align, giving a 112×112 aligned face (57.4 ms) → SG-3 recognise, giving a student ID or UNKNOWN (54.5 ms) → SG-4 track, giving a track ID and identity votes (2.4 ms) → SG-5 decide, giving Present or Absent per enrolled student (0.26 ms) → the attendance record plus a session log with arrival and departure times.<br>Each boundary is the frozen V1 contract in interfaces/INTERFACES.md, passed as a plain function call; the exact field names are listed there. |


| Item | What to Describe | Team's Answer |
|---|---|---|
| Module execution | How the modules run together on the Jetson (one program, separate processes, threads, queues) and why | One program, one process, with the six modules called in sequence for each frame (`integration/run_pipeline.py` for batch runs, `integration/live_demo.py` for live).<br>Chosen for a measured reason, not by default: the TensorRT runtime adds 430–520 MB per process, and with 7.3 GB shared between CPU and GPU and no swap, one process per module would not fit alongside the desktop. Sequential execution is also affordable — the whole chain is 207 ms per 2560×1440 frame on the GPU path — and it keeps each V1 boundary a plain function call, so any module can be replaced without touching its neighbours. |
| Data exchange | How each module passes its output to the next (function call, shared memory, message queue, files) | Direct Python function calls passing plain dictionaries and NumPy arrays, with the shapes fixed by the V1 contract. No shared memory, message queues or intermediate files between modules.<br>One adapter exists and is deliberate: SG-2 names its fields `bbox` and `reject_reasons` where V1 says `box` and `reject_reason`. Rather than renaming either side mid-project, the mismatch is bridged in `run_pipeline.py` and logged as integration issue 6, so neither sub-group's tests break.<br>On the GPU path, `trt_runtime.py` uses CUDA managed memory shared between CPU and GPU, so frames are not copied across the boundary. |


## 7. Performance Targets and Resource Budget

State your targets before testing, then fill in what you measured on the Jetson with the complete pipeline running.


| Requirement | Target | Measured on Jetson | Met? (Yes / No) |
|---|---|---|---|
| End-to-end FPS | ≥ 15 FPS on the live camera — above half the 25–30 fps source, so no backlog can accumulate | 28.4 FPS at 1920×1080 and 30.1 FPS at 1280×720 on the GPU path (live USB camera, 300 frames). CPU fallback: 15.9 and 29.6 FPS. On the 2560×1440 recording: 20.5 FPS (GPU), 7.4 FPS (CPU). | Yes — on the GPU path |
| End-to-end latency (input frame to output) | ≤ 300 ms per frame through all six modules at full 2560×1440 resolution | 207 ms per frame (GPU path). CPU path 651 ms. Compiling SG-1 and SG-3 to TensorRT produced identical outputs: YuNet boxes within 1 px on all 12 test frames, SFace embeddings equal at cosine 0.999999. | Yes (GPU) / No (CPU) |
| Decision time (attendance marked / drowsiness alert raised) | Attendance recorded within about 5 s of a student being recognised | SG-5's chosen rule (vote_60) has a mean decision delay of 2.33 s over 120 labelled sessions. Engine update costs 17.6 µs per observation; the in-pipeline decider costs 0.023 ms per frame of 30 tracks. | Yes |
| System-level accuracy measure of your choice | No stranger is ever marked present — the project's one hard requirement | Per-frame stranger acceptance is 0.0% at cosine 0.65 (8.8% at 0.60, 30–36% at the OpenCV tutorial default). Wrong-identity errors are 0 in every setting tested. ⚠ End-to-end attendance accuracy is NOT YET MEASURABLE: no lecture has a manual roll call, so the 40-mark integrated metric has no evidence behind it yet. | Partly — the false-accept target is met per frame; end-to-end accuracy is unevidenced |
| Continuous run time without failure | One full lecture (70 minutes) without crash, memory exhaustion or thermal throttling | Longest measured runs are 300 frames per configuration; junction temperature never above 53 °C and memory stable. No multi-hour soak test has been done. | Not yet tested |


| Resource (full pipeline running) | Measured Value | How Measured (tool/command) |
|---|---|---|
| Memory used (of 8 GB) | 7.3 GB usable, shared by CPU and GPU, with no swap. The desktop session alone used 4.0–6.2 GB during measurements, and with a desktop, browser and editor open only about 1 GB was free. The TensorRT runtime adds 430–520 MB per process. Per-module peaks above baseline: SG-1 306 MB on CPU and 743 MB as a GPU engine, SG-2 248 MB, SG-4 +38 MB only if the SORT backup is used, SG-5 2.8 MB. | tegrastats at 1 Hz; per-module peaks from the benchmark harness in embedded_sg6/ |
| GPU utilisation | ⚠ NOT SEPARATELY RECORDED — the Lab 11 runs logged CPU%, power and temperature but did not tabulate GPU utilisation, so no figure is entered here rather than an invented one. To obtain it: run `sudo tegrastats --interval 1000 \| tee gpu.log` during a live run and read the GR3D_FREQ field. | tegrastats (GR3D_FREQ field) — to be run |
| CPU utilisation | Live USB camera, full pipeline, 300 frames each: at 1280×720 MJPG, 52% on the CPU path against 28% on the GPU path; at 1920×1080 MJPG, 68% against 47%. Board power 6.3–8.4 W. Moving detection and recognition to the GPU roughly halves CPU load as well as raising frame rate. | tegrastats at 1 Hz (Lab 11 Table IX) |
| Temperature after a long run | Junction temperature never exceeded 53 °C in MAXN_SUPER across all runs, with no throttling observed. ⚠ This is a minutes-long figure, not a soak test — see section 5. | tegrastats at 1 Hz |
| Heaviest module and how it was optimised | After the TensorRT move, SG-2 (quality and alignment) is the heaviest stage at 54–57 ms per frame, because it is CPU-only and its second refinement pass re-runs YuNet (15–20 ms) on strongly tilted faces. Before the move the heaviest were SG-3 at 302 ms and SG-1 at 293 ms; compiling both to TensorRT cut the full pipeline from 651 ms to 207 ms per frame with identical outputs. The next optimisation, not yet done, is moving SG-2 to the GPU. | Per-module timing harness over 30 full-pipeline frames (Lab 11 Table X) |


## 8. Data Privacy (Attendance Project)

Student face images and attendance records are personal data. Attendance teams must describe how they protect them.


| Item | What to Describe | Team's Answer |
|---|---|---|
| Consent | How students agreed to be enrolled and recorded | ⚠ NOT YET OBTAINED — stated plainly, because the evaluator will check it and because no attendance claim can honestly be made without it.<br>There is no roster.csv and no consent record for any image in the project. Every identity used so far is a pseudonym (S01, SEAT_04), and SG-3's own documentation names the missing consent record as the reason no result can be attached to a person.<br>Required before the final evaluation, and named as the first next step in the Lab 11 conclusion: written consent per student, collected at the same session as camera enrolment, recording what is captured, what it is used for, how long it is kept and how to withdraw. |
| Storage | Where enrolment images/embeddings and attendance records are stored | Recordings, enrolment photographs, face crops, galleries and embeddings are held only on team members' own machines and on the Jetson, outside the repository and outside any shared drive.<br>Derived artefacts that do leave those machines — reports, results tables, the session log — carry pseudonyms and aggregate numbers only. |
| Access | Who can view or change the stored data | ⚠ TO BE WRITTEN DOWN — no access list exists today; in practice it is whichever team members hold the files.<br>State before the evaluation: who holds the lecture recording, who holds the enrolment images and galleries, and on which machines. An unwritten access list is indistinguishable from no access control. |
| GitHub | How personal data is kept out of the repository | Enforced by .gitignore and verified, not left to convention. Excluded: `Class Dataset/`, `*.HEIC`/`*.heic`, `*.mov`/`*.MOV`, `datasets/raw/`, `module_sg2/{test_data,models,results}`, `module_sg3/week5_sface/galleries/`, `.../data/private/`, `*.zip`, `demo_*.png`, and `*/midterm/mail/*.{mp4,jpg,jpeg,png,mov}`. Exclusions were checked with `git check-ignore -v` before the demonstration media were generated.<br>An audit of the tracked files confirms no classmate's photograph is in the repository: all tracked images are stock photographs or synthetic placeholders.<br>The repository is private; the course instructor is given Read access rather than the repository being made public.<br>⚠ One item still to fix: `integration/LIVE_DEMO.md` contains an example attendance table with three real names and their arrival and departure times. It should be rewritten with pseudonyms. |
| Deletion | What happens to the data after the project ends | ⚠ TO BE AGREED AND STATED — no deletion policy is recorded today.<br>Proposed, and consistent with what consent forms would promise: every recording, crop, gallery and embedding deleted from all machines and from the Jetson within one month of the final evaluation, with the repository retaining only code, pseudonymous results and aggregate numbers. Whoever holds a copy is responsible for deleting it, which is why the access list above has to exist first. |


## 9. Evidence and Sources


| Item | Team's Answer |
|---|---|
| Photos of the complete setup (links) | ⚠ TO BE ADDED — no photographs of the physical setup exist yet.<br>Needed: the Jetson with camera, display and power connected; the camera in its classroom position; and a screen photograph of the running demo with the timing panel visible. |
| Test results (FPS, latency, run time) | Lab 11 report, G2A1_Lab11_Report_IEEE.pdf (3 December 2026) — Table IX gives full-pipeline FPS, CPU%, power and temperature on the live camera; Table X gives per-module time per frame, CPU against TensorRT; Tables III–VIII give each module's accuracy comparison.<br>Earlier per-module evidence: documentation/G2A1_Evaluation_Pack.pdf and each module's weekly_work/ folder.<br>Reproduction check worth quoting: every accuracy experiment from Labs 6–8 was re-run on the Jetson and reproduced exactly — SG-1 precision and recall, SG-2 accept counts, SG-3 FAR/FRR, SG-4 ID switches and SG-5 attendance errors are identical to the laptop runs. Only timings changed. |
| Sources consulted (datasheets, documentation, papers) | Viola & Jones, CVPR 2001 (Haar baseline). Wu, Peng & Yu, “YuNet: a tiny millisecond-level face detector”, Machine Intelligence Research 20(5), 2023. Guo et al., “SCRFD”, ICLR 2022. Deng et al., “ArcFace”, CVPR 2019 (the five-point alignment template). Zhong et al., “SFace”, IEEE TIP 30, 2021. Kalman, J. Basic Eng. 82(1), 1960. Kuhn, Naval Res. Logist. Q. 2, 1955. Bewley et al., “SORT”, ICIP 2016. Zhang et al., “ByteTrack”, ECCV 2022. NVIDIA, TensorRT Developer Guide v11.4, 2026.<br>Board and environment: embedded_sg6/JETSON_SETUP.md reproduces the setup step by step; embedded_sg6/INTEGRATION_ISSUES.md logs every integration problem with its owner. |
| Known issues and planned fixes | In the order they should be fixed:<br>1. No consent record and no roll call. Until one lecture has both, end-to-end attendance accuracy cannot be measured at all — this blocks the 40-mark integrated metric, not just the paperwork. Fix: one enrolment session with written consent, then one lecture with a manual roll call.<br>2. Camera placement rejects 57% of faces for pose. No software change recovers these. Fix: enrol through the classroom camera and, if possible, move it off the rear corner.<br>3. Portrait enrolment does not transfer to the CCTV camera (0.237 similarity, the same as two different people). Fix: build the gallery from camera crops — already demonstrated to work (0.555 genuine against 0.331 impostor, 74.4% rank-1).<br>4. The classroom RTSP stream has never been consumed end to end, and there is no reconnect on stream loss. Fix: rehearse the live stream and add a reconnect loop.<br>5. No input validation in SG-2, SG-4 and SG-5 — a None detection crashes SG-2, malformed detections crash SG-4, and a NaN box is reported as extreme_pose_yaw rather than invalid_bbox.<br>6. No long-run test, no image backup, and GPU utilisation never measured.<br>7. SG-2 is now the heaviest stage (54–57 ms) and is still CPU-only. Fix: move it to the GPU.<br>8. The pipeline still runs the simple count-and-duration decider, not SG-5's nine-rule engine. |
