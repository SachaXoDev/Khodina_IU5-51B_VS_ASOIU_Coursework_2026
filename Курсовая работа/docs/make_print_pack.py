#!/usr/bin/env python3
"""Build the printable pack from the MGTU title/assignment template.

Pages:
  1) title page, 2) assignment, 3) calendar plan.
The first two pages are edited directly in the DOCX template so that
fonts, margins, emblem, lines, bold/underline and table geometry match it 1:1.
"""

import os
import shutil
import subprocess
from copy import deepcopy

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "docs", "template_print_pack.docx")
OUT = os.path.join(BASE, "docs", "Печать_титул_задание_календарный_план.docx")
PDF = OUT.replace(".docx", ".pdf")

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def set_text(node, text):
    node.text = text
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        node.set(XML_SPACE, "preserve")
    elif XML_SPACE in node.attrib:
        del node.attrib[XML_SPACE]


def build():
    doc = Document(TEMPLATE)
    ts = doc.element.body.findall(".//" + qn("w:t"))

    # ------------------------------------------------------------------
    # Page 1: title page
    # ------------------------------------------------------------------
    set_text(ts[11], "РАСЧЁТНО-ПОЯСНИТЕЛЬНАЯ ЗАПИСКА")

    set_text(ts[13], "Ходина ")
    set_text(ts[14], "А. П.")
    set_text(ts[16], "ИУ5-51Б")
    for i in (17, 18, 19):
        set_text(ts[i], "")

    set_text(ts[20], "Дисциплина")
    set_text(ts[21], "Вычислительные средства АСОИУ")
    set_text(ts[22], "Тема ")
    set_text(ts[23], "работы")
    set_text(ts[24], "Разработка 16-разрядной системы на кристалле")
    set_text(ts[25], "с аппаратным ускорителем Sokoban")

    set_text(ts[27], "ИУ5-51Б")
    set_text(ts[28], "")
    set_text(ts[29], "Ходина ")
    set_text(ts[30], "А. П.")
    set_text(ts[40], "Руководитель проекта")
    set_text(ts[41], "Земляков В. Н.")

    # ------------------------------------------------------------------
    # Page 2: assignment
    # ------------------------------------------------------------------
    set_text(ts[64], "на выполнение курсового проекта")
    set_text(ts[65], "«Вычислительные средства АСОИУ»")
    set_text(ts[66], "(Дисциплина)")

    set_text(ts[67], "Студент  Ходина А. П. ")
    set_text(ts[68], "2")
    set_text(ts[69], "курса группы")
    set_text(ts[70], "ИУ5-51Б")

    set_text(ts[75], "«02»")
    set_text(ts[76], "ноября")
    set_text(ts[77], "2026 г. по")
    set_text(ts[78], "«17»")
    set_text(ts[79], "декабря")
    set_text(ts[80], "2026 г.")

    set_text(ts[85], "Руководитель курсового проекта от кафедры:")
    set_text(ts[86], "Земляков В. Н.")

    items = [
        "Проанализировать задание и сформулировать технические требования.",
        "Спроектировать архитектуру процессора: регистры, форматы команд, карту памяти и MMIO.",
        "Реализовать процессорное ядро, память и контроллер периферии на языке Verilog.",
        "Разработать двухпроходный кросс-ассемблер и дизассемблер.",
        "Реализовать бинарный поиск, контроллер стиральной машины и Sokoban.",
        "Разработать аппаратный ускоритель PUSH_LOGIC и встроить его в АЛУ.",
        "Реализовать интерактивный мост «терминал — RTL-симулятор».",
        "Провести верификацию, оценить ресурсы и оформить РПЗ.",
    ]
    for i, item in enumerate(items[:7]):
        set_text(ts[89 + i], item)

    # Add the 8th item by duplicating the last numbered paragraph.
    par95 = ts[95].getparent().getparent()
    newp = deepcopy(par95)
    newts = newp.findall(".//" + qn("w:t"))
    set_text(newts[0], items[7])
    for extra in newts[1:]:
        set_text(extra, "")
    par95.addnext(newp)

    set_text(ts[97], "«02»")
    set_text(ts[98], "ноября")
    set_text(ts[100], "Руководитель проекта")
    set_text(ts[102], "Земляков В. Н.")

    # Remove yellow placeholder highlighting inherited from the template.
    for hl in doc.element.body.findall(".//" + qn("w:highlight")):
        hl.getparent().remove(hl)

    # ------------------------------------------------------------------
    # Page 3: calendar plan
    # ------------------------------------------------------------------
    doc.add_page_break()

    def cp(text="", size=12, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, after=0):
        par = doc.add_paragraph()
        par.alignment = align
        pf = par.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(after)
        pf.line_spacing = 1.15
        if text:
            run = par.add_run(text)
            run.font.name = "Times New Roman"
            run.font.size = Pt(size)
            run.font.bold = bold
        return par

    cp("КАЛЕНДАРНЫЙ ПЛАН", 14, True, after=4)
    cp("выполнения курсового проекта по дисциплине «Вычислительные средства АСОИУ»",
       11, False, after=6)
    cp("Студент: Ходина А. П.    Группа: ИУ5-51Б    Вариант: № 16",
       11, False, WD_ALIGN_PARAGRAPH.LEFT)
    cp("", 11)

    rows = [
        ["№", "Этап", "Содержание работ", "Срок"],
        ["1", "Анализ задания", "Требования, архитектура, система команд, карта памяти", "02.11–08.11"],
        ["2", "RTL-ядро", "Процессор, ROM/RAM, MMIO, первые тесты", "09.11–15.11"],
        ["3", "Toolchain", "Двухпроходный ассемблер, бинарный поиск", "16.11–22.11"],
        ["4", "Задача № 23", "Контроллер стиральной машины, отладка", "23.11–29.11"],
        ["5", "Задача № 18", "Sokoban, аппаратный PUSH_LOGIC", "30.11–06.12"],
        ["6", "Мост и тесты", "Интерактивный RTL-мост, тесты", "07.12–13.12"],
        ["7", "Оформление", "РПЗ, презентация, печать документов", "14.12–16.12"],
        ["8", "Защита", "Демонстрация и ответы на вопросы", "17.12"],
    ]
    tbl = doc.add_table(rows=len(rows), cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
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
    widths = [1.0, 3.6, 8.8, 3.0]
    for i, w in enumerate(widths):
        tbl.columns[i].width = Cm(w)
    for r, vals in enumerate(rows):
        for c, val in enumerate(vals):
            cell = tbl.cell(r, c)
            par = cell.paragraphs[0]
            par.alignment = (WD_ALIGN_PARAGRAPH.CENTER if r == 0
                             else WD_ALIGN_PARAGRAPH.LEFT)
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_before = Pt(1)
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.0
            run = par.add_run(str(val))
            run.font.name = "Times New Roman"
            run.font.size = Pt(10.5)
            run.font.bold = (r == 0)

    cp("", 11)
    cp("Студент: _______________________ / Ходина А. П. /", 11, False,
       WD_ALIGN_PARAGRAPH.LEFT)
    cp("Руководитель: _______________________ / Земляков В. Н. /", 11, False,
       WD_ALIGN_PARAGRAPH.LEFT)
    cp("", 11)
    cp("«___» __________ 2026 г.", 11, False, WD_ALIGN_PARAGRAPH.LEFT)

    doc.save(OUT)
    print("DOCX saved:", OUT)


build()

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
