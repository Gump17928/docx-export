"""The conversion pipeline for one report, and for a list of reports."""
from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from ..errors import ExportError
from ..toolchain import Toolchain, resolve_command
from ..translate import prepare
from ..word import CROSSREF_METADATA, LUA_FILTER, build_reference_docx, postprocess, refresh_with_word
from .validate import validate

MAX_LATEX_PASSES = 4
MIN_DOCX_BYTES = 5000   # anything smaller is an error stub, not a document


@dataclass
class Options:
    engine: str = "pandoc"    # "pandoc" (styled, default) or "tex2docx" (comparison)
    use_word: bool = True     # refresh the TOC and export a comparison PDF if Word is installed
    build_pdf: bool = True    # run MiKTeX first (needed for labels and the reference PDF)


class Log:
    """Prints progress and writes everything, including tool output, to the .convert.log file."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(path, "w", encoding="utf-8")

    def __call__(self, message) -> None:
        print(message)
        self._file.write(f"{message}\n")
        self._file.flush()

    def raw(self, text: str) -> None:
        self._file.write(text)
        self._file.flush()

    def __enter__(self) -> "Log":
        return self

    def __exit__(self, *_exc) -> None:
        self._file.close()


def run(command, cwd: Path, env: dict, log: Log) -> subprocess.CompletedProcess:
    log.raw(f"\n$ {' '.join(map(str, command))}\n")
    result = subprocess.run(resolve_command(command, env), cwd=cwd, env=env, capture_output=True, text=True,
                            errors="replace")
    log.raw(result.stdout + result.stderr)
    return result


def build_pdf(main_tex: Path, out_dir: Path, env: dict, log: Log) -> Path:
    """Build like a normal LaTeX build, in the source folder.

    A separate -output-directory would still read stale .toc/.aux files from the source folder
    and produce wrong contents and page counts.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = main_tex.with_suffix(".pdf")
    for attempt in range(1, MAX_LATEX_PASSES + 1):  # repeat until TOC / references / page counts settle
        result = run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", main_tex.name],
                     main_tex.parent, env, log)
        if result.returncode != 0 or not pdf.exists():
            raise ExportError(f"pdflatex failed on pass {attempt}; details are in the convert log.")
        settled = "Rerun to get" not in result.stdout and "Rerun LaTeX" not in result.stdout
        if attempt >= 2 and settled:
            break
    shutil.copy2(pdf, out_dir / pdf.name)
    shutil.copy2(main_tex.with_suffix(".aux"), out_dir / f"{main_tex.stem}.aux")
    return out_dir / pdf.name


def _run_pandoc(toolchain: Toolchain, prepared: Path, reference_docx: Path, out_docx: Path, env, log):
    command = [
        toolchain.path("pandoc"), prepared.name, "-f", "latex", "-t", "docx+native_numbering", "--number-sections",
        f"--reference-doc={reference_docx.name}",
        "--filter", toolchain.path("pandoc-crossref"),
        f"--metadata-file={CROSSREF_METADATA}",
        f"--lua-filter={LUA_FILTER}",
        "--wrap=none", "--resource-path=.", "-o", out_docx,
    ]
    return run(command, prepared.parent, env, log)


def _run_tex2docx(prepared: Path, reference_docx: Path, out_docx: Path, env, log):
    """The tex2docx library drives the same Pandoc + pandoc-crossref; `env` lets it find them.

    It writes the result next to the input file (not to the path given), so move it into place.
    """
    command = [sys.executable, "-m", "tex2docx", "convert", "--input-texfile", prepared.name,
               "--output-docxfile", out_docx, "--reference-docfile", reference_docx.name]
    result = run(command, prepared.parent, env, log)
    written = prepared.parent / out_docx.name
    if result.returncode == 0 and written.exists():
        shutil.move(str(written), str(out_docx))
    return result


