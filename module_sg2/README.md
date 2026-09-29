# SG-2 Face Quality, Alignment & Preprocessing
**Members:** Muhammad Ibraheem (414115), Haleema Kausar (463588)

## In plain words
For every face SG-1 finds, we answer two questions:
1. **Is this face good enough to recognize?** (not blurry, not tiny, not too dark, not turned sideways). If not, we **reject** it with a reason.
2. **If yes, make it neat:** rotate and scale it so the eyes are always at the same place, 112×112 pixels. This is **alignment**.

Why a separate module? If recognition fails, we need to know whether the *picture was bad* (our problem) or the *recognizer was wrong* (SG-3's problem).

---

## Lab 1: Problem & system definition
- **Input:** the full frame + one face from SG-1 (box + 5 landmarks)
- **Processing:** align with landmarks → measure blur, brightness, size, head turn → accept/reject
- **Output:** accepted yes/no, reason, quality score (0–1), aligned 112×112 face
- **Data needs:** face crops labelled by us as "usable" / "not usable"; classroom frames with blur, dim light, turned heads.
- **Dependencies:** SG-1 (boxes + **landmarks**). **Who depends on us:** SG-3 (needs clean 112×112 faces).

## Lab 2: Candidate approaches
**Quality assessment**
| Approach | How it works | Good | Bad | Jetson |
|---|---|---|---|---|
| **Hand-made checks**, *our baseline* | Blur = Laplacian variance (measures sharp edges), brightness = average pixel, size = box width, head turn = nose position between the eyes | Very fast, easy to explain, no training | Thresholds need tuning; doesn't "understand" faces | Excellent (≈1 ms) |
| **Learned face-quality models** (e.g. MagFace, SER-FIQ, CR-FIQA) | A neural network predicts how recognizable a face is | Matches what the recognizer actually needs | Extra model to run, harder to explain | OK if small / shared with SG-3 |
| **Head pose from landmarks + 3D model** (`cv2.solvePnP`) | Estimates real yaw/pitch/roll angles | More accurate pose than our simple ratio | Needs a 3D face template, more math | Excellent |

**Alignment**
| Approach | Good | Bad |
|---|---|---|
| **Simple crop + resize** | Needs no landmarks | Tilted faces stay tilted → worse recognition |
| **5-point similarity transform to the ArcFace template**, *our baseline* | Standard for modern recognizers; fixes tilt and scale | Needs landmarks from SG-1 |

## Lab 3: Interface, data, metrics, experiment plan
- **Frozen interface:** SG-2 section of `interfaces/INTERFACES.md`
- **Mock input:** `interfaces/mock/sg1_output.json` + `interfaces/mock/frames/`
- **Mock output we provide to SG-3:** `interfaces/mock/sg2_output.json` + `sg2_faces/*.png`
- **Datasets:** our own classroom face crops (~200), hand-labelled usable/not usable. **LFW** (public) for the "does alignment help recognition" test.
- **Metrics:**
  - **Reject precision/recall:** agreement between our accept/reject and the human label
  - **Recognition accuracy with vs. without SG-2** (using SG-3's recognizer), **the real proof our module helps**
  - % of faces rejected (too many = students never get recognized)
  - ms per face
- **Experiment plan:**
  1. Tune each threshold (blur, size, brightness, yaw) and plot accuracy vs threshold
  2. Compare crop+resize vs 5-point alignment on SG-3 accuracy
  3. Compare hand-made checks vs one learned quality score (if time allows)

## Current thresholds (starting guesses, tune in Labs 5–6)
| Check | Value | Why |
|---|---|---|
| min face width | 40 px | smaller faces carry too little detail |
| min blur (Laplacian var.) | 100 | mock: sharp faces ≥ 324, blurred face = 3 |
| brightness | 40–220 | outside this = too dark / washed out |
| max yaw ratio | 0.35 | nose more than 35% of eye-distance off-centre = turned away |

## How to run
```bash
python module_sg2/test_sg2.py      # Lab 3 gate test
```

## Current performance (mock data)
Interface ✅. Accept/reject agrees with mock labels on **112/112** faces (blurry and tiny faces correctly rejected). ~1.4 ms per frame on PC.

## Be ready to explain
- **What is Laplacian variance?** The Laplacian highlights edges. A sharp image has strong edges → high variance. Blurry → low.
- **What is alignment and why?** Rotating/scaling so eyes, nose and mouth land at fixed pixel positions. Recognizers were trained on aligned faces, so unaligned faces score worse.
- **What's a similarity transform?** Rotate + scale + move. No stretching, so the face shape is preserved.
- **Why 112×112?** It's the input size ArcFace-type recognizers expect; agreed with SG-3.
- **How do you detect a turned head?** When the head turns, the nose moves away from the middle of the two eyes.
- **Why judge blur on the aligned face?** So every face is measured at the same size; otherwise big faces always look "sharper".
