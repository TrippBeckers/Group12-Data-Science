"""Apply the report layout to the .docx produced by pandoc.

Pandoc's default reference document is 11 pt with 2.54 cm margins; the milestone
brief asks for a 4-6 page report, so this script sets a slightly denser but
still readable layout: 10.5 pt Calibri body, 2.0 cm top/bottom margins,
2.2 cm left/right, 8.5 pt tables, 4 pt paragraph spacing.

Usage:
    python scripts/format_report_docx.py reports/AIEN4101_Earthquakes_Data_Collection_Report.docx
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


def set_run_size(run, size: float) -> None:
    run.font.size = Pt(size)


def set_cell_margins(table, left_cm: float = 0.08, right_cm: float = 0.08) -> None:
    """Narrow the cell padding; the Word default (0.19 cm each side) wastes width."""
    tbl_pr = table._tbl.tblPr
    for existing in tbl_pr.findall(qn("w:tblCellMar")):
        tbl_pr.remove(existing)
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", 0), ("left", int(left_cm * 567)), ("bottom", 0), ("right", int(right_cm * 567))):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    tbl_pr.append(margins)


def main(path: Path) -> None:
    document = Document(str(path))

    for section in document.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    for style in document.styles:
        name = style.name or ""
        if name in {"Normal", "Body Text", "First Paragraph", "Compact"}:
            style.font.size = Pt(10.5)
            style.font.name = "Calibri"
            style.paragraph_format.space_after = Pt(4)
            style.paragraph_format.space_before = Pt(0)
            style.paragraph_format.line_spacing = 1.05
        elif name == "Heading 1":
            style.font.size = Pt(15)
            style.paragraph_format.space_before = Pt(10)
            style.paragraph_format.space_after = Pt(4)
        elif name == "Heading 2":
            style.font.size = Pt(11.5)
            style.paragraph_format.space_before = Pt(8)
            style.paragraph_format.space_after = Pt(3)
        elif name in {"Image Caption", "Caption", "Table Caption"}:
            style.font.size = Pt(9)
            style.paragraph_format.space_before = Pt(1)
            style.paragraph_format.space_after = Pt(4)

    # Body paragraphs: one consistent size (pandoc leaves some runs at 11 pt).
    for paragraph in document.paragraphs:
        for run in paragraph.runs:
            set_run_size(run, 10.5)

    # Tables: smaller type and no extra spacing, so the wide tables stay readable.
    for table in document.tables:
        table.autofit = True
        set_cell_margins(table)
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
                    for run in paragraph.runs:
                        set_run_size(run, 8)

    document.save(str(path))


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/AIEN4101_Earthquakes_Data_Collection_Report.docx")
    main(target)
    print(f"formatted {target}")