def _convert(options: Options, toolchain: Toolchain, prepared: Path, reference_docx: Path, out_docx: Path, env, log):
    try:
        out_docx.unlink(missing_ok=True)
    except PermissionError:
        raise ExportError(f"{out_docx.name} is open in Word (or locked). Close it and run again.")
    if options.engine == "pandoc":
        result = _run_pandoc(toolchain, prepared, reference_docx, out_docx, env, log)
    else:
        result = _run_tex2docx(prepared, reference_docx, out_docx, env, log)
    if result.returncode != 0 or not out_docx.exists() or out_docx.stat().st_size < MIN_DOCX_BYTES:
        raise ExportError(f"conversion failed (exit {result.returncode}):\n{(result.stderr or result.stdout)[-1500:]}")
    warnings = [line for line in result.stderr.splitlines() if "WARNING" in line.upper()]
    if warnings and options.engine == "pandoc":
        log("Pandoc warnings:\n  " + "\n  ".join(warnings[:10]))


def _word_step(options: Options, toolchain: Toolchain, docx: Path, word_pdf: Path, log) -> Path | None:
    """Refresh fields in Word. Returns the comparison PDF it exported (None if Word was not used)."""
    if not options.use_word:
        return None
    if not toolchain.path("word"):
        log("Word not found: the table of contents will be built when the file is first opened in Word.")
        return None
    pages = refresh_with_word(docx, word_pdf, log)
    if pages:
        log(f"Word refreshed fields: {pages} pages")
    return word_pdf


def convert_one(main_tex: Path, out_dir: Path, toolchain: Toolchain, options: Options) -> bool:
    """Convert one report. Returns True if every hard check passed; raises ExportError on failure."""
    env = toolchain.env()
    stem = main_tex.stem
    suffix = "" if options.engine == "pandoc" else ".tex2docx"
    work = out_dir / "_work" / stem
    work.mkdir(parents=True, exist_ok=True)
    out_docx = out_dir / f"{stem}{suffix}.docx"
    reference_pdf = out_dir / f"{stem}.reference.pdf"

    with Log(out_dir / f"{stem}{suffix}.convert.log") as log:
        log(f"Source : {main_tex}\nOutput : {out_docx}\nEngine : {options.engine}")

        if options.build_pdf:
            log("[1/4] Building the PDF with MiKTeX (labels + reference for comparison)...")
            shutil.copy2(build_pdf(main_tex, work / "latex", env, log), reference_pdf)

        log("[2/4] Preparing the LaTeX for conversion...")
        source, meta = prepare(main_tex, work, work / "latex" / f"{stem}.aux", env, log=log)
        prepared = work / "docx-input.tex"
        prepared.write_text(source, encoding="utf-8")

        log("[3/4] Converting...")
        reference_docx = work / "reference.docx"
        build_reference_docx(str(toolchain.path("pandoc")), reference_docx, meta.doc_id, meta.marking)
        _convert(options, toolchain, prepared, reference_docx, out_docx, env, log)

        log("[4/4] Styling...")
        word_will_refresh = options.use_word and bool(toolchain.path("word"))
        tables = postprocess(out_docx, refresh_fields_on_open=not word_will_refresh)
        log(f"Wrote {out_docx.name}: {out_docx.stat().st_size // 1024} KB, {tables} tables")

        word_pdf = _word_step(options, toolchain, out_docx, out_dir / f"{stem}{suffix}.word.pdf", log)
        return validate(out_docx, main_tex, reference_pdf if reference_pdf.exists() else None, word_pdf, log)


def _enable_miktex_autoinstall(toolchain: Toolchain) -> None:
    """Let MiKTeX fetch missing LaTeX packages without a GUI prompt that would hang a script."""
    initexmf = toolchain.path("pdflatex").parent / "initexmf.exe"
    subprocess.run([str(initexmf), "--set-config-value", "[MPM]AutoInstall=1"], capture_output=True)


def convert_all(sources: list[Path], out_dir: Path, toolchain: Toolchain, options: Options) -> list[str]:
    """Convert every report; returns the names of the ones that failed."""
    missing = [source for source in sources if not source.exists()]
    if missing:
        raise ExportError("report file not found: " + ", ".join(str(m) for m in missing))
    _enable_miktex_autoinstall(toolchain)
    failed = []
    for source in sources:
        print(f"\n=== {source.stem} ===")
        try:
            passed = convert_one(source, out_dir, toolchain, options)
        except ExportError as error:
            print(f"ERROR: {error}")
            passed = False
        if not passed:
            failed.append(source.stem)
    return failed
