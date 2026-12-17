#!/usr/bin/env python3
"""Build the compact, defence-ready 16-bit SoC presentation (PPTX + PDF)."""

import os
import shutil
import subprocess

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(BASE, "docs")
OUT = os.path.join(DOCS, "Презентация_защита_Вариант16.pptx")
PDF = OUT.replace(".pptx", ".pdf")

NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
GRAY = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
DARK = RGBColor(0x22, 0x22, 0x22)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

page_no = 0


def new_slide(title, subtitle=None):
    global page_no
    page_no += 1
    slide = prs.slides.add_slide(BLANK)
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(12.2), Inches(0.7))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Arial"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = NAVY
    line_shape = slide.shapes.add_shape(1, Inches(0.55), Inches(1.0), Inches(12.2), Inches(0.035))
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = BLUE
    line_shape.line.fill.background()
    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.55), Inches(1.06), Inches(12.2), Inches(0.4))
        sp = sb.text_frame.paragraphs[0]
        sp.text = subtitle
        sp.font.name = "Arial"
        sp.font.size = Pt(13)
        sp.font.color.rgb = GRAY
    fb = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.5), Inches(0.25))
    fp = fb.text_frame.paragraphs[0]
    fp.text = "ВС АСОИУ · Вариант 16"
    fp.font.name = "Arial"
    fp.font.size = Pt(9)
    fp.font.color.rgb = GRAY
    nb = slide.shapes.add_textbox(Inches(12.1), Inches(7.12), Inches(0.7), Inches(0.25))
    np = nb.text_frame.paragraphs[0]
    np.text = str(page_no)
    np.alignment = PP_ALIGN.RIGHT
    np.font.name = "Arial"
    np.font.size = Pt(9)
    np.font.color.rgb = GRAY
    return slide


def textbox(slide, left, top, width, height, text, size=16, bold=False,
            color=DARK, align=PP_ALIGN.LEFT, font="Arial"):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = font
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    return box


def bullets(slide, items, left, top, width, height, size=16):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = "• " + item
        p.font.name = "Arial"
        p.font.size = Pt(size)
        p.font.color.rgb = DARK
        p.space_after = Pt(6)
    return box


def box(slide, text, left, top, width, height, size=11, bold=False,
        fill=LIGHT, font_color=DARK):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = NAVY
    shape.line.width = Pt(1.0)
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = PP_ALIGN.CENTER
    p.font.name = "Arial"
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = font_color
    return shape


def line(slide, x1, y1, x2, y2, color=BLUE, width=1.4):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1), Inches(y1), Inches(x2), Inches(y2),
    )
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    return conn


def arrow(slide, x1, y1, x2, y2, both=False, color=BLUE, width=1.4):
    conn = line(slide, x1, y1, x2, y2, color, width)
    ln = conn.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    if both:
        head = etree.SubElement(ln, qn("a:headEnd"))
        head.set("type", "triangle")
    return conn


def table(slide, data, left, top, width, height, col_widths=None, size=12):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)
    for r, row in enumerate(data):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(value)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (LIGHT if r % 2 == 0 else WHITE)
            for p in cell.text_frame.paragraphs:
                p.font.name = "Arial"
                p.font.size = Pt(size)
                p.font.bold = (r == 0)
                p.font.color.rgb = WHITE if r == 0 else DARK
                p.alignment = PP_ALIGN.CENTER if c != 1 else PP_ALIGN.LEFT
    return shape


def picture(slide, filename, left, top, width, height):
    return slide.shapes.add_picture(os.path.join(DOCS, filename), Inches(left), Inches(top),
                                    Inches(width), Inches(height))


# ---------------------------------------------------------------------------
# 1. Title
# ---------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
band = slide.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.55))
band.fill.solid()
band.fill.fore_color.rgb = NAVY
band.line.fill.background()
textbox(slide, 0.8, 0.9, 11.7, 0.5,
        "Курсовой проект по дисциплине «Вычислительные средства АСОИУ»",
        18, False, GRAY)
textbox(slide, 0.8, 1.45, 11.7, 2.1,
        "Разработка 16-разрядной системы\n"
        "на кристалле\n"
        "с аппаратным ускорителем Sokoban",
        28, True, NAVY)
textbox(slide, 0.8, 3.6, 11.7, 0.5, "Вариант № 16", 20, True, BLUE)
textbox(slide, 0.8, 4.25, 11.7, 1.2,
        "Ходина А. П. · группа ИУ5-51Б\n"
        "Руководитель: преподаватель кафедры ИУ5 Маслеников К. Ю.",
        15, False, DARK)
