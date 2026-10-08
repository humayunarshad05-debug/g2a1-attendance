# Installed on this Windows computer

Double-click the **SG3 Student Recognition** desktop shortcut, or `Launch_SG3.cmd` in the project folder.

1. Choose **1** for an immediate SFace demonstration using geometric placeholders.
2. Choose **2** to enroll a participating student. Enter an ID such as S001. Click the camera window and press **S** five times while varying pose slightly. Exactly one face must be detected. **Q** cancels without changing the gallery.
3. Choose **3** to start live recognition. Press **Q** in its preview window to stop.
4. Choose **5** to open saved results.

The launcher uses the installed `.venv` automatically. No command entry, activation, or reinstall is needed on this computer. The local environment depends on the Python runtime already installed with this desktop environment; the ZIP remains a source distribution requiring setup on a different computer.

Verified on 2026-10-08: 11 tests passed in the installed environment; actual SFace placeholder enrollment/inference/experiments passed; launcher startup passed; webcam opened and returned five frames. No face was detected during that brief camera health check, so it does not verify real-person recognition. Raw camera frames and embeddings were not saved by that check.

User-driven webcam enrollment saves model-specific embeddings in `modules/sg3/galleries/sface.json`, not raw photographs. Using an existing student ID replaces that student's gallery entry after successful capture. Other student entries are preserved. Quality/recognition performance and operating thresholds still require validation with real enrolled/non-enrolled participants.

The new capture workflow has automated simulated-camera tests for adding, replacing, and cancelling enrollment. Actual enrollment requires the participant to use the visible controls; no student has been silently enrolled.

Jetson deployment is deferred at the user's request. No GitHub publication or remote deployment was performed.

Execution evidence: `modules/sg3/results/deployment/verification.txt` and `camera_health.json`.
