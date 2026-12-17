"""Running the export: the per-report pipeline, the checks, the built-in sample and the page comparison.

Public API:
    Options, convert_all(sources, out_dir, toolchain, options) -> names of failed reports
    prepare_selftest(quick), SELFTEST_DIR                      the `selftest` reports (from examples/)
    compare_pages(reference_pdf, word_pdf, out_png, pages)

Modules:
    pipeline.py  PDF build -> translate.prepare -> Pandoc -> word.postprocess -> Word refresh -> checks
    validate.py  the checklist printed after each conversion
    selftest.py  SAMPLE_REPORT: add a use of each new template macro here
    compare.py   side-by-side page images

Depends on: latex, translate, word, toolchain, errors, paths. This is the only package that wires the others
together; the others never import it.
"""
from .compare import compare_pages
from .pipeline import Options, convert_all
from .selftest import SELFTEST_DIR, prepare_selftest

__all__ = ["Options", "convert_all", "prepare_selftest", "SELFTEST_DIR", "compare_pages"]