textbox(slide, 0.8, 6.1, 11.7, 0.4, "Защита: 17.12.2026", 14, False, GRAY)
page_no = 1

# ---------------------------------------------------------------------------
# 2. Architecture
# ---------------------------------------------------------------------------
s = new_slide("Архитектура системы",
              "Команды хранятся в ROM. Данные и устройства имеют общее адресное пространство.")
core = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2.8), Inches(1.45),
                          Inches(5.75), Inches(4.25))
core.fill.solid()
core.fill.fore_color.rgb = LIGHT
core.line.color.rgb = NAVY
core.line.width = Pt(1.3)
textbox(s, 2.95, 1.5, 3.8, 0.35, "Многоцикловое ядро", 13, True, NAVY)
box(s, "PC · IR", 3.05, 1.95, 2.45, 1.15, 13, True)
box(s, "Автомат\nуправления", 3.05, 3.55, 2.45, 1.15, 12)
box(s, "Регистры\n16 × 16, R0 = 0", 5.85, 1.95, 2.45, 1.15, 12)
box(s, "АЛУ + PUSH_LOGIC\nADD · SUB · CMP", 5.85, 3.55, 2.45, 1.15, 10)
box(s, "ROM команд\n256 × 16", 0.55, 1.95, 1.85, 1.15, 12)
box(s, "RAM данных\n256 × 16", 9.2, 1.95, 3.55, 1.15, 12)
box(s, "MMIO 0xFF00–0xFFFF\nклавиатура · экран · LED", 9.2, 3.55, 3.55, 1.15, 11)
box(s, "мост play_rtl.py ↔ терминал", 9.2, 5.1, 3.55, 0.65, 10)
arrow(s, 2.4, 2.52, 2.8, 2.52, both=True)
arrow(s, 8.55, 2.52, 9.2, 2.52, both=True)
arrow(s, 8.55, 4.12, 9.2, 4.12, both=True)
arrow(s, 10.98, 4.7, 10.98, 5.1, both=True)
arrow(s, 4.28, 3.1, 4.28, 3.55)
arrow(s, 7.08, 3.1, 7.08, 3.55, both=True)
textbox(s, 0.55, 3.35, 1.85, 0.65, "команды\n16 бит", 11, False, GRAY, PP_ALIGN.CENTER)
bullets(s, [
    "16-битные команды и данные, 16 регистров; R0 всегда равен нулю.",
    "Гарвардская память: ROM и RAM разделены, нет конфликта выборки и данных.",
    "Без конвейера и кэша: проще и надёжнее, команда занимает несколько тактов.",
    "Устройства — не отдельные команды ввода-вывода, а MMIO по адресам 0xFFxx.",
], 0.55, 5.9, 12.2, 1.1, 12)

# ---------------------------------------------------------------------------
# 3. Command execution
# ---------------------------------------------------------------------------
s = new_slide("Выполнение команды",
              "Ядро заканчивает одну команду, прежде чем начать следующую.")
boxes = [
    ("S_FETCH", "IR ← ROM[PC]:\nвыборка команды"),
    ("S_EXECUTE", "декодирование:\nАЛУ · регистры · переходы · STORE"),
    ("S_MEM_READ", "только LOAD:\nданные RAM/MMIO → Rd"),
]
xs = [0.6, 4.4, 8.2]
for (title, sub), x in zip(boxes, xs):
    box(s, f"{title}\n{sub}", x, 1.85, 3.2, 1.3, 11)
for x1, x2 in [(3.8, 4.4), (7.6, 8.2)]:
    arrow(s, x1, 2.5, x2, 2.5)
textbox(s, 8.2, 1.55, 3.2, 0.3, "только для LOAD", 10, True, BLUE, PP_ALIGN.CENTER)
# return path to FETCH (both EXECUTE and MEM_READ finish and return)
line(s, 6.0, 3.1, 6.0, 3.55)
line(s, 9.8, 3.15, 9.8, 3.55)
line(s, 2.2, 3.55, 9.8, 3.55)
arrow(s, 2.2, 3.55, 2.2, 3.15)
textbox(s, 3.7, 3.57, 4.8, 0.3, "переход к следующей команде", 10, False, GRAY, PP_ALIGN.CENTER)
bullets(s, [
    "S_FETCH читает команду из ROM по адресу PC в IR; S_EXECUTE выполняет её.",
    "S_MEM_READ — только для LOAD: дождаться данных из RAM или MMIO и записать в Rd.",
    "HALT переводит в S_HALTED; сброс rst обнуляет PC и переводит в S_FETCH.",
    "ADD и STORE — 2 такта, LOAD — 3 такта.",
], 0.65, 4.15, 12.0, 2.3, 14)

