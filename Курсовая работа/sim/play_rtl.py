#!/usr/bin/env python3
"""
===============================================================================
16-bit SoC Interactive RTL Bridge: Sokoban (Task 18)
Coursework VS ASOIU 2026, Variant 16 (Grade 5 demonstration)
Student: Khodina A. P. (IU5-51B)

Unlike sim/play_sokoban.py (a Python instruction-set emulator), this script
runs the REAL Verilog model in Icarus Verilog:

    terminal keys  ->  pipe  ->  tb_interactive.v  ->  ext_key_data/strobe
    UART MMIO[0xFF00]  ->  stdout pipe  ->  coloured terminal frame

The simulator blocks inside $fgetc() exactly when the firmware polls an empty
keyboard status register, so gameplay is paced by the player, not by a
pre-programmed test vector.

Controls: WASD, arrow keys, Russian layout (ЦФЫВ), Q / Й / Ctrl+C to quit.
===============================================================================
"""

import os
import select
import subprocess
import sys
import termios
import tty

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RTL_SRCS = [
    "rtl/push_logic.v", "rtl/cross_xor.v", "rtl/alu.v", "rtl/register_file.v",
    "rtl/cpu_core.v", "rtl/memory_top.v", "rtl/mmio.v", "rtl/soc_top.v",
]
TB_SRC = "sim/tb_interactive.v"
VVP_OUT = "sim/tb_interactive.vvp"

RESET, BOLD = "\033[0m", "\033[1m"
CYAN, GREEN, YELLOW, RED, BLUE = (
    "\033[36m", "\033[32m", "\033[33m", "\033[31m", "\033[34m")
CLEAR = "\033[2J\033[H"

# Terminal glyphs.  The firmware still stores ASCII tile codes; the bridge
# only chooses how to draw them.  Every emoji below is East-Asian Wide, i.e.
# occupies exactly two terminal columns, so the 10x10 grid stays aligned.
GLYPHS = {
    "#": (None, "🧱"),   # wall
    " ": (None, "  "),   # floor
    "@": (None, "🧍"),   # player
    "+": (None, "🧍"),   # player on goal
    "$": (None, "📦"),   # box
    ".": (None, "🎯"),   # goal
    "*": (None, "✅"),   # box on goal
}
TILE_CHARS = set(GLYPHS)

KEYMAP = {
    "w": "w", "a": "a", "s": "s", "d": "d", "q": "q", "r": "r",
    "ц": "w", "ф": "a", "ы": "s", "в": "d", "й": "q", "к": "r",
}
ARROWS = {b"A": "w", b"B": "s", b"C": "d", b"D": "a"}


def build():
    vvp = os.path.join(ROOT, VVP_OUT)
    sources = [os.path.join(ROOT, p) for p in RTL_SRCS + [TB_SRC]]
    if os.path.exists(vvp) and all(
            os.path.getmtime(s) <= os.path.getmtime(vvp) for s in sources):
        return
    print("Сборка RTL-модели (iverilog)...")
    subprocess.run(
        ["iverilog", "-Wall", "-g2012", "-o", VVP_OUT, *RTL_SRCS, TB_SRC],
        cwd=ROOT, check=True,
    )


def banner():
    print(f"{BOLD}{CYAN}{'=' * 54}{RESET}")
    print(f"{BOLD}{YELLOW}  16-bit SoC · SOKOBAN · РЕАЛЬНАЯ RTL-МОДЕЛЬ{RESET}")
    print(f"{BOLD}{CYAN}  Icarus Verilog + PUSH_LOGIC (1 такт на ход){RESET}")
    print(f"{BOLD}{CYAN}{'=' * 54}{RESET}")


def render(rows, moves, status):
    out = [CLEAR]
    out.append(f"{BOLD}{CYAN}{'=' * 54}{RESET}")
    out.append(f"{BOLD}{YELLOW}  16-bit SoC · SOKOBAN · RTL-СИМУЛЯЦИЯ{RESET}")
    out.append(f"{BOLD}{CYAN}{'=' * 54}{RESET}")
    if status == 1:
        status_text = f"{BOLD}{GREEN}ВЫ ВЫИГРАЛИ!{RESET}"
    elif status == 2:
        status_text = f"{BOLD}{RED}ВЫ ПРОИГРАЛИ!{RESET}"
    else:
        status_text = f"{YELLOW}в игре{RESET}"
    out.append(f"  Ходов: {BOLD}{moves}{RESET}   Статус: {status_text}\n")
    for row in rows:
        line = "   "
        for ch in row:
            colour, glyph = GLYPHS.get(ch, (None, "  "))
            line += f"{colour or ''}{glyph}{RESET if colour else ''}"
        out.append(line)
    out.append(f"\n{CYAN}{'-' * 54}{RESET}")
    if status == 1:
        out.append(f"{BOLD}{GREEN}ВЫ ВЫИГРАЛИ! Хотите сначала или выйти из игры?{RESET}")
        out.append(f"  {BOLD}R{RESET} — начать сначала      {BOLD}Q{RESET} — выйти из игры")
    elif status == 2:
        out.append(f"{BOLD}{RED}ВЫ ПРОИГРАЛИ! Ящик застрял в углу и не может попасть на цель.{RESET}")
        out.append(f"{BOLD}{RED}Хотите сначала или выйти из игры?{RESET}")
        out.append(f"  {BOLD}R{RESET} — начать сначала      {BOLD}Q{RESET} — выйти из игры")
    else:
        out.append(f"{BOLD}Управление:{RESET} WASD / стрелки, русская раскладка ЦФЫВ")
        out.append(f"           {BOLD}Q{RESET} или {BOLD}Ctrl+C{RESET} — выход")
    sys.stdout.write("\n".join(out) + "\n")
    sys.stdout.flush()


