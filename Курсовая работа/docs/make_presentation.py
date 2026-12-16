#!/usr/bin/env python3
"""Build the 16-bit SoC defence presentation (PPTX + PDF)."""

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
OUT = os.path.join(BASE, "docs", "Презентация_защита_Вариант16.pptx")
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
    # title
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(12.2), Inches(0.7))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Arial"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = NAVY
    # accent line
    line = slide.shapes.add_shape(1, Inches(0.55), Inches(1.0), Inches(12.2), Inches(0.035))
    line.fill.solid()
    line.fill.fore_color.rgb = BLUE
    line.line.fill.background()
    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.55), Inches(1.06), Inches(12.2), Inches(0.4))
        sp = sb.text_frame.paragraphs[0]
        sp.text = subtitle
        sp.font.name = "Arial"
        sp.font.size = Pt(13)
        sp.font.color.rgb = GRAY
    # footer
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
        if isinstance(item, tuple):
            level, text = item
        else:
            level, text = 0, item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = ("• " if level == 0 else "– ") + text
        p.level = level
        p.font.name = "Arial"
        p.font.size = Pt(size if level == 0 else size - 2)
        p.font.color.rgb = DARK
        p.space_after = Pt(5)
    return box


def code(slide, left, top, width, height, text, size=11):
    shape = slide.shapes.add_shape(1, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT
    shape.line.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.12)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.06)
    tf.margin_bottom = Inches(0.04)
    first = True
    for line in text.splitlines():
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = line if line else " "
        p.alignment = PP_ALIGN.LEFT
        p.font.name = "Courier New"
        p.font.size = Pt(size)
        p.font.color.rgb = DARK
        p.space_after = Pt(0)
    return shape


def box(slide, text, left, top, width, height, size=11, bold=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT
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
    p.font.color.rgb = DARK
    return shape


def arrow(slide, x1, y1, x2, y2, both=False, color=BLUE, width=1.4):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1), Inches(y1), Inches(x2), Inches(y2),
    )
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    if both:
        head = etree.SubElement(ln, qn("a:headEnd"))
        head.set("type", "triangle")
    return conn


def table(slide, data, left, top, width, height, col_widths=None, size=11):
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
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.04)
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
                p.alignment = PP_ALIGN.CENTER
    return shape


# ---------------------------------------------------------------------------
# 1. Title
# ---------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
# top band
band = slide.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.55))
band.fill.solid(); band.fill.fore_color.rgb = NAVY; band.line.fill.background()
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
# 2. Task
# ---------------------------------------------------------------------------
s = new_slide("Задание варианта № 16: три уровня")
table(s, [
    ["Уровень", "Задача", "Что сделано", "Проверка"],
    ["«3»", "№ 16. Бинарный поиск", "Поиск в массиве из 16 элементов в RAM", "3/3 сценария"],
    ["«4»", "№ 23. Стиральная машина", "FSM: 5 этапов, LEDs, таймер, MMIO", "3/3 сценария"],
    ["«5»", "№ 18. Sokoban", "Поле 10×10, PUSH_LOGIC, интерактивная игра", "3/3 + 4/4"],
], 0.7, 1.5, 11.9, 3.4, [1.3, 3.5, 5.2, 1.9], 14)
textbox(s, 0.7, 5.3, 11.9, 0.9,
        "Все три задания выполнены и проверены на RTL-модели. "
        "Плюс собственный ассемблер и интерактивный мост «терминал — Verilog».",
        16, True, GREEN)

# ---------------------------------------------------------------------------
# 2.5 Overview: how everything works together
# ---------------------------------------------------------------------------
s = new_slide("Как всё работает: общая картина")
flow = [
    ("1. Программа\nasm/*.asm", "текст: команды,\nметки, комментарии"),
    ("2. Ассемблер\nassembler.py", "два прохода:\nтекст → .hex"),
    ("3. ROM\n256 × 16", "команды лежат\nв памяти команд"),
    ("4. Процессор\nPC → IR → АЛУ", "читает ROM,\nпишет RAM/MMIO"),
    ("5. Результат", "PASSED в тесте\nили ход в игре"),
]
xs = [0.45, 2.95, 5.45, 7.95, 10.45]
for (title, sub), x in zip(flow, xs):
    box(s, title, x, 1.35, 2.25, 0.85, 12, True)
    textbox(s, x, 2.25, 2.25, 0.55, sub, 10, False, GRAY, PP_ALIGN.CENTER)
for x in [2.72, 5.22, 7.72, 10.22]:
    textbox(s, x, 1.55, 0.25, 0.4, "→", 18, True, BLUE)
bullets(s, [
    "Verilog (RTL) — это описание схемы. Icarus Verilog (vvp) исполняет её так, как работало бы железо.",
    "Программа — последовательность 16-битных команд в ROM. Процессор выбирает команду по PC и выполняет её.",
    "Данные лежат в RAM; устройства (клавиатура, экран, LED, таймер) — это регистры MMIO по адресам 0xFFxx.",
    "Testbench подаёт сигналы и сам проверяет ответ. В игре клавиши подаёт человек, но инструкции всё равно исполняет RTL-модель.",
], 0.6, 3.0, 12.1, 2.6, 13)
textbox(s, 0.6, 4.75, 12.1, 0.7,
        "Главная мысль: .asm — программа; ассемблер — переводчик; Verilog — процессор; "
        "testbench и мост — способы запустить и проверить.",
        13, True, BLUE)

