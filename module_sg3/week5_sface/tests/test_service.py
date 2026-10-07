import unittest
from sg3.core import build_gallery
from sg3.service import RecognitionService


class FakeEmbedder:
    fingerprint='fake'
    alignment='arcface5_112_v1'
    def embed(self, image):
        return [1.,0.]


class ServiceTests(unittest.TestCase):
    def setUp(self):
        gallery=build_gallery([('S001',[1,0])],'fake','arcface5_112_v1')
        self.service=RecognitionService(FakeEmbedder(),gallery,{'metric':'cosine','threshold':.5})
        self.packet={'schema_version':'sg2.sg3.v1','frame_id':'1','face_id':'1:0','timestamp_ms':0,
                     'bbox_xywh':[0,0,112,112],'quality_accepted':False,'alignment':'arcface5_112_v1'}

    def test_quality_rejected_without_model(self):
        result=self.service.infer(self.packet)
        self.assertEqual(result['status'],'REJECTED')
        self.assertIsNone(result['student_id'])
        self.assertIsNone(result['score'])
        self.assertEqual(result['face_id'],'1:0')

    def test_invalid_packet(self):
        for update in ({'schema_version':'bad'},{'bbox_xywh':[0,0,-1,4]},
                       {'timestamp_ms':float('nan')},{'quality_accepted':'true'},{'face_id':''}):
            with self.assertRaises(ValueError): self.service.infer(dict(self.packet,**update))

    def test_wrong_alignment(self):
        with self.assertRaises(ValueError):
            self.service.infer(dict(self.packet,quality_accepted=True,alignment='wrong'))

    def test_accepted_crop(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('NumPy unavailable; run full tests with requirements installed')
        result=self.service.infer(dict(self.packet,quality_accepted=True),np.zeros((112,112,3),dtype=np.uint8))
        self.assertEqual(result['student_id'],'S001')
        with self.assertRaises(ValueError):
            self.service.infer(dict(self.packet,quality_accepted=True),np.zeros((80,80,3),dtype=np.uint8))


if __name__=='__main__': unittest.main()
