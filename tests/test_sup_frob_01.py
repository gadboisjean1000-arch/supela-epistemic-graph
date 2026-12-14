"""Adversarial scope-limited checks for SUP-FROB-01."""
import unittest
from engine.sup_frob_01 import horizontal,theta,obstruction,admission,reset,Ledger,step

class TestFrob(unittest.TestCase):
    def test_horizontal_lifts_off_origin(self):
        p=(2.,-1.,.5)
        for a,b in [(1.,0.),(0.,1.),(.5,1.5),(-1.,2.)]:
            self.assertAlmostEqual(theta(p,horizontal(p[0],p[1],a,b)),0.)
    def test_collinear(self):
        self.assertEqual(obstruction((1,0),(2,0)),0)
    def test_nonflat(self):
        self.assertEqual(obstruction((1,0),(0,1)),1)
        self.assertEqual(obstruction((.5,1.5),(-1,2)),2.5)
    def test_t1_t2_t3(self):
        ledger=Ledger(); p=(2.,-1.,.5)
        final,ok,o=step(p,(.5,1.5),(-1,2),ledger)
        self.assertFalse(ok); self.assertEqual(o,2.5); self.assertEqual(final,p)
        self.assertEqual(ledger.entries[-1]['q'],'REFUTE_CONTRAT')
        self.assertTrue(ledger.verify())
    def test_detect_bad_gate(self):
        ledger=Ledger(); p=(0.,0.,0.)
        final,ok,o=step(p,(1,0),(0,1),ledger,gate=lambda _: True)
        self.assertTrue(ok); self.assertNotEqual(final,p)
        self.assertNotEqual(ok,admission(o))
    def test_detect_bad_reset(self):
        ledger=Ledger(); p=(0.,0.,0.)
        final,ok,_=step(p,(1,0),(0,1),ledger,restore=lambda initial,candidate,allowed:candidate)
        self.assertFalse(ok); self.assertNotEqual(final,p)
    def test_tamper_and_deletion(self):
        ledger=Ledger(); p=(0.,0.,0.)
        step(p,(1,0),(0,1),ledger); step(p,(1,0),(2,0),ledger)
        self.assertTrue(ledger.verify())
        ledger.entries[0]['obstruction']=999
        self.assertFalse(ledger.verify())
    def test_prefix_deletion_limit(self):
        ledger=Ledger(); p=(0.,0.,0.)
        step(p,(1,0),(0,1),ledger)
        ledger.entries.clear()
        self.assertTrue(ledger.verify()) # empty chain needs an external checkpoint to detect deletion
    def test_numerical_not_exact(self):
        self.assertTrue(admission(1e-13))
        self.assertNotEqual(1e-13,0)
    def test_orthogonality_is_metric_dependent(self):
        u=(1,0); v=(0,1)
        euclidean=u[0]*v[0]+u[1]*v[1]
        alternate=u[0]*v[0]+u[0]*v[1]+u[1]*v[0]+2*u[1]*v[1]
        self.assertEqual(euclidean,0)
        self.assertNotEqual(alternate,0)

if __name__ == '__main__': unittest.main()
