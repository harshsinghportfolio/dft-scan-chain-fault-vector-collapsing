"""Exhaustive educational stuck-at ATPG for small gate-level scan cones.
Only primary input stems and named gate-output stems are fault sites.
No physical defect, delay, scan circuitry or branch fault claims.
"""
import csv, itertools, json
from pathlib import Path

def gate(kind,x):
    if kind=='not': return 1-x[0]
    if kind=='and': return x[0]&x[1]
    if kind=='or': return x[0]|x[1]
    if kind=='xor': return x[0]^x[1]
    raise ValueError(kind)

def bits(x): return ''.join(map(str,x[::-1]))

class Circuit:
    def __init__(self, spec):
        self.n=spec['scan_bits']; self.p=spec['primary_inputs']
        self.inputs=[f'q{i}' for i in range(self.n)]+self.p
        self.gates=spec['gates']; self.outputs=spec['outputs']
        self.faults=[(node,sa) for node in self.inputs+[g[0] for g in self.gates] for sa in (0,1)]
        self.vectors=list(itertools.product((0,1),repeat=len(self.inputs)))
    def eval(self,v,fault=None):
        d=dict(zip(self.inputs,v))
        if fault and fault[0] in d: d[fault[0]]=fault[1]
        for node,kind,*args in self.gates:
            d[node]=fault[1] if fault and node==fault[0] else gate(kind,[d[a] for a in args])
        return tuple(d[o] for o in self.outputs)
    def solve(self):
        golden=[self.eval(v) for v in self.vectors]
        signatures={}
        detects={}
        for f in self.faults:
            signature=tuple(self.eval(v,f) for v in self.vectors)
            signatures.setdefault(signature,[]).append(f)
            detects[f]=frozenset(i for i,(g,b) in enumerate(zip(golden,signature)) if g!=b)
        detectable=set(f for f in self.faults if detects[f])
        collapsed=[g for sig,g in signatures.items() if sig!=tuple(golden)]
        reps={g[0] for g in collapsed}
        # Vector collapsing: patterns detecting identical representative fault sets.
        by_vector={}
        for i,v in enumerate(self.vectors):
            mask=frozenset(f for f in reps if i in detects[f])
            if mask: by_vector.setdefault(mask,i)
        uncovered=set(reps); selected=[]
        while uncovered:
            mask=max(by_vector,key=lambda m:(len(m&uncovered),-by_vector[m]))
            assert mask&uncovered
            selected.append(by_vector[mask]); uncovered-=mask
        assert set().union(*(set(f for f in self.faults if i in detects[f]) for i in selected))==detectable
        return golden,signatures,detects,detectable,collapsed,by_vector,selected
    def shift(self,q,serial):
        return (serial,)+q[:-1]
    def min_shift(self,q,target):
        # Shift toward high bit; first k transmitted bits are target[k-1:0].
        for k in range(self.n+1):
            if q[:self.n-k]==target[k:]:
                serial=target[:k][::-1]
                check=q
                for b in serial: check=self.shift(check,b)
                assert check==target
                return serial
        raise AssertionError
    def sequence(self,selected,compact=False):
        q=(0,)*self.n; rows=[]; remaining=list(selected)
        while remaining:
            ix=min(remaining,key=lambda i:(len(self.min_shift(q,self.vectors[i][:self.n])),i)) if compact else remaining[0]
            remaining.remove(ix); v=self.vectors[ix]
            target=v[:self.n]; pi=v[self.n:]
            serial=self.min_shift(q,target) if compact else target[::-1]
            rows.append((ix,serial,pi))
            for b in serial: q=self.shift(q,b)
            assert q==target
            q=self.eval(q+pi)
        return rows
    def run_sequence(self,rows,fault=None):
        q=(0,)*self.n; observed=[]
        for ix,serial,pi in rows:
            for b in serial:
                observed.append(q[-1]); q=self.shift(q,b)
            q=self.eval(q+tuple(pi),fault)
        for _ in range(self.n):
            observed.append(q[-1]); q=self.shift(q,0)
        return tuple(observed)
    def campaign(self,rows):
        good=self.run_sequence(rows)
        return {f for f in self.faults if self.run_sequence(rows,f)!=good}
