"""Folder layout. Everything the tool needs lives under TOOL_DIR, so the folder can be copied anywhere."""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
TOOL_DIR = PACKAGE_DIR.parent                      # the folder that holds convert.cmd
VENV_DIR = TOOL_DIR / ".venv"
BIN = TOOL_DIR / "bin"                             # portable pandoc / pandoc-crossref live here
EXAMPLES_DIR = TOOL_DIR / "examples"               # full template styles + a full report, used by `selftest`
CONFIG_FILE = TOOL_DIR / "docx-export.ini"         # your reports (copy of docx-export.example.ini)
CONFIG_TEMPLATE = TOOL_DIR / "docx-export.example.ini"
DEFAULT_OUT_DIR = TOOL_DIR / "build" / "docx"