# ---------------------------------------------------------------------------
# 2.6 Mini glossary
# ---------------------------------------------------------------------------
s = new_slide("Мини-словарь: без чего не понять доклад")
table(s, [
    ["Термин", "Простыми словами"],
    ["RTL / Verilog", "Описание цифровой схемы текстом. Icarus Verilog (vvp) исполняет это описание."],
    ["ISA", "Система команд: полный список операций, которые понимает процессор."],
    ["ROM и RAM", "ROM — память команд; RAM — память данных (переменные, массив, карта игры)."],
    ["MMIO", "Регистры устройств по адресам 0xFFxx: клавиатура, экран, LED, таймер."],
    ["FSM", "Конечный автомат: состояния процессора — выборка, исполнение, чтение памяти, останов."],
    ["Testbench", "Verilog-файл, который подаёт сигналы, ждёт такты и проверяет результат."],
    ["Ассемблер", "Переводчик текста .asm в машинные 16-битные слова .hex."],
    ["RTL и Python", "В игре RTL исполняет vvp; Python в мосте только передаёт клавиши и рисует кадр."],
], 0.6, 1.35, 12.1, 4.9, [2.5, 9.6], 11)

# ---------------------------------------------------------------------------
# 3. Architecture
# ---------------------------------------------------------------------------
s = new_slide("Архитектура SoC")

outer = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.35),
                           Inches(8.2), Inches(4.15))
outer.fill.background()
outer.line.color.rgb = NAVY
outer.line.width = Pt(1.2)
textbox(s, 0.75, 1.4, 3.0, 0.3, "cpu_core", 12, True, NAVY)
box(s, "PC · IR", 0.8, 1.9, 2.0, 0.9)
box(s, "Регистры\n16 × 16", 3.0, 1.9, 2.2, 0.9)
box(s, "АЛУ + PUSH_LOGIC\nADD · SUB · CMP · логика", 5.6, 1.9, 2.8, 0.9, 10)
box(s, "Автомат\nуправления", 0.8, 3.3, 2.6, 1.1)
box(s, "флаги Z / N", 5.6, 3.3, 2.8, 1.1)
box(s, "ROM команд\n256 × 16", 9.2, 1.6, 3.5, 1.0)
box(s, "RAM данных\n256 × 16", 9.2, 2.8, 3.5, 1.0)
box(s, "MMIO 0xFF00–0xFFFF\nклавиатура · экран · LED", 9.2, 4.1, 3.5, 1.2, 10)
box(s, "мост play_rtl.py\nUART/MMIO ↔ терминал", 5.6, 5.75, 3.3, 0.7, 9)
box(s, "терминал: клавиатура / экран", 9.2, 5.75, 3.5, 0.7, 10)
# внутренние связи процессорного ядра
arrow(s, 1.8, 2.8, 1.8, 3.3)              # PC/IR -> автомат управления
arrow(s, 5.2, 2.35, 5.6, 2.35, both=True) # регистры <-> АЛУ
arrow(s, 7.0, 2.8, 7.0, 3.3)              # АЛУ -> флаги
arrow(s, 5.6, 3.85, 3.4, 3.85)            # флаги -> автомат управления
arrow(s, 2.55, 3.3, 4.15, 2.8)            # управление -> регистры
arrow(s, 3.1, 3.3, 6.5, 2.8)              # управление -> АЛУ
# внешние связи
arrow(s, 8.75, 2.1, 9.2, 2.1, both=True)
arrow(s, 8.75, 3.3, 9.2, 3.3, both=True)
arrow(s, 8.75, 4.7, 9.2, 4.7, both=True)
arrow(s, 7.25, 5.5, 7.25, 5.75, both=True)  # ядро/MMIO <-> мост
arrow(s, 8.9, 6.1, 9.2, 6.1, both=True)
textbox(s, 0.8, 4.65, 7.6, 0.4,
        "сигналы управления: регистры · АЛУ · память/MMIO",
        10, True, BLUE)
textbox(s, 0.6, 6.55, 12.1, 0.5,
        "PC адресует ROM, команда идёт в IR; автомат управления задаёт операции АЛУ, "
        "доступ к регистрам и памяти/MMIO; флаги Z/N возвращаются в автомат.",
        11, False, GRAY)

