# Architecture

```mermaid
flowchart LR
  A[SG1 face detections] --> B[SG2 quality and alignment]
  B --> C[112x112 BGR crop + detection metadata]
  C --> D[SG3 embedding backend]
  E[Enrollment images] --> F[Separate enrollment script]
  F --> G[Versioned model-specific gallery]
  D --> H[Normalize + cosine or L2 search]
  G --> H
  H --> I[Threshold: KNOWN or UNKNOWN]
  I --> J[SG4 tracking and identity association]
  J --> K[SG5 attendance decision]
```

The standalone demo's YuNet/alignment adapter substitutes upstream SG1/SG2 for local demonstration. Integrated inference accepts already aligned crops and does not detect faces. Enrollment uses the same alignment and embedding model as inference. Each student has one unit centroid; large intra-person variation and gallery size can affect matching and need empirical evaluation.

The matching core and synthetic experiment use only Python's standard library. SFace uses OpenCV CPU inference. buffalo_s uses the recognition model through ONNX Runtime, with explicit provider availability validation. No network access occurs at inference. Downloads are a separate script with a pinned OpenCV Zoo revision and SHA256 checks.
