"""Small helpers for reading LaTeX text: comments, brace groups and macro calls."""
from __future__ import annotations

import re
from typing import Callable

from ..errors import TexError


def strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def skip_ws(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t\r\n":
        i += 1
    return i


def parse_group(text: str, i: int) -> tuple[str, int]:
    """text[i] must be '{'. Returns (content, index just after the matching '}')."""
    if i >= len(text) or text[i] != "{":
        raise TexError(f"expected '{{' at offset {i}: {text[i:i + 40]!r}")
    depth, j = 0, i
    while j < len(text):
        char = text[j]
        if char == "\\":
            j += 2  # an escaped brace does not count
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1 : j], j + 1
        j += 1
    raise TexError("unbalanced braces")


def read_group(text: str, i: int) -> tuple[str, int]:
    """Like parse_group, but whitespace before the group is allowed."""
    return parse_group(text, skip_ws(text, i))


def _read_call(text: str, i: int, nargs: int, optional: bool) -> tuple[str, list[str], int]:
    """Read '[opt]{a1}{a2}...' starting at i. Returns (opt, args, end)."""
    opt = ""
    if optional and i < len(text) and text[i] == "[":
        close = text.index("]", i)
        opt = text[i + 1 : close]
        i = close + 1
    args = []
    for k in range(nargs):
        if k:
            i = skip_ws(text, i)
        arg, i = parse_group(text, i)
        args.append(arg)
    return opt, args, i


def replace_macro(
    text: str,
    name: str,
    nargs: int,
    handler: Callable[[str, list[str]], str],
    optional: bool = False,
) -> str:
    """Replace every \\name[opt]{a1}...{aN} with handler(opt, [a1..aN])."""
    pattern = re.compile(r"\\" + name + r"(?![A-Za-z])")
    out, pos = [], 0
    while True:
        match = pattern.search(text, pos)
        if not match:
            out.append(text[pos:])
            return "".join(out)
        out.append(text[pos : match.start()])
        opt, args, pos = _read_call(text, match.end(), nargs, optional)
        out.append(handler(opt, args))


def marker(env: str, content: str) -> str:
    """A \\begin{env}...\\end{env} block. Pandoc turns it into a <div> that filter.lua styles."""
    return f"\n\\begin{{{env}}}\n{content}\n\\end{{{env}}}\n"
