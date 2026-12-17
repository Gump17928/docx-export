"""Low-level helpers for editing Word XML (python-docx does not cover these)."""
from __future__ import annotations

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

# Child order that Word's schema requires. Word refuses (or silently repairs) files that break it.
TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize",
               "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"]
TCPR_ORDER = ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar",
              "textDirection", "tcFitText", "vAlign", "hideMark"]
TRPR_ORDER = ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter", "cantSplit", "trHeight",
              "tblHeader", "tblCellSpacing", "jc", "hidden"]
SETTINGS_ORDER = ["zoom", "embedSystemFonts", "stylePaneFormatFilter", "doNotTrackMoves", "defaultTabStop",
                  "drawingGridHorizontalSpacing", "drawingGridVerticalSpacing", "displayHorizontalDrawingGridEvery",
                  "displayVerticalDrawingGridEvery", "updateFields", "characterSpacingControl", "footnotePr",
                  "endnotePr", "compat", "rsids", "themeFontLang", "clrSchemeMapping", "shapeDefaults",
                  "decimalSymbol", "listSeparator"]
_PARAGRAPH_AFTER_BORDER = ("w:shd", "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:jc", "w:outlineLvl")


def element(tag: str, attributes: dict[str, str] | None = None, children=()):
    el = OxmlElement(tag)
    for name, value in (attributes or {}).items():
        el.set(qn(name), str(value))
    for child in children:
        el.append(child)
    return el


def insert_ordered(parent, child, order: list[str]) -> None:
    """Insert child into parent at the position the schema sequence `order` requires (replacing any twin)."""
    tag = child.tag.split("}")[1]
    for existing in parent.findall(child.tag):
        parent.remove(existing)
    later = set(order[order.index(tag) + 1 :])
    for sibling in parent:
        if sibling.tag.split("}")[1] in later:
            sibling.addprevious(child)
            return
    parent.append(child)


def paragraph_border(target, sides: list[str], size: int = 4, space: int = 1) -> None:
    """Single black rule(s) on a paragraph or a paragraph style (sides: top, bottom, ...)."""
    ppr = (target._p if hasattr(target, "_p") else target.element).get_or_add_pPr()
    old = ppr.find(qn("w:pBdr"))
    if old is not None:
        ppr.remove(old)
    border = element("w:pBdr", children=[
        element(f"w:{side}", {"w:val": "single", "w:sz": size, "w:space": space, "w:color": "000000"})
        for side in sides
    ])
    following = next((el for tag in _PARAGRAPH_AFTER_BORDER if (el := ppr.find(qn(tag))) is not None), None)
    if following is not None:
        following.addprevious(border)
    else:
        ppr.append(border)


def add_field(paragraph, instruction: str, size_pt: float = 9) -> None:
    """A Word field such as PAGE or NUMPAGES, with a placeholder result of 1."""
    run = paragraph.add_run()
    run.font.size = Pt(size_pt)
    instr = element("w:instrText", {"xml:space": "preserve"})
    instr.text = f" {instruction} "
    result = element("w:t")
    result.text = "1"
    for part in (element("w:fldChar", {"w:fldCharType": "begin"}), instr,
                 element("w:fldChar", {"w:fldCharType": "separate"}), result,
                 element("w:fldChar", {"w:fldCharType": "end"})):
        run._r.append(part)
