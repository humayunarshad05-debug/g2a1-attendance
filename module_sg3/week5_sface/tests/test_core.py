import math
import unittest
from sg3.core import build_gallery, Matcher, unit
from sg3.evaluation import metrics


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        self.gallery=build_gallery([('A',[1,0]),('B',[0,1])],'model','align')

    def test_known_unknown_and_boundary(self):
        matcher=Matcher(self.gallery,'cosine',1)
        self.assertEqual(matcher.match([1,0])['student_id'],'A')
        self.assertEqual(matcher.match([-1,-1])['status'],'UNKNOWN')

    def test_l2_equivalence(self):
        a=Matcher(self.gallery,'cosine',.6)
        b=Matcher(self.gallery,'l2',math.sqrt(.8))
        for v in ([1,0],[0,1],[-1,-1],[.2,.9],[.3,-.95]):
            self.assertEqual(a.match(v)['student_id'],b.match(v)['student_id'])

    def test_bad_vectors(self):
        for v in ([],[0,0],[float('nan'),1],[float('inf'),1]):
            with self.assertRaises(ValueError): unit(v)
        with self.assertRaises(ValueError): Matcher(self.gallery,'cosine',.3).match([1,0,0])

    def test_model_alignment_mismatch(self):
        with self.assertRaises(ValueError): Matcher(self.gallery,'cosine',.3,'other')
        with self.assertRaises(ValueError): Matcher(self.gallery,'cosine',.3,'model','other')

    def test_enrollment_failures(self):
        for samples in ([],[('UNKNOWN',[1,0])],[('A',[1,0]),('A',[1,0,0])]):
            with self.assertRaises(ValueError): build_gallery(samples,'x','x')

    def test_metric_denominators(self):
        rows=[dict(truth='A',student_id=None,status='UNKNOWN',latency_ms=1),
              dict(truth='A',student_id='B',status='KNOWN',latency_ms=1),
              dict(truth='UNKNOWN',student_id='A',status='KNOWN',latency_ms=1),
              dict(truth='UNKNOWN',student_id=None,status='UNKNOWN',latency_ms=1)]
        m=metrics(rows)
        self.assertEqual(m['accuracy'],.25)
        self.assertEqual(m['far'],.5)
        self.assertEqual(m['frr'],.5)
        self.assertEqual(m['wrong_identity_count'],1)
        self.assertEqual(m['unknown_rejection_rate'],.5)
        self.assertIsNone(metrics(rows[:1])['far'])


if __name__=='__main__': unittest.main()
