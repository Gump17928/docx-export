"""Fail loudly when the template defines something this export does not know how to translate."""
from __future__ import annotations

import re
from pathlib import Path

from ..errors import TexError
from ..latex import strip_comments

# Environments that survive translation on purpose: filter.lua maps them to a Word style.
KEPT_ENVIRONMENTS = {"ReportNote"}

_USEPACKAGE = re.compile(r"\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}")
_DEFINED_COMMAND = re.compile(r"\\(?:newcommand|renewcommand|providecommand)\*?\{\\([A-Za-z]+)\}")
_DEFINED_ENVIRONMENT = re.compile(r"\\newenvironment\*?\{([A-Za-z]+)\}")


def _template_definitions(main_tex: Path) -> tuple[set[str], set[str]]:
    """(commands, environments) defined by the .sty files the document loads from its own folder tree."""
    commands: set[str] = set()
    environments: set[str] = set()
    for package in _USEPACKAGE.findall(main_tex.read_text(encoding="utf-8")):
        sty = (main_tex.parent / package).with_suffix(".sty")
        if not sty.exists():
            continue
        source = strip_comments(sty.read_text(encoding="utf-8"))
        commands |= set(_DEFINED_COMMAND.findall(source))
        environments |= set(_DEFINED_ENVIRONMENT.findall(source))
    return commands, environments


def find_untranslated(main_tex: Path, body: str) -> list[str]:
    commands, environments = _template_definitions(main_tex)
    left = {c for c in commands if re.search(r"\\" + c + r"(?![A-Za-z])", body)}
    left |= {e for e in environments - KEPT_ENVIRONMENTS if re.search(r"\\begin\{" + e + r"\}", body)}
    return sorted(left)


def ensure_everything_translated(main_tex: Path, body: str) -> None:
    left = find_untranslated(main_tex, body)
    if left:
        raise TexError(
            "The document uses template macros/environments that the DOCX export does not translate: "
            + ", ".join(left)
            + ". Add a translation in docxexport/translate/macros.py (see tools/docx-export/README.md)."
        )
