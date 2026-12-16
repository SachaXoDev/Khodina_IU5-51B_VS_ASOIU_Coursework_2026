# =============================================================================
# Makefile for 16-bit SoC Coursework Project (VS ASOIU 2026, Variant 16)
# Student: Khodina A. P. (IU5-51B)
# Tasks based on Hash Generator:
#   Grade 3: Task 16 (Binary Search in RAM)
#   Grade 4: Task 23 (Washing Machine FSM Controller with MMIO LEDs & Timer)
#   Grade 5: Task 18 (Sokoban Puzzle Game with PUSH_LOGIC Hardware Accelerator)
# =============================================================================

PYTHON ?= python3
PYTHON_GUI ?= python3.14
IVERILOG ?= iverilog
VVP ?= vvp
FLAGS = -Wall -g2012

RTL_SRCS = rtl/push_logic.v rtl/cross_xor.v rtl/alu.v rtl/register_file.v \
           rtl/cpu_core.v rtl/memory_top.v rtl/mmio.v rtl/soc_top.v

all: assemble verify_asm lint sim_all

# Assemble all assembly programs into machine code
assemble:
	@echo "=== Assembling All Firmware Programs ==="
	$(PYTHON) toolchain/assembler.py asm/grade3_binary_search.asm firmware/binary_search.hex firmware/binary_search.lst
	$(PYTHON) firmware/gen_ram.py
	$(PYTHON) toolchain/assembler.py asm/grade4_washing_machine.asm firmware/washing_machine.hex firmware/washing_machine.lst
	$(PYTHON) toolchain/assembler.py asm/grade4_rpn_calc.asm firmware/rpn_calc.hex firmware/rpn_calc.lst
	$(PYTHON) toolchain/assembler.py asm/grade5_sokoban.asm firmware/sokoban.hex firmware/sokoban.lst
	$(PYTHON) toolchain/assembler.py asm/grade5_lights_out.asm firmware/lights_out.hex firmware/lights_out.lst
	@echo ">>> All firmware successfully assembled."

# Cross-verification: known encodings + regeneration of all firmware images
verify_asm: assemble
	$(PYTHON) toolchain/verify_assembler.py

# RTL lint: compile the SoC and main testbenches with all Icarus warnings
lint:
	$(IVERILOG) $(FLAGS) -tnull -s soc_top $(RTL_SRCS)
	$(IVERILOG) $(FLAGS) -tnull -s tb_binary_search $(RTL_SRCS) sim/tb_binary_search.v
	$(IVERILOG) $(FLAGS) -tnull -s tb_washing_machine $(RTL_SRCS) sim/tb_washing_machine.v
	$(IVERILOG) $(FLAGS) -tnull -s tb_sokoban $(RTL_SRCS) sim/tb_sokoban.v
	$(IVERILOG) $(FLAGS) -tnull -s tb_sokoban_states $(RTL_SRCS) sim/tb_sokoban_states.v
	$(IVERILOG) $(FLAGS) -tnull -s tb_interactive $(RTL_SRCS) sim/tb_interactive.v
	@echo ">>> Lint passed: no Icarus warnings."

# Run all testbenches
sim_all: sim_grade3 sim_grade4 sim_grade5

# Grade 3: Binary Search in RAM (Task 16)
sim_grade3: assemble
	@echo "\n=== Running Grade 3 Simulation: Task 16 (Binary Search) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_binary_search.vvp $(RTL_SRCS) sim/tb_binary_search.v
	$(VVP) sim/tb_binary_search.vvp

# Grade 4: Washing Machine Controller (Task 23 from hash generator)
sim_grade4: assemble
	@echo "\n=== Running Grade 4 Simulation: Task 23 (Washing Machine FSM) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_washing_machine.vvp $(RTL_SRCS) sim/tb_washing_machine.v
	$(VVP) sim/tb_washing_machine.vvp

sim_grade4_rpn: assemble
	@echo "\n=== Running Grade 4 Simulation: Task 16 (RPN Calculator) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_rpn_calc.vvp $(RTL_SRCS) sim/tb_rpn_calc.v
	$(VVP) sim/tb_rpn_calc.vvp

# Grade 5: Sokoban Game with PUSH_LOGIC (Task 18 from hash generator)
sim_grade5: assemble
	@echo "\n=== Running Grade 5 Simulation: Task 18 (Sokoban + PUSH_LOGIC) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_sokoban.vvp $(RTL_SRCS) sim/tb_sokoban.v
	$(VVP) sim/tb_sokoban.vvp
	$(IVERILOG) $(FLAGS) -o sim/tb_sokoban_states.vvp $(RTL_SRCS) sim/tb_sokoban_states.v
	$(VVP) sim/tb_sokoban_states.vvp

sim_grade5_lights_out: assemble
	@echo "\n=== Running Grade 5 Simulation: Task 16 (Lights Out + CROSS_XOR) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_lights_out.vvp $(RTL_SRCS) sim/tb_lights_out.v
	$(VVP) sim/tb_lights_out.vvp

# Interactive gameplay on the REAL Verilog model (Icarus Verilog + stdin bridge)
sim_interactive: assemble
	@echo "\n=== Building Interactive RTL Bridge (Sokoban) ==="
	$(IVERILOG) $(FLAGS) -o sim/tb_interactive.vvp $(RTL_SRCS) sim/tb_interactive.v

play: sim_interactive
	$(PYTHON) sim/play_rtl.py

# Graphical cocotb + pygame bridge (second variant from the assignment)
setup_gui:
	$(PYTHON_GUI) -m venv .venv-gui
	.venv-gui/bin/python -m pip install --upgrade pip
	.venv-gui/bin/python -m pip install cocotb pygame-ce

play_gui: assemble
	@test -x .venv-gui/bin/python || (echo "Run 'make setup_gui' first"; exit 1)
	PYTHON_GUI=$(PYTHON_GUI) .venv-gui/bin/python sim/run_cocotb_gui.py

# Python instruction-set emulator (fallback / comparison)
play_emu: assemble
	$(PYTHON) sim/play_sokoban.py

play_lights_out: assemble
	$(PYTHON) sim/play_lights_out.py

clean:
	rm -f sim/*.vvp sim/*.vcd
	rm -f /tmp/*.vvp

.PHONY: all assemble verify_asm lint sim_all sim_grade3 sim_grade4 sim_grade4_rpn sim_grade5 sim_grade5_lights_out sim_interactive play play_emu play_gui setup_gui play_lights_out clean
