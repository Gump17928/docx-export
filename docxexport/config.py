"""The project settings file (docx-export.ini): which reports to convert and where the output goes."""
from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

from .errors import ExportError
from .paths import CONFIG_FILE, CONFIG_TEMPLATE, DEFAULT_OUT_DIR

SECTION = "export"


@dataclass
class Config:
    reports: list[Path]
    output_dir: Path
    source: Path | None = None    # the file it was read from, None when there was none


def _lines(value: str) -> list[str]:
    """One entry per non-empty line; full-line comments (# or ;) are ignored."""
    entries = (line.strip() for line in value.splitlines())
    return [line for line in entries if line and not line.startswith(("#", ";"))]


def load_config(path: Path | None = None) -> Config:
    """Read the settings. Relative paths in the file are relative to the file itself.

    path=None uses docx-export.ini next to the tool if it exists; otherwise there are simply no
    configured reports (reports can still be given on the command line).
    """
    if path is None:
        if not CONFIG_FILE.exists():
            return Config([], DEFAULT_OUT_DIR)
        path = CONFIG_FILE
    if not path.exists():
        raise ExportError(f"settings file not found: {path}")

    parser = configparser.ConfigParser(interpolation=None)   # no interpolation: paths may contain '%'
    try:
        parser.read(path, encoding="utf-8")
    except configparser.Error as error:
        raise ExportError(f"cannot read {path.name}: {error}")
    if not parser.has_section(SECTION):
        raise ExportError(f"{path.name} needs an [{SECTION}] section (see {CONFIG_TEMPLATE.name}).")

    here = path.resolve().parent
    reports = [(here / entry).resolve() for entry in _lines(parser.get(SECTION, "reports", fallback=""))]
    output = _lines(parser.get(SECTION, "output_dir", fallback=""))
    output_dir = (here / output[0]).resolve() if output else DEFAULT_OUT_DIR
    return Config(reports, output_dir, path.resolve())
