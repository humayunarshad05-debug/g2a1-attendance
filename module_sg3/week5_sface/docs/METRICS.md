# Metric definitions and experiment controls

For N accepted SG2 evaluation crops, K enrolled probes and U non-enrolled probes:

- Accuracy = (correct enrolled identity decisions + correctly rejected unknown probes) / N.
- FAR = unknown probes labeled KNOWN / U. This is an open-set false identification/accept rate, not pairwise verification FMR.
- FRR = enrolled probes labeled UNKNOWN / K. Wrong enrolled-identity matches are separate, not hidden within FRR.
- Unknown rejection rate = unknown probes labeled UNKNOWN / U = 1 − FAR when no quality rejection occurs.
- Known identification rate = correctly identified enrolled probes / K.
- Wrong-identity count = enrolled probes accepted as the wrong student.
- REJECTED = SG2 quality rejection; reported separately and counted incorrect in end-to-end accuracy if supplied to the metric function. The aligned-image experiment contains no quality-rejected samples.
- Serial faces/s = 1000 / mean(embedding + gallery search milliseconds); **not camera FPS**.
- p95 uses nearest rank; warmup defaults to five discarded inferences. CPU paths are synchronous. Model initialization is excluded.
- RSS is the process resident memory snapshot at completion; it includes loaded modules/data and is neither peak memory nor total Jetson shared/GPU memory.

Keep input resolution, alignment, gallery, data split, trial order, hardware, power mode and background load documented. Record gallery size and repeat runs on Jetson with temperature/power stable. Representative errors appear in `errors.json`; review consented samples locally and categorize blur, pose, occlusion, lighting, alignment and nearest-lookalike errors. Never assign a visual cause without inspecting the corresponding sample.

Cosine acceptance: s ≥ t. L2 acceptance: d ≤ t. All vectors and gallery centroids are L2-normalized. Then d² = 2 − 2s, so matched thresholds are mathematically equivalent except rounding. Similarity is not probability or calibrated confidence. Tie handling is deterministic by student ID.

Before Week 6: agree acceptable false-attendance risk with SG4/SG5, define a validation FAR target, select the threshold meeting it with best known identification, and freeze it before held-out testing. If none meets the target, report that outcome. Do not select a threshold using synthetic placeholders.
