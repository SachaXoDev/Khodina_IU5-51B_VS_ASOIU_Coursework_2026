#!/usr/bin/env python3
"""Build a printable pack: title page, assignment, calendar plan."""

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
OUT = os.path.join(BASE, "docs", "Печать_титул_задание_календарный_план.docx")
PDF = OUT.replace(".docx", ".pdf")
FONT = "Times New Roman"


def add_run(par, text, size=12, bold=False):
    r = par.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)
    return r


def p(text="", size=12, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
      indent=1.25, before=0, after=0, spacing=1.15):
    par = doc.add_paragraph()
    par.alignment = align
    par.paragraph_format.first_line_indent = Cm(indent) if indent else Cm(0)
    par.paragraph_format.space_before = Pt(before)
    par.paragraph_format.space_after = Pt(after)
    par.paragraph_format.line_spacing = spacing
    if text:
        add_run(par, text, size, bold)
    return par


def table(rows, widths, size=11):
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, w in enumerate(widths):
        tbl.columns[i].width = Cm(w)
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            cell = tbl.cell(r, c)
            par = cell.paragraphs[0]
            par.alignment = (WD_ALIGN_PARAGRAPH.CENTER if r == 0 else WD_ALIGN_PARAGRAPH.LEFT)
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_before = Pt(1)
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.0
            add_run(par, str(value), size, bold=(r == 0))
    for row in tbl.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:trHeight w:val="560" w:hRule="atLeast" {nsdecls("w")}/>'))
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
sec.left_margin = Cm(3)
sec.right_margin = Cm(1.5)
sec.top_margin = Cm(2)
sec.bottom_margin = Cm(2)
sec.different_first_page_header_footer = True
footer(sec)

style = doc.styles["Normal"]
style.font.name = FONT
style.font.size = Pt(12)

