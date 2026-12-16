#!/usr/bin/env python3
"""Build a short 'before -> steps -> after' demonstration document."""

import os
import shutil
import subprocess

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "docs", "Демонстрация_работы_Вариант16.docx")
PDF = OUT.replace(".docx", ".pdf")
FONT = "Times New Roman"


def run(par, text, size=12, bold=False, mono=False):
    r = par.add_run(text)
    r.font.name = "Courier New" if mono else FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)
    return r


def p(text="", size=12, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
      indent=1.0, before=0, after=0):
    par = doc.add_paragraph()
    par.alignment = align
    par.paragraph_format.first_line_indent = Cm(indent) if indent else Cm(0)
    par.paragraph_format.space_before = Pt(before)
    par.paragraph_format.space_after = Pt(after)
    par.paragraph_format.line_spacing = 1.15
    if text:
        run(par, text, size, bold)
    return par


def heading(text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(12)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.keep_with_next = True
    run(par, text, 14, True)
    return par


def code(lines, size=8):
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(3)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.line_spacing = 1.0
    run(par, "\n".join(lines), size, mono=True)
    return par


def table(rows, widths, size=10.5):
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, w in enumerate(widths):
        tbl.columns[i].width = Cm(w)
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            cell = tbl.cell(r, c)
            par = cell.paragraphs[0]
            par.alignment = (WD_ALIGN_PARAGRAPH.CENTER if r == 0 or len(str(value)) < 12
                             else WD_ALIGN_PARAGRAPH.LEFT)
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_before = Pt(1)
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.0
            run(par, str(value), size, bold=(r == 0))
    for row in tbl.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    return tbl


def footer(section):
    par = section.footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run()
    r.font.size = Pt(10)
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = "PAGE"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    r._r.append(b); r._r.append(i); r._r.append(e)


doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.0)
sec.right_margin = Cm(1.5)
sec.top_margin = Cm(1.8)
sec.bottom_margin = Cm(1.8)
footer(sec)

style = doc.styles["Normal"]
style.font.name = FONT
style.font.size = Pt(12)

