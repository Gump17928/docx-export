import tempfile
import unittest
from pathlib import Path

from docx import Document

from docxexport.translate.macros import MACRO_RULES
from docxexport.word.ooxml import element
from docxexport.workflow.selftest import SAMPLE_REPORT
from docxexport.workflow.validate import _count_macros, validate

# Macros handled outside MACRO_RULES (see translate/macros.py)
OTHER_TEMPLATE_MACROS = ("CoverPage",)
OTHER_TEMPLATE_ENVIRONMENTS = ("ReportNote",)


class SelftestCoverageTests(unittest.TestCase):
    """`convert.cmd selftest` is only as good as its sample: every template macro must appear in it."""

    def test_sample_report_uses_every_translated_macro(self):
        names = [rule[0] for rule in MACRO_RULES] + list(OTHER_TEMPLATE_MACROS)
        unused = [name for name in names if f"\\{name}" not in SAMPLE_REPORT]
        self.assertEqual(unused, [], "add a use of each of these to SAMPLE_REPORT in workflow/selftest.py")

    def test_sample_report_uses_every_translated_environment(self):
        unused = [env for env in OTHER_TEMPLATE_ENVIRONMENTS if f"\\begin{{{env}}}" not in SAMPLE_REPORT]
        self.assertEqual(unused, [])


class ValidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.log = []

    def source(self, body):
        path = self.dir / "main.tex"
        path.write_text(f"\\begin{{document}}{body}\\end{{document}}", encoding="utf-8")
        return path

    def docx(self, headings=1, toc=True):
        doc = Document()
        for i in range(headings):
            doc.add_heading(f"Heading {i}", level=1)
        if toc:
            run = doc.add_paragraph().add_run()
            instruction = element("w:instrText")
            instruction.text = ' TOC \\o "1-3" '
            run._r.append(instruction)
        path = self.dir / "out.docx"
        doc.save(path)
        return path

    def test_count_macros_ignores_longer_names(self):
        self.assertEqual(_count_macros(r"\ReportSection{a} \ReportSectionX{b} \ReportSection{c}", ("ReportSection",)), 2)

    def test_matching_document_passes(self):
        ok = validate(self.docx(headings=1), self.source(r"\ReportSection{A}"), None, None, self.log.append)
        self.assertTrue(ok, self.log)
        self.assertTrue(any("[PASS] headings" in line for line in self.log))

    def test_missing_heading_fails_the_run(self):
        ok = validate(self.docx(headings=0), self.source(r"\ReportSection{A}"), None, None, self.log.append)
        self.assertFalse(ok)
        self.assertTrue(any("[FAIL] headings" in line for line in self.log))

    def test_missing_table_of_contents_fails_the_run(self):
        ok = validate(self.docx(headings=1, toc=False), self.source(r"\ReportSection{A}"), None, None, self.log.append)
        self.assertFalse(ok)
        self.assertTrue(any("[FAIL] table of contents" in line for line in self.log))


if __name__ == "__main__":
    unittest.main()