# ---------------------------------------------------------------------------
# 4. ISA
# ---------------------------------------------------------------------------
s = new_slide("Система команд",
              "16-битная команда: 4 бита — код операции, 12 бит — операнды.")
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.55), Inches(2.7), Inches(0.65))
bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
tf = bar.text_frame; p = tf.paragraphs[0]; p.text = "OpCode — 4 бита"; p.alignment = PP_ALIGN.CENTER
p.font.name = "Arial"; p.font.size = Pt(12); p.font.bold = True; p.font.color.rgb = WHITE
bar2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(3.3), Inches(1.55), Inches(9.4), Inches(0.65))
bar2.fill.solid(); bar2.fill.fore_color.rgb = LIGHT; bar2.line.color.rgb = NAVY; bar2.line.width = Pt(1)
tf = bar2.text_frame; p = tf.paragraphs[0]
p.text = "Rd · Rs1 · Rs2  /  Imm8  /  Rb + Off  /  Cond + Target  /  Sh4"
p.alignment = PP_ALIGN.CENTER; p.font.name = "Arial"; p.font.size = Pt(12); p.font.color.rgb = DARK
table(s, [
    ["Код", "Команда", "Что делает"],
    ["0x1–0x6", "ADD · SUB · AND · OR · XOR · CMP", "АЛУ, логика, сравнение; флаги Z / N"],
    ["0x7–0x8", "LDI / LDH", "Загрузка младшего / старшего байта"],
    ["0x9–0xA", "LOAD / STORE", "RAM или MMIO по адресу Rb + смещение"],
    ["0xB", "BRANCH · CALL · RET", "Переходы по флагам; R14 — адрес возврата"],
    ["0xE · 0xF", "PUSH_LOGIC, HALT · CROSS_XOR", "Ускорители; HALT кодируется как 0xE000"],
], 0.6, 2.5, 12.1, 3.1, [1.5, 4.4, 6.2], 12)
bullets(s, [
    "Форматы: R — регистры, I — Imm8, M — память, B — переход, S — сдвиг, SYS/HALT.",
    "Флаги Z/N: Z = результат 0, N = старший бит 1. CMP ставит флаги, результат не пишет.",
    "CALL сохраняет PC+1 в R14; RET возвращает PC из R14.",
    "Пример: ADD R1, R2, R3 → 0001 0001 0010 0011 = 0x1123.",
], 0.65, 5.8, 12.0, 1.35, 13)

# ---------------------------------------------------------------------------
# 5. Assembler and launch
# ---------------------------------------------------------------------------
s = new_slide("Ассемблер и запуск программы",
              "Два прохода: сначала метки, затем кодирование. Результат — .hex для ROM.")
flow = [
    ("Файл .asm", "команды и метки"),
    ("Первый проход", "метки, таблица\nсимволов, псевдоинструкции"),
    ("Второй проход", "кодирование команд\nи адресов меток"),
    ("Образ .hex", "загрузка в ROM\n+ .lst для проверки"),
]
xs = [0.55, 3.7, 6.85, 10.0]
for (title, sub), x in zip(flow, xs):
    box(s, f"{title}\n{sub}", x, 1.55, 2.75, 1.35, 11)
for x1, x2 in [(3.3, 3.7), (6.45, 6.85), (9.6, 10.0)]:
    arrow(s, x1, 2.22, x2, 2.22)
textbox(s, 0.6, 3.35, 6.1, 0.35, "Проверка и инструменты", 15, True, NAVY)
bullets(s, [
    "verify_asm: 26/26 контрольных слов, 5/5 образов прошивок.",
    "Листинг .lst: адрес, hex, двоичные биты и исходная команда.",
    "Псевдоинструкции: MOV, CLR, LI, HALT, RET, JMP и условия переходов.",
], 0.65, 3.8, 5.95, 2.1, 13)
textbox(s, 7.0, 3.35, 5.8, 0.35, "Запуск и интерактивный мост", 15, True, NAVY)
bullets(s, [
    "make play — терминал: play_rtl.py + vvp; make play_gui — cocotb + pygame.",
    "Python только передаёт клавиши и рисует кадр; инструкции исполняет RTL-модель.",
    "Клавиша → ext_key_data / strobe → MMIO[0xFF01]; UART 0xFF00 → кадр.",
], 7.0, 3.8, 5.75, 2.1, 13)
textbox(s, 0.65, 6.35, 12.0, 0.4,
        "make sim_all — все тесты · make verify_asm — проверка ассемблера", 12, True, BLUE)