# ---------------------------------------------------------------------------
# 3.5 Core / FSM
# ---------------------------------------------------------------------------
s = new_slide("Как процессор выполняет команду")
table(s, [
    ["Состояние", "Что происходит", "Куда дальше"],
    ["S_FETCH", "IR ← ROM[PC]: взяли команду из памяти команд", "S_EXECUTE"],
    ["S_EXECUTE", "Декодировали команду: АЛУ, регистры, переход или STORE", "S_FETCH / S_MEM_READ / S_HALTED"],
    ["S_MEM_READ", "Ждём данные из RAM/MMIO и записываем в Rd", "S_FETCH"],
    ["S_HALTED", "Процессор остановлен: HALT", "—"],
], 0.6, 1.45, 7.4, 3.3, [1.5, 4.0, 1.9], 11.5)
bullets(s, [
    "PC — счётчик команд; IR — текущая команда; регистровый файл — 16 регистров",
    "АЛУ считает; FSM решает, что делать на каждом такте",
    "Адрес данных = [Rb] + 4-битное смещение",
    "Без конвейера и кэша: проще и надёжнее, но команда занимает несколько тактов",
], 8.2, 1.55, 4.6, 4.2, 12)
textbox(s, 0.6, 5.25, 12.0, 0.7,
        "Пример: LOAD — три шага (FETCH → EXECUTE → MEM_READ), ADD — два шага. "
        "Такт задаёт общий clk; сброс переводит PC в 0.", 12, False, GRAY)

# ---------------------------------------------------------------------------
# 4. ISA: registers, formats, flags
# ---------------------------------------------------------------------------
s = new_slide("Система команд: регистры, форматы, флаги")
bullets(s, [
    "16 регистров по 16 бит; R0 всегда равен 0",
    "R1–R10 — рабочие; R11 — база MMIO; R14 — адрес возврата CALL",
    "PC — 8 бит (ROM 256 команд); RAM — 256 слов 0x0000–0x00FF; MMIO — 0xFF00–0xFFFF",
    "Флаги: Z = результат 0, N = старший бит 1",
    "Флаги ставят АЛУ, CMP, сдвиги и PUSH_LOGIC; LOAD/STORE и переходы их не меняют",
    "Адрес данных: [Rb] + смещение 0..15",
], 0.55, 1.35, 6.1, 4.9, 12)
table(s, [
    ["Формат", "Как разбиты 16 бит", "Для чего"],
    ["R", "Код 4 · Rd 4 · Rs1 4 · Rs2 4", "ADD, SUB, AND, OR, XOR, CMP, PUSH_LOGIC, CROSS_XOR"],
    ["I", "Код 4 · Rd 4 · Imm8 8", "LDI, LDH"],
    ["M", "Код 4 · Rd/Rs 4 · Rb 4 · Off 4", "LOAD, STORE"],
    ["B", "Код 4 · Cond 4 · Target 8", "BRANCH, CALL, RET"],
    ["S", "Код 4 · Rd 4 · Rs1 4 · Sh4 4", "SHL, SHR"],
    ["SYS/HALT", "0xE · Rd=0 · Imm8", "HALT (SYS 0)"],
], 6.8, 1.35, 5.9, 4.2, [0.85, 2.35, 2.7], 10)
textbox(s, 6.8, 5.75, 5.9, 0.9,
        "Пример: ADD R1, R2, R3 → 0001 0001 0010 0011 = 0x1123.\n"
        "0xE — это PUSH_LOGIC или HALT (HALT при Rd=R0 и Imm8=0x00/0xFF).",
        10.5, True, BLUE)

# ---------------------------------------------------------------------------
# 5. ISA: arithmetic / logic / constants
# ---------------------------------------------------------------------------
s = new_slide("Система команд: арифметика, логика, константы")
table(s, [
    ["Код", "Формат", "Команда", "Что делает"],
    ["0x0", "—", "NOP", "Ничего не делает; PC ← PC + 1"],
    ["0x1", "R", "ADD Rd, Rs1, Rs2", "Rd = Rs1 + Rs2; обновляет Z/N"],
    ["0x2", "R", "SUB Rd, Rs1, Rs2", "Rd = Rs1 − Rs2; обновляет Z/N"],
    ["0x3", "R", "AND Rd, Rs1, Rs2", "Rd = Rs1 & Rs2; обновляет Z/N"],
    ["0x4", "R", "OR Rd, Rs1, Rs2", "Rd = Rs1 | Rs2; обновляет Z/N"],
    ["0x5", "R", "XOR Rd, Rs1, Rs2", "Rd = Rs1 ^ Rs2; обновляет Z/N"],
    ["0x6", "R", "CMP Rs1, Rs2", "Сравнивает Rs1 и Rs2; ставит Z/N, Rd не меняется"],
    ["0x7", "I", "LDI Rd, Imm8", "Загружает младший байт: Rd = Imm8"],
    ["0x8", "I", "LDH Rd, Imm8", "Загружает старший байт; младший байт сохраняется"],
], 0.65, 1.3, 12.0, 4.65, [0.7, 0.8, 2.4, 8.1], 11.5)
textbox(s, 0.65, 6.05, 12.0, 0.8,
        "Rd — куда записать результат, Rs1/Rs2 — откуда взять.\n"
        "Псевдоинструкции: MOV Rd,Rs → ADD Rd,Rs,R0; CLR Rd → ADD Rd,R0,R0; "
        "LI Rd,Imm16 → LDI + LDH (1–2 слова).", 11, True, BLUE)

