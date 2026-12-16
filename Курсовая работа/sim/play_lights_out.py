#!/usr/bin/env python3
"""
===============================================================================
16-bit SoC Interactive Console Bridge: Lights Out 5x5
Coursework VS ASOIU 2026, Variant 16 (Grade 5 Demonstration)
===============================================================================
Allows playing the Lights Out game in real time with keyboard controls (WASD + Space)
and ANSI color rendering directly in your terminal.
"""

import sys
import os
import tty
import termios
import select
import time

# Colors
C_RESET   = "\033[0m"
C_BOLD    = "\033[1m"
C_DIM     = "\033[2m"
C_YELLOW  = "\033[93m"
C_CYAN    = "\033[96m"
C_GREEN   = "\033[92m"
C_RED     = "\033[91m"
C_BG_BLUE = "\033[44m"
C_CLEAR   = "\033[H\033[J"

class Soc16Emulator:
    """Cycle-accurate software model of the 16-bit SoC executing firmware/lights_out.hex"""
    def __init__(self, hex_file):
        self.rom = [0] * 256
        self.ram = [0] * 256
        self.reg = [0] * 16
        self.pc = 0
        self.flag_z = False
        self.flag_n = False
        self.halted = False

        # MMIO Registers
        self.mmio_leds = [0] * 5
        self.cursor_x = 2
        self.cursor_y = 2
        self.move_count = 0
        self.game_won = 0
        self.key_buffer = 0
        self.key_avail = 0

        self.load_rom(hex_file)

    def load_rom(self, hex_file):
        with open(hex_file, "r") as f:
            for i, line in enumerate(f):
                line = line.strip()
                if line and not line.startswith("//") and not line.startswith(";"):
                    if i < 256:
                        self.rom[i] = int(line, 16)

    def cross_xor(self, row_in, control_in):
        click_x = control_in & 0x7
        click_y = (control_in >> 3) & 0x7
        current_row = (control_in >> 6) & 0x7
        mask = 0

        if current_row == click_y:
            if click_x <= 4:
                mask |= (1 << click_x)
                if click_x > 0:
                    mask |= (1 << (click_x - 1))
                if click_x < 4:
                    mask |= (1 << (click_x + 1))
        elif (click_y > 0 and current_row == click_y - 1) or (click_y < 4 and current_row == click_y + 1):
            if click_x <= 4:
                mask |= (1 << click_x)

        return (row_in ^ mask) & 0x1F

    def inject_key(self, key_code):
        self.key_buffer = key_code
        self.key_avail = 1

    def step(self):
        if self.halted:
            return

        ir = self.rom[self.pc]
        op = (ir >> 12) & 0xF
        rd = (ir >> 8) & 0xF
        rs1 = (ir >> 4) & 0xF
        rs2 = ir & 0xF
        imm8 = ir & 0xFF
        offset4 = ir & 0xF
        cond = rd
        target = imm8

        r1_val = 0 if rs1 == 0 else self.reg[rs1]
        r2_val = 0 if rs2 == 0 else self.reg[rs2]

        next_pc = (self.pc + 1) & 0xFF

        if op == 0x0: # NOP
            pass
        elif op == 0x1: # ADD
            res = (r1_val + r2_val) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0x2: # SUB
            res = (r1_val - r2_val) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0x3: # AND
            res = (r1_val & r2_val) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0x4: # OR
            res = (r1_val | r2_val) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0x5: # XOR
            res = (r1_val ^ r2_val) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0x6: # CMP
            self.flag_z = (r1_val == r2_val)
            s_r1 = r1_val if r1_val < 0x8000 else r1_val - 0x10000
            s_r2 = r2_val if r2_val < 0x8000 else r2_val - 0x10000
            self.flag_n = (s_r1 < s_r2)
        elif op == 0x7: # LDI
            if rd != 0: self.reg[rd] = imm8
        elif op == 0x8: # LDH
            if rd != 0:
                low = self.reg[rd] & 0xFF
                self.reg[rd] = (imm8 << 8) | low
        elif op == 0x9: # LOAD
            addr = (r1_val + offset4) & 0xFFFF
            if addr >= 0xFF00: # MMIO
                if addr == 0xFF01:
                    val = self.key_buffer
                    self.key_avail = 0
                elif addr == 0xFF02:
                    val = self.key_avail
                elif 0xFF10 <= addr <= 0xFF14:
                    val = self.mmio_leds[addr - 0xFF10]
                elif addr == 0xFF15:
                    val = (self.cursor_y << 3) | self.cursor_x
                elif addr == 0xFF16:
                    val = self.move_count
                elif addr == 0xFF17:
                    val = self.game_won
                else:
                    val = 0
            else:
                val = self.ram[addr & 0xFF]
            if rd != 0: self.reg[rd] = val
        elif op == 0xA: # STORE
            addr = (r1_val + offset4) & 0xFFFF
            wdata = 0 if rd == 0 else self.reg[rd]
            if addr >= 0xFF00: # MMIO
                if 0xFF10 <= addr <= 0xFF14:
                    self.mmio_leds[addr - 0xFF10] = wdata & 0x1F
                elif addr == 0xFF15:
                    self.cursor_x = wdata & 0x7
                    self.cursor_y = (wdata >> 3) & 0x7
                elif addr == 0xFF16:
                    self.move_count = wdata
                elif addr == 0xFF17:
                    self.game_won = wdata
            else:
                self.ram[addr & 0xFF] = wdata
        elif op == 0xB: # BRANCH
            taken = False
            if cond == 0x0 and self.flag_z: taken = True
            elif cond == 0x1 and not self.flag_z: taken = True
            elif cond == 0x2 and self.flag_n: taken = True
            elif cond == 0x3 and not self.flag_n: taken = True
            elif cond == 0x4: taken = True
            elif cond == 0x5:
                self.reg[14] = next_pc
                taken = True
            elif cond == 0x6:
                next_pc = self.reg[14] & 0xFF
                taken = False

            if taken:
                next_pc = target
        elif op == 0xC: # SHL
            res = (r1_val << offset4) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0xD: # SHR
            res = (r1_val >> offset4) & 0xFFFF
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = bool(res & 0x8000)
        elif op == 0xE: # SYS / HALT
            self.halted = True
            return
        elif op == 0xF: # CROSS_XOR Hardware Acceleration
            res = self.cross_xor(r1_val, r2_val)
            if rd != 0: self.reg[rd] = res
            self.flag_z = (res == 0)
            self.flag_n = False

        self.pc = next_pc

    def run_until_wait(self, max_steps=2000):
        for _ in range(max_steps):
            if self.halted or self.pc == 0x20:
                break
            self.step()

