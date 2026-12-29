PYTHON ?= python3
.PHONY: all atpg test sim clean
all: test sim
atpg:
	$(PYTHON) atpg.py
test: atpg
	$(PYTHON) test_atpg.py
sim: atpg
	iverilog -g2012 -I reports -o reports/scan_sim scan_dut.v tb_scan.v
	vvp reports/scan_sim
clean:
	rm -f reports/scan_sim reports/scan.vcd
