# dv-harness IP-safe sandbox Makefile (cocotb + Verilator/Icarus + SymbiYosys)
#
# Quick targets:
#   make sim            -> Run cocotb tests against clean RTL (generates waves)
#   make sim-buggy      -> Run cocotb tests with -DBUG_INJECT (triggers Referee scoreboard fail)
#   make formal         -> Run SymbiYosys BMC + Cover witness verification on clean RTL
#   make formal-buggy   -> Run SymbiYosys BMC with -DBUG_INJECT (generates CEX trace.vcd)
#   make triage         -> Cluster sample overnight regression logs
#   make check-referee  -> Verify Referee files are untouched & SVA hygiene passes

SIM ?= verilator
TOPLEVEL_LANG ?= verilog
TOPLEVEL := fifo_sync
MODULE := test_fifo_sync
COCOTB_TEST_MODULES := test_fifo_sync

VERILOG_SOURCES := $(PWD)/rtl/fifo_sync.sv
PYTHONPATH := $(PWD)/setter/tests:$(PYTHONPATH)
export PYTHONPATH

ifeq ($(SIM),verilator)
    EXTRA_ARGS += --trace --trace-fst --trace-structs --Wno-DECLFILENAME
else ifeq ($(SIM),icarus)
    WAVES ?= 1
    export WAVES
endif

ifeq ($(BUG_INJECT),1)
    ifeq ($(SIM),verilator)
        EXTRA_ARGS += -DBUG_INJECT
    else ifeq ($(SIM),icarus)
        COMPILE_ARGS += -DBUG_INJECT
    endif
endif

# Convenience targets
.PHONY: sim sim-buggy formal formal-buggy triage check-referee help

help:
	@echo "dv-harness fifo_sync sandbox targets:"
	@echo "  make sim            Run cocotb tests (clean RTL, SIM=$(SIM))"
	@echo "  make sim-buggy      Run cocotb tests with BUG_INJECT=1"
	@echo "  make formal         Run SymbiYosys BMC + Cover witnesses (clean RTL)"
	@echo "  make formal-buggy   Run SymbiYosys BMC with BUG_INJECT (produces CEX trace)"
	@echo "  make triage         Cluster sample regression logs via scripts/triage_logs.py"
	@echo "  make check-referee  Verify Referee integrity and SVA hygiene"
	@echo "  make clean          Remove simulation and formal build artifacts"

sim-verify:
	rm -rf sim_build
	$(MAKE) sim
	$(MAKE) check-results

sim-buggy:
	rm -rf sim_build
	$(MAKE) sim BUG_INJECT=1
	$(MAKE) check-results

check-results:
	@python3 -c "import sys, xml.etree.ElementTree as ET; r = ET.parse('results.xml'); fails = r.findall('.//failure'); print(f'cocotb results.xml: {len(fails)} failure(s)'); sys.exit(1 if fails else 0)"

formal:
	cd referee/assertions && sby -f fifo_sync.sby bmc cover

formal-buggy:
	cd referee/assertions && sby -f fifo_sync.sby bmc_buggy

triage:
	python3 ../../scripts/triage_logs.py ../sample_logs/regression_2026_11_30

check-referee:
	python3 ../../scripts/check_referee.py

# Include cocotb simulation Makefile when cocotb-config is installed
COCOTB_MAKEFILES := $(shell cocotb-config --makefiles 2>/dev/null)
ifneq ($(COCOTB_MAKEFILES),)
    include $(COCOTB_MAKEFILES)/Makefile.sim
else
sim:
	@echo "ERROR: cocotb-config not found. Install cocotb (`pip install cocotb`) or open the .devcontainer."
	@exit 1

clean:
	rm -rf sim_build results.xml dump.fst dump.vcd __pycache__ \
	       referee/assertions/fifo_sync_bmc referee/assertions/fifo_sync_cover referee/assertions/fifo_sync_bmc_buggy
endif
