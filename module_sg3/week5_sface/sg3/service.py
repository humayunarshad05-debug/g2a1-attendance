import time
from .core import Matcher
from .backends import validate_crop
from . import INFERENCE_VERSION


class RecognitionService:
    def __init__(self, embedder, gallery, config):
        self.embedder = embedder
        self.matcher = Matcher(gallery, config['metric'], config['threshold'], embedder.fingerprint, embedder.alignment)

    def infer(self, packet, crop=None, include_embedding=False):
        start = time.perf_counter()
        if packet.get('schema_version') != 'sg2.sg3.v1':
            raise ValueError('Unsupported SG2 schema')
        for key in ('frame_id', 'face_id', 'timestamp_ms', 'bbox_xywh', 'quality_accepted', 'alignment'):
            if key not in packet:
                raise ValueError(f'Missing SG2 field: {key}')
        if any(not isinstance(packet[k],str) or not packet[k] for k in ('frame_id','face_id')):
            raise ValueError('frame_id and face_id must be nonempty strings')
        import math
        box = packet['bbox_xywh']
        if len(box) != 4 or not all(isinstance(x, (int,float)) and math.isfinite(x) for x in box) or min(box[2:]) <= 0:
            raise ValueError('Invalid bbox_xywh')
        if not isinstance(packet['quality_accepted'], bool):
            raise ValueError('quality_accepted must be boolean')
        if not isinstance(packet['timestamp_ms'], (int,float)) or not math.isfinite(packet['timestamp_ms']) or packet['timestamp_ms'] < 0:
            raise ValueError('Invalid timestamp_ms')
        output = {k: packet[k] for k in ('frame_id','face_id','timestamp_ms','bbox_xywh')}
        output.update(schema_version='sg3.sg4.v1', model_fingerprint=self.embedder.fingerprint,
                      inference_version=INFERENCE_VERSION)
        if not packet['quality_accepted']:
            output.update(status='REJECTED', student_id=None, score=None, reason='sg2_quality_rejected',
                          metric=self.matcher.metric, threshold=self.matcher.threshold)
        else:
            if packet['alignment'] != self.embedder.alignment:
                raise ValueError('Wrong alignment contract')
            validate_crop(crop)
            vector = self.embedder.embed(crop)
            output.update(self.matcher.match(vector))
            if include_embedding:
                output['embedding'] = vector
        output['latency_ms'] = (time.perf_counter()-start)*1000
        return output
