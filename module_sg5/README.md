# SG-5 Attendance Decision & Validation
**Members:** Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)

## In plain words
We make the **final call**: Present or Absent, for every enrolled student.
The golden rule from the project guide: **never mark attendance from one glimpse.** One frame of recognition can be wrong. We only say "Present" when there's **repeated, confident evidence over time**.

Why separate? **Recognition accuracy ≠ attendance accuracy.** A recognizer that's 95% right per frame could still wrongly mark someone present if we trust single frames.

---

## Lab 1: Problem & system definition
- **Input:** SG-4 tracks frame by frame + list of enrolled students
- **Processing:** collect evidence per student → apply decision rules at the end of the attendance window
- **Output:** one record per enrolled student: status, first/last seen, number of confident frames, which tracks were the evidence
- **The two errors:**
  - **False Present:** marked present but wasn't there (**worst**: it defeats the purpose)
  - **Missed Present:** was there but marked absent (annoying; the student complains)
- **Data needs:** SG-4-style outputs from real sessions + the **true** attendance (manual roll call).
- **Dependencies:** SG-4. **Output goes to:** the final attendance record (SG-6 saves/displays it).

## Lab 2: Candidate approaches
| Approach | How it works | Good | Bad |
|---|---|---|---|
| **Count + duration rule**, *our baseline* | Present if seen confidently in ≥ N frames spread over ≥ T seconds | Simple, explainable, blocks single glimpses | N, T depend on FPS and lecture length |
| **Sliding-window voting** | Split the lecture into windows (e.g. 1 min); Present if identified in ≥ K windows | Robust to bursts of wrong frames; also shows *how long* someone stayed | More parameters |
| **Confidence-weighted accumulation** | Sum of confidences must pass a limit; low-confidence frames count less | Uses all evidence smoothly | Harder to explain the exact rule |
| **Conflict check** | If one student ID appears on 2 tracks at the same time → flag it (someone is being mis-recognized) | Catches recognition errors | Needs a policy for what to do |

**Baseline:** count + duration (coded). **Plan:** compare with window voting; add the conflict check.

## Lab 3: Interface, data, metrics, experiment plan
- **Frozen interface:** SG-5 section of `interfaces/INTERFACES.md`
- **Mock input:** `interfaces/mock/sg4_output.json`
- **Correct answer:** `interfaces/mock/expected_attendance.json`
- **Datasets:** (1) **simulated** SG-4 outputs where we inject errors (random wrong IDs, short glimpses, visitors) to stress-test rules; (2) real recorded sessions + manual roll call.
- **Metrics:**
  - **False Present count / rate**, most important
  - **Missed Present count / rate**
  - Attendance precision and recall
  - Robustness: how the error rates change as we inject more recognition mistakes
- **Experiment plan:** sweep N (frames), T (seconds), and min confidence → table of false/missed present → pick values that keep False Present ≈ 0 with the fewest misses.

## Current parameters (for the 10 fps, 3-second mock video only)
`min_identity_conf = 0.6`, `min_confident_frames = 10`, `min_duration_s = 1.0`.
A real lecture needs bigger values (e.g. an attendance window over the first 10 minutes), to be justified with experiments.

## How to run
```bash
python module_sg5/test_sg5.py      # Lab 3 gate test
```

## Current performance (mock data)
Interface ✅. **4/4** correct: S001 and S002 Present, S003 Absent (only a 2-frame glimpse), S004 Absent (never seen); visitor never marked.

## Be ready to explain
- **Why not mark present on the first recognition?** One frame can be wrong. We need repeated evidence.
- **Which error is worse and why?** False Present, because it makes the attendance record untrustworthy.
- **What is "evidence"?** Which tracks and how many confident frames supported the decision, so a teacher can check it.
- **Why is S003 Absent in the mock?** Only 2 confident frames, below the minimum of 10.