p("Демонстрация работы курсового проекта", 16, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("Вариант № 16 · три задачи", 12, False, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("Для каждой задачи показано: исходное состояние (до), этапы преобразования и результат (после).",
  11, False, WD_ALIGN_PARAGRAPH.CENTER, 0, after=8)

# ---------------------------------------------------------------------------
heading("1. Бинарный поиск (оценка «3», задача № 16)")
p("До: в RAM лежит отсортированный массив из 16 чисел; ищем число 77. "
  "Результат должен появиться в RAM[0x01].", 12)
code([
    "A[0..15] = [10, 20, 35, 42, 55, 68, 77, 89, 99, 120, 150, 200, 310, 450, 500, 999]",
    "TARGET = 77",
    "RAM[0x01] = ?",
])
p("Этапы: на каждом шаге сужаются границы LOW/HIGH, вычисляется MID и сравнивается A[MID].", 12)
table([
    ["Шаг", "LOW", "HIGH", "MID", "A[MID]", "Сравнение", "Действие"],
    ["1", "0", "15", "7", "89", "77 < 89", "HIGH = 6"],
    ["2", "0", "6", "3", "42", "77 > 42", "LOW = 4"],
    ["3", "4", "6", "5", "68", "77 > 68", "LOW = 6"],
    ["4", "6", "6", "6", "77", "77 = 77", "FOUND"],
], [1.2, 1.6, 1.6, 1.6, 2.0, 3.4, 4.6])
p("После: RAM[0x01] = 6, процессор выполнил HALT. Число 77 действительно лежит по индексу 6.", 12, True)
p("Проверка отсутствующего числа 50: HIGH становится меньше LOW, поэтому результат — 0xFFFF.", 12)
table([
    ["Шаг", "LOW", "HIGH", "MID", "A[MID]", "Сравнение", "Действие"],
    ["1", "0", "15", "7", "89", "50 < 89", "HIGH = 6"],
    ["2", "0", "6", "3", "42", "50 > 42", "LOW = 4"],
    ["3", "4", "6", "5", "68", "50 < 68", "HIGH = 4"],
    ["4", "4", "4", "4", "55", "50 < 55", "HIGH = 3"],
    ["5", "4", "3", "—", "—", "HIGH < LOW", "NOT FOUND"],
], [1.2, 1.6, 1.6, 1.6, 2.0, 3.4, 4.6])
p("После: RAM[0x01] = 0xFFFF.", 12, True)

# ---------------------------------------------------------------------------
doc.add_page_break()
heading("2. Стиральная машина (оценка «4», задача № 23)")
p("До: после сброса LED = 0x00, таймер = 0, активных этапов нет.", 12)
code(["LED   = 0x00", "TIMER = 0", "STAGE = —"])
p("Этапы: контроллер последовательно выставляет маску LED и ведёт обратный отсчёт.", 12)
table([
    ["Этап", "Режим", "LED", "Таймер", "Что происходит"],
    ["1", "Залив воды", "0x01", "3 → 2 → 1", "Клапан открыт, идёт отсчёт"],
    ["2", "Стирка", "0x02", "4 → 3 → 2 → 1", "Вращение барабана"],
    ["3", "Слив", "0x04", "2 → 1", "Откачка воды"],
    ["4", "Отжим", "0x08", "3 → 2 → 1", "Высокие обороты"],
    ["5", "Готовность", "0x10", "0", "HALT"],
], [1.6, 3.4, 1.8, 3.2, 6.0])
p("После: LED = 0x10, таймер = 0, процессор остановлен.", 12, True)
p("Проверка сброса: если сбросить контроллер на этапе 3, LED и таймер обнуляются, "
  "а после отпускания reset цикл начинается заново с этапа 1 и доходит до этапа 5.", 12)
table([
    ["Момент", "LED", "Таймер", "Состояние"],
    ["До сброса", "0x04", "1", "этап 3, слив"],
    ["Reset", "0x00", "0", "сброс"],
    ["После reset", "0x01", "3 → 2 → 1", "этап 1 заново"],
    ["Конец", "0x10", "0", "этап 5, HALT"],
], [4.0, 2.4, 4.4, 5.2])

# ---------------------------------------------------------------------------
doc.add_page_break()
heading("3. Sokoban (оценка «5», задача № 18)")
p("До: игрок стоит в позиции 12, ящик — в 54, цель — в 37. Счётчик ходов = 0, победы нет.", 12)
code([
    "##########",
    "# @      #",
    "#  ##    #",
    "#  ##  . #",
    "#        #",
    "#   $    #",
    "#  ##    #",
    "#  ##    #",
    "#        #",
    "##########",
])
p("Обозначения: @ — игрок, $ — ящик, . — цель, * — ящик на цели, # — стена, · — пол.", 10)
p("Этапы: 12 ходов; на ходах 6–8 и 11–12 срабатывает аппаратный PUSH_LOGIC.", 12)
table([
    ["Ход", "Клавиша", "Игрок", "Ящик", "Ходов", "Победа", "Что произошло"],
    ["1–4", "s", "22 → 52", "54", "4", "0", "игрок спустился по левому коридору"],
    ["5", "d", "53", "54", "5", "0", "подошёл к ящику слева"],
    ["6", "d", "54", "55", "6", "0", "толчок вправо"],
    ["7", "d", "55", "56", "7", "0", "толчок вправо"],
    ["8", "d", "56", "57", "8", "0", "толчок вправо"],
    ["9", "s", "66", "57", "9", "0", "обход ящика снизу"],
    ["10", "d", "67", "57", "10", "0", "встал под ящик"],
    ["11", "w", "57", "47", "11", "0", "толчок вверх"],
    ["12", "w", "47", "37", "12", "1", "ящик на цели"],
], [1.2, 2.2, 2.6, 2.0, 1.8, 1.8, 4.4])
p("Ключевые кадры поля:", 12)
boards = [
    ("Ход 0", ["##########", "# @      #", "#  ##    #", "#  ##  . #", "#        #",
               "#   $    #", "#  ##    #", "#  ##    #", "#        #", "##########"]),
    ("Ход 5", ["##########", "#        #", "#  ##    #", "#  ##  . #", "#        #",
               "#  @$    #", "#  ##    #", "#  ##    #", "#        #", "##########"]),
    ("Ход 10", ["##########", "#        #", "#  ##    #", "#  ##  . #", "#        #",
                "#      $ #", "#  ##  @ #", "#  ##    #", "#        #", "##########"]),
    ("Ход 12", ["##########", "#        #", "#  ##    #", "#  ##  * #", "#      @ #",
                "#        #", "#  ##    #", "#  ##    #", "#        #", "##########"]),
]
for i in range(0, len(boards), 2):
    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.columns[0].width = Cm(8.0)
    tbl.columns[1].width = Cm(8.0)
    for j in range(2):
        if i + j < len(boards):
            title, board = boards[i + j]
            cell = tbl.cell(0, j)
            par = cell.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.first_line_indent = Cm(0)
            run(par, title, 10, True)
            cell2 = tbl.cell(1, j)
            par2 = cell2.paragraphs[0]
            par2.alignment = WD_ALIGN_PARAGRAPH.LEFT
            par2.paragraph_format.first_line_indent = Cm(0)
            par2.paragraph_format.left_indent = Cm(0)
            par2.paragraph_format.line_spacing = 1.0
            run(par2, "\n".join(line.replace(" ", "·") for line in board), 8.5, mono=True)
p("После: на поле символ «*» (ящик на цели), счётчик ходов = 12, GAME_STATUS = 1, "
  "мост выводит «ВЫ ВЫИГРАЛИ!» и выбор R/Q. Если ящик загнан в угол — GAME_STATUS = 2, "
  "выводится «ВЫ ПРОИГРАЛИ!» и тот же выбор; R сбрасывает игру, Q завершает.", 12, True)

# ---------------------------------------------------------------------------
doc.add_page_break()
heading("Как это показать на экране")
p("Порядок показа и короткие фразы:", 12)
p("• Бинарный поиск: «77 находится по индексу 6; 10 — по индексу 0; 50 отсутствует, результат 0xFFFF».", 11, indent=0)
p("• Стиральная машина: «пять этапов, на каждом своя маска LED и обратный отсчёт; сброс перезапускает цикл с этапа 1».", 11, indent=0)
p("• Sokoban: «12 ходов, ящик на цели; при ходе в стену позиция и счётчик не меняются».", 11, indent=0)
p("Все три примера воспроизводятся командами:", 12)
code([
    "cd \"/Users/sachaxodina/VS_ASOIU_2026/Курсовая работа\"",
    "make sim_grade3 | tee grade3.log",
    "make sim_grade4 | tee grade4.log",
    "make sim_grade5 | tee grade5.log",
])
p("В логе видны те же шаги. Что именно смотреть:", 12)
table([
    ["Задача", "Что видно в логе", "Итог"],
    ["Бинарный поиск", "LOW, HIGH, MID, A[MID], решение на каждой итерации", "3/3, индекс или 0xFFFF"],
    ["Стиральная машина", "номер этапа, маска LED, значения таймера", "3/3, пять этапов и HALT"],
    ["Sokoban", "клавиша, позиция игрока, счётчик ходов, победа/проигрыш", "3/3 + endgame 4/4"],
], [3.6, 8.4, 4.0], 10)
p("В конце каждого лога печатается строка RESULT и CASE PASSED; это и есть "
  "доказательство выполнения конкретного сценария.", 12)

doc.save(OUT)
print("DOCX saved:", OUT)

try:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", os.path.dirname(OUT), OUT],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF saved:", PDF)
    for dest in (os.path.expanduser("~/Desktop/Демонстрация_работы_Вариант16.pdf"),
                 os.path.expanduser("~/асоиу/Демонстрация_работы_Вариант16.pdf")):
        shutil.copy2(PDF, dest)
        print("Copied:", dest)
except Exception as exc:
    print("PDF conversion failed:", exc)
