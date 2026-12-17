"""Reading a report: flatten \\input files, document identity, labels from the PDF build."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..errors import TexError
from .parsing import replace_macro, strip_comments


@dataclass
class DocMeta:
    title: str = "Untitled Document"
    doc_id: str = "DOC-000"
    version: str = ""
    company: str = ""
    marking: str = ""
    purpose: str = ""


def read_flattened(path: Path, _seen: frozenset = frozenset()) -> str:
    """Inline \\input / \\include recursively (relative to the including file), without comments."""
    path = path.resolve()
    if path in _seen:
        raise TexError(f"circular \\input: {path}")
    text = strip_comments(path.read_text(encoding="utf-8"))

    def inline(match: re.Match) -> str:
        target = path.parent / match.group(2).strip()
        if not target.suffix:
            target = target.with_suffix(".tex")
        if not target.exists():
            raise TexError(f"\\input target not found: {target}")
        return "\n" + read_flattened(target, _seen | {path}) + "\n"

    return re.sub(r"\\(input|include)\{([^}]+)\}", inline, text)


def document_body(flattened: str) -> str:
    match = re.search(r"\\begin\{document\}(.*)\\end\{document\}", flattened, flags=re.S)
    if not match:
        raise TexError("no \\begin{document} ... \\end{document} found")
    return match.group(1)


def _last_call(text: str, name: str, nargs: int) -> list[str] | None:
    """Arguments of the last \\name{..}... call in text, or None."""
    calls: list[list[str]] = []

    def collect(_opt: str, args: list[str]) -> str:
        calls.append(args)
        return ""

    replace_macro(text, name, nargs, collect)
    return calls[-1] if calls else None


def extract_meta(flattened: str) -> DocMeta:
    """Read the \\SetDocIdentity / \\SetCompanyName / ... calls from the main file."""
    meta = DocMeta()
    identity = _last_call(flattened, "SetDocIdentity", 3)
    if identity:
        meta.title, meta.doc_id, meta.version = (part.strip() for part in identity)
    company = _last_call(flattened, "SetCompanyName", 1)
    if company:
        meta.company = company[0].strip()
    marking = _last_call(flattened, "SetMarkingText", 1)
    if marking:
        meta.marking = marking[0].strip()
    purpose = _last_call(flattened, "SetDocPurpose", 1)
    if purpose:
        meta.purpose = re.sub(r"\s+", " ", purpose[0]).strip()
    return meta


def read_labels(aux: Path | None) -> dict[str, str]:
    """label -> printed number, from the .aux file of the PDF build."""
    if not aux or not aux.exists():
        return {}
    text = aux.read_text(encoding="utf-8", errors="replace")
    return {m.group(1): m.group(2) for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", text)}
