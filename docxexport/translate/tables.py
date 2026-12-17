"""xltabular / tabularx -> longtable with explicit column widths (what Pandoc turns into a Word table)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..latex import read_group

# LaTeX size switches that the reports put around a table: {\footnotesize \begin{xltabular}...}
SIZE_SWITCH = r"\\(?:footnotesize|small|scriptsize)"
_TABULAR_BEGIN = re.compile(r"\\begin\{(xltabular|tabularx)\}")
_SIZE_GROUP_AROUND_TABLE = re.compile(
    r"\{\s*" + SIZE_SWITCH + r"\s*(\\begin\{longtable\}.*?\\end\{longtable\})\s*\}", flags=re.S
)
_RULE_MACROS = r"\\(?:toprule|midrule|bottomrule|endhead|hline)"
_ROW_END = r"\\\\(?:\[[^\]]*\])?"          # \\ with an optional [length]
_CELL_SEPARATOR = re.compile(r"(?<!\\)&")
_COLUMN_TOKEN = re.compile(r"@\{[^}]*\}|Y\{([\d.]+)\}|p\{[^}]*\}|([lrcX])")

# Width of a content-sized (l, r, c) column: 0.011 of the page per character plus padding, clamped.
_CHAR_WIDTH, _PADDING, _MIN_WIDTH, _MAX_WIDTH, _MAX_CHARS = 0.011, 0.035, 0.05, 0.22, 28

_ALIGNMENT_MARKER = {"r": "AlignRight", "c": "AlignCenter"}   # styled by filter.lua


@dataclass(frozen=True)
class Column:
    kind: str            # "l", "r", "c": sized to content.  "Y": stretches
    weight: float = 0.0  # share of the stretch space (Y only)

    @property
    def stretches(self) -> bool:
        return self.kind == "Y"


def parse_column_spec(spec: str) -> list[Column]:
    """'@{}l Y{0.5} r@{}' -> [l, Y(0.5), r]. p{..} and X count as an equal-weight stretch column."""
    columns = []
    for token in _COLUMN_TOKEN.finditer(spec):
        text = token.group(0)
        if text.startswith("@"):
            continue
        if token.group(1):
            columns.append(Column("Y", float(token.group(1))))
        elif text.startswith("p{") or text == "X":
            columns.append(Column("Y", 1.0))
        else:
            columns.append(Column(text))
    return columns


def _cells(row: str) -> list[str]:
    return _CELL_SEPARATOR.split(row)


def _longest_cell_per_column(body: str, ncols: int) -> list[int]:
    longest = [0] * ncols
    for row in re.split(_ROW_END, body):
        cells = _cells(re.sub(_RULE_MACROS, "", row))
        if len(cells) != ncols:
            continue  # not a data row (caption line, trailing text, ...)
        for k, cell in enumerate(cells):
            plain = re.sub(r"\\[A-Za-z]+|[{}$\\]", "", cell).strip()
            longest[k] = max(longest[k], min(len(plain), _MAX_CHARS))
    return longest


def _column_widths(columns: list[Column], longest: list[int]) -> list[float]:
    """Fractions of the line width. Content columns get what they need, Y columns share the rest."""
    fixed = {
        k: min(max(_CHAR_WIDTH * longest[k] + _PADDING, _MIN_WIDTH), _MAX_WIDTH)
        for k, col in enumerate(columns) if not col.stretches
    }
    total_weight = sum(col.weight for col in columns if col.stretches)
    if total_weight == 0:  # no stretch column: scale the content columns to fill the line
        scale = 1.0 / sum(fixed.values())
        fixed = {k: width * scale for k, width in fixed.items()}
    remaining = 1.0 - sum(fixed.values())
    return [
        remaining * col.weight / total_weight if col.stretches else fixed[k]
        for k, col in enumerate(columns)
    ]


def convert_table_spec(spec: str, body: str) -> tuple[str, list[str | None]]:
    """Returns (Pandoc column spec, per-column alignment marker or None)."""
    columns = parse_column_spec(spec)
    widths = _column_widths(columns, _longest_cell_per_column(body, len(columns)))
    new_spec = "".join(f"p{{{width:.4f}\\linewidth}}" for width in widths)
    return new_spec, [_ALIGNMENT_MARKER.get(col.kind) for col in columns]


def apply_cell_alignment(body: str, alignments: list[str | None]) -> str:
    """Wrap cells of centered / right-aligned columns in marker environments.

    Pandoc drops the content of columns that use >{\\centering} style specs, so alignment is carried
    by a marker environment that filter.lua maps to a Word paragraph style.
    """
    if not any(alignments):
        return body
    leading_rules = re.compile(r"\s*(?:" + _RULE_MACROS + r"\s*)*")
    parts = re.split(f"({_ROW_END})", body)  # keep the row terminators at odd indexes
    for index in range(0, len(parts), 2):
        cells = _cells(parts[index])
        if len(cells) != len(alignments):
            continue
        for k, cell in enumerate(cells):
            if not alignments[k]:
                continue
            lead = leading_rules.match(cell).group(0)
            content = cell[len(lead):].strip()
            if content:
                cells[k] = f"{lead}\n\\begin{{{alignments[k]}}}\n{content}\n\\end{{{alignments[k]}}}\n"
        parts[index] = "&".join(cells)
    return "".join(parts)


def convert_tables(text: str) -> str:
    out, pos = [], 0
    while True:
        begin = _TABULAR_BEGIN.search(text, pos)
        if not begin:
            out.append(text[pos:])
            break
        env = begin.group(1)
        out.append(text[pos : begin.start()])
        _, width_end = read_group(text, begin.end())      # {\textwidth}
        spec, spec_end = read_group(text, width_end)      # {column spec}
        end = text.index(f"\\end{{{env}}}", spec_end)
        body = text[spec_end:end]
        if r"\endhead" not in body and r"\midrule" in body:
            body = body.replace(r"\midrule", "\\midrule\n\\endhead", 1)  # repeat the header row on each page
        new_spec, alignments = convert_table_spec(spec, body)
        body = apply_cell_alignment(body, alignments)
        out.append("\\begin{longtable}{" + new_spec + "}" + body + "\\end{longtable}")
        pos = end + len(f"\\end{{{env}}}")
    return _SIZE_GROUP_AROUND_TABLE.sub(r"\1", "".join(out))
