# Scan Chain, Fault & Vector Collapsing

A small reproducible DFT portfolio project for Harsh Singh. Verilog structural digital logic, Python 3 reference algorithms, Linux/Ubuntu, Make, and a documented Cadence Genus/Modus handoff (licensed run pending).

## Measured reference-model results

- 36 modeled stuck-at fault cases at 18 signal stems
- 29 fault equivalence groups (including undetectable)
- 4 selected patterns; 34/36 modeled faults detected (94.44%)

Two modeled faults on an intentionally unobservable gate output are undetectable. The 94.44% denominator includes them; detectable-fault coverage is 34/34. Synthesis can remove the unused gate.

## How it works

1. Serial scan loading and parallel capture with 4 scan flip-flops
2. Collapse equivalent stuck-at faults using complete faulty response signatures
3. Collapse vectors with identical detection sets, then select patterns using greedy fault dropping

The scan register uses q[0] as the serial input end and q[N-1] as scan out; scan_en=1 shifts and scan_en=0 captures the digital logic response. Input bits a,b map to pi[0],pi[1]. The reference model uses tuple order q0,...,qN-1,a,b; serial and state strings in CSV are MSB first unless explicitly named otherwise.

Fault collapsing compares **complete faulty output response signatures** over every possible capture input. Vector collapsing groups nonempty, identical sets of detected representative faults. A greedy set-cover step selects ATPG patterns until every detectable raw fault is covered. Sequence compaction is state-aware shortening of scan loads, not a claim of commercial ATPG or globally optimal compaction. See coverage.json for exact fault denominator and whether compact sequences or full scans are selected.

## Run (Ubuntu/Linux)

```bash
sudo apt-get update
sudo apt-get install -y python3 make iverilog
make test    # generate reports + Python unit tests
make sim     # run the supplied Verilog scan testbench
```

Python reference tests and actual Icarus Verilog RTL simulation passed on Ubuntu GitHub Actions. The captured VCD was checked against the pattern memory, including pre-edge and post-edge state and scan output. Cadence Modus licensed execution is pending.

## Files

- `scan_dut.v`: structural scan-chain RTL
- `circuit.json`: matching gate-level reference model
- `atpg.py`: fault modeling, collapsing, ATPG, sequence compaction and serial fault simulation
- `test_atpg.py`: independent truth-table checks, scan direction, fault-equivalence and sequence tests
- `coverage.json`: actual reference results
- `fault_equivalence.csv`, `vector_equivalence.csv`, `fault_detection.csv`, `atpg_patterns.csv`, `scan_sequence.csv`: auditable report tables
- `tb_scan.v`: generated sequence verification bench; simulation creates VCD
- `CADENCE_MODUS_HANDOFF.md`: setup guidance and Tcl preflight for licensed Cadence tool inputs

Scope: single stuck-at faults at modeled primary-input and gate-output stems. No transition, branch, scan mux, clock, flop-internal, physical defect or technology-mapped coverage claim. Full-chain flush observes the final captured response. This is an educational, exhaustive ATPG method intended for small digital circuits; it is not a commercial ATPG replacement.

The root contains a flat runnable version and generated report snapshots for browsing. The source.zip contains the original organized tree and CI workflow. `make test` regenerates reports/ locally.

<!-- waveform-verification -->
## Verified RTL waveform and score

**Icarus Verilog simulation: PASS — 24/24 shift/capture clocks verified.**  Zero state or scan output mismatches.

![Verified scan-chain RTL waveform](waveform.svg)

| Metric | Result |
|---|---:|
| Scan chain length | 4 bits |
| Verified shift cycles | 20 |
| Verified capture cycles | 4 |
| RTL sequence pass rate | 100% (24/24) |
| Python reference modeled stuck-at coverage | 94.44% (34/36) |
| Selected ATPG patterns | 4 |

- [VCD waveform — open in GTKWave](waveform.vcd)
- [Full-size waveform diagram](waveform.svg)
- [Machine-readable verification score](waveform_report.json)
- [Icarus Verilog simulation log](simulation.log)
- [Waveform validation and renderer](verify_and_render_waveform.py)

The RTL waveform verifies the supplied fault-free test sequence. Stuck-at fault coverage is a separate Python reference-model metric, not Cadence Modus coverage. No licensed Modus run is claimed.
