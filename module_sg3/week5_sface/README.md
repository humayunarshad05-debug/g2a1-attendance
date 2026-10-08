# SG3 — Student Face Recognition

Input: SG2-aligned face crop. Processing: SFace embedding → unit-normalized gallery search → KNOWN/UNKNOWN decision. Output: identity evidence for SG4, not attendance or a persistent track ID.

## Windows development (PowerShell, Python 3.10–3.12)

```powershell
cd module_sg3/week5_sface
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/mock_demo.py
```

Use `.venv\Scripts\python.exe` instead of `python` in the following commands, or activate the virtual environment. If `py -3.12` is unavailable, install Python 3.12 or select your installed supported version.

## Linux development

```sh
cd module_sg3/week5_sface
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

Run all commands from `modules/sg3`; config model paths resolve from that directory. GUI preview needs a desktop display. For headless systems omit `--show`. Do not install multiple OpenCV wheel variants together.

## Immediate demonstrations

After dependencies and models are available, `python scripts/placeholder_demo.py` runs the complete geometric-input smoke demo in one command.

```sh
python scripts/mock_demo.py
python -m unittest discover -s tests -v
python scripts/download_models.py
python scripts/generate_placeholders.py
python scripts/enroll.py --input data/placeholders/enroll --aligned --gallery galleries/placeholder.json
python scripts/infer.py --gallery galleries/placeholder.json --input data/placeholders/sg2.jsonl --output results/placeholder_inference.jsonl
python scripts/demo.py --gallery galleries/placeholder.json --source data/placeholders/test/S001 --aligned --output results/placeholder_demo
```

The downloader verifies pinned upstream Git LFS hashes and preserves model licenses. Models may already be bundled with this archive; rerunning verifies them. Geometric placeholders only verify that model and interface code execute. They are **not** a classroom dataset, aligned real faces, or accuracy evidence.

## Enroll consenting test participants

Place approved local images under `data/private/enroll/S001/`, `S002/`, etc. Each full image must contain exactly one face. Use pseudonymous student IDs. Enrollment fails explicitly on zero/multiple faces. Use 3–5 diverse enrollment images per identity; gallery stores the normalized mean embedding. Never mix models in one gallery.

```sh
python scripts/enroll.py --input data/private/enroll --gallery galleries/sface.json
python scripts/demo.py --gallery galleries/sface.json --source 0 --show
python scripts/demo.py --gallery galleries/sface.json --source data/private/clip.mp4 --show
python scripts/demo.py --gallery galleries/sface.json --source data/private/images --output results/demo
```

`--source` accepts webcam index, video, single image or flat image folder. Default stops after 300 frames; increase `--max-frames` for longer runs; q exits preview. Image inputs produce annotated images. JSONL predictions and wall-FPS session metadata are written for every source. The standalone YuNet adapter performs detection/alignment, but integrated SG3 does not duplicate SG2. Demo adapter accepts detected crops without blur/pose filtering; actual quality filtering belongs to SG2.

## SG2/SG4 integration

See [interface](shared/interfaces/README.md). `scripts/infer.py` consumes JSONL packets plus relative local crop paths. `RecognitionService.infer(packet, bgr_crop)` accepts in-memory crops. No embedding leaves SG3 unless `--include-embedding` is explicitly chosen. REJECTED quality input is distinct from UNKNOWN identity. Malformed packets abort with an error; use a caller-side exception handler to quarantine bad packets in a streaming system.

## Controlled experiment

Create `data/private/manifest.csv` with columns `path,student_id,split,condition`. Paths are relative to that CSV and must point to already aligned uint8 BGR 112×112 crops. Use `UNKNOWN` for identities absent from enrollment, and `validation` or `test` for split. Example conditions: frontal, low_light, blur, pose, occlusion, distant.

Keep enrollment, validation and test captures separate by session; split unknown identities between validation and test. Do not reuse enrollment images. Exact image overlap is detected by SHA256; near-duplicates require manual review. Every split must include known and unknown faces. Model comparisons must use the same images and alignment. Preserve detection/quality failures in a separate upstream count; this experiment evaluates accepted SG2 crops, not full-system recall.

```sh
python scripts/experiment.py --configs configs/sface_cosine.json configs/sface_strict.json configs/sface_l2.json --galleries galleries/sface.json galleries/sface.json galleries/sface.json --manifest data/private/manifest.csv --split validation --output results/real/validation
python scripts/experiment.py --configs configs/sface_cosine.json configs/sface_strict.json configs/sface_l2.json --galleries galleries/sface.json galleries/sface.json galleries/sface.json --manifest data/private/manifest.csv --split test --output results/real/test
```

Choose/freeze the operating point using validation only, then use test once for reporting. Default cosine 0.363 is an upstream tutorial starting point, **not a calibrated classroom threshold**. Strict 0.60 is an illustrative comparison. L2 uses sqrt(2−2×0.363), making it decision-equivalent for unit vectors; do not claim an independent accuracy improvement from that metric change. Real threshold calibration is pending.

Exports: `comparison.csv`, `comparison.md`, per-configuration `metrics.json`, `predictions.csv`, `errors.json`. Metrics include exact identity/open-set accuracy, unknown FAR, known FRR, unknown rejection, known identification, wrong-identity count and mean/p50/p95 latency. Undefined rates are JSON null. Per-face speed excludes model load, detection, alignment, decoding and output; demo wall FPS includes those per-frame costs. Memory is end-of-run process RSS, not peak or GPU memory. Small datasets give unstable rates: always report sample counts.

## Optional buffalo_s reference

The adapter runs the buffalo_s recognition ONNX directly through ONNX Runtime; installing the large InsightFace Python package is unnecessary. Obtain the official `buffalo_s.zip` from the [InsightFace v0.7 release](https://github.com/deepinsight/insightface/releases/tag/v0.7), review its non-commercial research model terms, and place `w600k_mbf.onnx` in `models/buffalo_s/`. Record its checksum and source. Do not substitute a different ONNX export without validating its RGB/127.5 normalization.

```sh
python -m pip install -r requirements-optional.txt
python scripts/enroll.py --config configs/buffalo_s.json --input data/private/enroll --gallery galleries/buffalo.json
python scripts/experiment.py --configs configs/sface_cosine.json configs/buffalo_s.json --galleries galleries/sface.json galleries/buffalo.json --manifest data/private/manifest.csv --split validation --output results/real/model_comparison
```

buffalo_s has its own gallery and requires separate threshold calibration. Its configured 0.5 is a trial value with no claimed accuracy. Keep SFace model installed for the standalone alignment adapter. ONNX Runtime version/provider compatibility and actual buffalo_s execution are Not Verified in this build unless explicitly recorded in verification evidence.

## Limitations

No liveness/spoof protection, temporal association, attendance decisions, database server or production access controls. Gallery embeddings remain sensitive data; keep galleries and private images out of Git. Generated placeholders are safe to commit. Store experiment outputs privately when they include identifiable sample paths. Hardware acceleration is not enabled in the default SFace backend. See [Jetson setup](docs/JETSON.md) and [metric definitions](docs/METRICS.md).

## Team repository integration

The historical `module_sg3/recognizer.py` baseline is preserved. See [TEAM_INTEGRATION.md](docs/TEAM_INTEGRATION.md) for the adapter to the actual shared V1 contract. Model weights and student data are intentionally excluded from Git. Run `python scripts/download_models.py` before the model demo.
