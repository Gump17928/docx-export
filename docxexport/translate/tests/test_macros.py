import unittest

from docxexport.latex import DocMeta
from docxexport.translate.macros import MACRO_RULES, translate_template_macros


class MacroTests(unittest.TestCase):
    META = DocMeta(title="My Report", doc_id="ENG-9", version="v1", company="Acme", purpose="Why it exists.")

    def translate(self, text):
        return translate_template_macros(text, self.META)

    def test_sections_keep_their_labels(self):
        out = self.translate(r"\ReportSection[sec:a]{Intro} \ReportSubsection{Sub} \IntakeSection{Plain}")
        self.assertIn("\\section{Intro}\\label{sec:a}", out)
        self.assertIn("\\subsection{Sub}\n", out)
        self.assertIn("\\section*{Plain}", out)

    def test_placeholder_and_todo_macros(self):
        out = self.translate(r"\PH{Author} \TodoAnchor{k1} \TodoLink{k1}{see here} \Guidance{hint}")
        self.assertIn("\\emph{[Author]}", out)
        self.assertIn("\\label{todo:k1}", out)
        self.assertIn("\\hyperref[todo:k1]{see here}", out)
        self.assertIn("\\emph{hint}", out)

    def test_table_and_figure_titles_become_placeholders_for_captions(self):
        out = self.translate(r"\TableTitle[tbl:x]{T} \FigureTitle{F}")
        self.assertIn("\\zzTitle{tbl}{tbl:x}{T}", out)
        self.assertIn("\\zzTitle{fig}{}{F}", out)

    def test_report_note_keeps_its_environment_and_gets_a_bold_title(self):
        out = self.translate("\\begin{ReportNote}{Estimates}\nbody\n\\end{ReportNote}")
        self.assertIn("\\begin{ReportNote}\n\\textbf{Estimates}\\par\n", out)
        self.assertIn("\\end{ReportNote}", out)

    def test_cover_page_uses_the_document_identity_and_adds_a_toc(self):
        out = self.translate(r"\CoverPage")
        for expected in ("Acme", "My Report", "ENG-9 -- Template v1", "Why it exists.", "\\begin{toc}"):
            self.assertIn(expected, out)

    def test_cover_page_without_company_uses_a_placeholder(self):
        out = translate_template_macros(r"\CoverPage", DocMeta())
        self.assertIn("[Company / Center Name]", out)

    def test_control_block_and_revision_history_become_tables(self):
        out = self.translate(r"\ReportControlBlock{a}{b}{c}{d}{e}{f} \RevisionHistory{v1 & x & y & z \\}")
        self.assertEqual(out.count("\\begin{longtable}"), 2)
        self.assertIn("a & b & c", out)
        self.assertIn("v1 & x & y & z", out)

    def test_layout_only_commands_are_removed(self):
        out = self.translate("a \\newpage b \\clearpage c \\phantomsection d")
        self.assertEqual(out.split(), ["a", "b", "c", "d"])

    def test_rules_have_unique_macro_names(self):
        names = [rule[0] for rule in MACRO_RULES]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
