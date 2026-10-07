# CS-477 · Week 5 · SG3 Student Face Recognition

Team: [fill in] · Members and actual contributions: [fill in] · Review date: [fill in]

## Objective and implementation

Implement the recognition stage of Automatic Class Attendance Monitoring for eventual Jetson Orin Nano 8GB deployment. SFace is the primary embedding backend; buffalo_s is an optional model reference. Enrollment and inference are separate, independently versioned scripts. The module receives an aligned 112×112 BGR crop from SG2 and sends a KNOWN/UNKNOWN identity decision with score, threshold, timing and model fingerprint to SG4. SG2 quality rejection yields REJECTED. Recognition alone does not decide attendance.

## Experimental method

The package preserves three explicit SFace trial configurations: cosine 0.363, cosine 0.60, and normalized L2 sqrt(2−2×0.363). The two cosine settings vary the acceptance operating point. Equivalent L2 is a correctness check, not an independent accuracy improvement. The same gallery and query set are used within each comparison. Model comparison requires separate galleries but the same enrollment identities, aligned input images and evaluation split.

No real student dataset was supplied. Two completed checks therefore have limited scope: a six-vector controlled matcher experiment and actual SFace execution on generated geometric placeholders. Neither establishes real-face accuracy. Real experiments must use independent enrollment, validation and test sessions with both enrolled and absent identities, a frozen manifest and documented conditions.

## Completed controlled matcher comparison

**Synthetic 3D vectors only: 4 known probes and 2 unknown probes.**

| Configuration | Exact decision accuracy | Unknown FAR | Known FRR | Unknown rejection | Wrong known identity |
|---|---:|---:|---:|---:|---:|
| Cosine ≥ 0.363 | 4/6 = 66.67% | 1/2 = 50% | 0/4 = 0% | 1/2 = 50% | 1 |
| Cosine ≥ 0.60 | 4/6 = 66.67% | 0/2 = 0% | 1/4 = 25% | 2/2 = 100% | 1 |
| Unit L2 ≤ 1.128716 | 4/6 = 66.67% | 1/2 = 50% | 0/4 = 0% | 1/2 = 50% | 1 |

Evidence: `modules/sg3/results/mock/comparison.csv`, per-configuration predictions and `errors.json`. These percentages describe constructed vectors, not faces or the SFace model.

Representative constructed errors: `near_unknown` has cosine 0.40 and is falsely accepted at 0.363, rejected at 0.60; `hard_known` has cosine 0.50 and is falsely rejected at 0.60; `wrong_identity` points toward S002 even though labeled S001 and stays wrongly identified. This shows why FAR/FRR alone are insufficient and wrong-identity errors must be reported separately.

## Report-ready real-face comparison table

| Trial | Model | Similarity / threshold | Known / unknown N | Accuracy | FAR | FRR | Unknown rejection | Mean / p95 face ms | Orin Nano FPS / memory |
|---|---|---|---|---|---|---|---|---|---|
| A: initial candidate | SFace | cosine ≥ 0.363 | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified |
| B: stricter trial | SFace | cosine ≥ 0.60 | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified |
| C: metric equivalence | SFace | unit L2 ≤ 1.128716 | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified |
| D: optional reference | buffalo_s | cosine ≥ 0.50 (uncalibrated) | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified | Not Verified |

Run `scripts/experiment.py` to replace this table with measured CSV/Markdown. Local geometric-model execution timings are separately documented in `VERIFICATION.md`; they must not fill these real-face/Jetson cells.

## Preliminary operating point and Week 6 decision

Retain SFace/cosine as the implementation candidate because its actual model path executed and its OpenCV interface is integrated. Keep 0.363 as an explicit **uncalibrated initial setting**, not a recommended deployment threshold. The synthetic experiment shows the expected trade-off but cannot justify a classroom operating point. A final preliminary classroom threshold remains pending validation on approved faces. Choose it using the team's agreed FAR target and known identification rate; then freeze and evaluate on held-out test captures. If validation evidence favors a stricter setting, record the false-reject cost.

Week 6 actions: preserve and compare the actual Week 4 baseline; agree the original frozen V1 adapter and Week 3 metric definitions; collect session-separated known/unknown probes under blur, pose, lighting and occlusion; review actual errors; verify buffalo_s if feasible; benchmark SFace with SG6 on Orin Nano under full pipeline load.

## GitHub and contribution evidence

Module source, configurations, generated nonpersonal data, tests, interface documentation and experiment results are packaged. Remote commit/PR/board links: [fill after actual publication]. Both members must explain their real contributions. The supplied layout and suggested issues are preparation, not evidence of active GitHub collaboration or bonus completion.
