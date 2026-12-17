"""TikZ pictures: rendered to PNG by MiKTeX and inserted as ordinary images."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from ..errors import TexError
from ..toolchain import resolve_command

PAGE_TEXT_WIDTH_IN = 6.5
RENDER_DPI = 250

_TIKZ_ENV = re.compile(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", flags=re.S)

# Must load whatever the shared style loads for TikZ (see shared/report-components.sty).
_STANDALONE = r"""\documentclass[border=6pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{amsmath,amssymb}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,backgrounds}
\begin{document}
%s
\end{document}
"""


def _render(tikz_source: str, workdir: Path, name: str, env: dict, log) -> tuple[str, float]:
    """Compile one picture. Returns (png file name, natural width in inches)."""
    import pymupdf

    tex = workdir / f"{name}.tex"
    pdf = workdir / f"{name}.pdf"
    tex.write_text(_STANDALONE % tikz_source, encoding="utf-8")
    result = subprocess.run(
        resolve_command(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex.name], env),
        cwd=workdir, env=env, capture_output=True, text=True, errors="replace",
    )
    if result.returncode != 0 or not pdf.exists():
        log(result.stdout[-2000:])
        raise TexError(f"TikZ figure {name} failed to compile (see log)")
    png = workdir / f"{name}.png"
    with pymupdf.open(pdf) as doc:
        page = doc[0]
        width_in = page.rect.width / 72.0
        page.get_pixmap(dpi=RENDER_DPI).save(png)
    return png.name, width_in


def replace_tikz_with_images(body: str, workdir: Path, env: dict, log) -> str:
    count = 0

    def to_image(match: re.Match) -> str:
        nonlocal count
        count += 1
        png, width_in = _render(match.group(0), workdir, f"figure-{count}", env, log)
        width = min(width_in, PAGE_TEXT_WIDTH_IN)
        return f"\\includegraphics[width={width:.2f}in]{{{png}}}"

    return _TIKZ_ENV.sub(to_image, body)
