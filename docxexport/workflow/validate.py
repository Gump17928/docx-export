"""Checks printed after every conversion: did everything in the source make it into the DOCX?"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from ..latex import document_body, read_flattened

_MENTION = re.compile(r"\b(Section|Table|Figure)\s+(\d+(?:\.\d+)*)")
_LEFTOVER_MARKUP = re.compile(r"zzTitle|\[@|\\(?:Report|Todo)")
_HEADING_MACROS = ("ReportSection", "ReportSubsection", "IntakeSection", "ReportControlBlock")
_TITLE_MACROS = ("TableTitle", "FigureTitle")
_CONTROL_BLOCK_TABLES = 2   # \ReportControlBlock produces the status table and the revision table


@dataclass
class Check:
    name: str
    detail: str
    passed: bool
    hard: bool = True   # a failing hard check fails the run; a soft one only warns


def _count(body: str, pattern: str) -> int:
    return len(re.findall(pattern, body))


def _count_macros(body: str, names: tuple[str, ...]) -> int:
    return sum(_count(body, r"\\" + name + r"(?![A-Za-z])") for name in names)


def _pdf_mentions(pdf: Path) -> Counter:
    import pymupdf

    mentions: Counter = Counter()
    with pymupdf.open(pdf) as doc:
        for page in doc:
            text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", page.get_text())  # undo line-break hyphenation
            mentions.update(f"{m.group(1)} {m.group(2)}" for m in _MENTION.finditer(text))
    return mentions


def _structure_checks(docx: Path, source_body: str) -> list[Check]:
    from docx import Document

    expected_headings = _count_macros(source_body, _HEADING_MACROS)
    expected_tables = _count(source_body, r"\\begin\{(?:xltabular|tabularx)\}")
    if r"\ReportControlBlock" in source_body:
        expected_tables += _CONTROL_BLOCK_TABLES
    expected_figures = _count(source_body, r"\\begin\{tikzpicture\}")
    expected_captions = _count_macros(source_body, _TITLE_MACROS)

    doc = Document(str(docx))
    xml = doc.element.xml
    cell_text = (cell.text for table in doc.tables for row in table.rows for cell in row.cells)
    text = "\n".join(p.text for p in doc.paragraphs) + "\n".join(cell_text)
    headings = sum(1 for p in doc.paragraphs if p.style.name.startswith("Heading"))
    captions = _count(xml, r"SEQ (?:Table|Figure)")
    unresolved = text.count("??")
    has_toc = "TOC \\o" in xml
    return [
        Check("headings", f"{headings} (expected {expected_headings})", headings == expected_headings),
        Check("tables", f"{len(doc.tables)} (expected {expected_tables})", len(doc.tables) == expected_tables),
        Check("figures", f"{len(doc.inline_shapes)} (expected {expected_figures})",
              len(doc.inline_shapes) == expected_figures),
        Check("numbered captions (Word SEQ fields)", f"{captions} (expected {expected_captions})",
              captions == expected_captions),
        Check("unresolved '??'", str(unresolved), unresolved == 0),
        Check("leftover markup", "none" if not _LEFTOVER_MARKUP.search(text) else "FOUND",
              not _LEFTOVER_MARKUP.search(text)),
        Check("table of contents field", "present" if has_toc else "missing", has_toc),
    ]


def _reference_check(reference_pdf: Path, word_pdf: Path) -> Check:
    in_latex, in_word = _pdf_mentions(reference_pdf), _pdf_mentions(word_pdf)
    different = {k: (in_latex[k], in_word[k]) for k in set(in_latex) | set(in_word) if in_latex[k] != in_word[k]}
    detail = "all identical" if not different else f"{len(different)} differ, e.g. {dict(list(different.items())[:4])}"
    return Check("Section/Table/Figure references vs PDF", detail, not different, hard=False)


def validate(docx: Path, main_tex: Path, reference_pdf: Path | None, word_pdf: Path | None, log) -> bool:
    """Print the checklist. Returns False if any hard check failed."""
    source_body = document_body(read_flattened(main_tex))
    checks = _structure_checks(docx, source_body)
    if reference_pdf and word_pdf and reference_pdf.exists() and word_pdf.exists():
        checks.append(_reference_check(reference_pdf, word_pdf))
    log("\nChecks:")
    ok = True
    for check in checks:
        tag = "PASS" if check.passed else ("FAIL" if check.hard else "WARN")
        ok = ok and (check.passed or not check.hard)
        log(f"  [{tag}] {check.name}: {check.detail}")
    return ok
