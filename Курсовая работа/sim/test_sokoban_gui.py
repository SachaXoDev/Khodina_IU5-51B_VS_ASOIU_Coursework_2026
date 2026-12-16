"""cocotb + pygame graphical bridge for the KOCTA-16 Sokoban game.

The Verilog model is the CPU; Python only:
  * drives clk/rst and keyboard MMIO signals,
  * reads the 10x10 game map from RTL RAM,
  * draws it in a pygame window.

Run: make play_gui
"""

import os

import cocotb
import pygame
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

CELL = 50
LEFT = 60
TOP = 105
WIDTH = LEFT * 2 + CELL * 10
HEIGHT = TOP + CELL * 10 + 75

WALL = (36, 54, 90)
FLOOR = (238, 241, 246)
GOAL = (46, 160, 67)
BOX = (166, 106, 61)
BOX_DONE = (46, 160, 67)
PLAYER = (230, 190, 40)
TEXT = (27, 54, 93)
WHITE = (255, 255, 255)


def draw_board(screen, font, ram, moves, won):
    screen.fill(WHITE)
    title = font.render("KOCTA-16 · Sokoban · RTL + cocotb", True, TEXT)
    screen.blit(title, (LEFT, 25))
    sub = font.render(f"Moves: {moves}    Status: {'WIN' if won else 'playing'}",
                      True, GOAL if won else TEXT)
    screen.blit(sub, (LEFT, 60))

    for r in range(10):
        for c in range(10):
            x = LEFT + c * CELL
            y = TOP + r * CELL
            pygame.draw.rect(screen, FLOOR, (x, y, CELL, CELL))
            val = ram[r * 10 + c]
            ch = chr(val & 0xFF) if val else " "
            if ch == "#":
                pygame.draw.rect(screen, WALL, (x, y, CELL, CELL))
            elif ch == ".":
                pygame.draw.circle(screen, GOAL, (x + CELL // 2, y + CELL // 2), 10)
            elif ch == "$":
                pygame.draw.rect(screen, BOX, (x + 8, y + 8, CELL - 16, CELL - 16),
                                 border_radius=5)
            elif ch == "*":
                pygame.draw.rect(screen, BOX_DONE, (x + 8, y + 8, CELL - 16, CELL - 16),
                                 border_radius=5)
            elif ch in ("@", "+"):
                if ch == "+":
                    pygame.draw.circle(screen, GOAL, (x + CELL // 2, y + CELL // 2), 10)
                pygame.draw.circle(screen, PLAYER, (x + CELL // 2, y + CELL // 2), 14)
            pygame.draw.rect(screen, (190, 198, 210), (x, y, CELL, CELL), 1)

    hint = font.render("WASD / arrows — move, Q — quit", True, TEXT)
    screen.blit(hint, (LEFT, TOP + CELL * 10 + 20))
    pygame.display.flip()


def read_ram(dut):
    values = []
    for i in range(100):
        try:
            values.append(int(dut.dut.u_memory.ram[i].value))
        except Exception:
            values.append(32)
    return values


def read_moves(dut):
    try:
        return int(dut.dut.u_mmio.move_counter.value)
    except Exception:
        return 0


def read_won(dut):
    try:
        return int(dut.dut.u_mmio.game_status.value) != 0
    except Exception:
        return False


KEYMAP = {
    pygame.K_w: "w", pygame.K_UP: "w",
    pygame.K_s: "s", pygame.K_DOWN: "s",
    pygame.K_a: "a", pygame.K_LEFT: "a",
    pygame.K_d: "d", pygame.K_RIGHT: "d",
}


@cocotb.test()
async def test_sokoban_gui(dut):
    clock = Clock(dut.clk, 10, unit="us")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    dut.ext_key_data.value = 0
    dut.ext_key_strobe.value = 0
    for _ in range(10):
        await RisingEdge(dut.clk)
    dut.rst.value = 0

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("KOCTA-16 Sokoban — RTL + cocotb")
    font = pygame.font.SysFont("Arial", 20)
    clock_ui = pygame.time.Clock()

    auto_quit = int(os.environ.get("SOKOBAN_AUTO_QUIT", "0"))
    auto_keys = list(os.environ.get("SOKOBAN_AUTO_KEYS", ""))
    frame = 0
    pending = None

    try:
        while True:
            await Timer(20, unit="ms")  # let the RTL game loop run
            frame += 1

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_q, pygame.K_ESCAPE):
                        return
                    if event.key in KEYMAP:
                        pending = KEYMAP[event.key]

            if auto_keys and pending is None:
                pending = auto_keys.pop(0)

            if pending is not None:
                try:
                    available = int(dut.dut.u_mmio.key_available.value)
                except Exception:
                    available = 0
                if not available:
                    dut.ext_key_data.value = ord(pending)
                    dut.ext_key_strobe.value = 1
                    await RisingEdge(dut.clk)
                    dut.ext_key_strobe.value = 0
                    pending = None

            draw_board(screen, font, read_ram(dut), read_moves(dut), read_won(dut))

            try:
                if int(dut.cpu_halted.value):
                    await Timer(50, unit="ms")
                    return
            except Exception:
                pass

            if auto_quit and frame >= auto_quit:
                dut._log.info("auto-quit: moves=%d won=%s", read_moves(dut), read_won(dut))
                return

            clock_ui.tick(50)
    finally:
        pygame.quit()
