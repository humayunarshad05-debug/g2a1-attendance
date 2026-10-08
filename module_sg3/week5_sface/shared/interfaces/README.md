# Proposed V1 recognition contract

Status: **proposed**, pending comparison to the team's actual frozen Week 4 V1 contract. Coordinate with SG2 and SG4 before merging. Version changes require their agreement.

SG2 owns quality filtering and 5-landmark alignment to the standard ArcFace 112×112 template. Pixels must be OpenCV uint8 BGR in [0,255], not RGB or pre-normalized floats. Canonical landmark destination coordinates: (38.2946,51.6963), (73.5318,51.5014), (56.0252,71.7366), (41.5493,92.3655), (70.7299,92.2041). Match landmark ordering to YuNet/OpenCV alignment. Do not align twice.

```json
{"schema_version":"sg2.sg3.v1","frame_id":"42","face_id":"42:0","timestamp_ms":1400.0,"bbox_xywh":[20,30,80,90],"quality_accepted":true,"alignment":"arcface5_112_v1","crop_path":"crops/42_0.png"}
```

`crop_path` is required only for the file transport, relative to the JSONL parent directory. In-memory service receives crop as a separate NumPy array. IDs identify a detection in a frame; they are not tracking IDs. Timestamp is source-relative milliseconds; retain the source clock consistently across subgroups. Bounding box remains in original frame pixel coordinates, not crop coordinates.

```json
{"schema_version":"sg3.sg4.v1","frame_id":"42","face_id":"42:0","timestamp_ms":1400.0,"bbox_xywh":[20,30,80,90],"status":"KNOWN","student_id":"S001","score":0.72,"metric":"cosine","threshold":0.363,"reason":"accepted","model_fingerprint":"sface:<sha256>","inference_version":"1.0.0","latency_ms":12.0}
```

This is an illustrative schema example, not a measured prediction. KNOWN has a student ID; UNKNOWN and REJECTED have null ID. UNKNOWN has the best gallery score; REJECTED has null score and reason `sg2_quality_rejected`. Output may optionally include a unit embedding; its dimensions/model fingerprint must accompany downstream use. SG4 must not treat a single KNOWN observation as confirmed attendance. SG3 does not maintain tracks or smooth identities.

Python integration, with project root `modules/sg3` on the import path:

```python
from sg3.backends import Embedder
from sg3.core import read_json
from sg3.service import RecognitionService
cfg = read_json('configs/sface_cosine.json')
service = RecognitionService(Embedder(cfg), read_json('galleries/sface.json'), cfg)
result = service.infer(packet, aligned_bgr_crop)
```

Enrollment and inference versions are independent constants in `sg3/__init__.py`; gallery metadata also records enrollment version, model hash, alignment, aggregation and dimension. Change preprocessing/embedding model → re-enroll. Change only decision threshold/metric → reuse compatible gallery. Validate integration using generated `data/placeholders/sg2.jsonl`, including UNKNOWN and REJECTED paths in tests.
