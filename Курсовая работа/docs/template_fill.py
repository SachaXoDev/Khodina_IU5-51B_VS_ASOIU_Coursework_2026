"""Fill the MGTU coursework template (title, assignment, calendar)."""

from copy import deepcopy
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def _set(node, text):
    node.text = text
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        node.set(XML_SPACE, "preserve")
    elif XML_SPACE in node.attrib:
        del node.attrib[XML_SPACE]


def _set_cell(cell, text):
    p = cell.paragraphs[0]
    for r in list(p.runs):
        p._p.remove(r._r)
    p.add_run(text)


def fill_title_assignment(doc, supervisor="Маслеников К. Ю."):
    """Edit title, assignment and calendar pages of the imported template.

    Fonts, margins, emblem, lines, table geometry and paragraph formatting
    are preserved exactly as in the template.
    """
    ts = doc.element.body.findall(".//" + qn("w:t"))

    # ------------------ Page 1: title page ------------------
    _set(ts[16], "Разработка 16-разрядной системы")
    _set(ts[17], "на кристалле с аппаратным")
    _set(ts[18], "ускорителем Sokoban")
    _set(ts[20], "ИУ5-51Б")
    _set(ts[21], "Ходина А. П.")
    # supervisor name in the template is split into runs (К . Ю . Маслеников)
    _set(ts[31], "Маслеников")

    # ------------------ Page 2: assignment ------------------
    _set(ts[59], "ИУ5-51Б ")
    _set(ts[60], "Ходина А. П. ___________________ ")
    _set(ts[64], "Разработка 16-разрядной системы на кристалле")
    _set(ts[65], "с аппаратным ускорителем Sokoban")

    _set(ts[71], "Вариант 16. Процессор Verilog, память и периферия MMIO.")
    for i in (72, 73, 74):
        _set(ts[i], "")
    _set(ts[75], "Реализовать бинарный поиск и стиральную машину на ассемблере.")
    _set(ts[76], "Реализовать Sokoban с PUSH_LOGIC и случайным стартом.")
    for i in (77, 78):
        _set(ts[i], "")
    _set(ts[79], "Проверить программы в симуляции и управление с клавиатуры.")
    _set(ts[80], "Оформить РПЗ, презентацию и печатные документы.")

    _set(ts[83], "61")
    _set(ts[93], "Ходина А. П.")
    _set(ts[99], supervisor)

    # Date of issue in the assignment table: « 02 » ноября 2026 г.
    # Unique cells of row 25: label, «, day, », month, 202, year digit, г.
    row25 = doc.tables[5].rows[25]
    unique = []
    seen = set()
    for cell in row25.cells:
        if cell._tc not in seen:
            seen.add(cell._tc)
            unique.append(cell)
    if len(unique) >= 8:
        _set_cell(unique[2], "02")
        _set_cell(unique[4], "ноября")
        _set_cell(unique[5], "2026")
        _set_cell(unique[6], "")
        _set_cell(unique[7], "г.")

    # ------------------ Page 3: calendar plan ------------------
    _set(ts[118], "Ходина А. П. ___________________ ")
    _set(ts[121], "Разработка 16-разрядной системы на кристалле")
    _set(ts[122], "с аппаратным ускорителем Sokoban")

    stages = {
        133: "Задание на выполнение курсовой работы",
        137: "Разработка процессора, памяти и MMIO",
        141: "Ассемблер и программы варианта № 16",
        145: "Аппаратный PUSH_LOGIC и игра Sokoban",
        149: "Оформление РПЗ, презентации и печати",
        153: "Защита курсовой работы",
    }
    for idx, text in stages.items():
        _set(ts[idx], text)

    dates = {
        134: "02.11–08.11",
        138: "09.11–22.11",
        142: "16.11–29.11",
        146: "30.11–06.12",
        150: "07.12–16.12",
        154: "17.12.2026",
    }
    for idx, text in dates.items():
        _set(ts[idx], text)
    for idx in (135, 139, 143, 147, 151, 155):
        _set(ts[idx], "")

    # Remove yellow highlighting/shading inherited from template placeholders.
    for hl in doc.element.body.findall(".//" + qn("w:highlight")):
        hl.getparent().remove(hl)
    for shd in doc.element.body.findall(".//" + qn("w:shd")):
        if (shd.get(qn("w:fill")) or "").upper() == "FFFF00":
            shd.getparent().remove(shd)