# ---------------------------------------------------------------------------
# 6. Task 16 — binary search
# ---------------------------------------------------------------------------
s = new_slide("Задача № 16: бинарный поиск — оценка «3»",
              "Найти TARGET = 77 в отсортированном массиве из 16 элементов в RAM.")
bullets(s, [
    "LOW = 0, HIGH = 15; MID = (LOW + HIGH) >> 1; читаем RAM[16 + MID] и сравниваем с TARGET.",
    "77 → индекс 6; 10 → индекс 0; отсутствующее 50 → 0xFFFF. Результат пишется в RAM[1].",
    "Автотест: 3/3. На диаграмме: маркер 285 нс — чтение RAM[0x17] = 0x004D (77), это A[7].",
], 0.65, 1.5, 12.0, 1.65, 13)
picture(s, "waveform_binary_search.png", 0.65, 3.25, 12.0, 2.98)
textbox(s, 0.65, 6.42, 12.0, 0.3,
        "GTKWave: реальный VCD тестбенча tb_binary_search; окно 275–305 нс.", 10, False, GRAY)

# ---------------------------------------------------------------------------
# 7. Task 23 — washing machine
# ---------------------------------------------------------------------------
s = new_slide("Задача № 23: стиральная машина — оценка «4»",
              "FSM из пяти этапов: LED-маска, обратный отсчёт в MMIO[0xFF20], программная задержка.")
stages = [
    ("1. Залив", "LED 0x01\n3→2→1"),
    ("2. Стирка", "LED 0x02\n4→3→2→1"),
    ("3. Слив", "LED 0x04\n2→1"),
    ("4. Отжим", "LED 0x08\n3→2→1"),
    ("5. Готово", "LED 0x10\n0, HALT"),
]
xs = [0.5, 2.98, 5.46, 7.94, 10.42]
for (title, sub), x in zip(stages, xs):
    box(s, f"{title}\n{sub}", x, 1.55, 2.2, 0.95, 10)
for x in [2.7, 5.18, 7.66, 10.14]:
    textbox(s, x, 1.85, 0.28, 0.35, "→", 16, True, BLUE, PP_ALIGN.CENTER)
bullets(s, [
    "Между значениями таймера — программная задержка DELAY_STEP; в конце дисплей 0 и HALT.",
    "Тест: полный цикл + сброс на этапах 1 и 3 → 3/3. Ниже: LED 0x01→0x02, таймер 3→2→1.",
], 0.65, 2.75, 12.0, 0.9, 12.5)
picture(s, "waveform_washing_machine.png", 0.9, 3.78, 11.5, 2.85)
textbox(s, 0.65, 6.72, 12.0, 0.3,
        "GTKWave: окно 200–1300 нс, маркер 855 нс; реальные сигналы тестбенча.", 10, False, GRAY)

# ---------------------------------------------------------------------------
# 8. Task 18 — Sokoban + PUSH_LOGIC
# ---------------------------------------------------------------------------
s = new_slide("Задача № 18: Sokoban и PUSH_LOGIC — оценка «5»",
              "Поле 10×10 в RAM[0x10..0x73] как ASCII-коды; победа — ящик на цели.")
bullets(s, [
    "Поле 10×10 и переменные в RAM: позиция игрока, число ходов, статус игры. Символы: # стена, . цель, $ ящик, @ игрок.",
    "Ход: опрос клавиши → смещение −10/+10/−1/+1 → клетки c1 и c2 → PUSH_LOGIC.",
    "PUSH_LOGIC: статус 0 — нельзя, 1 — шаг, 2 — толкание. В результате: статус (2 бита) + новая клетка c2.",
    "Победа: * на клетке 37 → GAME_STATUS = 1; ящик в углу → 2. R — рестарт, Q — выход.",
    "Старт случайный: 32 комбинации от LFSR 0xFF03. Тесты: 3/3 + endgame 4/4.",
], 0.65, 1.55, 7.55, 4.6, 13)
box(s, "c1, c2 → PUSH_LOGIC → статус + новая c2", 0.65, 5.7, 7.4, 0.65, 11, True, WHITE, NAVY)
picture(s, "sokoban_gui.png", 8.65, 1.55, 3.95, 4.5)
textbox(s, 8.55, 6.15, 4.25, 0.25, "cocotb + pygame: победа за 12 ходов", 9, False, GRAY, PP_ALIGN.CENTER)

