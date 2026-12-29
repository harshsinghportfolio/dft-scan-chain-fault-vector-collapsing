"""Validate an Icarus Verilog VCD against the existing ATPG pattern memory."""
import html
import json
import re
import shutil
from pathlib import Path
from atpg import Circuit, bits

ROOT = Path(__file__).resolve().parent
VCD = ROOT / "reports" / "scan.vcd"
NAMES = ["clk", "rst_n", "scan_en", "scan_in", "scan_out", "pi", "state"]

def parse_vcd(path):
    source = path.read_text()
    header, data = source.split("$enddefinitions", 1)
    scale = re.search(r"\$timescale\s+(\d+)\s*(fs|ps|ns|us|ms|s)\s+\$end", header)
    assert scale, "Missing VCD timescale"
    tick_ns = int(scale[1]) * {"fs":1e-6,"ps":1e-3,"ns":1,"us":1e3,"ms":1e6,"s":1e9}[scale[2]]
    scopes, ids, widths = [], {}, {}
    for line in header.splitlines():
        parts = line.split()
        if not parts: continue
        if parts[0] == "$scope": scopes.append(parts[2])
        elif parts[0] == "$upscope": scopes.pop()
        elif parts[0] == "$var" and scopes == ["tb_scan"] and parts[4] in NAMES:
            ids[parts[3]] = parts[4]
            widths[parts[4]] = int(parts[2])
    assert set(ids.values()) == set(NAMES), f"Top-level traces found: {ids}"
    time, vals, samples = 0, {n:"x"*widths[n] for n in NAMES}, []
    def flush():
        if samples and samples[-1][0] == time: samples[-1] = (time, dict(vals))
        elif not samples or samples[-1][1] != vals: samples.append((time, dict(vals)))
    for line in data.splitlines():
        line = line.strip()
        if not line or line.startswith("$"): continue
        if line[0] == "#":
            flush()
            time = int(line[1:])
        elif line[0] in "bB":
            v, ident = line[1:].split()
            if ident in ids:
                n=ids[ident]; vals[n]=v.lower().rjust(widths[n], v[0] if v[0] in "xz" else "0")
        elif line[0] in "01xzXZ":
            if line[1:] in ids: vals[ids[line[1:]]] = line[0].lower()
    flush()
    if samples[-1][0] < time: samples.append((time, dict(vals)))
    return samples, tick_ns, widths

def check(samples):
    c = Circuit(json.loads((ROOT/"circuit.json").read_text()))
    words = [int(x,16) for x in (ROOT/"reports"/"sequence.mem").read_text().split()]
    edges=[]
    for (t0, prev), (t, now) in zip(samples,samples[1:]):
        if prev["clk"]=="0" and now["clk"]=="1" and now["rst_n"]=="1":
            edges.append((t,prev,now))
    assert len(edges) == len(words), (len(edges),len(words))
    q = (0,)*c.n; captures=[]; shifts=0
    for i, (word,(t,prev,now)) in enumerate(zip(words,edges),1):
        en, si, pi, so = (word>>4)&1,(word>>3)&1,(word>>1)&3,word&1
        assert int(now["scan_en"],2)==en and int(now["scan_in"],2)==si and int(now["pi"],2)==pi, f"Stimulus mismatch at cycle {i}"
        assert int(prev["state"],2)==int(bits(q),2), f"Pre-edge state mismatch at cycle {i}"
        if en:
            assert int(prev["scan_out"],2)==so==q[-1], f"Serial output mismatch at cycle {i}"
            q=c.shift(q,si); shifts+=1
        else:
            q=c.eval(q+tuple((pi>>j)&1 for j in range(len(c.p))))
            captures.append(t)
        assert int(now["state"],2)==int(bits(q),2), f"Post-edge state mismatch at cycle {i}"
        assert int(now["scan_out"],2)==q[-1], f"Post-edge scan output mismatch at cycle {i}"
    return c.n, len(edges), shifts, captures

