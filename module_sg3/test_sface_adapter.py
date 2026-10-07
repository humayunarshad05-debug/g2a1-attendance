"""Run from repository root: python module_sg3/test_sface_adapter.py."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from interfaces.validate import validate_sg3
from module_sg3.week5_sface.sg3.team_adapter import TeamFaceRecognizer


class AdapterTests(unittest.TestCase):
    def test_v1_outputs(self):
        class Model:
            def embed(self,image): return [1,0]
        class Match:
            def __init__(self,result): self.result=result
            def match(self,vector): return self.result
        for metric,score,identity in [('cosine',.8,'S001'),('cosine',-.2,None),('l2',.5,'S001'),('l2',1.8,None)]:
            adapter=TeamFaceRecognizer.__new__(TeamFaceRecognizer)
            adapter.model=Model()
            adapter.matcher=Match({'metric':metric,'score':score,'student_id':identity})
            out=adapter.process(3,None)
            self.assertTrue(validate_sg3(out))
            self.assertEqual(out['student_id'],identity or 'UNKNOWN')
            self.assertEqual(out['face_id'],3)
            expected=score if metric=='cosine' else 1-score**2/2
            self.assertAlmostEqual(out['confidence'],max(0,min(1,expected)))
            with self.assertRaises(ValueError): adapter.process('3',None)


if __name__=='__main__': unittest.main()
