"""The `doctor` report: what was found, what is missing, and how to fix it."""
from __future__ import annotations

import re
from pathlib import Path

from .model import Toolchain

REQUIRED_MODULES = (("docx", "python-docx (styling)"), ("pymupdf", "PyMuPDF (figures, checks)"))
OPTIONAL_MODULES = (("tex2docx", "tex2docx (optional second engine)"),
                    ("win32com", "pywin32 (optional, Word automation)"))


def _has_module(name: str) -> bool:
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def crossref_mismatch(toolchain: Toolchain) -> str | None:
    """pandoc-crossref must be built for the installed Pandoc major.minor, or it can refuse to run."""
    pandoc = re.search(r"pandoc (\d+\.\d+)", toolchain.tools["pandoc"].version or "")
    built_with = re.search(r"built with Pandoc v(\d+\.\d+)", toolchain.tools["pandoc-crossref"].version or "")
    if pandoc and built_with and pandoc.group(1) != built_with.group(1):
        return (f"pandoc {pandoc.group(1)} but pandoc-crossref was built with Pandoc {built_with.group(1)}; "
                "mismatched versions can refuse to run.")
    return None


def print_report(toolchain: Toolchain, tool_dir: Path) -> int:
    """Prints the report. Returns the number of missing required items."""
    print(f"\nTool folder: {tool_dir}\n")
    width = max(len(tool.name) for tool in toolchain.tools.values())
    for tool in toolchain.tools.values():
        state = "OK     " if tool.path else ("MISSING" if tool.required else "absent ")
        print(f"  [{state}] {tool.name:<{width}}  {tool.path or ''}  {tool.version or ''}")
        if not tool.path:
            print(f"            -> {tool.hint}")
    print()
    missing_modules = 0
    for name, purpose in REQUIRED_MODULES + OPTIONAL_MODULES:
        present = _has_module(name)
        required = (name, purpose) in REQUIRED_MODULES
        if required and not present:
            missing_modules += 1
        print(f"  [{'OK     ' if present else 'MISSING'}] module {name:<9} {purpose}")
    mismatch = crossref_mismatch(toolchain)
    if mismatch:
        print(f"\n  [WARN] {mismatch}")
    missing = len(toolchain.missing_required()) + missing_modules
    print("\n" + ("All required tools found." if not missing else f"{missing} required item(s) missing."))
    return missing