# ---------------------------------------------------------------------------
# 6. ISA: memory / shifts / branches
# ---------------------------------------------------------------------------
s = new_slide("Система команд: память, сдвиги, переходы")
table(s, [
    ["Код", "Формат", "Команда", "Что делает"],
    ["0x9", "M", "LOAD Rd, [Rb+Off]", "Rd ← память[Rb+Off]; может читать RAM или MMIO"],
    ["0xA", "M", "STORE Rs, [Rb+Off]", "память[Rb+Off] ← Rs"],
    ["0xB", "B", "BRANCH Cond, Target", "Переход по условию; Target — адрес команды в ROM"],
    ["0xC", "S", "SHL Rd, Rs1, Imm4", "Сдвиг влево на Imm4 бит; обновляет Z/N"],
    ["0xD", "S", "SHR Rd, Rs1, Imm4", "Сдвиг вправо на Imm4 бит; обновляет Z/N"],
], 0.6, 1.3, 7.3, 3.15, [0.7, 0.75, 2.1, 3.75], 10.5)
table(s, [
    ["Cond", "Команда", "Условие"],
    ["0x0", "BEQ / JZ", "Z = 1 (равно)"],
    ["0x1", "BNE / JNZ", "Z = 0 (не равно)"],
    ["0x2", "BLT / JLT", "N = 1 (меньше)"],
    ["0x3", "BGE / JGE", "N = 0 (больше/равно)"],
    ["0x4", "JMP", "всегда"],
    ["0x5", "CALL", "R14 ← PC+1; PC ← Target"],
    ["0x6", "RET", "PC ← R14"],
], 8.1, 1.3, 4.6, 4.3, [0.65, 1.45, 2.5], 10)
bullets(s, [
    "LOAD — 3 такта: FETCH, EXECUTE, MEM_READ; STORE — 2 такта",
    "CMP ставит Z и N; условные переходы смотрят на эти флаги",
    "CALL сохраняет PC+1 в R14; RET возвращает PC из R14",
], 0.6, 4.75, 7.2, 1.7, 11)

# ---------------------------------------------------------------------------
# 7. ISA: accelerators / HALT / pseudo
# ---------------------------------------------------------------------------
s = new_slide("Система команд: ускорители, HALT, псевдоинструкции")
table(s, [
    ["Код", "Формат", "Команда", "Что делает"],
    ["0xE", "R", "PUSH_LOGIC Rd, Rs1, Rs2", "Проверяет ход в Sokoban: две клетки → статус и новая клетка"],
    ["0xE", "SYS", "HALT (SYS 0 = 0xE000)", "Останавливает процессор (Rd = R0 и Imm8 = 0x00/0xFF)"],
    ["0xF", "R", "CROSS_XOR Rd, Rs1, Rs2", "Дополнительный ускоритель Lights Out (крестовая XOR-маска)"],
], 0.6, 1.3, 12.0, 1.85, [0.7, 0.8, 2.9, 7.6], 10.5)
bullets(s, [
    "PUSH_LOGIC получает c1 — клетку перед игроком и c2 — клетку за ящиком",
    "Ответ: статус (0 — нельзя, 1 — шаг, 2 — толкание) и новая клетка c2",
    "Клетку игрока c1 прошивка обновляет сама",
    "CROSS_XOR: вход — строка 5 бит, координаты X/Y и номер строки; выход — строка после XOR-маски",
], 0.6, 3.35, 7.2, 3.1, 11)
bullets(s, [
    "MOV Rd,Rs → ADD Rd,Rs,R0",
    "CLR Rd → ADD Rd,R0,R0",
    "LI Rd,Imm16 → LDI + LDH (1–2 слова)",
    "HALT → SYS 0; RET → BRANCH 6,0",
    "Bcc: BEQ/JZ, BNE/JNZ, BLT/JLT, BGE/JGE, JMP, CALL",
    "Метки и комментарии: //, ;, #",
], 8.1, 3.35, 4.6, 3.1, 10.5)

# ---------------------------------------------------------------------------
# 8. Memory / MMIO
# ---------------------------------------------------------------------------
s = new_slide("Память и MMIO")
table(s, [
    ["Адрес", "Назначение"],
    ["0x0000–0x00FF", "RAM: переменные, массив, поле Sokoban"],
    ["0xFF00", "UART_TX — вывод символа"],
    ["0xFF01 / 0xFF02", "KEY_DATA / KEY_STATUS"],
    ["0xFF03", "RNG (LFSR) — случайный старт Sokoban"],
    ["0xFF10–0xFF14", "LED0–LED4 (этапы)"],
    ["0xFF16 / 0xFF17", "MOVE_COUNTER / GAME_STATUS"],
    ["0xFF20", "TIMER / числовой дисплей"],
    ["0xFFFE / 0xFFFF", "CYCLE_TIMER / HALT_SIM"],
], 0.6, 1.45, 7.2, 4.6, [3.0, 4.0], 12)
bullets(s, [
    "LOAD/STORE обращаются к памяти по адресу в регистре + смещение",
    "Адрес 0x00xx — это RAM, адрес 0xFFxx — регистр устройства",
    "Записал символ в 0xFF00 — он ушёл на экран; прочитал 0xFF01 — получил клавишу",
    "Всё, что видит игра, — значения регистров MMIO",
], 8.1, 1.6, 4.6, 4.2, 13)