def parse_keys(buf):
    """Decode raw terminal bytes into game commands; return (cmds, rest)."""
    cmds, i = [], 0
    while i < len(buf):
        b = buf[i:i + 1]
        if b == b"\x1b":
            if i + 2 >= len(buf):
                break
            if buf[i + 1:i + 2] == b"[":
                cmds.append(ARROWS.get(buf[i + 2:i + 3], ""))
                i += 3
            else:
                i += 1
            continue
        if b in (b"\xd0", b"\xd1"):
            if i + 1 >= len(buf):
                break
            ch = buf[i:i + 2].decode("utf-8", "ignore").lower()
            cmds.append(KEYMAP.get(ch, ""))
            i += 2
            continue
        if b == b"\x03":
            cmds.append("q")
        else:
            cmds.append(KEYMAP.get(b.decode("latin-1").lower(), ""))
        i += 1
    return [c for c in cmds if c], buf[i:]


def main():
    os.chdir(ROOT)
    if not os.path.exists("firmware/sokoban.hex"):
        print("Нет firmware/sokoban.hex — выполните 'make assemble'.")
        return 1
    build()

    proc = subprocess.Popen(
        ["vvp", VVP_OUT],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=None,
        bufsize=0,
    )
    os.set_blocking(proc.stdout.fileno(), False)

    fd_in = sys.stdin.fileno()
    old_term = termios.tcgetattr(fd_in)
    tty.setraw(fd_in)
    # setraw() also clears OPOST/ONLCR, so "\n" would only move the cursor
    # down without returning to column 0. Keep input raw, restore output CRLF.
    attrs = termios.tcgetattr(fd_in)
    attrs[1] |= termios.OPOST | termios.ONLCR
    termios.tcsetattr(fd_in, termios.TCSANOW, attrs)

    banner()
    print("Загрузка прошивки и первый кадр...\n")

    text_buf = ""
    key_buf = b""
    pending = []
    rows = []
    moves, status = 0, 0
    prompt_ready = False
    stdout_eof = False

    try:
        while True:
            rlist = [fd_in, proc.stdout]
            ready, _, _ = select.select(rlist, [], [], 0.1)

            if proc.stdout in ready:
                chunk = os.read(proc.stdout.fileno(), 4096)
                if not chunk:
                    stdout_eof = True
                else:
                    text_buf += chunk.decode("utf-8", "ignore")

            while "\n" in text_buf:
                line, text_buf = text_buf.split("\n", 1)
                if line.startswith("@MOVES"):
                    moves = int(line.split()[1])
                elif line.startswith("@STATUS"):
                    status = int(line.split()[1])
                    if len(rows) >= 10:
                        render(rows[-10:], moves, status)
                        rows = []
                        prompt_ready = True
                elif line.startswith("@WON"):
                    status = 1 if int(line.split()[1]) else 0
                    if len(rows) >= 10:
                        render(rows[-10:], moves, status)
                        rows = []
                        prompt_ready = True
                elif len(line) == 10 and set(line) <= TILE_CHARS:
                    rows.append(line)
                elif line.strip():
                    print(line)

            if fd_in in ready:
                key_buf += os.read(fd_in, 64)
                cmds, key_buf = parse_keys(key_buf)
                pending.extend(cmds)

            while prompt_ready and pending:
                cmd = pending.pop(0)
                if status != 0 and cmd not in ("r", "q"):
                    continue
                proc.stdin.write(cmd.encode())
                proc.stdin.flush()
                prompt_ready = False
                break

            if stdout_eof and proc.poll() is not None:
                break
            if proc.poll() is not None and not ready:
                break
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd_in, termios.TCSADRAIN, old_term)
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("\nИгра завершена.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
