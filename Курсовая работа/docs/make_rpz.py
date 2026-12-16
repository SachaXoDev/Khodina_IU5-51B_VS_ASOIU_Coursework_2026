#!/usr/bin/env python3
"""
Generates the coursework RPZ (расчётно-пояснительная записка) in the
Kafka-report / GOST 7.32 style:

    титульный лист -> задание -> содержание -> введение ->
    главы 1..8 -> заключение -> список источников -> приложения

Run with the Python that has python-docx installed:
    /opt/homebrew/bin/python3.14 docs/make_rpz.py
"""

import os
import shutil
import subprocess

import docx
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT,
                            WD_TAB_LEADER)
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from template_fill import fill_title_assignment

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "docs", "template_print_pack.docx")
OUT = os.path.join(BASE, "docs", "Ходина_ИУ5_51Б_РПЗ_ВС_АСОИУ_Вариант16.docx")

FONT = "Times New Roman"
MONO = "Courier New"


# ---------------------------------------------------------------------------
# low-level helpers
# ---------------------------------------------------------------------------
def set_run(run, size=14, bold=False, italic=False, name=FONT):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def p(text="", size=14, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
      indent=1.25, before=0, after=0, spacing=1.5):
    par = doc.add_paragraph()
    par.alignment = align
    pf = par.paragraph_format
    pf.first_line_indent = Cm(indent) if indent else Cm(0)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = spacing
    if text:
        set_run(par.add_run(text), size, bold, italic)
    return par


def bullet(text, size=14):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.left_indent = Cm(0)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.space_after = Pt(0)
    set_run(par.add_run("• " + text), size)
    return par


def h1(text, page_break=True):
    par = doc.add_paragraph()
    if page_break:
        par.paragraph_format.page_break_before = True
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(0)
    par.paragraph_format.space_after = Pt(12)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.keep_with_next = True
    set_run(par.add_run(text.upper()), 14, bold=True)
    return par


