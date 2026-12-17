"""One finder per tool. Each tries: override variable, bin\\ next to the tool, PATH, then standard install folders."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from ..paths import BIN
from .model import Tool, Toolchain


def _version(exe: Path, args=("--version",)) -> str | None:
    """First line of the tool's version output, or None if it does not run."""
    try:
        result = subprocess.run([str(exe), *args], capture_output=True, text=True, timeout=60, errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    output = (result.stdout or result.stderr or "").strip()
    return output.splitlines()[0] if result.returncode == 0 and output else None


def first_working(candidates, exe_name: str | None = None) -> tuple[Path | None, str | None]:
    """First candidate that exists and runs. A folder candidate is combined with exe_name."""
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if path.is_dir() and exe_name:
            path = path / exe_name
        key = str(path).lower()
        if key in seen or not path.exists() or "\\windowsapps\\" in key:  # skip Microsoft Store stubs
            continue
        seen.add(key)
        version = _version(path)
        if version:
            return path, version
    return None, None


def _on_path(exe_name: str) -> list[str]:
    found = []
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        path = Path(folder) / exe_name
        if folder and path.exists():
            found.append(str(path))
    return found


def _program_dirs() -> list[Path]:
    names = ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
    return [Path(os.environ[name]) for name in names if os.environ.get(name)]


def _find_pandoc():
    candidates = [os.environ.get("DOCX_PANDOC"), *sorted(BIN.glob("**/pandoc.exe")), *_on_path("pandoc.exe")]
    candidates += [folder / "Pandoc" / "pandoc.exe" for folder in _program_dirs()]
    return first_working(candidates)


def _find_crossref():
    candidates = [os.environ.get("DOCX_PANDOC_CROSSREF"), *sorted(BIN.glob("**/pandoc-crossref.exe")),
                  *_on_path("pandoc-crossref.exe")]
    return first_working(candidates)


def _find_pdflatex():
    candidates = [os.environ.get("DOCX_MIKTEX_BIN"), *_on_path("pdflatex.exe")]
    for folder in _program_dirs():
        for sub in ("Programs/MiKTeX", "MiKTeX", "MiKTeX 2.9", "Programs/MiKTeX 2.9"):
            candidates.append(folder / sub / "miktex" / "bin" / "x64")
    return first_working(candidates, "pdflatex.exe")


def _find_word() -> Path | None:
    candidates = []
    try:  # the registry knows about every install flavour
        import winreg

        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\winword.exe") as key:
                    candidates.append(winreg.QueryValue(key, None))
            except OSError:
                pass
    except ImportError:
        pass
    for folder in _program_dirs():
        for version in ("Office16", "Office15", "Office14"):
            candidates.append(folder / "Microsoft Office" / "root" / version / "WINWORD.EXE")
            candidates.append(folder / "Microsoft Office" / version / "WINWORD.EXE")
    return next((Path(c) for c in candidates if c and Path(c).exists()), None)


def discover() -> Toolchain:
    toolchain = Toolchain()
    python_hint = "" if sys.version_info >= (3, 9) else "Python 3.9+ is required."
    toolchain.tools["python"] = Tool("Python", Path(sys.executable), sys.version.split()[0], True, python_hint)

    path, version = _find_pandoc()
    toolchain.tools["pandoc"] = Tool("Pandoc", path, version, True,
                                     "Install Pandoc (per-user MSI) or unzip the portable build under bin\\pandoc.")
    path, version = _find_crossref()
    toolchain.tools["pandoc-crossref"] = Tool(
        "pandoc-crossref", path, version, True,
        "Unzip pandoc-crossref.exe into bin\\pandoc-crossref\\, or set DOCX_PANDOC_CROSSREF (README section 1).")
    path, version = _find_pdflatex()
    toolchain.tools["pdflatex"] = Tool("MiKTeX (pdflatex)", path, version, True,
                                       "Install MiKTeX (per-user is fine) and let it install missing packages on the fly.")
    word = _find_word()
    toolchain.tools["word"] = Tool("Microsoft Word", word, "found" if word else None, False,
                                   "Optional: refreshes the table of contents and exports a PDF for comparison.")
    return toolchain
