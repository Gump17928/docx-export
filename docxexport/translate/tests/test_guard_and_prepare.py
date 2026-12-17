import tempfile
import unittest
from pathlib import Path

from docxexport.errors import TexError
from docxexport.translate import prepare
from docxexport.translate.figures import replace_tikz_with_images
from docxexport.translate.guard import ensure_everything_translated, find_untranslated


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        (folder / "style.sty").write_text(
            "\\newcommand{\\Foo}{x}\n% \\newcommand{\\Commented}{y}\n"
            "\\newenvironment{Bar}{}{}\n\\newenvironment{ReportNote}{}{}\n", encoding="utf-8")
        self.main = folder / "main.tex"
        self.main.write_text("\\usepackage{style}\n\\begin{document}\\end{document}", encoding="utf-8")

    def test_leftover_template_macros_and_environments_are_found(self):
        left = find_untranslated(self.main, "text \\Foo and \\begin{Bar} and \\Commented")
        self.assertEqual(left, ["Bar", "Foo"])

    def test_environments_kept_on_purpose_are_not_reported(self):
        self.assertEqual(find_untranslated(self.main, "\\begin{ReportNote}{t}"), [])

    def test_clean_text_passes(self):
        ensure_everything_translated(self.main, "plain \\emph{text}")

    def test_error_names_the_macro(self):
        with self.assertRaises(TexError) as caught:
            ensure_everything_translated(self.main, "uses \\Foo")
        self.assertIn("Foo", str(caught.exception))


class PrepareTests(unittest.TestCase):
    """The whole translate step on a tiny report (no TikZ, so no MiKTeX is needed)."""

    def test_small_report_is_translated_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.tex"
            main.write_text(
                "\\SetDocIdentity{T}{ID-1}{v1}\n\\begin{document}\n"
                "\\ReportSection[sec:a]{Intro}\nSee Section~\\ref{sec:a}, $3 \\times 4$.\n\\end{document}",
                encoding="utf-8")
            logged = []
            source, meta = prepare(main, Path(tmp), None, {}, log=logged.append)
        self.assertEqual(meta.doc_id, "ID-1")
        self.assertIn("\\section{Intro}\\label{sec:a}", source)
        self.assertIn("\\citeyear{sec:a}", source)
        self.assertIn("3 \u00d7 4", source)
        self.assertTrue(source.startswith("\\documentclass{article}"))
        self.assertTrue(any("no .aux labels" in line for line in logged))


class FigureTests(unittest.TestCase):
    def test_text_without_tikz_is_returned_untouched_and_runs_no_tools(self):
        self.assertEqual(replace_tikz_with_images("no picture", Path("."), {}, print), "no picture")


if __name__ == "__main__":
    unittest.main()
