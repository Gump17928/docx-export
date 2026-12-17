import tempfile
import unittest
from pathlib import Path
from unittest import mock

from docxexport import config
from docxexport.config import load_config
from docxexport.errors import ExportError
from docxexport.paths import EXAMPLES_DIR, TOOL_DIR


class LoadConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name).resolve()

    def write(self, text, name="docx-export.ini"):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_reports_and_output_are_relative_to_the_settings_file(self):
        path = self.write("[export]\nreports =\n    docs/a/a.tex\n    docs/b/b.tex\noutput_dir = out\n")
        result = load_config(path)
        self.assertEqual(result.reports, [self.dir / "docs/a/a.tex", self.dir / "docs/b/b.tex"])
        self.assertEqual(result.output_dir, self.dir / "out")
        self.assertEqual(result.source, path)

    def test_comment_and_blank_lines_are_ignored(self):
        path = self.write("[export]\nreports =\n    # path/to/main.tex\n    ; another\n\n    real.tex\n")
        self.assertEqual(load_config(path).reports, [self.dir / "real.tex"])

    def test_the_template_with_no_reports_filled_in_gives_an_empty_list(self):
        template = load_config(TOOL_DIR / "docx-export.example.ini")
        self.assertEqual(template.reports, [])

    def test_parent_folders_in_paths_are_resolved(self):
        path = self.write("[export]\nreports = ../elsewhere/r.tex\n")
        self.assertEqual(load_config(path).reports, [(self.dir.parent / "elsewhere" / "r.tex")])

    def test_percent_signs_in_paths_are_not_interpolated(self):
        path = self.write("[export]\nreports = 100%/r.tex\n")
        self.assertEqual(load_config(path).reports, [self.dir / "100%" / "r.tex"])

    def test_output_dir_defaults_when_not_given(self):
        self.assertEqual(load_config(self.write("[export]\nreports = a.tex\n")).output_dir, config.DEFAULT_OUT_DIR)

    def test_missing_export_section_is_a_clear_error(self):
        with self.assertRaises(ExportError) as caught:
            load_config(self.write("[other]\nx = 1\n"))
        self.assertIn("[export]", str(caught.exception))

    def test_missing_file_is_a_clear_error(self):
        with self.assertRaises(ExportError):
            load_config(self.dir / "nope.ini")

    def test_no_default_file_means_no_configured_reports(self):
        with mock.patch.object(config, "CONFIG_FILE", self.dir / "absent.ini"):
            result = load_config()
        self.assertEqual(result.reports, [])
        self.assertIsNone(result.source)


class ExamplesTests(unittest.TestCase):
    """`selftest` needs these; they must be complete and in step with the project's own template."""

    def test_full_styles_and_report_are_bundled(self):
        for relative in ("shared/intake-style.sty", "shared/report-components.sty",
                         "documents/01-analysis-of-alternatives/analysis-of-alternatives.tex"):
            self.assertTrue((EXAMPLES_DIR / relative).exists(), relative)
        sections = list((EXAMPLES_DIR / "documents/01-analysis-of-alternatives/sections").glob("*.tex"))
        self.assertGreaterEqual(len(sections), 13)

    def test_bundled_styles_match_the_projects_shared_styles_when_this_tool_sits_in_that_repo(self):
        project_shared = TOOL_DIR.parent.parent / "shared"
        if not (project_shared / "report-components.sty").exists():
            self.skipTest("not inside the project repo (standalone checkout)")
        for name in ("intake-style.sty", "report-components.sty"):
            self.assertEqual((EXAMPLES_DIR / "shared" / name).read_text(encoding="utf-8"),
                             (project_shared / name).read_text(encoding="utf-8"),
                             f"examples/shared/{name} is out of date: copy it from {project_shared}")


if __name__ == "__main__":
    unittest.main()
