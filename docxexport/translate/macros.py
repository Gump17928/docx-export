"""Translation of the shared template's macros (shared/*.sty) into plain LaTeX that Pandoc understands.

To support a new macro or environment: add a row to MACRO_RULES (or a function below) and run
`convert.cmd selftest`. Anything defined in a .sty that is still present after translation stops the
export (see guard.py), so a template change can never silently drop content.
"""
from __future__ import annotations

import re
from typing import Callable

from ..latex import DocMeta, marker, read_group, replace_macro
from .captions import TITLE_PLACEHOLDER


def _label(key: str) -> str:
    return f"\\label{{{key}}}" if key else ""


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _control_block(_opt: str, args: list[str]) -> str:
    status, revision, date, prepared_by, reference, distribution = (_one_line(a) for a in args)
    return (
        "\n\\section*{Document Control}\n"
        "\\emph{Update this block each time the report is revised. The document ID and version are "
        "maintainer-controlled; status and revision describe this particular copy.}\n\n"
        "\\begin{longtable}{p{0.3333\\linewidth}p{0.3333\\linewidth}p{0.3333\\linewidth}}\n"
        "\\toprule\n"
        "\\emph{Status} & \\emph{Current revision} & \\emph{Revision date} \\\\\n"
        "\\midrule\n\\endhead\n"
        f"{status} & {revision} & {date} \\\\\n"
        "\\emph{Prepared by} & \\emph{Linked reference} & \\emph{Distribution} \\\\\n"
        f"{prepared_by} & {reference} & {distribution} \\\\\n"
        "\\bottomrule\n\\end{longtable}\n"
    )


def _revision_history(_opt: str, args: list[str]) -> str:
    return (
        "\n\\emph{Revision history -- add a row each time the report changes.}\n\n"
        "\\begin{longtable}{p{0.10\\linewidth}p{0.22\\linewidth}p{0.16\\linewidth}p{0.52\\linewidth}}\n"
        "\\toprule\nRev. & Author & Date & Change Summary \\\\\n\\midrule\n\\endhead\n"
        f"{args[0]}\n\\bottomrule\n\\end{{longtable}}\n"
    )


# (macro, number of {arguments}, takes a [label], replacement). Applied in this order.
MACRO_RULES: list[tuple[str, int, bool, Callable[[str, list[str]], str]]] = [
    ("ReportSection",    1, True,  lambda opt, a: f"\n\\section{{{a[0]}}}{_label(opt)}\n"),
    ("ReportSubsection", 1, True,  lambda opt, a: f"\n\\subsection{{{a[0]}}}{_label(opt)}\n"),
    ("IntakeSection",    1, False, lambda opt, a: f"\n\\section*{{{a[0]}}}\n"),
    ("Guidance",         1, False, lambda opt, a: f"\\emph{{{a[0]}}}"),
    ("PH",               1, False, lambda opt, a: f"\\emph{{[{a[0]}]}}"),
    ("TodoAnchor",       1, False, lambda opt, a: f"\\label{{todo:{a[0]}}}"),
    ("TodoLink",         2, False, lambda opt, a: f"\\hyperref[todo:{a[0]}]{{{a[1]}}}"),
    # Titles are attached to their table/figure as real captions later (captions.py).
    ("TableTitle",       1, True,  lambda opt, a: f"{TITLE_PLACEHOLDER}{{tbl}}{{{opt}}}{{{a[0]}}}"),
    ("FigureTitle",      1, True,  lambda opt, a: f"{TITLE_PLACEHOLDER}{{fig}}{{{opt}}}{{{a[0]}}}"),
    ("ReportControlBlock", 6, False, _control_block),
    ("RevisionHistory",    1, False, _revision_history),
]

# Layout commands with no Word equivalent.
_DROPPED = re.compile(r"\\(newpage|clearpage|phantomsection|ContinuationNote)(?![A-Za-z])")


def _report_notes_to_bold_title(body: str) -> str:
    """\\begin{ReportNote}{Title} -> the environment (styled by filter.lua) starting with a bold title."""
    out, pos = [], 0
    for begin in re.finditer(r"\\begin\{ReportNote\}", body):
        if begin.start() < pos:
            continue
        out.append(body[pos : begin.end()])
        title, pos = read_group(body, begin.end())
        out.append(f"\n\\textbf{{{title}}}\\par\n")
    out.append(body[pos:])
    return "".join(out)


def _cover_page(meta: DocMeta) -> str:
    """Cover, page break, table of contents, page break (the TOC is a Word field, see filter.lua)."""
    page_break = marker("pagebreak", ".")
    return "".join([
        marker("CoverCompany", f"\\textrm{{{meta.company or '[Company / Center Name]'}}}"),
        marker("CoverTitle", meta.title),
        marker("CoverId", f"{meta.doc_id} -- Template {meta.version}"),
        marker("CoverHeading", "Purpose of This Document"),
        marker("CoverPurpose", meta.purpose),
        page_break,
        marker("toc", "."),
        page_break,
    ])


def translate_template_macros(body: str, meta: DocMeta) -> str:
    for name, nargs, optional, handler in MACRO_RULES:
        body = replace_macro(body, name, nargs, handler, optional=optional)
    body = _report_notes_to_bold_title(body)
    body = re.sub(r"\\CoverPage(?![A-Za-z])", lambda _m: _cover_page(meta), body)
    return _DROPPED.sub("", body)