def render_board(emu):
    buf = []
    buf.append(C_CLEAR)
    buf.append(f"{C_BOLD}{C_CYAN}======================================================{C_RESET}")
    buf.append(f"{C_BOLD}  16-bit SoC: LIGHTS OUT (ПОГАСИ СВЕТ 5x5)            {C_RESET}")
    buf.append(f"{C_DIM}  Курсовой проект: Вариант 16 (Hardware Acceleration)  {C_RESET}")
    buf.append(f"{C_BOLD}{C_CYAN}======================================================{C_RESET}\n")

    buf.append(f"  {C_BOLD}Ходов сделано:{C_RESET} {C_YELLOW}{emu.move_count:<4}{C_RESET}  "
               f"  {C_BOLD}Курсор:{C_RESET} ({emu.cursor_x}, {emu.cursor_y})  "
               f"  {C_BOLD}Статус:{C_RESET} {'ПОБЕДА!' if emu.game_won else 'В игре'}\n")

    buf.append("      0   1   2   3   4")
    buf.append("    ┌───┬───┬───┬───┬───┐")

    for y in range(5):
        row_bits = emu.mmio_leds[y]
        row_str = f"  {y} │"
        for x in range(5):
            is_lit = bool((row_bits >> x) & 1)
            is_cursor = (x == emu.cursor_x and y == emu.cursor_y)

            if is_lit:
                symbol = f"{C_YELLOW}●{C_RESET}"
            else:
                symbol = f"{C_DIM}○{C_RESET}"

            if is_cursor:
                cell = f"[{symbol}]"
            else:
                cell = f" {symbol} "

            row_str += cell + "│"
        buf.append(row_str)
        if y < 4:
            buf.append("    ├───┼───┼───┼───┼───┤")
        else:
            buf.append("    └───┴───┴───┴───┴───┘")

    buf.append("")
    if emu.game_won:
        buf.append(f"{C_BOLD}{C_GREEN}  ****************************************************{C_RESET}")
        buf.append(f"{C_BOLD}{C_GREEN}  *** ПОЗДРАВЛЯЕМ! ВСЕ ОГНИ ПОГАШЕНЫ! ВЫ ПОБЕДИЛИ! ***{C_RESET}")
        buf.append(f"{C_BOLD}{C_GREEN}  ****************************************************{C_RESET}\n")

    buf.append(f"{C_BOLD}Управление:{C_RESET}")
    buf.append("  [W / ↑] Вверх   [S / ↓] Вниз   [A / ←] Влево   [D / →] Вправо")
    buf.append("  [SPACE / ENTER] Переключить лампу (CROSS_XOR)")
    buf.append("  [R] Сброс игры  [Q] Выход")
    buf.append(f"{C_BOLD}{C_CYAN}------------------------------------------------------{C_RESET}")

    sys.stdout.write("\n".join(buf) + "\n")
    sys.stdout.flush()

def get_key():
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        r, _, _ = select.select([sys.stdin], [], [], 0.05)
        if r:
            ch = sys.stdin.read(1)
            if ch == '\x1b': # Escape sequence for arrow keys
                seq = sys.stdin.read(2)
                if seq == '[A': return 'w'
                elif seq == '[B': return 's'
                elif seq == '[D': return 'a'
                elif seq == '[C': return 'd'
            return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return None

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    hex_file = os.path.join(script_dir, "../firmware/lights_out.hex")

    if not os.path.exists(hex_file):
        print(f"Error: Firmware file {hex_file} not found. Assemble first!")
        sys.exit(1)

    emu = Soc16Emulator(hex_file)
    emu.run_until_wait()

    render_board(emu)

    print("\nИнтерактивный режим запущен. Нажимайте клавиши...")

    try:
        while not emu.halted:
            key = get_key()
            if key is not None:
                if key in ['q', 'Q', '\x03']: # 'q' or Ctrl+C
                    emu.inject_key(ord('q'))
                    emu.step()
                    emu.run_until_wait()
                    break
                elif key in ['w', 'W']:
                    emu.inject_key(ord('w'))
                elif key in ['s', 'S']:
                    emu.inject_key(ord('s'))
                elif key in ['a', 'A']:
                    emu.inject_key(ord('a'))
                elif key in ['d', 'D']:
                    emu.inject_key(ord('d'))
                elif key in [' ', '\r', '\n']:
                    emu.inject_key(ord(' '))
                elif key in ['r', 'R']:
                    emu.inject_key(ord('r'))

                # Step processor until it finishes logic and returns to wait
                emu.step()
                emu.run_until_wait()
                render_board(emu)

            time.sleep(0.01)

    except KeyboardInterrupt:
        pass
    finally:
        print(f"\n{C_BOLD}Сеанс игры завершен.{C_RESET}\n")

if __name__ == "__main__":
    main()
