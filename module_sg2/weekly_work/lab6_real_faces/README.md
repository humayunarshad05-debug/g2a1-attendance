# Lab 6 — Quantitative Comparison on Our Own Faces (SG-2)
Deliverable: the Week 5 configuration comparison repeated on real students instead of
borrowed photographs, with the same metrics, so the Week 6 choice rests on our own data.

## 1. What changed since Lab 5
| | Lab 5 | Lab 6 |
|---|---|---|
| Source faces | 14 photos found online | **11 of our own enrollment portraits** (the ones frontal enough to be trusted as clean sources) |
| Test faces | 196 (14 x 14 damage variants) | **154** (11 x 14) |
| Who they are | strangers | the actual students the system must handle |
| Everything else | unchanged | unchanged - same damage set, same metrics, same thresholds |

Build the set and run it:
```bash
python module_sg2/get_test_faces.py --enrollment     # YuNet crops our enrollment photos
python module_sg2/run_experiment.py --images test_data
```
`get_test_faces.py` skips any photo without exactly one face, which removed 7 of the 52
(someone is in the background). Results land in `module_sg2/results/`.

## 2. Results

| Config | good accept % | bad reject % | residual tilt (rotated) ° | NME % | consistency | landmarks found % | ms/face |
|---|---|---|---|---|---|---|---|
| A baseline (crop only) | 100 | 100 | 20.55 | 38.5 | 0.259 | 0 | 0.14 |
| B Haar eyes | 100 | 100 | 4.97 | 12.9 | 0.746 | 93.2 | 4.13 |
| C YuNet re-run in the box | 98.9 | 100 | 6.53 | 11.7 | 0.562 | 100 | 7.59 |
| D SG-1's landmarks | 98.9 | 100 | 6.53 | 11.7 | 0.562 | 100 | 0.47 |
| **E SG-1's landmarks + refinement** | 98.9 | 100 | **1.96** | **6.5** | **0.816** | 100 | 0.55 |

## 3. What we learned
* **E wins on every alignment metric, on real faces as it did on borrowed ones.**
  Residual tilt 1.96° against the baseline's 20.55°, and consistency 0.816 against 0.259.
  The second pass costs **0.08 ms**.
* **C and D are identical to three decimal places.** They should be: both align from
  YuNet's 5 landmarks, but C re-runs the detector inside the box to get them while D uses
  the ones SG-1 already sent. **D is 16x faster for the same answer**, which is a
  concrete argument for keeping landmarks in the frozen interface rather than each module
  re-detecting.
* **B (Haar eyes) is better on real faces than it was on borrowed ones** - 4.97° here
  against 15.9° in Week 5, and it found eyes on 93% rather than 37%. Our portraits are
  frontal and evenly lit, which is exactly what a Haar eye cascade wants. It is still 7x
  slower than D and fails on the turned faces the classroom is full of.
* **The script's automatic "Best" picker chose B, not E.** Its scoring weights
  good-accept rate first, and B accepts one borderline face that E rejects (100% vs
  98.9%). On every metric that measures *alignment* - what this module exists to do - E
  is ahead. We report both and choose E deliberately; the picker's rule is a
  tie-breaker, not the decision.
* **Nothing is rejected that should be accepted at this face size.** Good-accept stays
  at 98.9-100% because these are portraits. That is precisely why Lab 7 had to re-measure
  on classroom faces, where the answer is completely different.

## 4. Decision
**Keep config E** (`configs/selected.json`), now justified on our own faces.
Backup: **D**, if Jetson profiling shows the refinement pass is unaffordable.

## 5. Limitations
* 11 source faces. The damage variants multiply the test set but not the number of
  distinct people.
* Synthetic damage: Gaussian blur is not motion blur, and a brightness multiplier is not
  a dark room.
* All 11 come from one session, one wall, one light.
* Accept/reject here is measured against *our* labels for damage we applied ourselves.
  It says nothing about whether a real classroom face is recognisable - see Lab 7.
