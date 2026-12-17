"""\\ref / \\pageref handling."""
from __future__ import annotations

from ..latex import replace_macro

# Labels with these prefixes are numbered by pandoc-crossref in Word; anything else uses the number
# LaTeX printed in the PDF (from the .aux file).
CROSSREF_PREFIXES = ("sec:", "tbl:", "fig:")


def convert_references(body: str, labels: dict[str, str], log) -> str:
    unresolved: set[str] = set()

    def reference(_opt: str, args: list[str]) -> str:
        key = args[0]
        if key.startswith(CROSSREF_PREFIXES):
            return f"\\citeyear{{{key}}}"  # pandoc-crossref turns this into a bare number
        if key not in labels:
            unresolved.add(key)
            return "??"
        return f"\\hyperref[{key}]{{{labels[key]}}}"

    body = replace_macro(body, "ref", 1, reference)
    body = replace_macro(body, "pageref", 1, lambda _opt, _args: "")  # page numbers do not carry over
    if unresolved:
        log(f"WARNING: unresolved references: {sorted(unresolved)}")
    return body