# ---------------------------------------------------------------------------
# 9. Interactive RTL bridge
# ---------------------------------------------------------------------------
s = new_slide("Интерактивный запуск на RTL-модели",
              "Тот же soc_top; Python передаёт клавиши и рисует кадр, а не эмулирует процессор.")
flow = [
    ("Клавиатура", "человек"),
    ("Мост", "play_rtl.py\nили cocotb + pygame"),
    ("RTL-модель", "vvp / Icarus\nsoc_top + прошивка"),
    ("MMIO", "0xFF01 — клавиша\n0xFF00 — UART"),
]
xs = [0.55, 3.55, 6.55, 9.55]
for (title, sub), x in zip(flow, xs):
    box(s, f"{title}\n{sub}", x, 1.55, 2.6, 1.25, 11)
for x1, x2 in [(3.15, 3.55), (6.15, 6.55), (9.15, 9.55)]:
    arrow(s, x1, 2.18, x2, 2.18)
bullets(s, [
    "Терминал (make play): tb_interactive.v ждёт ввод, когда прошивка опрашивает MMIO[0xFF02]; симуляционное время стоит. Клавиша → ext_key_data/strobe → MMIO[0xFF01].",
    "Символы из MMIO[0xFF00] (UART) → stdout → Python собирает кадр 10×10.",
    "Графика (make play_gui): cocotb + pygame читает карту из RAM[0x10..0x73] и рисует поле; тот же RTL.",
    "Python не эмулирует процессор: инструкции исполняет vvp, а мост только вводит клавиши и выводит кадр.",
], 0.65, 3.25, 12.0, 2.9, 14)
textbox(s, 0.65, 6.35, 12.0, 0.35,
        "make play — терминал · make play_gui — окно pygame", 12, True, BLUE)

# ---------------------------------------------------------------------------
# 10. Test results
# ---------------------------------------------------------------------------
s = new_slide("Результаты тестирования",
              "Все сценарии проверены на RTL-модели; каждый тест печатает пошаговый протокол.")
table(s, [
    ["Задача", "Что проверяли", "Результат"],
    ["Бинарный поиск (3)", "3 вектора: 77 → 6, 10 → 0, 50 → 0xFFFF", "3/3"],
    ["Стиральная машина (4)", "Полный цикл + сброс на этапах 1 и 3", "3/3"],
    ["Sokoban (5)", "Победа, стена, частичный маршрут", "3/3"],
    ["Sokoban endgame", "Ящик в углу, рестарт после победы/поражения", "4/4"],
    ["Интерактив", "Терминал и pygame; победа за 12 ходов", "PASS"],
    ["Ассемблер", "26 контрольных слов, 5 образов прошивок", "26/26 · 5/5"],
], 0.55, 1.55, 12.2, 4.1, [2.7, 7.1, 2.4], 12)
textbox(s, 0.65, 6.0, 12.0, 0.45,
        "make sim_all — все сценарии PASSED · make verify_asm — 26/26 и 5/5", 14, True, GREEN)
textbox(s, 0.65, 6.55, 12.0, 0.35,
        "Временные диаграммы ниже получены из реальных VCD-файлов тестбенчей.", 11, False, GRAY)

# ---------------------------------------------------------------------------
# 11. Full structural scheme
# ---------------------------------------------------------------------------
s = new_slide("Подробная структурная схема SoC")
picture(s, "architecture_variant2_slide.png", 0.68, 1.28, 11.95, 5.76)

# ---------------------------------------------------------------------------
# 12. Waveforms: binary search + washing machine
# ---------------------------------------------------------------------------
s = new_slide("Диаграммы: бинарный поиск и стиральная машина")
textbox(s, 0.65, 1.08, 12.0, 0.3,
        "Бинарный поиск: окно 275–305 нс; маркер 285 нс — mem_addr = 0x0017, mem_rdata = 0x004D (77).",
        12, True, BLUE)
picture(s, "waveform_binary_search.png", 1.55, 1.4, 10.2, 2.53)
textbox(s, 0.65, 4.0, 12.0, 0.3,
        "Стиральная машина: окно 200–1300 нс; stage_leds 0x01 → 0x02, таймер 3 → 2 → 1.",
        12, True, BLUE)