def draw(samples, tick_ns, widths, n, cycles, shifts, captures, coverage):
    W=1580; H=595; x0=175; x1=W-32; end=samples[-1][0]; y0=173; row=48
    def xp(t): return x0+(x1-x0)*t/end
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Verified Verilog scan waveform">']
    def rect(x,y,w,h,col,rx=0,opacity=1):
        lines.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{col}" rx="{rx}" opacity="{opacity}"/>')
    def line(xa,ya,xb,yb,col,width=1,dash=""):
        lines.append(f'<line x1="{xa:.2f}" y1="{ya:.2f}" x2="{xb:.2f}" y2="{yb:.2f}" stroke="{col}" stroke-width="{width}" {("stroke-dasharray="+chr(34)+dash+chr(34)) if dash else ""}/>')
    def text(x,y,s,size=14,col="#d7e4f7",anchor="start",weight="400"):
        lines.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="monospace" font-size="{size}" fill="{col}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(s))}</text>')
    rect(0,0,W,H,"#0a1528",14)
    text(32,42,f"DFT SCAN CHAIN  |  {n}-BIT RTL SIMULATION",25,"#f1f8ff",weight="700")
    text(32,71,"Icarus Verilog · fault-free scan sequence · VCD trace",15,"#99b2d3")
    text(32,110,f"PASS: {cycles}/{cycles} clocks     SHIFT: {shifts}     CAPTURE: {len(captures)}",20,"#6ee7b7",weight="700")
    text(W-32,110,f"Reference modeled fault coverage: {coverage['raw_fault_coverage_percent']:.2f}%",17,"#b3d7ff","end","700")
    rect(24,126,W-48,35,"#14253d",6)
    text(38,149,"Time (ns)  ·  Amber markers = capture edges  ·  Binary bus labels",13,"#b8c9df")
    for k in range(0,int(end*tick_ns)+1,8):
        x=xp(k/tick_ns); line(x,y0-3,x,y0+7*row+10,"#293f5c",1); text(x,y0-9,str(k),11,"#8ca9cb","middle")
    for j,t in enumerate(captures,1):
        x=xp(t); rect(x-4,y0,8,7*row,"#fbbf24",opacity=.15); line(x,y0,x,y0+7*row,"#fbbf24",1,"4 3")
        text(x,y0+7*row+20,f"C{j}",12,"#fbbf24","middle","700")
    for i,name in enumerate(NAMES):
        y=y0+i*row
        text(24,y+25,name+ (f"[{widths[name]-1}:0]" if widths[name]>1 else ""),16,"#e0ecff",weight="700")
        line(x0,y+44,x1,y+44,"#203751")
        changes=[]
        for t,v in samples:
            if not changes or changes[-1][1] != v[name]: changes.append((t,v[name]))
        changes.append((end,changes[-1][1]))
        col="#6ee7b7" if name in ("clk","rst_n") else "#a5cfef" if name=="state" else "#67e8f9"
        for j,((ta,va),(tb,vb)) in enumerate(zip(changes,changes[1:])):
            xa,xb=xp(ta),xp(tb)
            if widths[name]==1:
                yy=y+10 if va=="1" else y+35 if va=="0" else y+23
                line(xa,yy,xb,yy,col if va in "01" else "#fbbf24",2)
                if j<len(changes)-2:
                    yn=y+10 if vb=="1" else y+35 if vb=="0" else y+23
                    line(xb,yy,xb,yn,col,2)
            else:
                inset=min(4,(xb-xa)/2)
                pts=f"{xa},{y+22} {xa+inset},{y+11} {xb-inset},{y+11} {xb},{y+22} {xb-inset},{y+34} {xa+inset},{y+34}"
                lines.append(f'<polygon points="{pts}" fill="#102b42" stroke="{col}" stroke-width="1.3"/>')
                if xb-xa>max(25,len(va)*7+5): text((xa+xb)/2,y+27,va,11,col,"middle")
    text(32,H-16,"RTL waveforms verify fault-free shift/capture. Fault percentages are independent Python stuck-at-model results, not Cadence Modus silicon coverage.",12,"#a7b9cf")
    lines.append("</svg>")
    (ROOT/"waveform.svg").write_text("\n".join(lines))

def main():
    samples, tick_ns, widths = parse_vcd(VCD)
    n, cycles, shifts, captures = check(samples)
    coverage=json.loads((ROOT/"reports"/"coverage.json").read_text())
    simlog=(ROOT/"simulation.log").read_text()
    assert f"PASS {cycles} scan/capture clocks" in simlog
    draw(samples,tick_ns,widths,n,cycles,shifts,captures,coverage)
    shutil.copyfile(VCD,ROOT/"waveform.vcd")
    summary={"simulator":"Icarus Verilog (iverilog/vvp)","rtl_waveform_validation":"PASS","scan_chain_bits":n,
             "checked_rising_edges":cycles,"verified_rising_edges":cycles,"shift_edges":shifts,
             "capture_edges":len(captures),"state_and_scan_output_mismatches":0,
             "reference_modeled_fault_coverage_percent":coverage["raw_fault_coverage_percent"],
             "reference_detected_raw_faults":coverage["selected_sequence_detected_raw_faults"],
             "reference_raw_faults":coverage["raw_faults"],"selected_atpg_patterns":coverage["selected_atpg_patterns"],
             "cadence_modus_execution":"not run (licensed tool required)"}
    (ROOT/"waveform_report.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
    r=ROOT/"README.md"
    md=r.read_text().split("\n<!-- waveform-verification -->")[0]
    md=md.replace("36 raw fault sites (SA0/SA1 cases)","36 modeled stuck-at fault cases at 18 signal stems")
    md=md.replace("Python tests have been executed successfully. Icarus Verilog was unavailable in the preparation environment; the HDL testbench and CI workflow are included for running after installation. Cadence Modus was not executed.","Python reference tests and actual Icarus Verilog RTL simulation passed on Ubuntu GitHub Actions. The captured VCD was checked against the pattern memory, including pre-edge and post-edge state and scan output. Cadence Modus licensed execution is pending.")
    md+=f"""
<!-- waveform-verification -->
## Verified RTL waveform and score

**Icarus Verilog simulation: PASS — {cycles}/{cycles} shift/capture clocks verified.**  Zero state or scan output mismatches.

![Verified scan-chain RTL waveform](waveform.svg)

| Metric | Result |
|---|---:|
| Scan chain length | {n} bits |
| Verified shift cycles | {shifts} |
| Verified capture cycles | {len(captures)} |
| RTL sequence pass rate | 100% ({cycles}/{cycles}) |
| Python reference modeled stuck-at coverage | {coverage["raw_fault_coverage_percent"]:.2f}% ({coverage["selected_sequence_detected_raw_faults"]}/{coverage["raw_faults"]}) |
| Selected ATPG patterns | {coverage["selected_atpg_patterns"]} |

- [VCD waveform — open in GTKWave](waveform.vcd)
- [Full-size waveform diagram](waveform.svg)
- [Machine-readable verification score](waveform_report.json)
- [Icarus Verilog simulation log](simulation.log)
- [Waveform validation and renderer](verify_and_render_waveform.py)

The RTL waveform verifies the supplied fault-free test sequence. Stuck-at fault coverage is a separate Python reference-model metric, not Cadence Modus coverage. No licensed Modus run is claimed.
"""
    r.write_text(md)

if __name__=="__main__": main()
