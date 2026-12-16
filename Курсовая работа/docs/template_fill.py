"""Fill the MGTU title/assignment DOCX template for this coursework."""

from copy import deepcopy
from docx.oxml.ns import qn

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def _set(node, text):
    node.text = text
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        node.set(XML_SPACE, "preserve")
    elif XML_SPACE in node.attrib:
        del node.attrib[XML_SPACE]


def fill_title_assignment(doc, supervisor="Маслеников К. Ю."):
    """Edit all text fields of the imported title + assignment template.

    The template is changed in place; all fonts, lines, tables, margins and
    images are preserved exactly.
    """
    ts = doc.element.body.findall(".//" + qn("w:t"))

    # Page 1 — title page
    _set(ts[11], "РАСЧЁТНО-ПОЯСНИТЕЛЬНАЯ ЗАПИСКА")
    _set(ts[13], "Ходина ")
    _set(ts[14], "А. П.")
    _set(ts[16], "ИУ5-51Б")
    for i in (17, 18, 19):
        _set(ts[i], "")
    _set(ts[20], "Дисциплина")
    _set(ts[21], "Вычислительные средства АСОИУ")
    _set(ts[22], "Тема ")
    _set(ts[23], "работы")
    _set(ts[24], "Разработка 16-разрядной системы на кристалле")
    _set(ts[25], "с аппаратным ускорителем Sokoban")
    _set(ts[27], "ИУ5-51Б")
    _set(ts[28], "")
    _set(ts[29], "Ходина ")
    _set(ts[30], "А. П.")
    _set(ts[40], "Руководитель проекта")
    _set(ts[41], supervisor)

    # Page 2 — assignment
    _set(ts[64], "на выполнение курсового проекта")
    _set(ts[65], "«Вычислительные средства АСОИУ»")
    _set(ts[66], "(Дисциплина)")
    _set(ts[67], "Студент  Ходина А. П. ")
    _set(ts[68], "2")
    _set(ts[69], "курса группы")
    _set(ts[70], "ИУ5-51Б")
    _set(ts[75], "«02»")
    _set(ts[76], "ноября")
    _set(ts[77], "2026 г. по")
    _set(ts[78], "«17»")
    _set(ts[79], "декабря")
    _set(ts[80], "2026 г.")
    _set(ts[85], "Руководитель курсового проекта от кафедры:")
    _set(ts[86], supervisor)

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
        _set(ts[89 + i], item)
    par95 = ts[95].getparent().getparent()
    newp = deepcopy(par95)
    newts = newp.findall(".//" + qn("w:t"))
    _set(newts[0], items[7])
    for extra in newts[1:]:
        _set(extra, "")
    par95.addnext(newp)

    _set(ts[97], "«02»")
    _set(ts[98], "ноября")
    _set(ts[100], "Руководитель проекта")
    _set(ts[102], supervisor)

    # Remove yellow placeholder highlighting inherited from the template.
    for hl in doc.element.body.findall(".//" + qn("w:highlight")):
        hl.getparent().remove(hl)
