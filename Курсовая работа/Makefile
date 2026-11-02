# =============================================================================
# Makefile for KOCTA-16 Coursework Project (VS ASOIU 2026, Variant 16)
# Student: Khodina A. P. (IU5-51B)
# =============================================================================

PYTHON ?= python3
IVERILOG ?= iverilog
VVP ?= vvp
FLAGS = -Wall -g2012

RTL_SRCS = rtl/cross_xor.v rtl/alu.v rtl/register_file.v rtl/cpu_core.v \
           rtl/memory_top.v rtl/mmio.v rtl/soc_top.v

all: assemble sim_all

# Assemble all assembly programs into machine code
assemble:
	@echo "=== Assembling Firmware ==="
	$(PYTHON) toolchain/assembler.py asm/grade3_binary_search.asm firmware/binary_search.hex firmware/binary_search.lst
	$(PYTHON) firmware/gen_ram.py
	$(PYTHON) toolchain/assembler.py asm/grade4_rpn_calc.asm firmware/rpn_calc.hex firmware/rpn_calc.lst
	$(PYTHON) toolchain/assembler.py asm/grade5_lights_out.asm firmware/lights_out.hex firmware/lights_out.lst
	@echo ">>> All firmware successfully assembled."

# Run all testbenches
sim_all: sim_grade3 sim_grade4 sim_grade5

sim_grade3: assemble
	@echo "\n=== Running Grade 3 Simulation (Binary Search) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_binary_search.vvp $(RTL_SRCS) sim/tb_binary_search.v
	$(VVP) sim/tb_binary_search.vvp

sim_grade4: assemble
	@echo "\n=== Running Grade 4 Simulation (RPN Calculator) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_rpn_calc.vvp $(RTL_SRCS) sim/tb_rpn_calc.v
	$(VVP) sim/tb_rpn_calc.vvp

sim_grade5: assemble
	@echo "\n=== Running Grade 5 Simulation (Lights Out + CROSS_XOR) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_lights_out.vvp $(RTL_SRCS) sim/tb_lights_out.v
	$(VVP) sim/tb_lights_out.vvp

# Launch Interactive Terminal Game
play: assemble
	$(PYTHON) sim/play_lights_out.py

clean:
	rm -f sim/*.vvp sim/*.vcd
	rm -f /tmp/*.vvp

.PHONY: all assemble sim_all sim_grade3 sim_grade4 sim_grade5 play clean
