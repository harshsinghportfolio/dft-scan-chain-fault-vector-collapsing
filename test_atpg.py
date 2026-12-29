import json, unittest
from pathlib import Path
from atpg import Circuit
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self): self.c=Circuit(json.loads((ROOT/'circuit.json').read_text()))
    def test_scan_direction(self):
        c=self.c
        for v in c.vectors:
            state=(0,)*c.n
            for b in v[:c.n][::-1]: state=c.shift(state,b)
            self.assertEqual(state,v[:c.n])
    def test_model_independent_expression(self):
        c=self.c
        for v in c.vectors:
            q=v[:c.n];a,b=v[-2:]
            if c.n==4:
                x=(q[0]^a)|(q[1]&b); y=x^(q[2]&q[3])
                z=(q[3]|((1-q[1])&a))&(q[2]^b)
                expected=(x,y,z,y|z)
            else:
                x=(q[0]^q[1])|(q[2]&a); y=x^((1-q[3])&b)
                z=(q[2]^q[4])|(q[0]&(q[4]|q[5]))
                w=((q[1]&q[5])^b)|((1-q[3])&b)
                expected=(x,y,z,w,(z&w)^a,(q[4]|q[5])^y)
            self.assertEqual(c.eval(v),expected)
    def test_fault_equivalence_and_detection(self):
        c=self.c; good,groups,det,d,collapsed,vg,sel=c.solve()
        for sig,fs in groups.items():
            for f in fs:
                self.assertEqual(sig,tuple(c.eval(v,f) for v in c.vectors))
        self.assertEqual({f for f in c.faults if any(i in det[f] for i in sel)},d)
        self.assertEqual(c.campaign(c.sequence(sel)),d)
    def test_shortest_shift(self):
        c=self.c
        from itertools import product
        for start in product((0,1),repeat=c.n):
            for target in product((0,1),repeat=c.n):
                result=c.min_shift(start,target); q=start
                for b in result: q=c.shift(q,b)
                self.assertEqual(q,target)
                for k in range(len(result)): self.assertNotEqual(start[:c.n-k],target[k:])
    def test_report(self):
        r=json.loads((ROOT/'reports/coverage.json').read_text())
        self.assertEqual(r['detectable_raw_faults'],r['selected_sequence_detected_raw_faults'])
        self.assertLessEqual(r['compact_shift_cycles_including_unload'],r['baseline_shift_cycles_including_unload'])
if __name__=='__main__': unittest.main()
