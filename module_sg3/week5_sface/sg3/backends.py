"""Models consume the same SG2 aligned uint8 BGR 112x112 crop."""
from pathlib import Path
from .core import digest, unit


def validate_crop(image):
    import numpy as np
    if image is None or image.shape != (112, 112, 3) or image.dtype != np.uint8:
        raise ValueError('SG2 crop must be uint8 BGR, shape 112x112x3; do not silently resize')


class Embedder:
    def __init__(self, config):
        self.config = config
        path = Path(config['model_path'])
        if not path.is_file():
            raise FileNotFoundError(f'Missing {path}; see scripts/download_models.py and README')
        self.fingerprint = config['backend'] + ':' + digest(path)
        self.alignment = config['alignment']
        if config['backend'] == 'sface':
            import cv2
            self.model = cv2.FaceRecognizerSF.create(str(path), '')
        elif config['backend'] in ('buffalo_s', 'buffalo_l'):
            import onnxruntime as ort
            providers = config.get('providers', ['CPUExecutionProvider'])
            missing = set(providers) - set(ort.get_available_providers())
            if missing:
                raise RuntimeError(f'Unavailable ONNX providers: {missing}')
            self.model = ort.InferenceSession(str(path), providers=providers)
            self.input = self.model.get_inputs()[0]
            if self.input.shape[1:] != [3,112,112]:
                raise ValueError('Expected an ArcFace recognition model with NCHW 112 input')
        else:
            raise ValueError('Unknown backend')

    def embed(self, image):
        validate_crop(image)
        if self.config['backend'] == 'sface':
            feature = self.model.feature(image).reshape(-1)
        else:
            import numpy as np
            # ArcFace (w600k_mbf / w600k_r50): BGR -> RGB, float32, [-1,1], NCHW.
            tensor = ((image[:,:,::-1].astype(np.float32)-127.5)/127.5).transpose(2,0,1)[None]
            feature = self.model.run(None, {self.input.name: np.ascontiguousarray(tensor)})[0].reshape(-1)
        return unit(feature)


class DetectorAligner:
    """Standalone demo adapter only; integrated SG3 receives aligned SG2 crops."""
    def __init__(self, config):
        import cv2
        self.detector = cv2.FaceDetectorYN.create(config['detector_path'], '', (320,320),
                                               config.get('detector_threshold', .9), .3, 5000)
        # SFace alignCrop uses the common ArcFace five-point 112x112 template.
        self.aligner = cv2.FaceRecognizerSF.create(config['alignment_model_path'], '')

    def faces(self, frame):
        self.detector.setInputSize((frame.shape[1], frame.shape[0]))
        _, faces = self.detector.detect(frame)
        if faces is None:
            return []
        return [(self.aligner.alignCrop(frame, face), [float(x) for x in face[:4]], float(face[-1])) for face in faces]
