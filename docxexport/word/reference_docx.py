"""Builds reference.docx: the page setup, fonts, paragraph styles and header/footer Pandoc copies into the DOCX."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH as ALIGN
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from .ooxml import add_field, element, paragraph_border

FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)
LINK_COLOR = RGBColor(0x1F, 0x3A, 0x7A)


@dataclass
class ParaStyle:
    """One paragraph style. None means "leave as Pandoc's template has it"."""
    name: str
    base: str = "Normal"           # parent, used only if the style has to be created
    create: bool = True            # False: restyle only if Pandoc's template already has it
    font: bool = True              # apply the report font (and colour) to the style
    size: float | None = None
    bold: bool | None = None
    italic: bool | None = None
    align: int | None = None
    before: float | None = None    # points
    after: float | None = None
    indent_both: float | None = None   # inches, left and right
    indent_left: float | None = None
    keep_with_next: bool | None = None
    rules: tuple[str, ...] = ()    # paragraph borders: "top" / "bottom"
    rule_space: int = 1


# Applied in this order (new styles are added to the file in this order).
STYLES: list[ParaStyle] = [
    # Body text
    ParaStyle("Normal", size=11, create=False),
    ParaStyle("Body Text", size=11, before=0, after=5, create=False),
    ParaStyle("First Paragraph", size=11, before=0, after=5, create=False),
    ParaStyle("Compact", size=10, before=1, after=1, create=False),
    ParaStyle("Block Text", size=11, create=False),
    # Headings: size and a thin rule, no bold (same look as the LaTeX report)
    ParaStyle("Heading 1", size=14, bold=False, before=14, after=6, keep_with_next=True, rules=("bottom",)),
    ParaStyle("Heading 2", size=11, bold=False, italic=True, before=8, after=3, keep_with_next=True),
    ParaStyle("Heading 3", size=11, bold=False, italic=True, before=6, after=2),
    ParaStyle("Heading 4", size=11, bold=False, italic=True, before=6, after=2),
    *[ParaStyle(name, create=False) for name in ("Title", "Subtitle", "Author", "Date", "Abstract")],
    # Captions (numbered by Word SEQ fields)
    ParaStyle("Table Caption", size=9, italic=True, before=6, after=2, keep_with_next=True),
    ParaStyle("Image Caption", size=9, italic=True, before=6, after=2, keep_with_next=True),
    # Table of contents
    ParaStyle("TOC Heading", base="Heading 1", size=14, bold=False),
    ParaStyle("TOC 1", size=11, indent_left=0.0, after=2),
    ParaStyle("TOC 2", size=11, indent_left=0.25, after=2),
    ParaStyle("TOC 3", size=11, indent_left=0.5, after=2),
    # Cover page
    ParaStyle("Cover Company", size=14, align=ALIGN.CENTER, before=70, after=42),
    ParaStyle("Cover Title", size=24, align=ALIGN.CENTER, after=28),
    ParaStyle("Cover Id", size=11, align=ALIGN.CENTER, after=70),
    ParaStyle("Cover Heading", size=13, indent_both=0.5, after=8, rules=("bottom",)),
    ParaStyle("Cover Purpose", size=11, indent_both=0.5, align=ALIGN.JUSTIFY),
    # Callout note, centered paragraphs, figures and table cells
    ParaStyle("Callout Note", size=10, before=0, after=3, rules=("top", "bottom"), rule_space=4),
    ParaStyle("Centered", font=False, align=ALIGN.CENTER),
    ParaStyle("Captioned Figure", font=False, align=ALIGN.CENTER, keep_with_next=True),
    ParaStyle("Cell Center", base="Compact", font=False, align=ALIGN.CENTER),
    ParaStyle("Cell Right", base="Compact", font=False, align=ALIGN.RIGHT),
]

_THEME_FONT_ATTRIBUTES = ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme")


def _find_style(doc, name: str, base: str, create: bool):
    try:
        return doc.styles[name]
    except KeyError:
        if not create:
            return None
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        try:
            style.base_style = doc.styles[base]
        except KeyError:  # template without that parent (Pandoc's has them all)
            style.base_style = doc.styles["Normal"]
        return style


def _apply_font(style, spec: ParaStyle) -> None:
    font = style.font
    font.name = FONT
    if spec.size is not None:
        font.size = Pt(spec.size)
    if spec.bold is not None:
        font.bold = spec.bold
    if spec.italic is not None:
        font.italic = spec.italic
    font.color.rgb = BLACK
    # A theme font attribute overrides the explicit font name, so drop it.
    rfonts = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    if rfonts is not None:
        for attribute in _THEME_FONT_ATTRIBUTES:
            rfonts.attrib.pop(qn(f"w:{attribute}"), None)
        rfonts.set(qn("w:eastAsia"), FONT)
        rfonts.set(qn("w:cs"), FONT)


def _apply_paragraph(style, spec: ParaStyle) -> None:
    fmt = style.paragraph_format
    if spec.align is not None:
        fmt.alignment = spec.align
    if spec.before is not None:
        fmt.space_before = Pt(spec.before)
    if spec.after is not None:
        fmt.space_after = Pt(spec.after)
    if spec.indent_both is not None:
        fmt.left_indent = fmt.right_indent = Inches(spec.indent_both)
    if spec.indent_left is not None:
        fmt.left_indent = Inches(spec.indent_left)
    if spec.keep_with_next is not None:
        fmt.keep_with_next = spec.keep_with_next
    if spec.rules:
        paragraph_border(style, list(spec.rules), space=spec.rule_space)


def _apply_styles(doc) -> None:
    for spec in STYLES:
        style = _find_style(doc, spec.name, spec.base, spec.create)
        if style is None:
            continue
        if spec.font:
            _apply_font(style, spec)
        _apply_paragraph(style, spec)
    try:
        doc.styles["Hyperlink"].font.color.rgb = LINK_COLOR
    except KeyError:
        pass


def _set_page(doc) -> None:
    """US Letter with 1 inch margins, same as the LaTeX geometry."""
    for section in doc.sections:
        section.page_width, section.page_height = Inches(8.5), Inches(11)
        section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Inches(1)
        section.header_distance = section.footer_distance = Inches(0.5)


def _set_default_font(doc) -> None:
    defaults = doc.styles.element.find(qn("w:docDefaults") + "/" + qn("w:rPrDefault") + "/" + qn("w:rPr"))
    rfonts = defaults.find(qn("w:rFonts")) if defaults is not None else None
    if rfonts is not None:
        rfonts.attrib.clear()
        for attribute in ("ascii", "hAnsi", "eastAsia", "cs"):
            rfonts.set(qn(f"w:{attribute}"), FONT)


def _sized_run(paragraph, text: str, size: float, named_font: bool = True) -> None:
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    if named_font:
        run.font.name = FONT


def _first_paragraph(part):
    part.is_linked_to_previous = False
    paragraph = part.paragraphs[0] if part.paragraphs else part.add_paragraph()
    paragraph.text = ""
    return paragraph


def _build_header(section, marking: str) -> None:
    """Centered marking with a rule underneath."""
    paragraph = _first_paragraph(section.header)
    paragraph.alignment = ALIGN.CENTER
    _sized_run(paragraph, marking, 10)
    paragraph_border(paragraph, ["bottom"], space=4)


def _build_footer(section, doc_id: str, marking: str) -> None:
    """Document ID (left), marking (center), Page X of Y (right), with a rule above."""
    paragraph = _first_paragraph(section.footer)
    tab_stops = element("w:tabs", children=[
        element("w:tab", {"w:val": kind, "w:pos": position})
        for kind, position in (("clear", 4680), ("clear", 9360), ("center", 4680), ("right", 9360))
    ])
    paragraph._p.get_or_add_pPr().append(tab_stops)
    paragraph_border(paragraph, ["top"], space=4)
    _sized_run(paragraph, doc_id, 9)
    _sized_run(paragraph, "\t" + marking + "\t", 9)
    _sized_run(paragraph, "Page ", 9, named_font=False)
    add_field(paragraph, "PAGE")
    _sized_run(paragraph, " of ", 9, named_font=False)
    add_field(paragraph, "NUMPAGES")


def build_reference_docx(pandoc: str, out: Path, doc_id: str, marking: str) -> None:
    default = subprocess.run([pandoc, "--print-default-data-file", "reference.docx"],
                             capture_output=True, check=True).stdout
    out.write_bytes(default)
    doc = Document(str(out))
    _set_page(doc)
    _set_default_font(doc)
    _apply_styles(doc)
    _build_header(doc.sections[0], marking)
    _build_footer(doc.sections[0], doc_id, marking)
    doc.save(str(out))
