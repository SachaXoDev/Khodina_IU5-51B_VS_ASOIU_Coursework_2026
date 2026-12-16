#!/usr/bin/env python3
"""Run the cocotb + pygame Sokoban bridge with Icarus Verilog."""

import os
import sys
from pathlib import Path

from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parent.parent
SIM = ROOT / "sim"

sources = [
    ROOT / "rtl" / "push_logic.v",
    ROOT / "rtl" / "cross_xor.v",
    ROOT / "rtl" / "alu.v",
    ROOT / "rtl" / "register_file.v",
    ROOT / "rtl" / "cpu_core.v",
    ROOT / "rtl" / "memory_top.v",
    ROOT / "rtl" / "mmio.v",
    ROOT / "rtl" / "soc_top.v",
    SIM / "soc_cocotb_top.v",
]

# $readmemh uses a path relative to the simulator working directory.
for d in (SIM, SIM / "cocotb_build"):
    link = d / "firmware"
    if not link.exists():
        try:
            link.symlink_to(ROOT / "firmware")
        except OSError:
            pass

runner = get_runner("icarus")
runner.build(
    sources=[str(p) for p in sources],
    hdl_toplevel="soc_cocotb_top",
    build_dir=str(SIM / "cocotb_build"),
    always=True,
)
runner.test(
    test_module="test_sokoban_gui",
    hdl_toplevel="soc_cocotb_top",
    test_dir=str(SIM),
    build_dir=str(SIM / "cocotb_build"),
    plusargs=["+quiet_uart"],
)
