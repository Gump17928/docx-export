"""Command-line interface: doctor, env, convert, selftest, compare, test."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import load_config
from .errors import ExportError
from .paths import CONFIG_FILE, CONFIG_TEMPLATE, PACKAGE_DIR, TOOL_DIR
from .toolchain import discover, print_report
from .workflow import SELFTEST_DIR, Options, compare_pages, convert_all, prepare_selftest

PACKAGES = ("latex", "translate", "word", "toolchain", "workflow")

EXIT_FAILED_CHECKS = 1
EXIT_PROBLEM = 2   # missing tools, missing settings, unreadable report path


def cmd_doctor(_args) -> int:
    return 1 if print_report(discover(), TOOL_DIR) else 0


def cmd_env(_args) -> int:
    """What this computer needs in its environment, as JSON for Setup-DocxEnv.ps1."""
    toolchain = discover()
    pdflatex = toolchain.path("pdflatex")
    print(json.dumps({
        "path_dirs": toolchain.path_dirs(),
        "vars": {
            "DOCX_PANDOC": str(toolchain.path("pandoc") or ""),
            "DOCX_PANDOC_CROSSREF": str(toolchain.path("pandoc-crossref") or ""),
            "DOCX_MIKTEX_BIN": str(pdflatex.parent) if pdflatex else "",
            "PYTHONUTF8": "1",
        },
        "missing": [tool.name for tool in toolchain.missing_required()],
    }))
    return 0


def _convert(sources: list[Path], out_dir: Path, options: Options) -> int:
    toolchain = discover()
    missing = toolchain.missing_required()
    if missing:
        for tool in missing:
            print(f"MISSING: {tool.name}. {tool.hint}")
        print("Run 'convert.cmd doctor' for details.")
        return EXIT_PROBLEM
    failed = convert_all(sources, out_dir, toolchain, options)
    print("\n" + ("All conversions passed their checks." if not failed else f"FAILED checks: {', '.join(failed)}"))
    return EXIT_FAILED_CHECKS if failed else 0


def cmd_convert(args) -> int:
    config = load_config(Path(args.config) if args.config else None)
    sources = [Path(s).resolve() for s in args.sources] or config.reports
    if not sources:
        raise ExportError(
            "no reports to convert. Pass a .tex file (convert.cmd path\\to\\report.tex) or list them in "
            f"{CONFIG_FILE.name}: copy {CONFIG_TEMPLATE.name} to {CONFIG_FILE.name} and fill it in.")
    out_dir = Path(args.out_dir).resolve() if args.out_dir else config.output_dir
    options = Options(engine=args.engine, use_word=not args.no_word, build_pdf=not args.no_pdf_build)
    return _convert(sources, out_dir, options)


def cmd_selftest(args) -> int:
    code = _convert(prepare_selftest(args.quick), SELFTEST_DIR / "out", Options(use_word=not args.no_word))
    print("\nSELFTEST " + ("PASSED" if code == 0 else "FAILED"))
    return code


def cmd_compare(args) -> int:
    print(compare_pages(Path(args.ref), Path(args.word), Path(args.out), args.pages))
    return 0


def cmd_test(args) -> int:
    """Run the unit tests of one package (latex, translate, word, toolchain, workflow) or of all of them."""
    import unittest

    start = PACKAGE_DIR / args.package if args.package else PACKAGE_DIR
    suite = unittest.defaultTestLoader.discover(str(start), top_level_dir=str(TOOL_DIR))
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful() else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docx_export.py", description="LaTeX report -> DOCX.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("doctor", help="show what was found / what is missing").set_defaults(run=cmd_doctor)
    commands.add_parser("env", help="print the needed environment as JSON").set_defaults(run=cmd_env)

    convert = commands.add_parser("convert", help="convert reports (default: the ones listed in docx-export.ini)")
    convert.add_argument("sources", nargs="*")
    convert.add_argument("--config", help="settings file (default: docx-export.ini next to the tool)")
    convert.add_argument("--out-dir")
    convert.add_argument("--engine", choices=["pandoc", "tex2docx"], default="pandoc")
    convert.add_argument("--no-word", action="store_true", help="skip the Word refresh / PDF export")
    convert.add_argument("--no-pdf-build", action="store_true", help="reuse the .aux from the last build")
    convert.set_defaults(run=cmd_convert)

    selftest = commands.add_parser("selftest", help="convert the built-in sample + full example and verify")
    selftest.add_argument("--no-word", action="store_true")
    selftest.add_argument("--quick", action="store_true", help="only the small sample, not the full example report")
    selftest.set_defaults(run=cmd_selftest)

    compare = commands.add_parser("compare", help="side-by-side page image of the PDF and the DOCX")
    compare.add_argument("ref")
    compare.add_argument("word")
    compare.add_argument("out")
    compare.add_argument("pages", nargs="+", type=int)
    compare.set_defaults(run=cmd_compare)

    test = commands.add_parser("test", help="run the unit tests (fast, no Word/MiKTeX/Pandoc needed)")
    test.add_argument("package", nargs="?", choices=PACKAGES, help="only this package's tests")
    test.add_argument("-v", "--verbose", action="store_true")
    test.set_defaults(run=cmd_test)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except ExportError as error:   # a problem the user can fix: show the message, not a traceback
        print(f"ERROR: {error}")
        return EXIT_PROBLEM
