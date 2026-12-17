"""Post-processing of Pandoc's DOCX: table look, caption punctuation, spacing, compatibility mode."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

from .ooxml import SETTINGS_ORDER, TBLPR_ORDER, TCPR_ORDER, TRPR_ORDER, element, insert_ordered

HEADER_FILL = "EDEDED"
TABLE_TEXT_PT = 9
CELL_ALIGNMENT_STYLES = ("Cell Center", "Cell Right")
CAPTION_STYLES = ("Table Caption", "Image Caption")
SPACE_AFTER_TABLE_PT = 8

# Table borders as (side, size in 1/8 pt, colour): heavy rules top and bottom, light between rows.
_BORDERS = (("top", 8, "000000"), ("bottom", 8, "000000"), ("insideH", 2, "BFBFBF"))
_CELL_MARGINS = (("top", 30), ("left", 70), ("bottom", 30), ("right", 70))   # twentieths of a point


def _style_table_frame(table) -> None:
    props = table._tbl.tblPr
    borders = element("w:tblBorders", children=[
        element(f"w:{side}", {"w:val": "single", "w:sz": size, "w:space": 0, "w:color": color})
        for side, size, color in _BORDERS
    ])
    margins = element("w:tblCellMar", children=[
        element(f"w:{side}", {"w:w": width, "w:type": "dxa"}) for side, width in _CELL_MARGINS
    ])
    insert_ordered(props, borders, TBLPR_ORDER)
    insert_ordered(props, margins, TBLPR_ORDER)


def _style_cell_paragraph(paragraph, row_index: int) -> None:
    if row_index < 2:  # keep the header row with the first data row
        paragraph.paragraph_format.keep_with_next = True
    # Pandoc stamps jc=left on every cell paragraph, which would override the centered / right cell styles.
    if paragraph.style is not None and paragraph.style.name in CELL_ALIGNMENT_STYLES:
        properties = paragraph._p.pPr
        if properties is not None and properties.find(qn("w:jc")) is not None:
            properties.remove(properties.find(qn("w:jc")))
    paragraph.paragraph_format.space_before = Pt(1)
    paragraph.paragraph_format.space_after = Pt(1)
    for run in paragraph.runs:
        run.font.size = Pt(TABLE_TEXT_PT)


def _style_header_cell(cell) -> None:
    shading = element("w:shd", {"w:val": "clear", "w:color": "auto", "w:fill": HEADER_FILL})
    insert_ordered(cell._tc.get_or_add_tcPr(), shading, TCPR_ORDER)
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.bold = True


def _style_tables(doc) -> int:
    for table in doc.tables:
        _style_table_frame(table)
        for row_index, row in enumerate(table.rows):
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    _style_cell_paragraph(paragraph, row_index)
                if row_index == 0:
                    _style_header_cell(cell)
        for row in table.rows:  # keep rows from splitting across pages
            insert_ordered(row._tr.get_or_add_trPr(), element("w:cantSplit"), TRPR_ORDER)
    return len(doc.tables)


def _use_report_caption_punctuation(doc) -> None:
    """The native-numbering writer emits "Table <SEQ>: title"; the report style is "Table 3. title"."""
    for paragraph in doc.paragraphs:
        if paragraph.style is None or paragraph.style.name not in CAPTION_STYLES:
            continue
        for run in paragraph.runs:
            if run.text.startswith(": "):
                run.text = ". " + run.text[2:]
                break


def _space_after_tables(doc) -> None:
    """Pandoc leaves no gap between a table and the paragraph that follows it."""
    after_table = False
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:tbl"):
            after_table = True
            continue
        if after_table and child.tag == qn("w:p"):
            Paragraph(child, doc._body).paragraph_format.space_before = Pt(SPACE_AFTER_TABLE_PT)
        after_table = False


def _update_settings(doc, refresh_fields_on_open: bool) -> None:
    settings = doc.settings.element
    for setting in settings.iter(qn("w:compatSetting")):
        if setting.get(qn("w:name")) == "compatibilityMode":
            setting.set(qn("w:val"), "15")  # open as a current Word document, not "Compatibility Mode"
    if refresh_fields_on_open and settings.find(qn("w:updateFields")) is None:
        insert_ordered(settings, element("w:updateFields", {"w:val": "true"}), SETTINGS_ORDER)


def postprocess(path: Path, refresh_fields_on_open: bool) -> int:
    """Style the DOCX in place. Returns the number of tables."""
    doc = Document(str(path))
    table_count = _style_tables(doc)
    _use_report_caption_punctuation(doc)
    _space_after_tables(doc)
    _update_settings(doc, refresh_fields_on_open)
    doc.save(str(path))
    return table_count
