import unittest

from docxexport.translate.references import convert_references
from docxexport.translate.symbols import simplify_inline_math


class SymbolTests(unittest.TestCase):
    def test_simple_symbols_become_unicode(self):
        self.assertEqual(simplify_inline_math(r"3 $\times$ 4 $\to$ 5 $\approx$ 6"), "3 \u00d7 4 \u2192 5 \u2248 6")

    def test_dagger_superscript(self):
        self.assertEqual(simplify_inline_math(r"cost$^\dagger$"), "cost\u2020")

    def test_real_math_is_left_for_pandoc(self):
        self.assertEqual(simplify_inline_math(r"$\frac{a}{b}$"), r"$\frac{a}{b}$")
        self.assertEqual(simplify_inline_math(r"$x_1$"), r"$x_1$")

    def test_escaped_dollars_are_money_not_math(self):
        text = r"costs \$5 to \$6"
        self.assertEqual(simplify_inline_math(text), text)


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.warnings = []

    def convert(self, text, labels=None):
        return convert_references(text, labels or {}, self.warnings.append)

    def test_section_table_figure_refs_are_left_to_pandoc_crossref(self):
        out = self.convert(r"\ref{sec:a} \ref{tbl:b} \ref{fig:c}")
        self.assertEqual(out, r"\citeyear{sec:a} \citeyear{tbl:b} \citeyear{fig:c}")

    def test_other_refs_use_the_number_from_the_pdf_build(self):
        self.assertEqual(self.convert(r"\ref{todo:x}", {"todo:x": "4"}), r"\hyperref[todo:x]{4}")

    def test_unknown_ref_is_marked_and_reported(self):
        self.assertEqual(self.convert(r"\ref{other:y}"), "??")
        self.assertEqual(len(self.warnings), 1)
        self.assertIn("other:y", self.warnings[0])

    def test_page_numbers_are_dropped(self):
        self.assertEqual(self.convert(r"(p.~\pageref{k})"), "(p.~)")


if __name__ == "__main__":
    unittest.main()
