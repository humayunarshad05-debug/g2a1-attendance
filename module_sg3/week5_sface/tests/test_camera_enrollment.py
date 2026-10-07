import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from sg3.core import read_json


class CameraEnrollmentTests(unittest.TestCase):
    def test_add_and_replace_without_raw_frames(self):
        try:
            import numpy as np
            import cv2
        except ImportError:
            self.skipTest('Camera enrollment tests require installed OpenCV and NumPy')
        scripts=Path(__file__).resolve().parents[1]/'scripts'
        sys.path.insert(0,str(scripts))
        spec=importlib.util.spec_from_file_location('enroll_camera_under_test',scripts/'enroll_camera.py')
        script=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        frame=np.zeros((112,112,3),dtype=np.uint8)
        class Model:
            fingerprint='fake-model'
            alignment='arcface5_112_v1'
            def __init__(self,*args): pass
            def embed(self,*args): return [1,0]
        class Detector:
            def __init__(self,*args): pass
            def faces(self,*args): return [(frame,[0,0,112,112],1)]
        class Camera:
            def __init__(self,*args): pass
            def isOpened(self): return True
            def read(self): return True,frame.copy()
            def release(self): pass
        with tempfile.TemporaryDirectory(prefix='sg3-test-',dir=Path.cwd()) as temporary:
            gallery=Path(temporary)/'gallery.json'
            config=str(scripts.parent/'configs/sface_cosine.json')
            for identity in ['S001','S002','S001']:
                with patch.object(sys,'argv',['enroll_camera.py','--student-id',identity,'--gallery',str(gallery),'--config',config,'--samples','3']), \
                     patch('sg3.backends.Embedder',Model), patch('sg3.backends.DetectorAligner',Detector), \
                     patch.object(cv2,'VideoCapture',Camera), patch.object(cv2,'imshow'), \
                     patch.object(cv2,'destroyAllWindows'), patch.object(cv2,'waitKey',return_value=ord('s')), \
                     patch.object(script.time,'monotonic',side_effect=range(100)):
                    script.main()
            result=read_json(gallery)
            self.assertEqual([r['student_id'] for r in result['identities']],['S001','S002'])
            self.assertTrue(all(r['sample_count']==3 for r in result['identities']))
            self.assertEqual([p.name for p in Path(temporary).iterdir()],['gallery.json'])
            old=gallery.read_bytes()
            with patch.object(sys,'argv',['enroll_camera.py','--student-id','S003','--gallery',str(gallery),'--config',config]), \
                 patch('sg3.backends.Embedder',Model), patch('sg3.backends.DetectorAligner',Detector), \
                 patch.object(cv2,'VideoCapture',Camera), patch.object(cv2,'imshow'), \
                 patch.object(cv2,'destroyAllWindows'), patch.object(cv2,'waitKey',return_value=ord('q')):
                script.main()
            self.assertEqual(gallery.read_bytes(),old)


if __name__=='__main__': unittest.main()
