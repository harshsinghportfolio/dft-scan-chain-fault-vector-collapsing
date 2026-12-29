# Cadence Genus / Modus handoff — licensed run pending

This is an educational scan RTL and Python reference ATPG project, **not** a Modus-generated result. No Cadence license, standard-cell library, or installed Modus binary was available when this repo was prepared.

1. Obtain authorized Cadence Genus/Modus access, the target technology Liberty file, and tool-version documentation.
2. Import `scan_dut.v`, constrain the clock and asynchronous reset, and synthesize to a mapped netlist. The RTL already implements behavioral scan muxes; use the appropriate DFT scan recognition or re-implement with library scan flops in Genus. Do not insert a second chain blindly.
3. Define scan mode (scan_en=1, clock=clk, serial input=scan_in, serial output=scan_out, reset inactive). Run DFT rule checks; verify chain order and length using the mapped design. Export netlist, library/test model and documented test protocol for Modus.
4. In Modus, build and verify the test model, select static stuck-at fault model, generate ATPG patterns, run fault simulation and export the tool coverage and patterns.
5. Compare fault sites, exclusions, test mode and shift/capture convention to the reference CSV/JSON. Technology-mapped gates and branch fault models can differ; their denominator is not equivalent.
6. Archive logs, tool version and coverage. Claim Modus results only after successful licensed execution.

Reference: https://www.cadence.com/en_US/home/tools/digital-design-and-signoff/test-flow/modus-dft-software-solution.html

`tclsh preflight.tcl mapped.v cells.lib` checks input files; it does not invoke Cadence. Tool-specific commands must come from the installed version's documentation.
