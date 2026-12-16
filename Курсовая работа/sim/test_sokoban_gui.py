"""cocotb + pygame graphical bridge for the Sokoban game.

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
HEIGHT = TOP + CELL * 10 + 100

WALL = (36, 54, 90)
FLOOR = (238, 241, 246)
GOAL = (46, 160, 67)
BOX = (166, 106, 61)
BOX_DONE = (46, 160, 67)
PLAYER = (230, 190, 40)
TEXT = (27, 54, 93)
WHITE = (255, 255, 255)
RED = (190, 40, 40)


def draw_wall(screen, x, y):
    pygame.draw.rect(screen, WALL, (x, y, CELL, CELL))
    for row in range(4):
        yy = y + row * 13
        pygame.draw.line(screen, (58, 80, 125), (x, yy), (x + CELL, yy), 1)
        offset = 0 if row % 2 == 0 else 16
        for xx in range(offset, CELL, 25):
            pygame.draw.line(screen, (58, 80, 125), (x + xx, yy), (x + xx, yy + 13), 1)


def draw_goal(screen, x, y):
    cx, cy = x + CELL // 2, y + CELL // 2
    pygame.draw.circle(screen, GOAL, (cx, cy), 14, 2)
    pygame.draw.circle(screen, GOAL, (cx, cy), 5, 2)
    pygame.draw.line(screen, GOAL, (cx - 18, cy), (cx - 11, cy), 2)
    pygame.draw.line(screen, GOAL, (cx + 11, cy), (cx + 18, cy), 2)
    pygame.draw.line(screen, GOAL, (cx, cy - 18), (cx, cy - 11), 2)
    pygame.draw.line(screen, GOAL, (cx, cy + 11), (cx, cy + 18), 2)


def draw_box(screen, x, y, done):
    left, top = x + 8, y + 8
    size = CELL - 16
    pygame.draw.rect(screen, BOX_DONE if done else BOX,
                     (left, top, size, size), border_radius=4)
    pygame.draw.rect(screen, (92, 55, 30), (left, top, size, size), 2)
    pygame.draw.line(screen, (92, 55, 30), (left + 3, top + 3),
                     (left + size - 3, top + size - 3), 2)
    pygame.draw.line(screen, (92, 55, 30), (left + size - 3, top + 3),
                     (left + 3, top + size - 3), 2)


def draw_player(screen, x, y):
    cx, cy = x + CELL // 2, y + CELL // 2
    skin = (246, 206, 160)
    shirt = (43, 98, 181)
    dark = (27, 54, 93)
    # head
    pygame.draw.circle(screen, skin, (cx, cy - 12), 7)
    # body
    pygame.draw.rect(screen, shirt, (cx - 7, cy - 4, 14, 17), border_radius=3)
    # arms
    pygame.draw.line(screen, shirt, (cx - 7, cy), (cx - 13, cy + 9), 4)
    pygame.draw.line(screen, shirt, (cx + 7, cy), (cx + 13, cy + 9), 4)
    # legs
    pygame.draw.line(screen, dark, (cx - 4, cy + 12), (cx - 7, cy + 20), 4)
    pygame.draw.line(screen, dark, (cx + 4, cy + 12), (cx + 7, cy + 20), 4)


def draw_board(screen, font, ram, moves, status):
    screen.fill(WHITE)
    title = font.render("16-bit SoC · Sokoban · RTL + cocotb", True, TEXT)
    screen.blit(title, (LEFT, 25))
    if status == 1:
        label, color = "WIN", GOAL
    elif status == 2:
        label, color = "LOSE", RED
    else:
        label, color = "playing", TEXT
    sub = font.render(f"Moves: {moves}    Status: {label}", True, color)
    screen.blit(sub, (LEFT, 60))

    for r in range(10):
        for c in range(10):
            x = LEFT + c * CELL
            y = TOP + r * CELL
            pygame.draw.rect(screen, FLOOR, (x, y, CELL, CELL))
            val = ram[r * 10 + c]
            ch = chr(val & 0xFF) if val else " "
            if ch == "#":
                draw_wall(screen, x, y)
            elif ch == ".":
                draw_goal(screen, x, y)
            elif ch == "$":
                draw_box(screen, x, y, False)
            elif ch == "*":
                draw_goal(screen, x, y)
                draw_box(screen, x, y, True)
                # show the target under the finished box
                pygame.draw.circle(screen, WHITE,
                                   (x + CELL // 2, y + CELL // 2), 7, 2)
                pygame.draw.circle(screen, WHITE,
                                   (x + CELL // 2, y + CELL // 2), 2)
            elif ch in ("@", "+"):
                if ch == "+":
                    draw_goal(screen, x, y)
                draw_player(screen, x, y)
            pygame.draw.rect(screen, (190, 198, 210), (x, y, CELL, CELL), 1)

    small = pygame.font.SysFont("Arial", 14)
    if status == 1:
        msg1 = small.render("ВЫ ВЫИГРАЛИ! Хотите сначала или выйти из игры?", True, GOAL)
        msg2 = small.render("R — начать сначала       Q — выйти", True, TEXT)
        screen.blit(msg1, (LEFT, TOP + CELL * 10 + 12))
        screen.blit(msg2, (LEFT, TOP + CELL * 10 + 38))
    elif status == 2:
        msg1 = small.render("ВЫ ПРОИГРАЛИ! Ящик застрял в углу.", True, RED)
        msg2 = small.render("Хотите сначала или выйти?  R — сначала  Q — выход", True, TEXT)
        screen.blit(msg1, (LEFT, TOP + CELL * 10 + 12))
        screen.blit(msg2, (LEFT, TOP + CELL * 10 + 38))
    else:
        hint = small.render("WASD / arrows — move, Q — quit", True, TEXT)
        screen.blit(hint, (LEFT, TOP + CELL * 10 + 20))
    pygame.display.flip()


def read_ram(dut):
    values = []
    for i in range(100):
        try:
            values.append(int(dut.dut.u_memory.ram[16 + i].value))
        except Exception:
            values.append(32)
    return values


def read_moves(dut):
    try:
        return int(dut.dut.u_mmio.move_counter.value)
    except Exception:
        return 0


def read_status(dut):
    try:
        return int(dut.dut.u_mmio.game_status.value) & 0xFFFF
    except Exception:
        return 0


KEYMAP = {
    pygame.K_w: "w", pygame.K_UP: "w",
    pygame.K_s: "s", pygame.K_DOWN: "s",
    pygame.K_a: "a", pygame.K_LEFT: "a",
    pygame.K_d: "d", pygame.K_RIGHT: "d",
    pygame.K_r: "r",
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
    pygame.display.set_caption("16-bit SoC Sokoban — RTL + cocotb")
    font = pygame.font.SysFont("Arial", 20)
    clock_ui = pygame.time.Clock()

    auto_quit = int(os.environ.get("SOKOBAN_AUTO_QUIT", "0"))
    snapshot = os.environ.get("SOKOBAN_SNAPSHOT", "")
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
                        key = KEYMAP[event.key]
                        status_now = read_status(dut)
                        if status_now == 0 or key in ("r", "q"):
                            pending = key

            if auto_keys and pending is None:
                pending = auto_keys.pop(0)

            status_now = read_status(dut)
            if pending is not None and status_now != 0 and pending not in ("r", "q"):
                pending = None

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

            status_now = read_status(dut)
            draw_board(screen, font, read_ram(dut), read_moves(dut), status_now)
            if snapshot and auto_quit and frame >= auto_quit - 1:
                pygame.image.save(screen, snapshot)

            try:
                if int(dut.cpu_halted.value):
                    await Timer(50, unit="ms")
                    return
            except Exception:
                pass

            if auto_quit and frame >= auto_quit:
                dut._log.info("auto-quit: moves=%d status=%d", read_moves(dut), read_status(dut))
                return

            clock_ui.tick(50)
    finally:
        pygame.quit()
