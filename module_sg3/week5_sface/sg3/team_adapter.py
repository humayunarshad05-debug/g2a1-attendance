"""Opt-in adapter to G2-A1 interfaces/INTERFACES.md; baseline stays unchanged."""
from pathlib import Path
import numpy as np
from .backends import Embedder
from .core import Matcher, read_json


class TeamFaceRecognizer:
    def __init__(self, config_path, gallery_path):
        config_path=Path(config_path).resolve()
        config=read_json(config_path)
        # Configs live in the module's configs folder; independent of caller cwd.
        root=config_path.parent.parent
        config['model_path']=str((root/config['model_path']).resolve())
        self.model=Embedder(config)
        self.matcher=Matcher(read_json(gallery_path),config['metric'],config['threshold'],
                             self.model.fingerprint,self.model.alignment)

    def process(self, face_id, aligned_face):
        if isinstance(face_id,bool) or not isinstance(face_id,(int,np.integer)):
            raise ValueError('Team V1 face_id must be an integer')
        # Rejected SG2 faces must be filtered by the caller, per team V1.
        prediction=self.matcher.match(self.model.embed(aligned_face))
        score=prediction['score']
        cosine=score if prediction['metric']=='cosine' else 1.-score*score/2.
        return {'face_id':int(face_id),'student_id':prediction['student_id'] or 'UNKNOWN',
                'confidence':float(np.clip(cosine,0.,1.))}
