import re
import unittest

from docxexport.translate.tables import (Column, apply_cell_alignment, convert_table_spec, convert_tables,
                                         parse_column_spec)


def widths(spec):
    return [float(w) for w in re.findall(r"p\{([\d.]+)\\linewidth\}", spec)]


class ColumnSpecTests(unittest.TestCase):
    def test_kinds_and_weights(self):
        self.assertEqual(parse_column_spec(r"@{}l Y{0.5} r@{}"), [Column("l"), Column("Y", 0.5), Column("r")])

    def test_p_and_X_columns_stretch_equally(self):
        self.assertEqual(parse_column_spec(r"p{3cm}X"), [Column("Y", 1.0), Column("Y", 1.0)])


class WidthTests(unittest.TestCase):
    BODY = "A & some longer text here & 5 \\\\\n"

    def test_widths_fill_the_line(self):
        spec, _ = convert_table_spec(r"@{}l Y{1.0} r@{}", self.BODY)
        self.assertAlmostEqual(sum(widths(spec)), 1.0, places=2)

    def test_stretch_weights_are_proportional(self):
        spec, _ = convert_table_spec(r"Y{0.5}Y{1.5}", "a & b \\\\\n")
        first, second = widths(spec)
        self.assertAlmostEqual(second / first, 3.0, places=1)

    def test_only_content_columns_are_scaled_to_fill_the_line(self):
        spec, _ = convert_table_spec("lr", "a & b \\\\\n")
        self.assertAlmostEqual(sum(widths(spec)), 1.0, places=2)

    def test_alignment_markers_follow_the_column_kinds(self):
        _, alignments = convert_table_spec(r"l c r Y{1}", "a & b & c & d \\\\\n")
        self.assertEqual(alignments, [None, "AlignCenter", "AlignRight", None])


class CellAlignmentTests(unittest.TestCase):
    def test_wraps_only_aligned_columns_and_keeps_rules_in_front(self):
        body = "\\toprule\n A & \\$1 \\\\\n \\midrule\n B & 2 \\\\\n"
        out = apply_cell_alignment(body, [None, "AlignRight"])
        self.assertEqual(out.count("\\begin{AlignRight}"), 2)
        self.assertLess(out.index("\\toprule"), out.index("\\begin{AlignRight}"))
        self.assertNotIn("\\begin{AlignRight}\nA", out)

    def test_no_aligned_columns_leaves_text_alone(self):
        self.assertEqual(apply_cell_alignment("a & b \\\\", [None, None]), "a & b \\\\")


class ConvertTablesTests(unittest.TestCase):
    TABLE = (
        "{\\footnotesize\n\\begin{xltabular}{\\textwidth}{@{}l Y{1.0}@{}}\n"
        "  \\toprule\n  A & B \\\\\n  \\midrule\n  1 & 2 \\\\\n  \\bottomrule\n\\end{xltabular}}\n"
    )

    def test_becomes_a_longtable_with_a_repeating_header(self):
        out = convert_tables(self.TABLE)
        self.assertIn("\\begin{longtable}", out)
        self.assertNotIn("xltabular", out)
        self.assertIn("\\midrule\n\\endhead", out)

    def test_size_group_around_the_table_is_dropped(self):
        self.assertTrue(convert_tables(self.TABLE).lstrip().startswith("\\begin{longtable}"))

    def test_text_without_tables_is_unchanged(self):
        self.assertEqual(convert_tables("just text"), "just text")


if __name__ == "__main__":
    unittest.main()