# ---------------------------------------------------------------------------
# 7. PUSH_LOGIC
# ---------------------------------------------------------------------------
s = new_slide("Аппаратный ускоритель PUSH_LOGIC")
bullets(s, [
    "Вход: c1 — клетка перед игроком, c2 — за ящиком",
    "c1 свободна → статус 1, обычный шаг",
    "c1 — ящик и c2 свободна → статус 2, толкание",
    "Иначе → статус 0, ход запрещён",
    "В результате: новая клетка c2 и статус (младшие 2 бита)",
], 0.6, 1.45, 6.4, 4.4, 14)
code(s, 7.2, 1.45, 5.5, 3.7,
     "if c1_walkable:\n"
     "    status = 1   # шаг\n"
     "elif c1_is_box and c2_is_free:\n"
     "    status = 2   # толкание\n"
     "else:\n"
     "    status = 0   # нельзя\n"
     "result = (new_c2, status)", 10)
textbox(s, 0.6, 5.8, 12.0, 0.8,
        "Сам блок комбинационный: проверка за 1 такт. "
        "Команда проходит выборку и исполнение в автомате управления.", 12, False, GRAY)

# ---------------------------------------------------------------------------
# 8. Toolchain
# ---------------------------------------------------------------------------
s = new_slide("Инструментарий: двухпроходный ассемблер")
bullets(s, [
    "Первый проход: метки, комментарии, таблица символов",
    "Второй проход: кодирование команд и подстановка адресов",
    "Псевдоинструкции: MOV, CLR, LI, HALT, JMP, RET",
    "Выход: .hex для $readmemh и .lst для проверки",
], 0.6, 1.45, 6.1, 4.6, 14)
code(s, 6.9, 1.45, 5.8, 2.6,
     "[05]  6032  CMP  R3, R2\n"
     "[06]  B214  BLT  NOT_FOUND\n"
     "[07]  1423  ADD  R4, R2, R3\n"
     "[08]  D441  SHR  R4, R4, 1", 11)
textbox(s, 6.9, 4.3, 5.8, 0.8,
        "python3 toolchain/assembler.py asm/grade3_binary_search.asm ...",
        10, False, GRAY, font="Courier New")

# ---------------------------------------------------------------------------
# 9. Binary search
# ---------------------------------------------------------------------------
s = new_slide("Задача № 16: бинарный поиск")
textbox(s, 0.6, 1.35, 12.2, 0.6,
        "До: A = [10, 20, 35, 42, 55, 68, 77, 89, 99, 120, 150, 200, 310, 450, 500, 999], TARGET = 77",
        12, False)
table(s, [
    ["Шаг", "LOW", "HIGH", "MID", "A[MID]", "Решение"],
    ["1", "0", "15", "7", "89", "77 < 89 → HIGH = 6"],
    ["2", "0", "6", "3", "42", "77 > 42 → LOW = 4"],
    ["3", "4", "6", "5", "68", "77 > 68 → LOW = 6"],
    ["4", "6", "6", "6", "77", "77 = 77 → FOUND"],
], 0.6, 2.1, 12.1, 2.5, [1.0, 1.2, 1.2, 1.2, 2.0, 5.0], 12)
textbox(s, 0.6, 5.1, 12.0, 0.9,
        "После: RAM[0x01] = 6, HALT. Для отсутствующего 50: HIGH < LOW → 0xFFFF.",
        15, True, GREEN)
textbox(s, 0.6, 5.9, 12.0, 0.5,
        "Проверка: 3 вектора (77, 10, 50) — 3/3 PASSED.", 13, False, GRAY)

# ---------------------------------------------------------------------------
# 10. Washing machine
# ---------------------------------------------------------------------------
s = new_slide("Задача № 23: контроллер стиральной машины")
table(s, [
    ["Этап", "Режим", "LED", "Таймер"],
    ["1", "Залив воды", "0x01", "3 → 2 → 1"],
    ["2", "Стирка", "0x02", "4 → 3 → 2 → 1"],
    ["3", "Слив", "0x04", "2 → 1"],
    ["4", "Отжим", "0x08", "3 → 2 → 1"],
    ["5", "Готовность", "0x10", "0, HALT"],
], 0.6, 1.5, 7.6, 3.6, [1.1, 2.7, 1.5, 2.3], 13)
bullets(s, [
    "До: LED = 0x00, таймер = 0",
    "Каждый этап выставляет свою маску LED",
    "Таймер идёт 3→2→1 или 4→3→2→1",
    "Сброс на этапе 3 → LED = 0 → цикл заново",
], 8.4, 1.6, 4.4, 4.0, 14)
textbox(s, 0.7, 5.5, 12.0, 0.7,
        "После: LED = 0x10, таймер = 0, HALT. Проверка: 3/3 сценария.", 15, True, GREEN)

