#!/usr/bin/env python3
"""Build the printable pack: template title/assignment + calendar plan."""

import os
import shutil
import subprocess

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from template_fill import fill_title_assignment

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "docs", "template_print_pack.docx")
OUT = os.path.join(BASE, "docs", "Печать_титул_задание_календарный_план.docx")
PDF = OUT.replace(".docx", ".pdf")


def build_calendar(doc):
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
    for i, w in enumerate([1.0, 3.6, 8.8, 3.0]):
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
    cp("Руководитель: _______________________ / Маслеников К. Ю. /", 11, False,
       WD_ALIGN_PARAGRAPH.LEFT)
    cp("", 11)
    cp("«___» __________ 2026 г.", 11, False, WD_ALIGN_PARAGRAPH.LEFT)


def main():
    doc = Document(TEMPLATE)
    fill_title_assignment(doc, supervisor="Маслеников К. Ю.")
    build_calendar(doc)
    doc.save(OUT)
    print("DOCX saved:", OUT)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    "--outdir", os.path.dirname(OUT), OUT],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF saved:", PDF)
    for dest in (os.path.expanduser("~/Desktop/Печать_титул_задание_календарный_план.pdf"),
                 os.path.expanduser("~/асоиу/Печать_титул_задание_календарный_план.pdf")):
        shutil.copy2(PDF, dest)
        print("Copied:", dest)


if __name__ == "__main__":
    main()
