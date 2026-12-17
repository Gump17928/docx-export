"""\\TableTitle / \\FigureTitle (title above the object) -> real \\caption + \\label.

pandoc-crossref plus Pandoc's native numbering then produce Word SEQ-field captions that renumber
automatically when someone adds or removes a table in Word.
"""
from __future__ import annotations

import re
from typing import Callable, Optional, Tuple

from ..latex import marker, parse_group, read_group, skip_ws
from .tables import SIZE_SWITCH

# The macro handlers turn \TableTitle[label]{text} into \zzTitle{tbl}{label}{text} (see macros.py);
# this module then finds the table/figure that follows each one.
TITLE_PLACEHOLDER = r"\zzTitle"
_TITLE = re.compile(r"\\zzTitle\{(tbl|fig)\}\{([^}]*)\}")
_SIZE_GROUP_OPEN = re.compile(r"\{\s*" + SIZE_SWITCH + r"\s*")
_TABULAR_BEGIN = re.compile(r"\\begin\{(?:xltabular|tabularx)\}")
_CENTERED_IMAGE = re.compile(r"\s*\\begin\{center\}\s*(\\includegraphics\[[^\]]*\]\{[^}]*\})\s*\\end\{center\}")

# A replacement plus the index where scanning continues; None when the title has no table/figure.
Attached = Optional[Tuple[str, int]]


def _caption_above_table(text: str, after: int, title: str, label: str) -> Attached:
    """Keep the table's opening lines, then add the caption inside the table (longtable style)."""
    start = skip_ws(text, after)
    size_group = _SIZE_GROUP_OPEN.match(text, start)
    begin = _TABULAR_BEGIN.match(text, skip_ws(text, size_group.end() if size_group else start))
    if not begin:
        return None
    _, width_end = read_group(text, begin.end())   # {\textwidth}
    _, spec_end = read_group(text, width_end)      # {column spec}
    return text[after:spec_end] + f"\\caption{{{title}}}\\label{{{label}}}\\\\\n", spec_end


def _caption_for_figure(text: str, after: int, title: str, label: str) -> Attached:
    figure = _CENTERED_IMAGE.match(text, after)
    if not figure:
        return None
    image = figure.group(1)
    return f"\n\\begin{{figure}}\n{image}\n\\caption{{{title}}}\\label{{{label}}}\n\\end{{figure}}\n", figure.end()


_ATTACHERS: dict[str, Callable[[str, int, str, str], Attached]] = {
    "tbl": _caption_above_table,
    "fig": _caption_for_figure,
}


def attach_captions(text: str, log) -> str:
    out, pos = [], 0
    counts = {"tbl": 0, "fig": 0}
    while True:
        found = _TITLE.search(text, pos)
        if not found:
            out.append(text[pos:])
            return "".join(out)
        kind, key = found.group(1), found.group(2)
        title, after = parse_group(text, found.end())
        counts[kind] += 1
        label = key or f"{kind}:auto-{counts[kind]}"
        out.append(text[pos : found.start()])
        attached = _ATTACHERS[kind](text, after, title, label)
        if attached:
            replacement, pos = attached
            out.append(replacement)
            continue
        log(f"WARNING: title not followed by a table/figure, kept as plain text: {title[:50]}")
        word = "Table" if kind == "tbl" else "Figure"
        out.append(marker("tabletitle", f"{word}: {title}"))
        pos = after
