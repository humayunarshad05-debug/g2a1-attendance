# Labs 5-6 — Alternative Rules and Quantitative Comparison (SG-5)
Deliverable: more than one decision rule, compared on identical labelled data with a
written-down selection criterion.

## 1. Getting the module to run at all
The Week 5 package was uploaded without the folders it needs and in a dialect of Python
half the team does not have. Before any experiment could run:

| Problem | Fix |
|---|---|
| `dict[str, Any] \| None` annotations need Python 3.10; several of us are on 3.9 | `from __future__ import annotations` in every module |
| `Path.write_text(..., newline="\n")` is 3.10-only, and is what writes the dataset | routed through a new `write_text_lf()` helper in `io.py`, used by `write_json`, the JSONL writer and the report writer |
| `data/` (120 sessions) never pushed | regenerated from the module's own seeded generator - it was designed to be reproducible, and it is |
| `configs/` never pushed | reconstructed: nine experiment configurations across the three rule families the engine implements, plus the baseline and the recommended file |

Result: **28/28 unit tests pass** and `evaluate` runs end to end.

```bash
cd module_sg5
python -m sg5_attendance generate --output data
python -m sg5_attendance evaluate
python -m unittest discover -s tests -v
```

## 2. The three rule families
| Family | Present when | Parameter swept |
|---|---|---|
| **count** | N confident observations accumulate | N = 2, 3, 5 |
| **persistence** | confident evidence spans T seconds | T = 1 s, 2 s, 3 s |
| **vote** | one identity wins a majority of a 5 s window | ratio = 0.60, 0.80, 0.90 |

All nine see the same 120 labelled sessions, the same roster, the same timestamps and
the same metrics. 80 development sessions choose the configuration; 40 seed-separated
holdout sessions are scored afterwards.

## 3. Selection criterion, written before looking
Minimise **`5 x false attendance + missed attendance`** on development data only; break
ties on F1, then on mean confirmation delay, then on name.

The 5:1 weight follows the project's own success criterion - "false Present ≈ 0, no
stranger ever marked" - and is an explicit engineering assumption, not the professor's
marking formula. It is printed in the generated report so nobody mistakes it for one.

## 4. Results (development split)

| Configuration | false attendance | missed | precision | recall | F1 | accuracy | mean delay |
|---|---|---|---|---|---|---|---|
| count_n2 | 8 | 8 | 88.89% | 88.89% | **88.89%** | **96.67%** | **0.39 s** |
| count_n3 | 8 | 16 | 87.50% | 77.78% | 82.35% | 95.00% | 1.07 s |
| count_n5_strict | **4** | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 1.96 s |
| persistence_1s | **4** | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 1.59 s |
| persistence_2s | **4** | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 2.35 s |
| persistence_3s_strict | **4** | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 3.52 s |
| **vote_60 (selected)** | **4** | 20 | **92.86%** | 72.22% | 81.25% | 95.00% | 2.33 s |
| vote_80 | **4** | 20 | **92.86%** | 72.22% | 81.25% | 95.00% | 2.45 s |
| vote_90_strict | **4** | 28 | 91.67% | 61.11% | 73.33% | 93.33% | 2.50 s |

Holdout (40 seed-separated sessions) reproduces the same ordering at half the counts.
Full tables: `results/week5/week5_report.md`, `metrics.csv`.

## 5. What we learned
* **Four false attendances is a floor that no rule family beats.** count_n5, all three
  persistence settings and all three voting settings land on exactly 4. Those four come
  from *persistent* confident misidentification - a wrong identity repeated often enough
  to satisfy any evidence rule. **SG-5 cannot fix them**; they have to be prevented
  upstream, by SG-3's threshold and SG-4's association. This is the most useful negative
  result of the lab.
* **Given that floor, the rules differ only in how many real students they lose.**
  `vote_60` misses 20 against persistence's 24, at the same 4 false attendances - so the
  voting family dominates the persistence family here.
* **The three persistence settings are indistinguishable on errors** and differ only in
  delay (1.59 s to 3.52 s). Waiting longer bought nothing. A clean negative result: do
  not pay latency for a stricter time span.
* **`count_n2` has the best headline accuracy (96.67%) and we did not choose it.** It
  halves the misses but doubles the false attendances. Under a 5:1 cost it loses; under
  plain accuracy it wins. Which is exactly why the criterion is written down in advance.
* **Delay is not free either.** `vote_60` takes 2.33 s to confirm against `count_n2`'s
  0.39 s. For a lecture that is irrelevant; for a door-entry system it would not be.

## 6. Decision
**`vote_60`** (`configs/recommended.json`), carried forward to Lab 7.
Backup: **`count_n2`**, if the team decides missed attendance is the costlier error after
seeing real data.

## 7. Limitations
* **Every number is synthetic.** The scenarios are our own constructions; repeated
  archetypes do not justify a classroom accuracy claim.
* **The holdout shares the generator**, so it demonstrates reproducibility across seeds,
  not generalisation to reality.
* **Confidence is assumed monotonic, not calibrated**; SG-5 averages scores rather than
  combining probabilities, and the scale has not been agreed with SG-3.
* **One error cost (5:1) was tested.** The ranking under 2:1 or 10:1 is unknown.
