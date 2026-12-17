"""Everything about the Word file itself: its template, its styling, and the optional Word automation.

Public API:
    build_reference_docx(pandoc, out, doc_id, marking)   the template Pandoc copies styles/page/header from
    postprocess(docx, refresh_fields_on_open)            table look, caption punctuation, compatibility mode
    refresh_with_word(docx, pdf, log)                    optional: update the TOC and export a PDF using Word
    LUA_FILTER, CROSSREF_METADATA                        files handed to Pandoc (filter.lua, crossref.yaml)

Modules:
    reference_docx.py  the STYLES table, page setup, header/footer            <- change the look here
    postprocess.py     table borders/shading, spacing
    ooxml.py           low-level Word XML helpers
    automation.py      drives Word through COM (hidden private instance)
    filter.lua         Pandoc filter: marker blocks -> Word styles, TOC field, bookmarks

Depends on: nothing else in docxexport (python-docx only; automation also needs pywin32 and Word).
"""
from pathlib import Path

from .automation import refresh_with_word
from .postprocess import postprocess
from .reference_docx import build_reference_docx

_HERE = Path(__file__).resolve().parent
LUA_FILTER = _HERE / "filter.lua"
CROSSREF_METADATA = _HERE / "crossref.yaml"

__all__ = ["build_reference_docx", "postprocess", "refresh_with_word", "LUA_FILTER", "CROSSREF_METADATA"]
