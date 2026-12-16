#!/usr/bin/env python3
"""Cross-verification of the 16-bit CPU assembler.

1. Assembles small source snippets whose expected 16-bit words are written
   explicitly from the ISA encoding rules (independent reference).
2. Re-assembles every asm/*.asm file and compares the generated 256-word
   image with the tracked firmware/*.hex reference.
"""

from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from assembler import Assembler  # noqa: E402


CASES = [
    ("NOP", "NOP", [0x0000]),
    ("ADD", "ADD R1, R2, R3", [0x1123]),
    ("SUB", "SUB R4, R5, R6", [0x2456]),
    ("AND", "AND R7, R8, R9", [0x3789]),
    ("OR", "OR R1, R2, R3", [0x4123]),
    ("XOR", "XOR R4, R5, R6", [0x5456]),
    ("CMP", "CMP R1, R2", [0x6012]),
    ("LDI", "LDI R1, 0xAB", [0x71AB]),
    ("LDH", "LDH R2, 0xCD", [0x82CD]),
    ("LOAD", "LOAD R3, [R4 + 5]", [0x9345]),
    ("STORE", "STORE R3, [R4 + 5]", [0xA345]),
    ("SHL", "SHL R1, R2, 3", [0xC123]),
    ("SHR", "SHR R1, R2, 3", [0xD123]),
    ("PUSH_LOGIC", "PUSH_LOGIC R6, R7, R8", [0xE678]),
    ("CROSS_XOR", "CROSS_XOR R4, R4, R10", [0xF44A]),
    ("HALT", "HALT", [0xE000]),
    ("MOV", "MOV R1, R2", [0x1120]),
    ("CLR", "CLR R5", [0x1500]),
    ("LI16", "LI R1, 0x1234", [0x7134, 0x8112]),
    ("LI8", "LI R2, 0x00AB", [0x72AB]),
    ("BEQ", "BEQ TARGET\nNOP\nTARGET: HALT", [0xB002, 0x0000, 0xE000]),
    ("JNZ", "JNZ TARGET\nTARGET: NOP", [0xB101, 0x0000]),
    ("CALL_RET", "CALL SUB\nHALT\nSUB: RET", [0xB502, 0xE000, 0xB600]),
    ("LOAD_NO_OFFSET", "LOAD R1, [R2]", [0x9120]),
    ("STORE_NO_OFFSET", "STORE R7, [R8]", [0xA780]),
    ("LI_LABEL", "LI R3, LBL\nNOP\nLBL: NOP", [0x7303, 0x8300, 0x0000, 0x0000]),
]

FIRMWARE = [
    ("asm/grade3_binary_search.asm", "firmware/binary_search.hex"),
    ("asm/grade4_washing_machine.asm", "firmware/washing_machine.hex"),
    ("asm/grade4_rpn_calc.asm", "firmware/rpn_calc.hex"),
    ("asm/grade5_sokoban.asm", "firmware/sokoban.hex"),
    ("asm/grade5_lights_out.asm", "firmware/lights_out.hex"),
]


def assemble_words(source: str):
    asm = Assembler()
    asm.assemble(source)
    return [code for _, code, _ in asm.machine_code]


def main() -> int:
    passed = 0
    for name, source, expected in CASES:
        got = assemble_words(source)
        if got == expected:
            passed += 1
        else:
            print(f"FAIL {name}: expected {expected}, got {got}")

    images_ok = 0
    with tempfile.TemporaryDirectory() as tmp:
        for asm_rel, hex_rel in FIRMWARE:
            source = (ROOT / asm_rel).read_text(encoding="utf-8")
            asm = Assembler()
            asm.assemble(source)
            out = Path(tmp) / Path(hex_rel).name
            asm.write_hex(str(out))
            expected = (ROOT / hex_rel).read_text(encoding="utf-8")
            got = out.read_text(encoding="utf-8")
            if got == expected:
                images_ok += 1
            else:
                print(f"FAIL image {asm_rel} != {hex_rel}")

    print(f"CROSS-VERIFY INSTRUCTION SUMMARY: {passed}/{len(CASES)} cases passed")
    print(f"CROSS-VERIFY FIRMWARE SUMMARY: {images_ok}/{len(FIRMWARE)} images match")
    return 0 if passed == len(CASES) and images_ok == len(FIRMWARE) else 1


if __name__ == "__main__":
    sys.exit(main())
