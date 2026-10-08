# Lab 1 — Problem & System Definition (SG-1)

No code this week — deliverable is the problem definition itself.

## In plain words
Look at a classroom picture and draw a box around **every face**. We don't know
*who* anyone is, only *where the faces are*. Everything after us depends on this:
a face we miss can never be marked present.

## Input → Processing → Output
- **Input:** one camera frame (image) + `frame_id` + `timestamp`
- **Processing:** run a face detector and keep boxes above a confidence threshold
- **Output:** list of face boxes + confidence + 5 landmarks (see `interfaces/INTERFACES.md`)

## Why it's hard in a classroom
Faces are **small** (back rows), **many at once**, turned at angles, partly hidden
(hands, other heads), and lighting is uneven.

## Data needs
A public face-detection dataset with small faces (WIDER FACE), plus our own
classroom frames with hand-drawn boxes.

## Dependencies
- **Depends on:** camera setup (SG-6)
- **Who depends on us:** SG-2 (needs boxes + landmarks), SG-4 (needs boxes)

*(Source: `module_sg1/README.md`, "Lab 1" section — kept in sync there; this is a
frozen copy of that week's content.)*
