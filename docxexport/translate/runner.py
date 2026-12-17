"""Step 2 of the export: the report's LaTeX -> plain LaTeX that Pandoc converts well."""
from __future__ import annotations

from pathlib import Path

from ..latex import DocMeta, document_body, extract_meta, read_flattened, read_labels
from .captions import attach_captions
from .figures import replace_tikz_with_images
from .guard import ensure_everything_translated
from .macros import translate_template_macros
from .references import convert_references
from .symbols import simplify_inline_math
from .tables import convert_tables


def prepare(main_tex: Path, workdir: Path, aux: Path | None, env: dict, log=print) -> tuple[str, DocMeta]:
    """Returns (LaTeX source for Pandoc, document identity). The original files are not modified."""
    flattened = read_flattened(main_tex)
    body = document_body(flattened)
    meta = extract_meta(flattened)
    labels = read_labels(aux)
    if not labels:
        log("WARNING: no .aux labels found; cross-references will show ??")

    body = replace_tikz_with_images(body, workdir, env, log)
    body = translate_template_macros(body, meta)
    body = attach_captions(body, log)
    body = convert_tables(body)
    body = simplify_inline_math(body)
    body = convert_references(body, labels, log)
    ensure_everything_translated(main_tex, body)

    return "\\documentclass{article}\n\\begin{document}\n" + body + "\n\\end{document}\n", meta