# ---------------------------------------------------------------------------
# 11. Sokoban
# ---------------------------------------------------------------------------
s = new_slide("Задача № 18: Sokoban и PUSH_LOGIC")
before = [
    "##########",
    "#·@······#",
    "#··##····#",
    "#··##··.·#",
    "#········#",
    "#···$····#",
    "#··##····#",
    "#··##····#",
    "#········#",
    "##########",
]
after = [
    "##########",
    "#········#",
    "#··##····#",
    "#··##··*·#",
    "#······@·#",
    "#········#",
    "#··##····#",
    "#··##····#",
    "#········#",
    "##########",
]
code(s, 0.5, 1.35, 2.7, 3.25, "\n".join(before), 12)
textbox(s, 0.5, 4.7, 2.7, 0.3, "До: ходов 0", 11, True)
code(s, 3.4, 1.35, 2.7, 3.25, "\n".join(after), 12)
textbox(s, 3.4, 4.7, 2.7, 0.3, "После: ходов 12, победа", 11, True)
table(s, [
    ["Ходы", "Клавиши", "Что произошло"],
    ["1–4", "s", "спуск по левому коридору"],
    ["5", "d", "подошёл к ящику"],
    ["6–8", "d d d", "толчки вправо"],
    ["9–10", "s d", "обход и позиция под ящиком"],
    ["11–12", "w w", "толчки вверх, ящик на цели"],
], 6.4, 1.4, 6.8, 3.3, [1.2, 1.5, 4.1], 11)
textbox(s, 0.5, 5.4, 12.2, 0.55,
        "На ходах 6–8 и 11–12 работает PUSH_LOGIC. Победа: '*' и GAME_STATUS = 1. "
        "Проигрыш: ящик в углу → GAME_STATUS = 2.", 12, True, GREEN)
textbox(s, 0.5, 6.0, 12.2, 0.75,
        "В обоих случаях: «ВЫ ВЫИГРАЛИ!» / «ВЫ ПРОИГРАЛИ!» и выбор: "
        "R — начать сначала, Q — выйти. Старт случайный: игрок 11..18, ящик 54..57. "
        "Тесты: 3/3 + endgame 4/4.", 11, False, DARK)

# ---------------------------------------------------------------------------
# 12. Bridge
# ---------------------------------------------------------------------------
s = new_slide("Интерактивный мост к RTL")
code(s, 0.6, 1.4, 12.0, 2.2,
     "клавиатура → play_rtl.py → stdin → tb_interactive.v\n"
     "                                      ↓\n"
     "                         ext_key_data / ext_key_strobe\n"
     "                                      ↓\n"
     "                         cpu_core → MMIO[0xFF01]\n"
     "UART MMIO[0xFF00] → play_rtl.py → кадр 10×10 в терминале", 11)
bullets(s, [
    "Терминал: клавиша → play_rtl.py → tb_interactive.v → MMIO[0xFF01]",
    "Символы из UART MMIO[0xFF00] → play_rtl.py → кадр 10×10 в терминале",
    "Python только передаёт клавиши и рисует кадр; инструкции исполняет vvp",
    "Второй вариант — cocotb + pygame: та же RTL-модель, но окно с картой",
], 0.6, 3.9, 12.0, 2.0, 13)
textbox(s, 0.6, 6.1, 12.0, 0.4,
        "make play  — терминал     |     make play_gui — окно pygame",
        15, True, BLUE)

# ---------------------------------------------------------------------------
# 13. Graphical bridge
# ---------------------------------------------------------------------------
s = new_slide("Графический мост: cocotb + pygame")
s.shapes.add_picture(os.path.join(BASE, "docs", "sokoban_gui.png"),
                     Inches(0.45), Inches(1.25), width=Inches(5.5))
bullets(s, [
    "Окно pygame, а не терминал",
    "cocotb запускает тот же soc_top через Icarus",
    "Карта читается из RAM[0x10..0x73]",
    "Нажатия → ext_key_data / ext_key_strobe",
    "make setup_gui → make play_gui",
], 6.4, 1.4, 6.3, 3.6, 14)
textbox(s, 6.4, 5.2, 6.3, 0.5,
        "Проверено: 12 ходов, GAME_STATUS = 1", 14, True, GREEN)

# ---------------------------------------------------------------------------
# 13. Test results
# ---------------------------------------------------------------------------
s = new_slide("Результаты тестирования")
table(s, [
    ["Задача", "Команда", "Результат"],
    ["Бинарный поиск", "make sim_grade3", "3/3: 77→6, 10→0, 50→0xFFFF"],
    ["Стиральная машина", "make sim_grade4", "3/3: полный цикл + 2 сброса"],
    ["Sokoban", "make sim_grade5", "3/3 + endgame 4/4"],
    ["Интерактивно (терминал)", "make play", "Победа за 12 ходов, Q — HALT"],
    ["Интерактивно (cocotb)", "make play_gui", "Окно pygame, победа за 12 ходов"],
], 0.6, 1.4, 10.8, 3.2, [3.4, 3.0, 4.4], 11)
textbox(s, 0.6, 4.6, 12.0, 0.6,
        "Каждый тестбенч печатает шаги: LOW/HIGH/MID, stage/LED/timer, key/pos/moves.",
        13, False, GRAY)
textbox(s, 0.6, 5.2, 12.0, 0.4,
        "make sim_all — все сценарии PASSED", 15, True, GREEN)