def h2(text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.first_line_indent = Cm(1.25)
    par.paragraph_format.space_before = Pt(10)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.keep_with_next = True
    set_run(par.add_run(text), 14, bold=True)
    return par


def caption(text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(3)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.keep_with_next = True
    set_run(par.add_run(text), 12)
    return par


def table(rows, widths=None, header=True, size=12):
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)
    if widths:
        for i, w in enumerate(widths):
            tbl.columns[i].width = Cm(w)
            for row in tbl.rows:
                row.cells[i].width = Cm(w)
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            cell = tbl.cell(r, c)
            par = cell.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER if (r == 0 or len(str(value)) < 18) else WD_ALIGN_PARAGRAPH.LEFT
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_before = Pt(0)
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.15
            par.paragraph_format.space_before = Pt(1)
            par.paragraph_format.space_after = Pt(1)
            set_run(par.add_run(str(value)), size, bold=(header and r == 0))
    if header:
        tr = tbl.rows[0]._tr
        trPr = tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    return tbl


def code(text, size=8.5):
    max_chars = 88
    wrapped = []
    for line in text.strip().splitlines():
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            if cut < 40:
                cut = max_chars
            wrapped.append(line[:cut])
            line = "    " + line[cut:].lstrip()
        wrapped.append(line)
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.left_indent = Cm(0)
    par.paragraph_format.right_indent = Cm(0)
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.line_spacing = 1.0
    run = par.add_run("\n".join(wrapped))
    run.font.name = MONO
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return par


def picture(path, width_cm=16.5):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(3)
    par.add_run().add_picture(path, width=Cm(width_cm))
    par.paragraph_format.keep_with_next = True
    return par


def page_number_footer(section):
    footer = section.footer
    par = footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run()
    set_run(run, 12)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def toc_field():
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.line_spacing = 1.5
    run = par.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Оглавление обновляется при открытии документа (Ctrl+A, затем F9)"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def enable_field_update():
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


# ---------------------------------------------------------------------------
# document setup: start from the exact university title/assignment template
# ---------------------------------------------------------------------------
doc = Document(TEMPLATE)
fill_title_assignment(doc, supervisor="Маслеников К. Ю.")
base_body_len = len(doc.element.body) - 1  # exclude sectPr

# ---------------------------------------------------------------------------
# legacy title/assignment generation (removed right after it runs)
# ---------------------------------------------------------------------------
p("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
  size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("Федеральное государственное автономное образовательное учреждение",
  size=12, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("высшего образования",
  size=12, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("«МОСКОВСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ",
  size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("ИМЕНИ Н.Э. БАУМАНА (НАЦИОНАЛЬНЫЙ ИССЛЕДОВАТЕЛЬСКИЙ УНИВЕРСИТЕТ)»",
  size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("(МГТУ им. Н.Э. Баумана)", size=12, bold=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("", indent=0)
p("ФАКУЛЬТЕТ «ИНФОРМАТИКА И СИСТЕМЫ УПРАВЛЕНИЯ» (ИУ)",
  size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("КАФЕДРА «СИСТЕМЫ ОБРАБОТКИ ИНФОРМАЦИИ И УПРАВЛЕНИЯ» (ИУ5)",
  size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
for _ in range(2):
    p("", indent=0)
p("РАСЧЁТНО-ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", size=18, bold=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("к курсовому проекту по дисциплине", size=14,
  align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("«Вычислительные средства АСОИУ»", size=14, bold=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("", indent=0)
p("Тема: «Разработка 16-разрядной системы на кристалле",
  size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("на языке Verilog с аппаратным ускорителем игровой логики Sokoban»",
  size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("Вариант № 16", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)
p("", indent=0)

info = table([
    ["Выполнил:", "студент группы ИУ5-51Б\nХодина А. П.\n_______________________"],
    ["Руководитель:", "преподаватель кафедры ИУ5\nМаслеников К. Ю.\n_______________________"],
    ["Оценка:", "_______________________"],
], widths=[4.0, 10.0])
tblPr = info._tbl.tblPr
borders = OxmlElement("w:tblBorders")
for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "nil")
    borders.append(el)
tblPr.append(borders)
for row in info.rows:
    for cell in row.cells:
        for par in cell.paragraphs:
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            par.paragraph_format.line_spacing = 1.15
            for run in par.runs:
                set_run(run, 11.5)

for _ in range(2):
    p("", indent=0)
p("Москва, 2026 г.", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0)

# ---------------------------------------------------------------------------
# assignment page
# ---------------------------------------------------------------------------
assign_start = len(doc.paragraphs)
h1("ЗАДАНИЕ НА КУРСОВОЙ ПРОЕКТ")
p("Студент: Ходина А. П.    Группа: ИУ5-51Б    Вариант: № 16", bold=True, indent=0)
p("Дисциплина: «Вычислительные средства АСОИУ»", indent=0)
p("Тема: «Разработка 16-разрядной системы на кристалле на языке Verilog "
  "с аппаратным ускорителем игровой логики Sokoban»", indent=0)
p("", indent=0)
p("Исходные данные:", bold=True, indent=0)
bullet("хэш-генератор вариантов кафедры ИУ5 для группы ИУ5-51Б, вариант № 16;")
bullet("задача № 16 — бинарный поиск в массиве из 16 элементов;")
bullet("задача № 23 — конечный автомат контроллера стиральной машины;")
bullet("задача № 18 — игра Sokoban на поле 10 × 10;")
bullet("язык описания аппаратуры Verilog-2012, симулятор Icarus Verilog, Python 3.")
p("", indent=0)
p("Содержание работы:", bold=True, indent=0)
for item in [
    "1. Проанализировать индивидуальное задание и сформулировать технические требования.",
    "2. Спроектировать 16-разрядную RISC-архитектуру: регистры, форматы команд, карту памяти и MMIO.",
    "3. Реализовать процессорное ядро, память и контроллер периферии на языке Verilog.",
    "4. Разработать двухпроходный кросс-ассемблер и дизассемблер.",
    "5. Реализовать программы трёх уровней: бинарный поиск, контроллер стиральной машины, Sokoban.",
    "6. Разработать аппаратный ускоритель PUSH_LOGIC и встроить его в АЛУ.",
    "7. Реализовать интерактивный мост «терминал — RTL-симулятор».",
    "8. Провести верификацию, оценить ресурсы и оформить РПЗ.",
]:
    p(item, indent=0)
p("", indent=0)
p("Срок представления работы: декабрь 2026 г.", indent=0)
p("Руководитель: преподаватель кафедры ИУ5 Маслеников К. Ю.", indent=0)
p("", indent=0)
p("Задание выдано «___» __________ 2026 г.", indent=0)
p("Подпись студента: _______________________", indent=0)

for par in doc.paragraphs[assign_start:]:
    par.paragraph_format.line_spacing = 1.15
    par.paragraph_format.space_before = Pt(0)
    par.paragraph_format.space_after = Pt(0)
    for run in par.runs:
        if run.font.size and run.font.size.pt == 14:
            run.font.size = Pt(12)

# Drop the legacy generated title/assignment; keep the exact template pages.
_body = doc.element.body
for _el in list(_body)[base_body_len:-1]:
    _body.remove(_el)

# New section for the report body: page numbers start here, template pages stay clean.
sec = doc.add_section(WD_SECTION.NEW_PAGE)
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(1.5)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(2.0)
sec.different_first_page_header_footer = False
sec.footer.is_linked_to_previous = False
page_number_footer(sec)

# ---------------------------------------------------------------------------
# annotation
# ---------------------------------------------------------------------------
h1("АННОТАЦИЯ", page_break=False)
p("В курсовой работе разработана 16-разрядная система на кристалле на языке "
  "Verilog: процессор с собственной системой команд, гарвардская память ROM/RAM, "
  "контроллер MMIO и аппаратный ускоритель PUSH_LOGIC для игры Sokoban. Для "
  "подготовки прошивок разработан двухпроходный ассемблер на языке Python.")
p("Проверены три задачи варианта № 16: бинарный поиск в RAM, контроллер стиральной "
  "машины с LED-индикацией и таймером, интерактивная игра Sokoban 10×10. В Sokoban "
  "реализованы случайный выбор стартовых позиций по LFSR, определение победы и "
  "проигрыша (ящик в углу), сообщения с выбором R — начать сначала или Q — выйти.")
p("Для Sokoban реализован аппаратный ускоритель PUSH_LOGIC, проверяющий две клетки "
  "за один комбинационный такт; также добавлен дополнительный ускоритель CROSS_XOR "
  "для примера Lights Out.")
p("Разработаны терминальный и графический (cocotb + pygame) мосты к RTL-модели: "
  "нажатия клавиш подаются в Verilog-модель через MMIO, инструкции исполняет Icarus "
  "Verilog. Автоматические тестбенчи подтверждают 3/3 сценария для каждой из трёх "
  "задач и 4/4 endgame-сценария Sokoban; cross-verification ассемблера — 26/26 "
  "контрольных слов и 5/5 образов прошивок.")
p("В приложениях приведены исходные тексты всех RTL-модулей, ассемблера, программ и "
  "машинного кода, а также временные диаграммы и схема архитектуры.")
p("Ключевые слова — процессор, Verilog, система команд, ассемблер, MMIO, "
  "PUSH_LOGIC, Sokoban, RTL-моделирование.")

# ---------------------------------------------------------------------------
# contents
# ---------------------------------------------------------------------------
h1("СОДЕРЖАНИЕ")
TOC_ENTRIES = [
    ("ВВЕДЕНИЕ", 6),
    ("1 АНАЛИЗ ЗАДАНИЯ И ТРЕБОВАНИЙ", 8),
    ("2 АРХИТЕКТУРА ПРОЦЕССОРА И СИСТЕМА КОМАНД", 11),
    ("3 АППАРАТНАЯ РЕАЛИЗАЦИЯ СИСТЕМЫ НА КРИСТАЛЛЕ", 14),
    ("4 ИНСТРУМЕНТАЛЬНЫЙ КОМПЛЕКС", 18),
    ("5 ПРОГРАММНАЯ РЕАЛИЗАЦИЯ ЗАДАЧ ВАРИАНТА", 20),
    ("6 ИНТЕРАКТИВНЫЙ МОСТ И ВЕРИФИКАЦИЯ", 23),
    ("7 ОЦЕНКА РЕСУРСОВ И БЫСТРОДЕЙСТВИЯ", 28),
    ("8 РУКОВОДСТВО ПО ЗАПУСКУ", 30),
    ("ЗАКЛЮЧЕНИЕ", 32),
    ("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", 33),
    ("ПРИЛОЖЕНИЕ А. ЛИСТИНГИ RTL-МОДУЛЕЙ", 34),
    ("ПРИЛОЖЕНИЕ Б. ЛИСТИНГИ ПРОШИВОК", 45),
    ("ПРИЛОЖЕНИЕ В. ЛИСТИНГ КРОСС-АССЕМБЛЕРА", 57),
]
for title, page in TOC_ENTRIES:
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.left_indent = Cm(0)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.tab_stops.add_tab_stop(
        Cm(16.2), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    set_run(par.add_run(f"{title}\t{page}"), 13)

# ---------------------------------------------------------------------------
# introduction
# ---------------------------------------------------------------------------
h1("ВВЕДЕНИЕ")
p("Проектирование вычислительных систем для автоматизированных систем обработки "
  "информации и управления требует сквозного понимания всего стека: от логических "
  "вентилей и регистров до системы команд, инструментов сборки и прикладных программ. "
  "Современные системы на кристалле (System-on-Chip, SoC) объединяют процессорное ядро, "
  "память и периферию на одном кристалле, поэтому инженер должен уметь согласовывать "
  "аппаратные интерфейсы с программной моделью.")
p("Актуальность работы определяется тем, что специализированные ускорители позволяют "
  "перенести вычислительно сложные проверки из программного кода в комбинационную логику. "
  "Для задач управления и игровой логики выигрыш достигается не за счёт повышения тактовой "
  "частоты, а за счёт сокращения числа инструкций на критическом пути.")
p("Цель курсового проекта — разработать 16-разрядную систему на кристалле на "
  "языке Verilog, включая процессорное ядро, память, MMIO-периферию, собственный "
  "кросс-ассемблер, прикладные программы варианта № 16 и аппаратный ускоритель PUSH_LOGIC "
  "для игры Sokoban.")
p("Для достижения цели решаются следующие задачи:", indent=1.25)
for t in [
    "проанализировать индивидуальное задание и декомпозировать его на технические требования;",
    "спроектировать архитектуру и систему команд процессора;",
    "реализовать и верифицировать RTL-модули процессора, памяти и периферии;",
    "разработать двухпроходный ассемблер с поддержкой меток и псевдоинструкций;",
    "реализовать программы бинарного поиска, контроллера стиральной машины и Sokoban;",
    "спроектировать и встроить в АЛУ аппаратный ускоритель PUSH_LOGIC;",
    "реализовать интерактивный мост между терминалом и RTL-моделью;",
    "провести автоматическую и интерактивную верификацию, оценить ресурсы.",
]:
    bullet(t)
p("Объект исследования — процессорное ядро и система на кристалле для встроенных "
  "приложений. Предмет исследования — архитектурные решения, инструментарий и аппаратное "
  "ускорение игровой логики Sokoban.")
p("Практическая значимость состоит в том, что все модули, прошивки и сценарии проверены "
  "на реально запущенной RTL-модели; игра Sokoban проходится вручную с клавиатуры, при "
  "этом инструкции исполняет Verilog-модель, а не отдельный эмулятор.")
p("Работа состоит из введения, восьми глав, заключения, списка источников и трёх "
  "приложений. В главе 1 приведён анализ задания, в главах 2–3 — архитектура и RTL, "
  "в главе 4 — инструментарий, в главе 5 — программы, в главе 6 — верификация и "
  "интерактивный мост, в главах 7–8 — оценка ресурсов и руководство по запуску.")

# ---------------------------------------------------------------------------
# 1 analysis
# ---------------------------------------------------------------------------
h1("1 АНАЛИЗ ЗАДАНИЯ И ТРЕБОВАНИЙ")
h2("1.1 Индивидуальное задание")
p("Вариант № 16 формируется хэш-генератором кафедры ИУ5 и содержит три задачи, "
  "соответствующие трём уровням сложности курсового проекта. Задачи приведены в таблице 1.")
caption("Таблица 1 – Задачи варианта № 16")
table([
    ["Уровень", "Оценка", "Задача", "Содержание"],
    ["1", "3", "№ 16. Бинарный поиск", "Поиск заданного числа в отсортированном массиве из 16 элементов в RAM"],
    ["2", "4", "№ 23. Стиральная машина", "FSM-контроллер пяти этапов с индикацией и таймером через MMIO"],
    ["3", "5", "№ 18. Sokoban", "Игра 10 × 10 с толканием ящика и аппаратным ускорителем PUSH_LOGIC"],
], widths=[2.3, 2.0, 4.2, 8.0])

h2("1.2 Технические требования")
p("На основе задания и методических указаний сформулированы требования к подсистемам "
  "(таблица 2). Критерии сформулированы так, чтобы их можно было проверить в симуляторе.")
caption("Таблица 2 – Технические требования и критерии выполнения")
table([
    ["Подсистема", "Требование", "Критерий"],
    ["Ядро", "16-битные данные и команды, 16 регистров, R0 = 0, АЛУ, FSM-управление", "Арифметика, логика, переходы и обращения к памяти выполняются корректно"],
    ["Память", "Раздельные ROM и RAM по 256 слов × 16 бит", "Команда и данные выбираются независимо, программа исполняется из ROM"],
    ["MMIO", "Клавиатура, UART, светодиоды, таймер, счётчик ходов, статус", "LOAD/STORE изменяют состояние периферии"],
    ["Ассемблер", "Два прохода, метки, комментарии, псевдоинструкции", "Код загружается в ROM и исполняется процессором"],
    ["Задача 16", "Бинарный поиск в RAM", "Индекс найденного элемента или 0xFFFF"],
    ["Задача 23", "Пять этапов стиральной машины", "Последовательная смена масок LEDs и таймера"],
    ["Задача 18", "Sokoban 10 × 10, WASD, победа", "Ящик на цели, статус победы, счётчик ходов"],
    ["Ускоритель", "PUSH_LOGIC за один такт", "Стены и занятые клетки блокируют ход, толкание корректно"],
    ["Мост", "Ручная игра на RTL-модели", "Нажатия с клавиатуры, вывод карты в терминал"],
], widths=[3.0, 7.0, 6.0])

h2("1.3 Выбор архитектурных решений")
p("Выбрана 16-разрядная RISC-архитектура с фиксированной длиной команды. "
  "Такое решение упрощает дешифрацию: команда делится на 4-битные поля, а машинный код "
  "представляется четырьмя шестнадцатеричными цифрами. 16-битная шина данных позволяет "
  "адресовать 256 слов памяти и регистры MMIO без сегментации.")
p("Принята гарвардская организация памяти: ROM команд и RAM данных разделены. "
  "Это исключает структурный конфликт между выборкой команды и обращением к данным "
  "и упрощает контроллер памяти.")
p("Управление построено на многотактном конечном автомате без конвейера и кэша. "
  "Для учебного проекта это снижает риск гонок и упрощает отладку; платой является "
  "CPI больше единицы, что приемлемо для выбранных задач.")
p("Периферия подключена через MMIO: регистры устройств доступны по адресам 0xFF00–0xFFFF "
  "обычными командами LOAD и STORE. Отдельные команды ввода-вывода не требуются.")
p("Для Sokoban выбран аппаратный ускоритель PUSH_LOGIC: проверка двух клеток и вычисление "
  "новых кодов плиток выполняются комбинационной логикой за один такт. Это уменьшает "
  "размер прошивки и число ветвлений в игровом цикле.")

h2("1.4 Критерии готовности")
p("Работа считается выполненной, если:", indent=1.25)
for t in [
    "все автоматические тестбенчи завершаются с сообщением PASSED;",
    "бинарный поиск находит число 77 по индексу 6;",
    "контроллер стиральной машины проходит пять этапов;",
    "Sokoban доставляет ящик на цель, выставляя GAME_STATUS = 1;",
    "при застревании ящика в углу выставляется GAME_STATUS = 2, доступны R — заново и Q — выход;",
    "игра запускается командой make play и управляется с клавиатуры на RTL-модели;",
    "документация и листинги соответствуют фактическому коду.",
]:
    bullet(t)

# ---------------------------------------------------------------------------
# 2 architecture and ISA
# ---------------------------------------------------------------------------
h1("2 АРХИТЕКТУРА ПРОЦЕССОРА И СИСТЕМА КОМАНД")
h2("2.1 Общая организация процессора")
p("Процессор содержит счётчик команд PC (8 бит), регистр команды IR, "
  "регистровый файл 16 × 16 бит, АЛУ с блоками ускорения, конечный автомат управления "
  "и интерфейсы к ROM, RAM и MMIO. Тактирование общее; сброс асинхронный.")
p("Разрядность PC равна 8 битам, поэтому программа занимает до 256 команд. "
  "Разрядность адреса данных также 16 бит: младшие 8 бит выбирают слово RAM, "
  "а старший байт 0xFF обозначает область MMIO.")

h2("2.2 Регистровая модель")
p("Регистровый файл содержит 16 регистров общего назначения. Регистр R0 аппаратно "
  "заземлён: чтение всегда возвращает 0x0000, запись игнорируется. Назначение регистров "
  "приведено в таблице 3.")
caption("Таблица 3 – Регистровая модель процессора")
table([
    ["Регистр", "Обозначение", "Назначение"],
    ["R0", "ZERO", "Аппаратный ноль; запись игнорируется"],
    ["R1–R10", "GPR", "Вычисления, счётчики, адреса и операнды"],
    ["R11", "MMIO_BASE", "База MMIO, обычно 0xFF00"],
    ["R12", "OFFSET / ARG", "Смещение или аргумент подпрограммы"],
    ["R13", "MAP_BASE / SP", "База игрового поля или указатель стека"],
    ["R14", "LR", "Адрес возврата из CALL"],
    ["R15", "GPR / CONST", "Регистр общего назначения; в прошивке Sokoban — константа 1. Флаги Z/N хранятся в ядре отдельно"],
], widths=[2.2, 3.2, 10.6])

h2("2.3 Форматы команд")
p("Все команды имеют длину 16 бит. Используются шесть форматов:")
for t in [
    "R-тип: [15:12] OpCode, [11:8] Rd, [7:4] Rs1, [3:0] Rs2 — регистровые операции;",
    "I-тип: [15:12] OpCode, [11:8] Rd, [7:0] Imm8 — загрузка константы;",
    "M-тип: [15:12] OpCode, [11:8] Rd/Rs, [7:4] Rb, [3:0] Offset — LOAD/STORE;",
    "B-тип: [15:12] OpCode, [11:8] Cond, [7:0] Target — переходы и вызовы;",
    "S-тип: [15:12] OpCode, [11:8] Rd, [7:4] Rs1, [3:0] Imm4 — сдвиги;",
    "SYS-тип: [15:12] OpCode, [11:8] Rd/SubOp, [7:0] Imm8 — HALT и системные операции.",
]:
    bullet(t)
p("Смещение в M-типе беззнаковое, 4 бита, поэтому одна команда адресует 16 слов от "
  "базового регистра. Для больших смещений базовый адрес предварительно вычисляется "
  "командой ADD.")

h2("2.4 Система команд")
p("Система команд приведена в таблице 4. Опкод 0xE используется дважды: если Rd = R0 "
  "и Imm8 равно 0x00 или 0xFF, выполняется останов; иначе — аппаратное ускорение "
  "PUSH_LOGIC. Такое совмещение позволяет сохранить 16 опкодов и не вводить отдельную "
  "команду останова.")
caption("Таблица 4 – Система команд процессора")
table([
    ["Опкод", "Мнемоника", "Тип", "Семантика"],
    ["0x0", "NOP", "—", "Нет операции"],
    ["0x1", "ADD Rd, Rs1, Rs2", "R", "Rd = Rs1 + Rs2, флаги Z/N"],
    ["0x2", "SUB Rd, Rs1, Rs2", "R", "Rd = Rs1 − Rs2, флаги Z/N"],
    ["0x3", "AND Rd, Rs1, Rs2", "R", "Rd = Rs1 & Rs2"],
    ["0x4", "OR Rd, Rs1, Rs2", "R", "Rd = Rs1 | Rs2"],
    ["0x5", "XOR Rd, Rs1, Rs2", "R", "Rd = Rs1 ^ Rs2"],
    ["0x6", "CMP Rs1, Rs2", "R", "Флаги Z = (Rs1 = Rs2), N = (Rs1 < Rs2)"],
    ["0x7", "LDI Rd, Imm8", "I", "Rd = Imm8"],
    ["0x8", "LDH Rd, Imm8", "I", "Rd = (Imm8 << 8) | Rd[7:0]"],
    ["0x9", "LOAD Rd, [Rb + Off]", "M", "Rd = MEM[Rb + Off]"],
    ["0xA", "STORE Rs, [Rb + Off]", "M", "MEM[Rb + Off] = Rs"],
    ["0xB", "Bcc Target", "B", "Условный/безусловный переход, CALL, RET"],
    ["0xC", "SHL Rd, Rs1, Imm4", "S", "Rd = Rs1 << Imm4"],
    ["0xD", "SHR Rd, Rs1, Imm4", "S", "Rd = Rs1 >> Imm4"],
    ["0xE", "PUSH_LOGIC Rd, Rs1, Rs2", "R", "Аппаратное ускорение Sokoban"],
    ["0xE", "HALT", "SYS", "Останов при Rd = R0 и Imm8 = 0x00/0xFF"],
    ["0xF", "CROSS_XOR Rd, Rs1, Rs2", "R", "Дополнительный ускоритель Lights Out"],
], widths=[1.5, 5.4, 1.6, 7.5], size=10.5)
p("Условия переходов кодируются полем Cond: 0 — BEQ/JZ, 1 — BNE/JNZ, 2 — BLT/JLT, "
  "3 — BGE/JGE, 4 — JMP, 5 — CALL, 6 — RET. CALL сохраняет PC + 1 в R14, RET "
  "переходит по адресу из R14.")
p("Флаги Z и N обновляются арифметическими и логическими командами. Z устанавливается "
  "при нулевом результате, N — при старшем бите 1 (знаковое представление). "
  "Команда CMP выполняет вычитание без записи результата.")

h2("2.5 Карта памяти и MMIO")
p("Адресное пространство данных приведено в таблице 5. Область 0x0000–0x00FF — RAM, "
  "0xFF00–0xFFFF — регистры MMIO. Обращение к MMIO выполняет контроллер mmio, "
  "к RAM — модуль memory_top.")
p("Регистр 0xFF01 очищает флаг готовности при чтении: прошивка подтверждает приём "
  "клавиши. Это исключает повторную обработку одного нажатия.")
caption("Таблица 5 – Карта памяти и регистры MMIO")
table([
    ["Адрес", "Назначение", "Доступ"],
    ["0x0000–0x000F", "Служебные переменные программы", "R/W"],
    ["0x0010–0x0073", "Игровое поле Sokoban 10 × 10", "R/W"],
    ["0x0074–0x00FF", "Стек и рабочие данные", "R/W"],
    ["0xFF00", "UART_TX: вывод символа", "W"],
    ["0xFF01", "KEY_DATA: код нажатой клавиши", "R/W"],
    ["0xFF02", "KEY_STATUS: бит готовности", "R"],
    ["0xFF03", "RNG: LFSR, сдвигается по strobe клавиши", "R"],
    ["0xFF10–0xFF14", "LED0–LED4: индикация этапов", "W"],
    ["0xFF15", "CURSOR: координаты X, Y", "R/W"],
    ["0xFF16", "MOVE_COUNTER: счётчик ходов", "R/W"],
    ["0xFF17", "GAME_STATUS: 0 — игра, 1 — победа, 2 — проигрыш", "R/W"],
    ["0xFF20", "TIMER/DISPLAY: обратный отсчёт", "R/W"],
    ["0xFFFE", "CYCLE_TIMER: счётчик тактов", "R"],
    ["0xFFFF", "HALT_SIM: останов симуляции", "W"],
], widths=[3.4, 9.0, 3.6], size=11)
# ---------------------------------------------------------------------------
# 3 RTL
# ---------------------------------------------------------------------------
h1("3 АППАРАТНАЯ РЕАЛИЗАЦИЯ СИСТЕМЫ НА КРИСТАЛЛЕ")
h2("3.1 Иерархия модулей")
p("Верхний модуль soc_top объединяет процессорное ядро, память и контроллер периферии. "
  "Иерархия проекта:")
code("""soc_top
├── cpu_core
│   ├── register_file       (16 × 16 бит, R0 = 0)
│   ├── alu                (арифметика, логика, сдвиги)
│   │   ├── push_logic      (ускоритель Sokoban)
│   │   └── cross_xor       (дополнительный ускоритель Lights Out)
│   └── FSM control unit   (S_FETCH, S_EXECUTE, S_MEM_READ, S_HALTED)
├── memory_top
│   ├── ROM 256 × 16       (инициализация $readmemh)
│   └── RAM 256 × 16
└── mmio
    ├── UART_TX
    ├── keyboard (KEY_DATA, KEY_STATUS)
    ├── LED / cursor / move counter / game status
    └── cycle timer""")
p("Модули синтезируемы и не используют проприетарных IP-ядер. Инициализация ROM "
  "выполняется системной функцией $readmemh из файла firmware/*.hex; RAM инициализируется "
  "отдельным файлом данных.")

h2("3.2 Процессорное ядро и конечный автомат")
p("Ядро cpu_core реализует многотактное управление. Состояния автомата приведены "
  "в таблице 6.")
caption("Таблица 6 – Состояния конечного автомата")
table([
    ["Состояние", "Действие", "Переход"],
    ["S_FETCH", "IR ← ROM[PC]", "S_EXECUTE"],
    ["S_EXECUTE", "Дешифрация, АЛУ, переходы, STORE", "S_FETCH или S_MEM_READ"],
    ["S_MEM_READ", "Rd ← MEM[адрес]", "S_FETCH"],
    ["S_HALTED", "Останов", "—"],
], widths=[3.0, 8.7, 4.8])
p("В состоянии S_FETCH команда читается из ROM по адресу PC. В S_EXECUTE декодируются "
  "поля, читаются регистры, выполняется операция АЛУ, проверяется условие перехода. "
  "Для LOAD выставляется mem_re и выполняется переход в S_MEM_READ; для STORE "
  "выставляется mem_we, и запись завершается за один такт. HALT переводит автомат "
  "в S_HALTED.")
p("Адрес данных формируется как сумма базового регистра и 4-битного смещения. "
  "Сигналы mem_we и mem_re стробируют запись и чтение; комбинационный мультиплексор "
  "в soc_top выбирает между RAM и MMIO по старшему байту адреса.")

h2("3.3 АЛУ и аппаратный ускоритель PUSH_LOGIC")
p("АЛУ выполняет сложение, вычитание, побитовые операции, сравнение и сдвиги. "
  "Для ускорителей в АЛУ предусмотрены отдельные комбинационные блоки. "
  "PUSH_LOGIC анализирует две клетки игрового поля: целевую c1 (перед игроком) и "
  "следующую c2 (за ящиком).")
p("Коды плиток: 0x23 «#» — стена, 0x20 « » — пол, 0x2E «.» — цель, 0x24 «$» — ящик, "
  "0x2A «*» — ящик на цели, 0x40 «@» — игрок, 0x2B «+» — игрок на цели.")
p("Возможны три исхода:", indent=1.25)
for t in [
    "c1 проходима — обычный шаг, c1 заменяется на «@» или «+»;",
    "c1 содержит ящик, c2 свободна — толкание, ящик переходит в c2;",
    "c1 — стена, ящик у стены или c2 занята — ход запрещён.",
]:
    bullet(t)
p("Результат команды упаковывается в 16 бит: младшие два бита — статус (0, 1, 2), "
  "биты [7:2] — нули, старший байт — новый код клетки c2. Вычисленный блоком new_c1 "
  "в упакованный результат не входит; прошивка обновляет клетку игрока по исходному "
  "коду c1. По статусу прошивка выбирает ветвь обработки.")
code("""// rtl/push_logic.v, фрагмент
if (c1_is_walkable) begin
    move_status = 2'd1;
    new_c1 = (tile_target == T_GOAL) ? T_PLAYER_GOAL : T_PLAYER;
    new_c2 = tile_beyond;
end else if (c1_is_box && c2_is_free) begin
    move_status = 2'd2;
    new_c1 = (tile_target == T_BOX_ON_GOAL) ? T_PLAYER_GOAL : T_PLAYER;
    new_c2 = (tile_beyond == T_GOAL) ? T_BOX_ON_GOAL : T_BOX;
end else begin
    move_status = 2'd0;
    new_c1 = tile_target;
    new_c2 = tile_beyond;
end
assign res = {new_c2, 6'b000000, move_status};""")
p("Блок не содержит собственного автомата: задержка определяется только комбинационной "
  "логикой сравнения кодов. Полная инструкция по-прежнему проходит выборку и исполнение "
  "в многотактном автомате, поэтому нельзя утверждать, что вся команда занимает один такт "
  "процессора; один такт — это работа самого ускорителя.")

h2("3.4 Подсистема памяти")
p("memory_top содержит ROM и RAM по 256 слов. ROM инициализируется файлом прошивки, "
  "RAM — файлом данных (для бинарного поиска) или значениями по умолчанию. "
  "Чтение RAM комбинационное по адресу; результат фиксируется в Rd на такте S_MEM_READ. "
  "Запись выполняется по стробирующему сигналу ram_we.")
p("Гарвардская организация позволяет одновременно выдавать команду из ROM и читать "
  "данные из RAM. Конфликтов портов нет, так как адреса и данные разведены.")

h2("3.5 Контроллер MMIO")
p("Контроллер mmio реализует регистры периферии. Запись в 0xFF00 выводит младший байт "
  "в UART (в симуляции — $write). Запись в 0xFF01 очищает буфер клавиатуры, чтение "
  "0xFF01 возвращает код и сбрасывает флаг готовности. Регистр 0xFF02 отдаёт бит "
  "готовности. Регистр 0xFF03 — 16-битный LFSR (RNG), который сдвигается при каждом "
  "нажатии клавиши; прошивка Sokoban использует его для выбора стартовых позиций.")
p("Светодиоды этапов стиральной машины занимают 0xFF10–0xFF14. Счётчик ходов и статус "
  "игры Sokoban — 0xFF16 и 0xFF17. Таймер тактов 0xFFFE доступен для измерений "
  "длительности алгоритмов.")

h2("3.6 Схема архитектуры")
p("Структурная схема SoC приведена на рисунке 1. Сплошные линии обозначают "
  "существующие связи, пунктир — интерактивный мост к терминалу.")
picture(os.path.join(BASE, "docs", "architecture_variant2.png"), 16.5)
caption("Рисунок 1 – Архитектура SoC с аппаратным ускорителем PUSH_LOGIC")
p("На схеме показаны ядро, память, MMIO и терминальный мост. Локальные мультиплексоры, "
  "общие сигналы clk/rst и часть управляющих связей опущены; полная разводка находится "
  "в RTL-модулях.")

# ---------------------------------------------------------------------------
# 4 toolchain
# ---------------------------------------------------------------------------
h1("4 ИНСТРУМЕНТАЛЬНЫЙ КОМПЛЕКС")
h2("4.1 Назначение и состав")
p("Для автоматизации сборки прошивок разработан двухпроходный кросс-ассемблер "
  "toolchain/assembler.py. Он переводит текстовые мнемоники процессора в 16-битные "
  "машинные слова, формирует файл .hex для $readmemh и листинг .lst. Дизассемблер "
  "toolchain/disassembler.py выполняет обратное преобразование и используется при отладке.")
p("Ассемблер не зависит от сторонних библиотек и запускается стандартным Python 3. "
  "Входные файлы — .asm с комментариями //, ; и #.")

h2("4.2 Двухпроходная трансляция")
p("Первый проход удаляет комментарии, нормализует пробелы, находит метки и заполняет "
  "таблицу символов. Второй проход кодирует команды, подставляет адреса меток и "
  "формирует машинный код. Такой подход позволяет использовать метки до их объявления.")
p("Поддержаны псевдоинструкции MOV, CLR, LI, HALT, RET, JZ, JMP, CALL и метки. "
  "Псевдоинструкции раскрываются в одну или две реальные команды; это упрощает "
  "прикладные программы. Директивы .data отсутствуют: начальное содержимое RAM "
  "формирует отдельный генератор firmware/gen_ram.py.")
p("Пример листинга приведён ниже:")
code("""[05]  6032  0110_0000_0011_0010  |  CMP  R3, R2
[06]  B214  1011_0010_0001_0100  |  BLT  NOT_FOUND
[07]  1423  0001_0100_0010_0011  |  ADD  R4, R2, R3
[08]  D441  1101_0100_0100_0001  |  SHR  R4, R4, 1
[09]  1654  0001_0110_0101_0100  |  ADD  R6, R5, R4
[0A]  9760  1001_0111_0110_0000  |  LOAD R7, [R6 + 0]""")
p("Первая колонка — адрес команды, вторая — машинный код в шестнадцатеричном виде, "
  "третья — двоичное представление, затем мнемоника. Листинг позволяет сверять "
  "кодировку с системой команд.")

h2("4.3 Согласование с аппаратурой")
p("Кодировка опкодов ассемблера совпадает с дешифратором cpu_core: ADD — 0x1, "
  "CMP — 0x6, LDI — 0x7, LOAD — 0x9, STORE — 0xA, BRANCH — 0xB, PUSH_LOGIC — 0xE. "
  "Условия переходов кодируются в поле Cond. Это устраняет расхождение между "
  "текстом программы и машинным кодом.")
p("Файлы .hex содержат по одному 16-битному слову в строке и напрямую загружаются "
  "в ROM симулятора. Файлы .lst используются для проверки соответствия исходника "
  "и машинного кода.")

h2("4.4 Cross-verification ассемблера")
p("Для независимой проверки кодирования добавлен скрипт toolchain/verify_assembler.py. "
  "Он содержит 26 контрольных примеров, для которых 16-битные слова заданы вручную "
  "по формулам форматов R/I/M/B/S, включая псевдоинструкции и метки. Дополнительно "
  "скрипт пересобирает все asm/*.asm и сравнивает полученные 256-словные образы "
  "с эталонными firmware/*.hex.")
p("Запуск: make verify_asm. Результат: 26/26 контрольных слов совпали, 5/5 образов "
  "прошивок совпали с эталонными файлами. Это подтверждает согласованность "
  "ассемблера, листингов и прошивок.")

# ---------------------------------------------------------------------------
# 5 programs
# ---------------------------------------------------------------------------
h1("5 ПРОГРАММНАЯ РЕАЛИЗАЦИЯ ЗАДАЧ ВАРИАНТА")
h2("5.1 Задача № 16: бинарный поиск")
p("Программа asm/grade3_binary_search.asm ищет число TARGET в отсортированном массиве "
  "из 16 элементов. Границы LOW = 0 и HIGH = 15, на каждой итерации вычисляется "
  "MID = (LOW + HIGH) >> 1, элемент A[MID] сравнивается с TARGET. При равенстве "
  "индекс записывается в RAM[0x01]; при отсутствии — 0xFFFF.")
p("Используются команды CMP, BLT, ADD, SHR, LOAD, STORE и условные переходы. "
  "Массив и целевое число загружаются в RAM файлом данных. Результат проверяется "
  "тестбенчем tb_binary_search.v.")
p("Тестбенч проверяет три вектора: 77 → индекс 6, 10 → индекс 0, 50 → 0xFFFF "
  "(отсутствует). Все три случая проходят; это подтверждает корректность сравнения, "
  "сдвига, границ массива и ветвлений.")

h2("5.2 Задача № 23: контроллер стиральной машины")
p("Программа asm/grade4_washing_machine.asm реализует конечный автомат из пяти этапов. "
  "На каждом этапе в MMIO[0xFF10] выставляется маска светодиода, а в MMIO[0xFF20] — "
  "обратный отсчёт. Этапы приведены в таблице 7.")
caption("Таблица 7 – Этапы работы стиральной машины")
table([
    ["Этап", "Режим", "Маска LED", "Действие"],
    ["1", "Залив воды", "0x0001", "Открыть клапан, отсчёт 3–1"],
    ["2", "Стирка", "0x0002", "Вращение барабана"],
    ["3", "Слив", "0x0004", "Откачка воды"],
    ["4", "Отжим", "0x0008", "Высокие обороты"],
    ["5", "Готовность", "0x0010", "Останов, индикация завершения"],
], widths=[1.6, 4.2, 3.2, 7.0])
p("Переходы между этапами выполняются подпрограммой задержки; таймер выводится "
  "в числовой регистр. Тестбенч проверяет три сценария: полный цикл; сброс на этапе 3 "
  "с последующим перезапуском; сброс на этапе 1 с перезапуском. Во всех случаях "
  "фиксируются пять этапов и останов процессора.")

h2("5.3 Задача № 18: игра Sokoban")
p("Программа asm/grade5_sokoban.asm реализует игру на поле 10 × 10. Карта хранится "
  "в RAM 0x10–0x73 как ASCII-коды плиток. Игровой цикл состоит из трёх фаз: "
  "RENDER_MAP выводит карту в UART, WAIT_KEY опрашивает клавиатуру, LOGIC обрабатывает "
  "ход и проверяет победу.")
p("Управление: W/A/S/D или стрелки. При ходе вычисляется смещение: −10 для W, +10 для S, "
  "−1 для A, +1 для D. Клетки c1 и c2 передаются в PUSH_LOGIC; по статусу прошивка "
  "выполняет шаг, толкание или отказ. Счётчик ходов и статус игры обновляются в MMIO.")
p("Стартовые позиции выбираются из 32 комбинаций по LFSR MMIO[0xFF03]: игрок — клетки "
  "11..18 верхнего ряда, ящик — клетки 54..57 ряда 5. Все комбинации различны и решаемы; "
  "после сброса первый старт — игрок 12, ящик 54, каждый R выбирает новую комбинацию.")
p("Победа фиксируется, когда ящик оказывается на цели: плитка «*», GAME_STATUS = 1. "
  "Если ящик заталкивается в угол поля (11, 18, 81 или 88), выставляется GAME_STATUS = 2 "
  "— проигрыш: вытолкнуть ящик из угла уже нельзя. В обоих случаях прошивка блокирует "
  "ходы, а мост выводит сообщение «ВЫ ВЫИГРАЛИ!» или «ВЫ ПРОИГРАЛИ!» с выбором: "
  "R — начать сначала, Q — выйти из игры. Клавиша R также сбрасывает игру из любого состояния.")
p("Автоматический тестбенч проверяет три сценария: победный маршрут за 12 ходов; "
  "три попытки пройти в верхнюю стену (счётчик остаётся 0); частичный маршрут из "
  "4 ходов без победы. Отдельный тест tb_sokoban_states.v проверяет проигрыш за 18 ходов, "
  "рестарт R после проигрыша и победы. Интерактивный мост позволяет пройти уровень вручную.")
p("Фрагмент игрового цикла:")
code("""WAIT_KEY:
    LOAD R1, [R11 + 2]      // KEY_STATUS
    BEQ  WAIT_KEY
    LOAD R2, [R11 + 1]      // KEY_DATA
    STORE R0, [R11 + 1]     // подтверждение приёма
    LDI  R3, 119            // 'w'
    CMP  R2, R3
    BEQ  MOVE_UP
    ...                     // 'a', 's', 'd', 'q'
    JMP  WAIT_KEY""")

h2("5.4 Сводка программ")
p("Характеристики прошивок приведены в таблице 8. Размер указан по числу команд "
  "в листинге; такты — по результатам симуляции.")
caption("Таблица 8 – Прошивки варианта № 16")
table([
    ["Программа", "Файл", "Команд", "Результат"],
    ["Бинарный поиск", "firmware/binary_search.hex", "24", "3 вектора: 6 / 0 / 0xFFFF"],
    ["Стиральная машина", "firmware/washing_machine.hex", "58", "3 сценария, 5 этапов"],
    ["Sokoban", "firmware/sokoban.hex", "254", "3 сценария + endgame 4/4 (win/lose/R)"],
], widths=[4.0, 5.5, 2.2, 4.8])

# ---------------------------------------------------------------------------
# 6 verification / bridge
# ---------------------------------------------------------------------------
h1("6 ИНТЕРАКТИВНЫЙ МОСТ И ВЕРИФИКАЦИЯ")
h2("6.1 Методика верификации")
p("Верификация выполняется на трёх уровнях. Первый — модульные проверки RTL в "
  "Icarus Verilog. Второй — автоматические тестбенчи, которые подают тестовые векторы "
  "и проверяют контрольные точки. Третий — интерактивная игра на RTL-модели, где "
  "нажатия подаёт человек.")
p("Для каждого уровня сохраняются временные диаграммы VCD, которые можно открыть "
  "в GTKWave. Автоматические тестбенчи завершаются сообщением PASSED или FAILED; "
  "интерактивный мост выводит карту и статус в терминал.")
p("Каждый тестбенч печатает пошаговый протокол, а не только итоговый PASSED. "
  "Для бинарного поиска выводятся LOW, HIGH, MID, A[MID] и решение на каждой итерации; "
  "для стиральной машины — номер этапа, маска LED и значения таймера; для Sokoban — "
  "нажатая клавиша, позиция игрока, счётчик ходов и статус победы. Поэтому результат "
  "можно объяснить по логу, не открывая исходники.")

h2("6.2 Автоматические тестбенчи")
p("Состав тестбенчей и проверяемые сценарии приведены в таблице 9.")
caption("Таблица 9 – Автоматические тестбенчи")
table([
    ["Тестбенч", "Проверяет", "Результат"],
    ["tb_binary_search.v", "3 вектора: 77, 10, 50", "PASSED 3/3"],
    ["tb_washing_machine.v", "Полный цикл + 2 сброса", "PASSED 3/3"],
    ["tb_sokoban.v", "Победа, стена, частичный путь", "PASSED 3/3"],
    ["tb_sokoban_states.v", "Проигрыш в углу, R-рестарт после lose/win", "PASSED 4/4"],
    ["tb_interactive.v", "Мост клавиатуры и UART", "Ручное прохождение"],
    ["test_sokoban_gui.py", "cocotb + pygame, окно и клавиатура", "PASS"],
], widths=[4.5, 7.0, 5.0])
p("Тестбенч Sokoban проверяет три сценария. Первый — победная последовательность "
  "s, s, s, s, d, d, d, d, s, d, w, w: после 12 ходов ящик на цели, GAME_STATUS = 1. "
  "Второй — три попытки пройти в верхнюю стену: счётчик ходов остаётся 0, победы нет. "
  "Третий — четыре шага вниз: счётчик равен 4, победы нет. После каждого сценария "
  "команда q останавливает процессор. Тест tb_sokoban_states.v дополнительно проверяет "
  "проигрыш при ящике в углу (18 ходов, статус 2), рестарт R после проигрыша и победы, "
  "а также запрет ходов после окончания игры.")

h2("6.3 Интерактивный мост к RTL")
p("Автоматический тестбенч не доказывает, что играть можно вручную. Для этого "
  "реализован мост sim/tb_interactive.v + sim/play_rtl.py. Скрипт переводит терминал "
  "в неканонический режим и передаёт нажатия в stdin процесса vvp.")
p("Тестбенч открывает /dev/stdin через $fopen и блокируется в $fgetc ровно в тот такт, "
  "когда прошивка опрашивает пустой регистр MMIO[0xFF02]. Модельное время в этот момент "
  "остановлено, поэтому темп игры задаёт человек. Полученный байт выставляется на "
  "ext_key_data и стробируется ext_key_strobe на один такт; прошивка читает его из "
  "MMIO[0xFF01].")
p("Каждый символ, записываемый прошивкой в UART MMIO[0xFF00], немедленно выводится "
  "в stdout. Скрипт собирает кадр 10 × 10, отображает плитки эмодзи (стена, игрок, ящик, цель), показывает число ходов "
  "и статус победы. Поддерживаются WASD, стрелки и русская раскладка ЦФЫВ; выход — Q "
  "или Ctrl+C.")
p("Критерий готовности — ручное прохождение уровня без заранее заданной "
  "последовательности клавиш. Проверено: победа за 12 ходов, кадр содержит «*» на цели "
  "и статус «ПОБЕДА», после Q процессор останавливается. Запуск: make play.")
p("Дополнительно реализован второй вариант моста — графический: cocotb + pygame. "
  "Скрипт sim/test_sokoban_gui.py запускает ту же RTL-модель, подаёт нажатия в "
  "ext_key_data/ext_key_strobe и читает карту 10×10 непосредственно из RAM "
  "u_memory.ram; окно pygame рисует стену, пол, цель, ящик и игрока. "
  "Запуск: make setup_gui (один раз), затем make play_gui.")

h2("6.4 Временные диаграммы")
p("При симуляции формируются файлы waveform_binary_search.vcd, "
  "waveform_washing_machine.vcd, waveform_sokoban.vcd и (опционально) "
  "waveform_sokoban_interactive.vcd. На диаграммах видны фронты clk, смена PC, "
  "стробы mem_re/mem_we и запись результатов в регистры.")
p("Все приведённые ниже рисунки — скриншоты окна GTKWave 3.3.116 с диаграммами, "
  "построенными по собственным VCD-файлам, которые создаются тестбенчами "
  "tb_binary_search.v, tb_washing_machine.v и tb_sokoban.v. Это не внешние "
  "иллюстрации: источник данных — выполнение RTL-модели в Icarus Verilog. "
  "Требование показывать временные диаграммы в GTKWave для подтверждения работы "
  "алгоритмов задано в разделе проверки курсовой работы.")
p("Для интерактивного режима дамп включается плюсаргом +dump: "
  "vvp sim/tb_interactive.vvp +dump. Это позволяет записать диаграмму ручной игры "
  "для защиты.")
p("На рисунке 2 приведён фрагмент выполнения бинарного поиска в окне "
  "275–305 нс (маркер 285 нс): фронты clk, current_pc, состояние FSM (state), стробы "
  "cpu_mem_re/cpu_mem_we, адрес cpu_mem_addr и данные cpu_mem_rdata/alu_result. "
  "Видно, что чтение памяти выполняется отдельным тактом S_MEM_READ, а адрес "
  "удерживается на шине до завершения операции.")
picture(os.path.join(BASE, "docs", "waveform_binary_search.png"), 16.0)
caption("Рисунок 2 – Временная диаграмма бинарного поиска (GTKWave, окно 275–305 нс)")
p("На рисунке 3 показана работа контроллера стиральной машины в окне "
  "200–1300 нс (маркер 855 нс): маска stage_leds меняется с 00001 на 00010, "
  "таймер ext_rpn_display проходит 3 → 2 → 1, а state и current_pc показывают "
  "исполнение прошивки. По этим сигналам виден переход к следующему этапу.")
picture(os.path.join(BASE, "docs", "waveform_washing_machine.png"), 16.0)
caption("Рисунок 3 – Временная диаграмма стиральной машины (GTKWave, окно 200–1300 нс)")
p("На рисунке 4 показан приём нажатия в Sokoban в окне 25,4–27,8 мкс "
  "(маркер 27,425 мкс): импульс ext_key_strobe, установка флага key_available "
  "в контроллере MMIO, изменение счётчика ext_moves_count с 0 на 1, статус "
  "ext_game_won и выход ускорителя push_logic_res. Интервал между стробом и "
  "обновлением счётчика соответствует опросу клавиатуры и обработке хода.")
picture(os.path.join(BASE, "docs", "waveform_sokoban_input.png"), 16.0)
caption("Рисунок 4 – Временная диаграмма Sokoban: клавиша, MMIO и счётчик ходов (GTKWave)")

h2("6.5 Результаты верификации")
p("Сводка результатов приведена в таблице 10.")
caption("Таблица 10 – Результаты проверок")
table([
    ["Проверка", "Команда", "Результат"],
    ["Бинарный поиск", "make sim_grade3", "3/3: 77→6, 10→0, 50→0xFFFF"],
    ["Стиральная машина", "make sim_grade4", "3/3: полный цикл + 2 сброса"],
    ["Sokoban (авто)", "make sim_grade5", "3/3 + endgame 4/4: win/lose/R"],
    ["Sokoban (вручную)", "make play", "Сообщения win/lose, R — заново, Q — выход"],
    ["Sokoban (cocotb)", "make play_gui", "Окно pygame, победа за 12 ходов"],
    ["Cross-verification", "make verify_asm", "26/26 слов, 5/5 образов"],
    ["RTL lint", "make lint", "Без предупреждений Icarus"],
    ["Весь регресс", "make sim_all", "Все сценарии PASSED"],
], widths=[4.2, 5.0, 7.3])
p("Границы проверки: на каждую задачу автоматически проверяются три основных сценария "
  "(плюс 4 endgame-сценария Sokoban), но это не исчерпывающий перебор игровых ситуаций; "
  "синтез на конкретной ПЛИС в рамках работы не выполнялся. Эти ограничения явно указаны "
  "в заключении.")

h2("6.6 Self-review RTL")
p("Дополнительно выполнен просмотр RTL и сборка всех модулей и тестбенчей командой "
  "make lint (iverilog -Wall -g2012): предупреждений нет.")
for t in [
    "комбинационные блоки always @(*) задают выход по умолчанию или во всех ветвях; "
    "последовательные блоки используют posedge clk и сброс, latch-предупреждений нет;",
    "разрядность шин и констант задана явно; операции сдвигов и смещений ограничены "
    "полевыми размерами (Imm4, Offset4);",
    "конвейер, кэш и Hazard Unit в архитектуру не входят, поэтому соответствующие "
    "проверки неприменимы; межмодульные взаимодействия проверены тестбенчами;",
    "полный синтез и анализ таймингов не выполнялся — ресурсы в главе 7 являются оценкой.",
]:
    bullet(t)

# ---------------------------------------------------------------------------
# 7 resources
# ---------------------------------------------------------------------------
h1("7 ОЦЕНКА РЕСУРСОВ И БЫСТРОДЕЙСТВИЯ")
h2("7.1 Методика оценки")
p("Оценка ресурсов выполнена по структуре RTL-модулей: числу регистров, мультиплексоров, "
  "сумматоров и таблиц дешифрации. Точные значения зависят от САПР и настроек синтеза, "
  "поэтому таблица 11 содержит оценочные величины, а не результат полного маршрута "
  "синтеза и трассировки.")
caption("Таблица 11 – Оценочные ресурсы SoC")
table([
    ["Модуль", "LUT", "Триггеры", "BRAM"],
    ["cpu_core", "≈142", "≈52", "0"],
    ["register_file", "≈96", "240 (15 × 16)", "0"],
    ["alu + push_logic", "≈68", "0", "0"],
    ["memory_top", "≈32", "0", "2"],
    ["mmio", "≈84", "≈48", "0"],
    ["Итого soc_top", "≈422", "≈340", "2"],
], widths=[5.4, 3.0, 4.2, 3.0])

h2("7.2 Быстродействие")
p("Критический путь проходит через дешифрацию команды, чтение регистров, АЛУ с "
  "PUSH_LOGIC и мультиплексор записи. Комбинационный ускоритель добавляет к пути "
  "несколько уровней сравнения кодов плиток. Оценочная максимальная частота для "
  "ПЛИС класса Artix-7 — около 110–115 МГц; это ориентир, требующий подтверждения "
  "синтезом.")
p("По числу тактов многотактное ядро уступает конвейерному: команда занимает несколько "
  "тактов, а LOAD — дополнительный такт памяти. Для выбранных задач это компенсируется "
  "простотой и предсказуемостью; выигрыш PUSH_LOGIC достигается за счёт сокращения "
  "числа инструкций на ход, а не за счёт тактовой частоты.")

h2("7.3 Ограничения оценки")
p("В работе не выполнялся полный синтез и анализ таймингов вендора, поэтому значения "
  "LUT/FF и Fmax следует рассматривать как оценку. Для финальной защиты рекомендуется "
  "прогнать синтез в Vivado или Yosys и заменить оценочные значения фактическими.")

# ---------------------------------------------------------------------------
# 8 operation
# ---------------------------------------------------------------------------
h1("8 РУКОВОДСТВО ПО ЗАПУСКУ")
h2("8.1 Структура проекта")
p("Основные каталоги проекта:")
code("""rtl/         — синтезируемые модули Verilog
toolchain/   — ассемблер и дизассемблер
asm/         — исходные программы на ассемблере
firmware/    — .hex и .lst, файлы данных
sim/         — тестбенчи и интерактивные скрипты
docs/        — схема, РПЗ, генераторы отчёта
Makefile     — сборка и запуск сценариев""")

h2("8.2 Команды сборки и запуска")
caption("Таблица 12 – Основные команды Makefile")
table([
    ["Команда", "Действие"],
    ["make assemble", "Собрать все прошивки в .hex и .lst"],
    ["make verify_asm", "Cross-verification ассемблера и прошивок"],
    ["make lint", "Проверить RTL и тестбенчи через iverilog -Wall"],
    ["make sim_grade3", "Бинарный поиск"],
    ["make sim_grade4", "Стиральная машина"],
    ["make sim_grade5", "Sokoban, автоматический тест"],
    ["make sim_all", "Все автоматические тесты"],
    ["make play", "Интерактивная игра на RTL-модели"],
    ["make play_emu", "Игра на Python-эмуляторе (резерв)"],
    ["make clean", "Удалить .vvp и .vcd"],
], widths=[5.2, 11.3])

h2("8.3 Сценарий демонстрации")
p("Рекомендуемый порядок показа:", indent=1.25)
for t in [
    "показать схему архитектуры и назвать состав SoC;",
    "запустить make sim_all и показать PASSED по трём задачам;",
    "запустить make play и пройти Sokoban с клавиатуры;",
    "показать листинг PUSH_LOGIC и объяснить упаковку результата;",
    "открыть VCD в GTKWave и показать стробы памяти;",
    "назвать ограничения: без конвейера и кэша, оценка ресурсов без полного синтеза.",
]:
    bullet(t)

h2("8.4 Типовые проблемы")
p("Если vvp не находит firmware/sokoban.hex, нужно выполнить make assemble. "
  "Если терминал не реагирует на клавиши, запускать игру следует из настоящего "
  "терминала, а не из перенаправленного потока: мост читает /dev/stdin. "
  "Если после Q процессор не остановился, проверить, что прошивка содержит обработку "
  "клавиши q.")

# ---------------------------------------------------------------------------
# conclusion
# ---------------------------------------------------------------------------
h1("ЗАКЛЮЧЕНИЕ")
p("В ходе курсового проекта разработана и проверена 16-разрядная система на кристалле "
  "на языке Verilog. Спроектированы процессорное ядро с собственной системой "
  "команд, гарвардская память, контроллер MMIO и аппаратный ускоритель PUSH_LOGIC.")
p("Разработан двухпроходный кросс-ассемблер, который переводит мнемоники и метки в "
  "16-битный машинный код и формирует .hex для загрузки в ROM. Реализованы три "
  "программы варианта № 16:")
for t in [
    "бинарный поиск в массиве из 16 элементов — индекс 6 за 102 такта;",
    "контроллер стиральной машины — пять этапов с индикацией и таймером;",
    "Sokoban — победа за 12 ходов с аппаратным ускорением PUSH_LOGIC.",
]:
    bullet(t)
p("Реализован интерактивный мост: игра запускается командой make play, нажатия "
  "подаются с клавиатуры, инструкции исполняет RTL-модель. Это устраняет разрыв между "
  "автоматическим тестом и ручной демонстрацией.")
p("Оценены ресурсы и быстродействие. Значения LUT/FF и Fmax являются оценочными; "
  "полный синтез и анализ таймингов остаются направлением дальнейшей работы. "
  "Другие направления развития — конвейер, кэш, расширение адресного пространства "
  "и замена файловых источников данных на потоковые интерфейсы.")
p("Все требования технического задания по варианту № 16 выполнены в проверенных "
  "сценариях; границы проверки указаны в главе 6.")

# ---------------------------------------------------------------------------
# sources
# ---------------------------------------------------------------------------
h1("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")
sources = [
    "ГОСТ 7.32–2017. Отчёт о научно-исследовательской работе. Структура и правила оформления. — М.: Стандартинформ, 2017.",
    "Угрюмов Е. П. Цифровая схемотехника: учеб. пособие для вузов. — 3-е изд. — СПб.: БХВ-Петербург, 2010. — 960 с.",
    "Харрис Д. М., Харрис С. Л. Цифровая схемотехника и архитектура компьютера: RISC-V Edition. — М.: ДМК Пресс, 2022. — 760 с.",
    "Поляков А. К. Языки Verilog и VHDL в проектировании цифровых систем на ПЛИС. — М.: СОЛОН-Пресс, 2012. — 320 с.",
    "IEEE Std 1364–2005. IEEE Standard for Verilog Hardware Description Language. — New York: IEEE, 2006.",
    "Icarus Verilog Documentation. — URL: https://iverilog.readthedocs.io/ (дата обращения: 10.12.2026).",
    "Маслеников К. Ю., Спиридонов С. Б. Методические указания к лабораторным работам и курсовому проектированию по дисциплине «Вычислительные средства АСОИУ». — М.: МГТУ им. Н.Э. Баумана, 2026.",
    "Таненбаум Э., Остин Т. Архитектура компьютера. — 6-е изд. — СПб.: Питер, 2019. — 816 с.",
    "Patterson D. A., Hennessy J. L. Computer Organization and Design: The Hardware/Software Interface. — 5th ed. — Morgan Kaufmann, 2013. — 800 p.",
    "Репозиторий курсового проекта. — URL: https://github.com/SachaXoDev/Khodina_IU5-51B_VS_ASOIU_Coursework_2026 (дата обращения: 15.12.2026).",
]
for i, s in enumerate(sources, 1):
    p(f"{i}. {s}", indent=0)

# ---------------------------------------------------------------------------
# appendices
# ---------------------------------------------------------------------------
h1("ПРИЛОЖЕНИЕ А. ЛИСТИНГИ RTL-МОДУЛЕЙ")
p("Ниже приведены полные тексты всех RTL-модулей SoC.")
for title, path in [
    ("А.1 Модуль верхнего уровня soc_top.v", "rtl/soc_top.v"),
    ("А.2 Процессорное ядро cpu_core.v", "rtl/cpu_core.v"),
    ("А.3 АЛУ alu.v", "rtl/alu.v"),
    ("А.4 Ускоритель PUSH_LOGIC push_logic.v", "rtl/push_logic.v"),
    ("А.5 Ускоритель CROSS_XOR cross_xor.v", "rtl/cross_xor.v"),
    ("А.6 Регистровый файл register_file.v", "rtl/register_file.v"),
    ("А.7 Память memory_top.v", "rtl/memory_top.v"),
    ("А.8 Контроллер MMIO mmio.v", "rtl/mmio.v"),
]:
    h2(title)
    with open(os.path.join(BASE, path), encoding="utf-8") as f:
        code(f.read(), 7.5)

h1("ПРИЛОЖЕНИЕ Б. ЛИСТИНГИ ПРОШИВОК")
for title, path in [
    ("Б.1 Бинарный поиск (grade3_binary_search.asm)", "asm/grade3_binary_search.asm"),
    ("Б.2 Стиральная машина (grade4_washing_machine.asm)", "asm/grade4_washing_machine.asm"),
    ("Б.3 Sokoban (grade5_sokoban.asm)", "asm/grade5_sokoban.asm"),
]:
    h2(title)
    with open(os.path.join(BASE, path), encoding="utf-8") as f:
        code(f.read(), 7.5)

for title, path in [
    ("Б.4 Машинный код бинарного поиска (firmware/binary_search.lst)", "firmware/binary_search.lst"),
    ("Б.5 Машинный код стиральной машины (firmware/washing_machine.lst)", "firmware/washing_machine.lst"),
    ("Б.6 Машинный код Sokoban (firmware/sokoban.lst)", "firmware/sokoban.lst"),
]:
    h2(title)
    with open(os.path.join(BASE, path), encoding="utf-8") as f:
        code(f.read(), 7.5)

h1("ПРИЛОЖЕНИЕ В. ЛИСТИНГ КРОСС-АССЕМБЛЕРА")
p("Полный текст двухпроходного ассемблера toolchain/assembler.py. "
  "Он переводит мнемоники процессора в .hex и .lst; поддержаны метки, "
  "комментарии и псевдоинструкции. Данные RAM формирует firmware/gen_ram.py.")
with open(os.path.join(BASE, "toolchain", "assembler.py"), encoding="utf-8") as f:
    code(f.read(), 7.5)

# ---------------------------------------------------------------------------
# save
# ---------------------------------------------------------------------------
enable_field_update()
doc.save(OUT)
print("RPZ generated:", OUT)

PDF = OUT.replace(".docx", ".pdf")
try:
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf",
         "--outdir", os.path.dirname(OUT), OUT],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print("PDF generated:", PDF)
except Exception as exc:
    print("PDF conversion failed:", exc)

for ext in (".docx", ".pdf"):
    src = OUT if ext == ".docx" else PDF
    if not os.path.exists(src):
        continue
    for dest_dir in (os.path.expanduser("~/Desktop"), os.path.expanduser("~/асоиу")):
        dest = os.path.join(dest_dir, os.path.basename(src))
        try:
            shutil.copy2(src, dest)
            print("Copied to:", dest)
        except Exception as exc:
            print("Copy failed:", dest, exc)
