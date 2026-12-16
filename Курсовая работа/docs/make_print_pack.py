#!/usr/bin/env python3
"""Build the printable pack: title page, assignment, calendar plan (3 pages)."""

import os
import shutil
import subprocess

from docx import Document

from template_fill import fill_title_assignment

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "docs", "template_print_pack.docx")
OUT = os.path.join(BASE, "docs", "Печать_титул_задание_календарный_план.docx")
PDF = OUT.replace(".docx", ".pdf")


def main():
    doc = Document(TEMPLATE)
    fill_title_assignment(doc, supervisor="Маслеников К. Ю.")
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
