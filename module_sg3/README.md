# SG-3 Student Face Recognition
**Members:** Mudassar Shakeel (454982), Taha Mahmood (454573)

## In plain words
Given a clean face from SG-2, say **which student it is**, or **"UNKNOWN"** if it's nobody we registered.
1. Turn the face into a list of numbers, a **"fingerprint" (embedding)**. Same person → similar fingerprints.
2. **Enrollment:** save a fingerprint for every registered student (the **gallery**).
3. **Matching:** compare the new fingerprint to all of them with **cosine similarity**.
4. **Open-set rejection:** if the best match is below a **threshold** → `"UNKNOWN"`. This stops a visitor being forced into being some student.

---

## Lab 1: Problem & system definition
- **Input:** `face_id` + aligned 112×112 face
- **Processing:** embedding → compare with gallery → threshold
- **Output:** `student_id` or `"UNKNOWN"` + confidence
- **Data needs:** a few enrollment photos per student (**collected with their consent**), public data to test verification.
- **Dependencies:** SG-2 (aligned faces). **Who depends on us:** SG-4 (identity votes per track).

## Lab 2: Candidate approaches
| Approach | How it works | Good | Bad | Jetson |
|---|---|---|---|---|
| **Raw-pixel matching**, *our baseline* | Fingerprint = tiny resized image | Zero setup, easy to understand | Breaks with lighting/pose changes; only OK for mock data | Excellent |
| **LBPH / Eigenfaces** (classical, OpenCV contrib) | Hand-designed texture / PCA features | No GPU needed, explainable | Much weaker than deep models on real faces | Excellent |
| **FaceNet** | Deep network trained with triplet loss, 128-number fingerprint | Big accuracy jump | Older than ArcFace | Good |
| **ArcFace** (e.g. InsightFace MobileFaceNet or ResNet, ONNX) | Deep network trained with angular-margin loss, 512-number fingerprint | State-of-the-art accuracy; MobileFaceNet is small | Needs ONNX Runtime/TensorRT; must use SG-2's 112×112 alignment | Very good (MobileFaceNet) |

**Baseline:** raw pixels (works on mock). **Plan:** replace `embed()` with ArcFace/MobileFaceNet in Labs 4–5. The rest of the code stays the same.

## Lab 3: Interface, data, metrics, experiment plan
- **Frozen interface:** SG-3 section of `interfaces/INTERFACES.md`
- **Mock input:** `interfaces/mock/sg2_faces/*.png` + `sg2_output.json`; enrollment photos in `interfaces/mock/enrollment/`
- **Mock output we provide to SG-4:** `interfaces/mock/sg3_output.json`
- **Datasets:** **LFW** (public, standard face-verification test). Own enrollment set: 3–5 photos per volunteer classmate (consent!), plus some "unknown" people not enrolled.
- **Metrics:**
  - **Rank-1 accuracy:** % of enrolled faces given the correct ID
  - **False accept rate for unknowns:** % of strangers wrongly given a student ID (**very bad** for attendance)
  - **False reject rate:** % of enrolled students called UNKNOWN
  - Plot both rates against the threshold and pick the threshold on purpose
  - ms per face
- **Experiment plan:** raw pixels vs LBPH vs ArcFace-MobileFaceNet on the same enrollment/test split; threshold sweep; effect of 1 vs 3 vs 5 enrollment photos.

## How to run
```bash
python module_sg3/test_sg3.py      # Lab 3 gate test
```

## Current performance (mock data)
Interface ✅. **77/77** mock identities correct, including the UNKNOWN visitor. Threshold 0.92 chosen on mock: genuine matches ≈ 0.99, closest look-alike ≈ 0.86. **Must be re-tuned on real faces.**

## Be ready to explain
- **What is an embedding?** A list of numbers describing a face; similar faces → similar numbers.
- **What is cosine similarity?** How much two vectors point the same way. 1 = identical, 0 = unrelated.
- **What is open-set recognition?** The person might not be in our list at all, so we need an "UNKNOWN" answer.
- **Threshold too low?** Strangers get accepted. **Too high?** Real students become UNKNOWN.
- **Why not train a classifier with one class per student?** You'd have to retrain whenever a student joins, and it can't say "unknown". Embeddings + gallery just need a new photo.


## Week 5 SFace implementation

The existing raw-pixel baseline remains unchanged. The new implementation, independent enrollment/inference, experiments and demos are in [week5_sface](week5_sface/README.md). Read its [team integration notes](week5_sface/docs/TEAM_INTEGRATION.md) before switching the shared pipeline.
