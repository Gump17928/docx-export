import unittest

from docxexport.translate.captions import attach_captions


class CaptionTests(unittest.TestCase):
    def setUp(self):
        self.warnings = []

    def attach(self, text):
        return attach_captions(text, self.warnings.append)

    def test_table_title_becomes_a_caption_inside_the_table(self):
        text = "\\zzTitle{tbl}{tbl:x}{My title}\n{\\footnotesize\n\\begin{xltabular}{\\textwidth}{@{}l@{}}\n rows"
        out = self.attach(text)
        self.assertIn("\\begin{xltabular}{\\textwidth}{@{}l@{}}\\caption{My title}\\label{tbl:x}\\\\", out)
        self.assertTrue(out.endswith(" rows"))
        self.assertEqual(self.warnings, [])

    def test_missing_label_gets_an_automatic_one_per_kind(self):
        text = ("\\zzTitle{tbl}{}{A}\n\\begin{tabularx}{\\textwidth}{l}\n"
                "\\zzTitle{tbl}{}{B}\n\\begin{tabularx}{\\textwidth}{l}\n")
        out = self.attach(text)
        self.assertIn("\\label{tbl:auto-1}", out)
        self.assertIn("\\label{tbl:auto-2}", out)

    def test_figure_title_wraps_the_picture_in_a_figure(self):
        text = "\\zzTitle{fig}{fig:a}{Cap}\n\\begin{center}\n\\includegraphics[width=1in]{f.png}\n\\end{center}\nafter"
        out = self.attach(text)
        self.assertIn("\\begin{figure}\n\\includegraphics[width=1in]{f.png}\n\\caption{Cap}\\label{fig:a}\n\\end{figure}", out)
        self.assertTrue(out.endswith("after"))

    def test_title_without_a_table_or_figure_is_kept_as_text_with_a_warning(self):
        out = self.attach("\\zzTitle{tbl}{}{Orphan}\nplain paragraph")
        self.assertIn("Table: Orphan", out)
        self.assertEqual(len(self.warnings), 1)

    def test_text_without_titles_is_unchanged(self):
        self.assertEqual(self.attach("nothing here"), "nothing here")


if __name__ == "__main__":
    unittest.main()
