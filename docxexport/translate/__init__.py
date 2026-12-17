"""Step 2 of the export: a report's LaTeX (with the shared template's macros) -> plain LaTeX Pandoc converts well.

Public API:
    prepare(main_tex, workdir, aux, env, log) -> (LaTeX source, DocMeta)

Modules, in the order runner.py applies them:
    figures.py     TikZ pictures -> PNG (needs MiKTeX, via the env it is given)
    macros.py      template macros (\\ReportSection, \\CoverPage, ...) -> plain LaTeX      <- add new macros here
    captions.py    \\TableTitle / \\FigureTitle -> real captions
    tables.py      xltabular / tabularx -> longtable with column widths
    symbols.py     $\\times$ and friends -> Unicode
    references.py  \\ref / \\pageref
    guard.py       stop if a template macro was left untranslated

Depends on: latex, toolchain (only to launch pdflatex), errors. Everything except figures.py is pure text,
so it is tested without any tools installed.
"""
from .runner import prepare

__all__ = ["prepare"]
