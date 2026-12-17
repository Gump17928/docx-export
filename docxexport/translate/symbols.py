"""Inline math: simple symbols become plain Unicode; real math is left for Pandoc (a Word equation)."""
from __future__ import annotations

import re

_SYMBOLS = {
    r"\square": "\u2610", r"\times": "\u00d7", r"\to": "\u2192", r"\approx": "\u2248",
    r"\geq": "\u2265", r"\leq": "\u2264", r"\pm": "\u00b1", r"\dagger": "\u2020",
    r"\ldots": "\u2026", r"\rightarrow": "\u2192",
}
_INLINE_MATH = re.compile(r"(?<!\\)\$(?!\$)((?:\\.|[^$\\])*)\$")
_SUPERSCRIPT_DAGGER = re.compile(r"\^\s*\{?([\u2020])\}?")
_REAL_MATH = re.compile(r"[\\^_{}]")


def simplify_inline_math(text: str) -> str:
    def simplify(match: re.Match) -> str:
        inner = match.group(1)
        for command, symbol in _SYMBOLS.items():
            inner = re.sub(re.escape(command) + r"(?![A-Za-z])", symbol, inner)
        inner = _SUPERSCRIPT_DAGGER.sub(r"\1", inner)
        if _REAL_MATH.search(inner):
            return match.group(0)  # genuine math (fractions, sub/superscripts): keep as math
        return inner

    return _INLINE_MATH.sub(simplify, text)
