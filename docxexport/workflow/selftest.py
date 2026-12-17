"""`selftest`: convert a small built-in report that exercises every template feature, plus the full
example report bundled in examples/, then check both."""
from __future__ import annotations

import shutil
from pathlib import Path

from ..errors import ExportError
from ..paths import EXAMPLES_DIR, TOOL_DIR

# Add a line here when you add a macro to the template (examples/shared/report-components.sty).
SAMPLE_REPORT = r"""\documentclass[11pt]{article}
\usepackage{../../shared/intake-style}
\usepackage{../../shared/report-components}
\SetDocIdentity{Self-test Report}{TEST-01}{v0.0}
\SetCompanyName{Test Company}
\SetDocPurpose{Checks that the DOCX export still works on this computer.}
\begin{document}
\CoverPage
\ReportControlBlock{Draft}{v0.0}{2026-01-01}{\PH{Author}}{\PH{Ref}}{\PH{Recipients}}
\RevisionHistory{v0.1 & \PH{Author} & 2026-01-01 & First. \\}
\TodoAnchor{t1}
\IntakeSection{An unnumbered section}
\Guidance{Some guidance text.}
\ReportSection[sec:one]{First section}
Text with a link \TodoLink{t1}{here}, a value of 3 $\times$ 4, and a reference to Section~\ref{sec:two}.
\begin{ReportNote}{A note}
Callout text.
\end{ReportNote}
\ReportSubsection[sec:two]{Second subsection}
\TableTitle[tbl:demo]{A demo table}
{\footnotesize
\begin{xltabular}{\textwidth}{@{}l Y{1.0} r@{}}
  \toprule
  Name & Description & Cost \\
  \midrule
  \endhead
  A & Something short. & \$1 \\
  B & Something that is a little longer so the column wraps in the output. & \$2 \\
  \bottomrule
\end{xltabular}}
See Table~\ref{tbl:demo} and Figure~\ref{fig:demo}.
\FigureTitle[fig:demo]{A demo figure}
\begin{center}
\begin{tikzpicture}
\node[draw] (a) at (0,0) {Source};
\node[draw] (b) at (3,0) {Target};
\draw[->] (a) -- (b);
\end{tikzpicture}
\end{center}
\end{document}
"""

SELFTEST_DIR = TOOL_DIR / "build" / "selftest"
FULL_EXAMPLE = Path("documents/01-analysis-of-alternatives/analysis-of-alternatives.tex")


def prepare_selftest(quick: bool = False) -> list[Path]:
    """Copy examples/ to a fresh folder (reports are built in place) and return the reports to convert.

    The small sample always runs; unless quick, the full bundled example report runs too.
    """
    if not EXAMPLES_DIR.exists():
        raise ExportError(f"the bundled examples folder is missing: {EXAMPLES_DIR}")
    shutil.rmtree(SELFTEST_DIR, ignore_errors=True)
    work = SELFTEST_DIR / "examples"
    shutil.copytree(EXAMPLES_DIR, work)
    sample = work / "documents" / "00-selftest" / "selftest.tex"
    sample.parent.mkdir(parents=True)
    sample.write_text(SAMPLE_REPORT, encoding="utf-8")
    return [sample] if quick else [sample, work / FULL_EXAMPLE]