code(s, 0.6, 5.65, 12.0, 1.2,
     "LOW=0 HIGH=15 MID=7 A[MID]=89      stage 2: WASH, LED=0x02, timer=4\n"
     "key 's': pos=22, moves=1, won=0   key 'w' in wall: pos=12, moves=0", 10)

# ---------------------------------------------------------------------------
# 14. GTKWave screenshots: binary search and washing machine
# ---------------------------------------------------------------------------
s = new_slide("GTKWave: бинарный поиск и стиральная машина")
s.shapes.add_picture(os.path.join(BASE, "docs", "waveform_binary_search.png"),
                     Inches(0.4), Inches(1.25), width=Inches(7.8))
s.shapes.add_picture(os.path.join(BASE, "docs", "waveform_washing_machine.png"),
                     Inches(0.4), Inches(3.35), width=Inches(7.8))
bullets(s, [
    "Источник: собственные VCD из Icarus Verilog; снимки окна GTKWave 3.3.116",
    "Binary: окно 275–305 нс, маркер 285 нс — clk, PC, state, mem_re/we, адрес",
    "Washing: окно 200–1300 нс, маркер 855 нс — stage_leds 1→2, timer 3→2→1",
    "Это реальные сигналы RTL, а не нарисованные графики; VCD создают тестбенчи",
], 8.35, 1.35, 4.5, 4.8, 11.5)

# ---------------------------------------------------------------------------
# 15. GTKWave screenshot: Sokoban input
# ---------------------------------------------------------------------------
s = new_slide("GTKWave: Sokoban — приём клавиши и ход")
s.shapes.add_picture(os.path.join(BASE, "docs", "waveform_sokoban_input.png"),
                     Inches(0.4), Inches(1.35), width=Inches(7.8))
code(s, 0.4, 3.55, 7.8, 1.5,
     "make sim_all\n"
     "gtkwave -a sim/wave_sokoban.gtkw\n"
     "Окно 25.4–27.8 мкс; маркер 27.425 мкс", 11)
bullets(s, [
    "ext_key_strobe — импульс нажатия",
    "key_available — флаг готовности клавиши в MMIO",
    "ext_moves_count: 0 → 1 после обработки хода",
    "push_logic_res — результат PUSH_LOGIC; game_won = 0",
], 8.35, 1.4, 4.5, 4.6, 11.5)
textbox(s, 8.35, 5.65, 4.5, 0.9,
        "Все диаграммы — собственные прогоны RTL; "
        "VCD создаются тестбенчами при make sim_all.", 10.5, True, BLUE)

# ---------------------------------------------------------------------------
# 16. Conclusions
# ---------------------------------------------------------------------------
s = new_slide("Выводы")
bullets(s, [
    "Спроектирована 16-разрядная SoC на Verilog",
    "Собственная ISA, память, MMIO и ассемблер",
    "Реализованы все три задачи варианта № 16",
    "PUSH_LOGIC ускоряет проверку хода Sokoban",
    "Интерактивная игра идёт на настоящей RTL-модели",
    "Проверено по три сценария на задачу",
], 0.7, 1.5, 7.2, 4.6, 16)
code(s, 8.2, 1.5, 4.5, 2.4,
     "Ограничения:\n"
     "• без конвейера и кэша\n"
     "• LUT/FF и Fmax — оценка\n"
     "• 3 сценария, не полный перебор", 12)

# ---------------------------------------------------------------------------
# 15. Q&A
# ---------------------------------------------------------------------------
s = new_slide("Вопросы, к которым готовы")
bullets(s, [
    "Почему 16 бит? Достаточно для задач, адресов и кодов клеток; проще дешифрация.",
    "Почему гарвардская память? Нет конфликта выборки команды и данных.",
    "Чем RTL отличается от Python-эмулятора? vvp исполняет Verilog; Python — только терминал.",
    "PUSH_LOGIC за один такт? Блок комбинационный; полная инструкция — выборка + исполнение.",
    "Как работает MMIO? LOAD/STORE по адресам 0xFFxx, без отдельных команд ввода-вывода.",
    "Что проверяют тесты? По три сценария на задачу, с пошаговым логом.",
], 0.7, 1.5, 11.9, 5.0, 14)