# ---------------------------------------------------------------------------
# 1. Title page
# ---------------------------------------------------------------------------
p("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
  11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("Федеральное государственное автономное образовательное учреждение",
  11.5, False, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("высшего образования", 11.5, False, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("«МОСКОВСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ",
  11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("ИМЕНИ Н.Э. БАУМАНА (НАЦИОНАЛЬНЫЙ ИССЛЕДОВАТЕЛЬСКИЙ УНИВЕРСИТЕТ)»",
  11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("(МГТУ им. Н.Э. Баумана)", 11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("", indent=0)
p("ФАКУЛЬТЕТ «ИНФОРМАТИКА И СИСТЕМЫ УПРАВЛЕНИЯ» (ИУ)",
  11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("КАФЕДРА «СИСТЕМЫ ОБРАБОТКИ ИНФОРМАЦИИ И УПРАВЛЕНИЯ» (ИУ5)",
  11.5, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
for _ in range(3):
    p("", indent=0)
p("РАСЧЁТНО-ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", 18, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("к курсовому проекту по дисциплине", 13, False, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("«Вычислительные средства АСОИУ»", 13, True, WD_ALIGN_PARAGRAPH.CENTER, 0)
p("", indent=0)
p("Тема: «Разработка 16-разрядной системы на кристалле", 13, True,
  WD_ALIGN_PARAGRAPH.CENTER, 0)
p("на языке Verilog с аппаратным ускорителем игровой логики Sokoban»", 13, True,
  WD_ALIGN_PARAGRAPH.CENTER, 0)
p("Вариант № 16", 13, False, WD_ALIGN_PARAGRAPH.CENTER, 0)
for _ in range(2):
    p("", indent=0)

info = table([
    ["Студент:", "студент группы ИУ5-51Б\nХодина А. П.\n_______________________\n(подпись, дата)"],
    ["Руководитель:", "преподаватель кафедры ИУ5\nЗемляков В. Н. / Маслеников К. Ю.\n_______________________\n(подпись, дата)"],
    ["Оценка:", "_______________________"],
], [4.0, 10.0], 11)
# remove borders of the info table
tblPr = info._tbl.tblPr
borders = OxmlElement("w:tblBorders")
for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "nil")
    borders.append(el)
tblPr.append(borders)

p("", indent=0)
p("Москва, 2026 г.", 12, False, WD_ALIGN_PARAGRAPH.CENTER, 0)

# ---------------------------------------------------------------------------
# 2. Assignment
# ---------------------------------------------------------------------------
doc.add_page_break()
p("УТВЕРЖДАЮ", 11, True, WD_ALIGN_PARAGRAPH.RIGHT, 0)
p("Заведующий кафедрой ИУ5", 11, False, WD_ALIGN_PARAGRAPH.RIGHT, 0)
p("_______________ / В.И. Терехов /", 11, False, WD_ALIGN_PARAGRAPH.RIGHT, 0)
p("«___» __________ 2026 г.", 11, False, WD_ALIGN_PARAGRAPH.RIGHT, 0)
p("", indent=0)
p("ЗАДАНИЕ НА КУРСОВОЙ ПРОЕКТ", 14, True, WD_ALIGN_PARAGRAPH.CENTER, 0, after=4)
p("Студент: Ходина А. П.    Группа: ИУ5-51Б    Вариант: № 16", 11.5, True, indent=0)
p("Дисциплина: «Вычислительные средства АСОИУ»", 11.5, False, indent=0)
p("Тема: «Разработка 16-разрядной системы на кристалле на языке "
  "Verilog с аппаратным ускорителем игровой логики Sokoban»", 11.5, False, indent=0)
p("", indent=0)
p("Исходные данные:", 11.5, True, indent=0)
for line in [
    "— хэш-генератор вариантов кафедры ИУ5 для группы ИУ5-51Б, вариант № 16;",
    "— задача № 16 — бинарный поиск в массиве из 16 элементов;",
    "— задача № 23 — конечный автомат контроллера стиральной машины;",
    "— задача № 18 — игра Sokoban на поле 10 × 10;",
    "— язык Verilog-2012, симулятор Icarus Verilog, Python 3.",
]:
    p(line, 11.5, False, indent=0)
p("", indent=0)
p("Содержание работы:", 11.5, True, indent=0)
for item in [
    "1. Проанализировать задание и сформулировать технические требования.",
    "2. Спроектировать архитектуру процессора: регистры, форматы команд, карту памяти и MMIO.",
    "3. Реализовать процессорное ядро, память и контроллер периферии на языке Verilog.",
    "4. Разработать двухпроходный кросс-ассемблер и дизассемблер.",
    "5. Реализовать бинарный поиск, контроллер стиральной машины и Sokoban.",
    "6. Разработать аппаратный ускоритель PUSH_LOGIC и встроить его в АЛУ.",
    "7. Реализовать интерактивный мост «терминал — RTL-симулятор».",
    "8. Провести верификацию, оценить ресурсы и оформить РПЗ.",
]:
    p(item, 11.5, False, indent=0)
p("", indent=0)
p("Срок представления работы: 17.12.2026.", 11.5, False, indent=0)
p("Руководитель: преподаватель кафедры ИУ5 Земляков В. Н. / Маслеников К. Ю.", 11.5, False, indent=0)
p("", indent=0)
p("Задание выдано «___» __________ 2026 г.", 11.5, False, indent=0)
p("Руководитель: ________________ / Земляков В. Н. /", 11.5, False, indent=0)
p("Студент: ________________ / Ходина А. П. /", 11.5, False, indent=0)

# ---------------------------------------------------------------------------
# 3. Calendar plan
# ---------------------------------------------------------------------------
doc.add_page_break()
p("КАЛЕНДАРНЫЙ ПЛАН", 14, True, WD_ALIGN_PARAGRAPH.CENTER, 0, after=4)
p("выполнения курсового проекта по дисциплине «Вычислительные средства АСОИУ»",
  11, False, WD_ALIGN_PARAGRAPH.CENTER, 0, after=4)
p("Студент: Ходина А. П.    Группа: ИУ5-51Б    Вариант: № 16", 11, False, indent=0)
p("", indent=0)
table([
    ["№", "Этап", "Содержание работ", "Срок"],
    ["1", "Анализ задания", "Требования, архитектура, система команд, карта памяти", "02.11–08.11"],
    ["2", "RTL-ядро", "Процессор, ROM/RAM, MMIO, первые тесты", "09.11–15.11"],
    ["3", "Toolchain", "Двухпроходный ассемблер, бинарный поиск", "16.11–22.11"],
    ["4", "Задача № 23", "Контроллер стиральной машины, отладка", "23.11–29.11"],
    ["5", "Задача № 18", "Sokoban, аппаратный PUSH_LOGIC", "30.11–06.12"],
    ["6", "Мост и тесты", "Интерактивный RTL-мост, три сценария на задачу", "07.12–13.12"],
    ["7", "Оформление", "РПЗ, презентация, печать документов", "14.12–16.12"],
    ["8", "Защита", "Демонстрация и ответы на вопросы", "17.12"],
], [1.0, 3.6, 8.8, 3.0], 10.5)
p("", indent=0)
p("Студент: _______________________ / Ходина А. П. /", 11, False, indent=0)
p("Руководитель: _______________________ / Земляков В. Н. /", 11, False, indent=0)
p("", indent=0)
p("«___» __________ 2026 г.", 11, False, indent=0)

doc.save(OUT)
print("DOCX saved:", OUT)

try:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", os.path.dirname(OUT), OUT],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF saved:", PDF)
    for dest in (os.path.expanduser("~/Desktop/Печать_титул_задание_календарный_план.pdf"),
                 os.path.expanduser("~/асоиу/Печать_титул_задание_календарный_план.pdf")):
        shutil.copy2(PDF, dest)
        print("Copied:", dest)
except Exception as exc:
    print("PDF conversion failed:", exc)
