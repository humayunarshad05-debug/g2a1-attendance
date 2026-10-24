# Lab 7 — Improved Module & Robustness (SG-1)
Deliverable: a deliberate change aimed at the failure mode Lab 6 identified, measured against
the unchanged module, and kept or rejected on the evidence.

## 1. The failure mode being attacked
Lab 6 showed that in this classroom **detection accuracy is governed by how many pixels of face
actually reach the network**, not by which network it is. SCRFD-10GF — the model Lab 2 expected
to be strongest on small faces — scored only 0.759 recall because it letterboxes every input
into a fixed **640x640**, turning a 30-px back-row face into a ~7-px smear before inference.

## 2. The change: tiled (sliced) inference
Cut the frame into overlapping tiles, detect inside each tile, map the boxes back to frame
coordinates, and merge duplicates with NMS. A back-row face that is 30 px in a 2560-px frame is
still 30 px in a 1280-px tile — but now it is 30 px out of 1280 instead of 30 out of 2560, so
after letterboxing it reaches the network roughly **twice as large**.

```
full frame 2560x1440 ──letterbox──> 640x640   face ≈ 7 px   SCRFD recall 0.759
 2x2 tiles 1280x720  ──letterbox──> 640x640   face ≈ 15 px  SCRFD recall 0.940
```

Implementation: `FaceDetector(tiles="2x2", tile_overlap=0.2)` in `module_sg1/detector.py`.
The 20% overlap stops a face that straddles a tile boundary from being cut in half; `nms()`
removes the duplicate copies of faces that appear in two tiles. It works with any mode, so the
same switch tests the idea on YuNet and on SCRFD.

```bash
python module_sg1/compare_sg1.py --suite lab7 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt     datasets/raw/cr29_2026-10-06/gt.json --tag cr29
```

## 3. Results
Same 3 labelled frames, 83 scored faces, 4 ignore regions, IoU >= 0.5.
Full table: [`evaluation/sg1_cr29_lab7.md`](../../../evaluation/sg1_cr29_lab7.md).

| Config | P | R | F1 | R small<40 | FP/frame | ms/frame |
|---|---|---|---|---|---|---|
| YuNet @0.5 full frame | 0.964 | 0.976 | **0.970** | 1.000 | 1.00 | **79** |
| YuNet @0.5 tiled 2x2 | 0.953 | 0.976 | 0.964 | 1.000 | 1.33 | 127 |
| YuNet @0.5 tiled 3x3 | 0.920 | 0.976 | 0.947 | 1.000 | 2.33 | 138 |
| SCRFD @0.5 full frame | 0.913 | 0.759 | 0.829 | 0.720 | 2.00 | 156 |
| **SCRFD @0.5 tiled 2x2** | **1.000** | **0.940** | **0.969** | 0.920 | **0.00** | 743 |
| SCRFD @0.5 tiled 3x3 | 0.988 | 0.952 | 0.969 | 0.960 | 0.33 | 1676 |
| SCRFD @0.3 tiled 2x2 | 0.963 | 0.952 | 0.958 | 0.940 | 1.00 | 711 |
| SCRFD @0.5 tiled 2x2, 1280 px | 1.000 | 0.940 | 0.969 | 0.920 | 0.00 | 737 |

## 4. What we learned
**The hypothesis was right, and it was right for the reason predicted.** Tiling does nothing
for YuNet and transforms SCRFD:

* **SCRFD: recall 0.759 → 0.940, small-face recall 0.720 → 0.920, precision 0.913 → 1.000,
  false positives 2.00 → 0.00 per frame.** Giving the model more pixels per face removed its
  false positives as well as its misses, which is what you expect when the input was simply too
  coarse to tell a face from a chair back.
* **YuNet: recall unchanged at 0.976, precision slightly WORSE (0.964 → 0.953 → 0.920 at 3x3).**
  YuNet already runs at native resolution, so tiles add no information — only more chances to
  hallucinate, and more edges for a face to straddle. This is a **negative result that we keep**:
  it rules out tiling as a way to squeeze more out of the chosen detector.
* **Cost:** SCRFD 2x2 is 4.8x slower than SCRFD full-frame, and **10x slower than plain YuNet**,
  for a worse score (0.969 vs 0.970 F1). 3x3 costs 1.7 s/frame — 21x YuNet — to gain 0.012
  recall over 2x2.
* **Tiled SCRFD is resolution-independent** (743 ms at native, 737 ms at 1280 px, identical
  accuracy): the tiles are letterboxed to 640 either way. That is precisely why it is the right
  fallback if the Jetson cannot feed full-resolution frames.

## 5. Decision
**Keep the tiling code; do NOT turn it on for the shipped configuration.**

The module stays **YuNet @0.5, native resolution, no tiles** — same F1 as the best tiled
variant, one tenth of the compute.

Tiling is retained for two concrete reasons, not as dead code:
1. **It is the backup path.** If Jetson profiling (Lab 9-10) shows native-resolution frames are
   unaffordable, YuNet collapses (0.289 recall at 1280 px) but SCRFD tiled 2x2 does not
   (0.940 at either resolution).
2. **It is the honest answer to "is YuNet winning because your ground truth came from YuNet?"**
   Tiled SCRFD is a completely different architecture at a different effective scale, and it
   independently reaches 0.940 recall against the same labels — so the labels are not simply a
   transcript of YuNet's output.

## 6. Robustness checks still outstanding
* **Failure cases by condition.** The 3 labelled frames are all mid-lecture, lights on, students
  seated. Lab 13's blind validation needs frames from arrival/departure (motion blur, people
  standing, doors open) — the recording has all of this, it just is not labelled yet.
* **Low light.** The lecture was daytime. No evening/artificial-light-only data exists.
* **The 2 faces YuNet still misses** are the extreme-yaw heads at the edge of the annotation
  protocol. Worth checking whether SG-2 would reject them anyway — if so, fixing them buys the
  system nothing and the effort belongs elsewhere.
* **Temporal smoothing is untested.** A face missed in one frame is usually found in the next;
  SG-4's tracker should recover it. Measuring detection recall *per track* rather than per frame
  is the right system-level metric and needs SG-4.
