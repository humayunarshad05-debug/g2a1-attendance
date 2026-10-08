"""Pure-Python gallery and matching; no model download or import side effects."""
import hashlib
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from . import ENROLLMENT_VERSION, INFERENCE_VERSION


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def unit(vector):
    values = [float(v) for v in vector]
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError('Embedding must be nonempty and finite')
    norm = math.sqrt(sum(v*v for v in values))
    if norm < 1e-12:
        raise ValueError('Zero embedding is invalid')
    return [v/norm for v in values]


def validate_setting(metric, threshold):
    if metric not in ('cosine', 'l2'):
        raise ValueError('metric must be cosine or l2')
    if not math.isfinite(threshold) or not ((-1 <= threshold <= 1) if metric == 'cosine' else (0 <= threshold <= 2)):
        raise ValueError('Invalid threshold for normalized embeddings')


def build_gallery(samples, fingerprint, alignment):
    groups = {}
    dim = None
    for identity, vector in samples:
        if not isinstance(identity, str) or not identity or identity == 'UNKNOWN':
            raise ValueError('Use a nonempty pseudonymous student ID; UNKNOWN is reserved')
        vector = unit(vector)
        dim = len(vector) if dim is None else dim
        if len(vector) != dim:
            raise ValueError('Embedding dimension mismatch')
        groups.setdefault(identity, []).append(vector)
    if not groups:
        raise ValueError('Enrollment contains no samples')
    identities = []
    for identity, vectors in sorted(groups.items()):
        centroid = unit([sum(v[j] for v in vectors)/len(vectors) for j in range(dim)])
        identities.append({'student_id': identity, 'embedding': centroid, 'sample_count': len(vectors)})
    return {'gallery_schema': 'sg3.gallery.v1', 'enrollment_version': ENROLLMENT_VERSION,
            'created_utc': datetime.now(timezone.utc).isoformat(), 'model_fingerprint': fingerprint,
            'alignment': alignment, 'dimension': dim, 'aggregation': 'unit_mean_then_unit', 'identities': identities}


class Matcher:
    def __init__(self, gallery, metric, threshold, fingerprint=None, alignment=None):
        validate_setting(metric, threshold)
        if gallery.get('gallery_schema') != 'sg3.gallery.v1' or not gallery.get('identities'):
            raise ValueError('Unsupported or empty gallery')
        if fingerprint is not None and gallery['model_fingerprint'] != fingerprint:
            raise ValueError('Model differs from enrollment; re-enroll with this model')
        if alignment is not None and gallery['alignment'] != alignment:
            raise ValueError('Alignment differs from enrollment; re-enroll')
        self.gallery, self.metric, self.threshold = gallery, metric, threshold
        self.identities = [(r['student_id'], unit(r['embedding'])) for r in gallery['identities']]
        if any(len(v) != gallery['dimension'] for _, v in self.identities):
            raise ValueError('Invalid gallery dimension')

    def match(self, embedding):
        query = unit(embedding)
        if len(query) != self.gallery['dimension']:
            raise ValueError('Embedding dimension mismatch')
        ranked = []
        for identity, vector in self.identities:
            cosine = max(-1.0, min(1.0, sum(a*b for a,b in zip(query, vector))))
            score = cosine if self.metric == 'cosine' else math.sqrt(max(0., 2.-2.*cosine))
            ranked.append((identity, score))
        identity, score = sorted(ranked, key=lambda pair: (-pair[1] if self.metric == 'cosine' else pair[1], pair[0]))[0]
        accepted = score >= self.threshold if self.metric == 'cosine' else score <= self.threshold
        return {'status': 'KNOWN' if accepted else 'UNKNOWN', 'student_id': identity if accepted else None,
                'score': score, 'metric': self.metric, 'threshold': self.threshold,
                'reason': 'accepted' if accepted else 'below_operating_point',
                'inference_version': INFERENCE_VERSION}