picture(s, "waveform_washing_machine.png", 1.55, 4.32, 10.2, 2.53)

# ---------------------------------------------------------------------------
# 13. Sokoban waveform
# ---------------------------------------------------------------------------
s = new_slide("Диаграмма Sokoban: приём клавиши и ход",
              "Окно 25,4–27,8 мкс; VCD записан тестбенчем tb_sokoban при make sim_all.")
picture(s, "waveform_sokoban_input.png", 0.65, 1.55, 12.0, 2.98)
bullets(s, [
    "ext_key_strobe — импульс нажатия; key_available — готовность клавиши в MMIO.",
    "ext_moves_count 0 → 1 после обработки хода; push_logic_res — результат PUSH_LOGIC.",
    "Маркер 27,425 мкс; реальные сигналы RTL, снимок GTKWave 3.3.116.",
    "Полный прогон: 3/3 + endgame 4/4; интерактивная победа за 12 ходов.",
], 0.65, 4.75, 12.0, 2.1, 13)

# ---------------------------------------------------------------------------
# Speaker notes
# ---------------------------------------------------------------------------
NOTES = [
    "Представьтесь: Ходина А. П., ИУ5-51Б, вариант 16. Тема — 16-разрядная SoC на Verilog с собственным ассемблером, ускорителем PUSH_LOGIC и игрой Sokoban.",
    "Архитектура: гарвардская память, ROM и RAM по 256×16, 16 регистров по 16 бит, R0 = 0, MMIO по 0xFFxx. Ядро многоциклическое, без конвейера и кэша.",
    "FSM: FETCH читает ROM[PC] в IR, EXECUTE выполняет команду, MEM_READ нужен только LOAD, HALT переводит в HALTED. ADD/STORE — 2 такта, LOAD — 3.",
    "Команда 16 бит: 4 бита OpCode + 12 бит операндов. Форматы R/I/M/B/S/SYS; флаги Z/N; CALL сохраняет PC+1 в R14, RET возвращает. HALT = 0xE000.",
    "Ассемблер двухпроходный: метки и псевдоинструкции, затем кодирование. Выход .hex и .lst; проверка 26/26 + 5/5. В интерактиве Python — только мост, инструкции исполняет vvp.",
    "Задача 16: бинарный поиск в массиве из 16 элементов. LOW/HIGH/MID, сравнение A[MID] с TARGET, результат RAM[1]. Тесты 3/3; на диаграмме чтение A[7]=77.",
    "Задача 23: пять этапов стиральной машины, LED-маски 0x01..0x10, вывод чисел в 0xFF20 и DELAY_STEP. Тесты: полный цикл и сбросы — 3/3.",
    "Задача 18: Sokoban 10×10 в RAM[0x10..0x73], ASCII-коды. Ход: опрос клавиатуры, смещение, c1/c2, PUSH_LOGIC. Победа/поражение, рестарт R. Тесты 3/3 + 4/4.",
    "Интерактивный мост: make play запускает play_rtl.py и vvp с tb_interactive.v; тестбенч ждёт клавишу на 0xFF02, UART 0xFF00 выводит кадр. make play_gui — cocotb + pygame, та же RTL-модель.",
    "Результаты: 3/3, 3/3, 3/3 + 4/4, интерактивные PASS, verify_asm 26/26 и 5/5. make sim_all — все сценарии PASSED.",
    "Полная структурная схема SoC: ядро, память, MMIO и мост к терминалу. Схема в приложении/отчете; на слайде — для вопросов по деталям.",
    "GTKWave: реальные VCD тестбенчей. Бинарный поиск — чтение 0x004D=77 по адресу 0x17; стиральная машина — смена LED этапов и таймер 3→2→1.",
    "Sokoban: импульс ext_key_strobe, флаг key_available, счётчик ходов 0→1 и результат PUSH_LOGIC. Полный тест: 3/3 + 4/4, победа за 12 ходов.",
]
for slide, note in zip(prs.slides, NOTES):
    slide.notes_slide.notes_text_frame.text = note

prs.save(OUT)
print("PPTX saved:", OUT)

try:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", DOCS, OUT],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF saved:", PDF)
    for dest in (os.path.expanduser("~/Desktop/Презентация_защита_Вариант16.pdf"),
                 os.path.expanduser("~/асоиу/Презентация_защита_Вариант16.pdf")):
        shutil.copy2(PDF, dest)
        print("Copied:", dest)
except Exception as exc:
    print("PDF conversion failed:", exc)
