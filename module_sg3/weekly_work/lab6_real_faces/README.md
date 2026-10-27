# Lab 6 — Quantitative Comparison on Real Faces (SG-3)
Deliverable: replace the "Not Verified" cells of the Week 5 report with measurements on
real students.

## 1. The data problem we hit first
The first attempt was simple: enrol each of the 52 enrollment photos as one student,
probe with the same face shrunk, measure. The first run gave a false-accept rate of 72% and 20
wrong identities, which was too bad to believe.

Checking the gallery against itself explained it. Pairs of supposedly *different*
students scored up to **0.90**, while the overall impostor average was a healthy 0.240.
The high pairs all had consecutive photo numbers. Looking at them side by side settled
it: **the 52 photos are not one per student. Each student was photographed twice, a
frontal and a profile.**

Scored naively, a student's own second photograph counts as a stranger being accepted.
Every number in the first run was meaningless.

So identities were written down explicitly in
[`data/private/identity_groups.json`](../../week5_sface/data/private/identity_groups.json):
similarity proposed the candidate pairs, and **every pair was checked by eye** before
being recorded. Two chains of three and four photos - people in similar glasses - could
not be settled by looking, so they were **excluded rather than guessed at**.

| | count |
|---|---|
| photos | 52 |
| usable (exactly one face) | 45 |
| **students verified with two captures** | **7** |
| single-capture photos, used as strangers | 9 |
| excluded as ambiguous | 7 |

This is the finding to lead with at the demo: it is invisible unless you check, and it
silently corrupts every recognition number.

> **Superseded, data retired.** This experiment used pseudonymous identities
> (`P001 ...`) inferred by similarity and checked by eye, because no names existed.
> `Class Dataset/` is now one folder per student with their real name, so
> `build_named_gallery.py` replaces this whole path. The probe images and the
> `make_verified_manifest.py` script have been deleted as superseded; the gallery
> (`galleries/verified.json`), the identity map and the results tables are kept, so
> every number below is still checkable.

## 2. The experiment
Enrol on **capture A**; probe with **capture B**, a genuinely different photograph of the
same person, rescaled so the face is 112, 64, 48, 40, 32 or 24 px - the range SG-1
measured in our classroom - plus blur and 20° tilt at 48 px. The 9 single-capture
students are never enrolled, so a false accept is a real false accept.

```bash
# (make_verified_manifest.py has been retired - see the note above)
python scripts/enroll.py --input data/private/verified/enroll --gallery galleries/verified.json --aligned
python scripts/experiment.py --configs configs/sface_cosine.json configs/sface_strict.json configs/sface_l2.json \
    --galleries galleries/verified.json galleries/verified.json galleries/verified.json \
    --manifest data/private/verified/manifest.csv --split validation --output results/verified/validation
```
128 probes: 56 genuine, 72 stranger. Alignment is SG-2's, so this is the real pipeline path.

## 3. Results

**Validation split**
| Configuration | accuracy | FAR | FRR | unknown rejection | wrong identity | ms/face |
|---|---|---|---|---|---|---|
| cosine ≥ 0.363 (tutorial default) | 0.833 | **0.296** | 0.000 | 0.704 | **0** | 7.30 |
| **cosine ≥ 0.60** | **0.917** | **0.000** | 0.190 | **1.000** | **0** | 7.10 |
| normalised L2 ≤ 1.1287 | 0.833 | 0.296 | 0.000 | 0.704 | **0** | 7.27 |

**Test split** (used once, after the choice was made)
| Configuration | accuracy | FAR | FRR | unknown rejection | wrong identity |
|---|---|---|---|---|---|
| cosine ≥ 0.363 | 0.788 | 0.356 | 0.029 | 0.644 | **0** |
| **cosine ≥ 0.60** | 0.788 | **0.000** | 0.486 | **1.000** | **0** |
| normalised L2 ≤ 1.1287 | 0.788 | 0.356 | 0.029 | 0.644 | **0** |

## 4. What we learned
* **Zero wrong identities, everywhere.** When SFace accepts an enrolled student it never
  picks the wrong one. Every error is an accept/reject decision, which means the problem
  is the *threshold*, not the embedding.
* **The tutorial default is unusable for attendance.** cosine 0.363 lets in 30-36% of
  strangers. For a system whose first success criterion is "no stranger is ever marked
  present", that single number disqualifies it.
* **cosine 0.60 reaches 0.0% false accept on both splits**, at the cost of rejecting 19%
  (validation) to 49% (test) of genuine faces.
* **L2 and cosine are identical to three decimals**, confirming SG-3's own documented
  claim that the equivalent-radius L2 configuration is decision-equivalent for unit
  embeddings. It is a correctness check that passed; it is not an accuracy improvement,
  and should not be reported as one.
* **Test is harder than validation by construction** - the splits divide by *condition*,
  so test holds 24/40/64 px, blur and tilt while validation holds 112/48/32 px. The FRR
  gap (19% → 49%) is that design, not overfitting. Splitting by person instead would be
  better practice and needs more students than we have verified.

## 5. Decision
**SFace, cosine ≥ 0.60**, carried into Lab 7 for the per-size analysis and calibration.
Backup: 0.50. Reasoning in `../lab7_threshold_calibration/README.md`.

## 6. Limitations
* 7 students, 9 strangers, one capture session, one wall, one light.
* Pseudonymous IDs; `roster.csv` is still empty.
* Probes are rescaled portraits, not photographs taken from across a room - which Lab 8
  shows matters enormously.
* The gallery holds one capture per student. SG-3's own README asks for 3-5; with two
  captures per person we could only spend one on enrolment and one on probing.