# ---------------------------------------------------------------------------
# Speaker notes: short plain-language explanation for each slide
# ---------------------------------------------------------------------------
NOTES = [
    "Представьтесь. Тема: 16-разрядная SoC на Verilog, собственный ассемблер, три задачи варианта № 16, аппаратный ускоритель PUSH_LOGIC и игра Sokoban.",
    "Вариант № 16 содержит три уровня: бинарный поиск (3), стиральная машина (4), Sokoban с PUSH_LOGIC (5). Мы делали всё, чтобы претендовать на 5.",
    "Главная цепочка: .asm → ассемблер → .hex → ROM → процессор → RAM/MMIO → результат. Verilog — это схема, testbench и мост — способы её запустить.",
    "Если преподаватель спросит про термин — ответ простой: RTL — описание схемы, ISA — список команд, MMIO — регистры устройств, FSM — состояния процессора.",
    "На схеме: внутри cpu_core — PC/IR, регистры, АЛУ, FSM и PUSH_LOGIC; снаружи — ROM, RAM и MMIO. ROM и RAM раздельные (гарвардская архитектура).",
    "Команда проходит FETCH → EXECUTE; LOAD добавляет MEM_READ; HALT переводит в S_HALTED. PC хранит адрес команды, IR — саму команду.",
    "Регистровый файл 16×16, R0 всегда равен 0. Форматы R/I/M/B/S; опкод 0xE совмещает PUSH_LOGIC и HALT. Флаги Z и N обновляются АЛУ, CMP, сдвигами и ускорителями.",
    "Здесь перечислены все команды 0x0–0x8: NOP, арифметика, логика, CMP, LDI и LDH. LDI загружает младший байт, LDH — старший; CMP только выставляет флаги.",
    "Команды 0x9–0xD: LOAD/STORE работают с памятью по адресу [Rb]+Offset, SHL/SHR сдвигают. BRANCH выбирает переход по Cond; CALL сохраняет PC+1 в R14, RET возвращает PC из R14.",
    "0xE — PUSH_LOGIC или HALT; 0xF — CROSS_XOR для дополнительного примера Lights Out. Псевдоинструкции нужны, чтобы писать программы проще: MOV, CLR, LI, HALT, RET и условия переходов.",
    "RAM занимает адреса 0x0000–0x00FF. MMIO — адреса 0xFF00–0xFFFF: запись в 0xFF00 выводит символ, чтение 0xFF01 забирает клавишу и сбрасывает флаг, LED и статус игры — отдельные регистры.",
    "PUSH_LOGIC проверяет две клетки за один комбинационный такт: c1 перед игроком и c2 за ящиком. В Rd возвращаются статус и новое содержимое c2; клетку игрока прошивка обновляет сама.",
    "Ассемблер двухпроходный: сначала находит метки, затем кодирует команды и подставляет адреса. На выходе .hex для ROM и .lst для проверки; cross-verification: 26/26 слов и 5/5 образов прошивок.",
    "Бинарный поиск: TARGET=77 находится за 4 шага в массиве из 16 элементов; результат пишется в RAM[0x01]. Для отсутствующего 50 алгоритм выдаёт 0xFFFF. Автотест: 3/3.",
    "Стиральная машина — конечный автомат из пяти этапов: залив, стирка, слив, отжим, готовность. Каждый этап включает свой LED и считает таймер. Тест проверяет полный цикл и два сброса.",
    "Sokoban: поле 10×10 хранится в RAM, цикл игры — ввод, логика, вывод. На 12 ходах ящик ставится на цель, GAME_STATUS=1. Если ящик застрял в углу — GAME_STATUS=2; в обоих случаях выводится сообщение и выбор R — начать сначала или Q — выйти. Стартовые позиции выбираются по LFSR 0xFF03: игрок 11..18, ящик 54..57.",
    "Терминальный мост: Python передаёт клавиши в stdin, tb_interactive блокируется на опросе клавиатуры и стробирует ext_key_data. UART выводит символы, Python собирает кадр. Инструкции исполняет vvp, а не Python.",
    "Графический мост: cocotb запускает тот же soc_top, подаёт нажатия и читает карту из RAM, pygame рисует окно. Это второй допустимый вариант интерактивного моста.",
    "Итоги проверки: make all — cross-verification 26/26 и 5/5, lint без предупреждений, основные тесты 3/3 и endgame Sokoban 4/4. make play и make play_gui — победа за 12 ходов и сообщения win/lose.",
    "Эти скриншоты сделаны в GTKWave 3.3.116 из собственных VCD-файлов, которые формируют тестбенчи при make sim_all. На бинарном поиске окно 275–305 нс: видны выборка команды, адрес памяти и стробы mem_re/mem_we. На стиральной машине окно 200–1300 нс: LED меняется с 1 на 2, таймер идёт 3→2→1.",
    "На диаграмме Sokoban окно 25,4–27,8 мкс: импульс ext_key_strobe, флаг key_available, затем изменение ext_moves_count с 0 на 1 и значение push_logic_res. Это подтверждает приём клавиши через MMIO и обработку хода на RTL-модели.",
    "Выводы: спроектирована 16-разрядная SoC, собственный ассемблер, три программы и интерактивная игра. Ограничения: без конвейера и кэша, ресурсы оценены без синтеза, по три основных сценария и 4 endgame-сценария Sokoban.",
    "Короткие ответы на вопросы. Помните: RTL исполняет vvp, Python в мосте только ввод/вывод; PUSH_LOGIC — комбинационный блок, полная инструкция проходит FETCH и EXECUTE.",
]
for slide, note in zip(prs.slides, NOTES):
    slide.notes_slide.notes_text_frame.text = note

prs.save(OUT)
print("PPTX saved:", OUT)

try:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", os.path.dirname(OUT), OUT],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF saved:", PDF)
    for dest in (os.path.expanduser("~/Desktop/Презентация_защита_Вариант16.pdf"),
                 os.path.expanduser("~/асоиу/Презентация_защита_Вариант16.pdf")):
        shutil.copy2(PDF, dest)
        print("Copied:", dest)
except Exception as exc:
    print("PDF conversion failed:", exc)