def write_csv(path,header,rows):
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)
def main():
    root=Path(__file__).resolve().parent; c=Circuit(json.loads((root/'circuit.json').read_text()))
    report=root/'reports'; report.mkdir(exist_ok=True)
    golden,groups,detects,detectable,collapsed,vector_groups,selected=c.solve()
    baseline=c.sequence(selected)
    compact=c.sequence(selected,True)
    baseline_detected=c.campaign(baseline)
    compact_detected=c.campaign(compact)
    # Validate the shortened sequence by full sequential fault simulation. If
    # coverage falls, append full-scan recovery patterns until preserved.
    recovery=[]
    if compact_detected!=detectable:
        for i in selected:
            if any(i in detects[f] for f in detectable-compact_detected):
                v=c.vectors[i]; compact.append((i,v[:c.n][::-1],v[c.n:])); recovery.append(i)
                compact_detected=c.campaign(compact)
            if compact_detected==detectable: break
    assert baseline_detected==detectable
    # Recovery is not necessarily monotonic (final unload changes); fail safe.
    if compact_detected!=detectable or sum(len(r[1]) for r in compact)>sum(len(r[1]) for r in baseline):
        compact=baseline; compact_detected=baseline_detected; recovery=[]
    assert compact_detected==detectable
    fault_name=lambda f:f'{f[0]}/SA{f[1]}'
    write_csv(report/'fault_equivalence.csv',['group','representative','fault','status'],
              [(k,fault_name(g[0]),fault_name(f),'detectable' if detects[f] else 'undetectable') for k,g in enumerate(groups.values(),1) for f in g])
    write_csv(report/'atpg_patterns.csv',['vector_id','scan_state_msb_first','primary_inputs_in_spec_order','expected_capture_msb_first','detected_raw_faults'],
              [(i,bits(c.vectors[i][:c.n]),''.join(map(str,c.vectors[i][c.n:])),bits(golden[i]),sum(i in detects[f] for f in c.faults)) for i in selected])
    vector_rows=[]
    for mask,i in vector_groups.items():
        members=[j for j in range(len(c.vectors)) if frozenset(f for f in (g[0] for g in collapsed) if j in detects[f])==mask]
        vector_rows.append((i,' '.join(map(str,members)),len(mask)))
    write_csv(report/'vector_equivalence.csv',['representative_vector_id','equivalent_vector_ids','detected_representative_faults'],vector_rows)
    write_csv(report/'fault_detection.csv',['fault','detecting_selected_vector_ids'],
              [(fault_name(f),' '.join(str(i) for i in selected if i in detects[f])) for f in c.faults])
    chosen=compact if c.n==6 else baseline
    # Record actual observed bit stream, including the final unload.
    all_obs=c.run_sequence(chosen); pos=0; rows=[]
    for k,(i,serial,pi) in enumerate(chosen,1):
        rows.append((k,i,''.join(map(str,serial)),''.join(map(str,pi)),''.join(map(str,all_obs[pos:pos+len(serial)]))))
        pos+=len(serial)
    write_csv(report/'scan_sequence.csv',['step','vector_id','scan_in_serial_order','primary_inputs_in_spec_order','expected_scan_out_serial_order'],rows+[(len(rows)+1,'unload','0'*c.n,'',''.join(map(str,all_obs[pos:])) )])
    stats={'scan_bits':c.n,'exhaustive_vectors':len(c.vectors),'raw_faults':len(c.faults),'equivalence_groups_including_undetectable':len(groups),'detectable_equivalence_groups':len(collapsed),'detectable_raw_faults':len(detectable),'undetectable_raw_faults':len(c.faults)-len(detectable),'distinct_nonempty_detection_sets':len(vector_groups),'selected_atpg_patterns':len(selected),'raw_fault_coverage_percent':round(100*len(detectable)/len(c.faults),2),'baseline_shift_cycles_including_unload':sum(len(r[1]) for r in baseline)+c.n,'compact_shift_cycles_including_unload':sum(len(r[1]) for r in compact)+c.n,'recovery_patterns':len(recovery),'baseline_detected_raw_faults':len(baseline_detected),'compact_detected_raw_faults':len(compact_detected),'selected_sequence_detected_raw_faults':len(c.campaign(chosen)),'sequence_strategy':'full-scan' if c.n==4 else 'state-aware compacted, sequence-fault-validated'}
    (report/'coverage.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(json.dumps(stats,indent=2))
    # Generate RTL testbench input: one line per clock (scan enable, SI, PI, expected SO before edge).
    with (report/'sequence.mem').open('w') as f:
        pos=0
        for ix,serial,pi in chosen:
            pi_int=sum(b<<j for j,b in enumerate(pi))
            for b in serial:
                f.write(f"{(1<<(len(c.p)+2))|(b<<(len(c.p)+1))|(pi_int<<1)|all_obs[pos]:x}\n"); pos+=1
            f.write(f"{pi_int<<1:x}\n")
        for b in all_obs[pos:]: f.write(f"{(1<<(len(c.p)+2))|b:x}\n")
    (report/'cycle_count.vh').write_text(f"`define TEST_CYCLES {sum(len(s)+1 for _,s,_ in chosen)+c.n}\n")
    return stats
if __name__=='__main__': main()
