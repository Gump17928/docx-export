import tempfile
import unittest
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

from docxexport.word.postprocess import postprocess
from docxexport.word.reference_docx import FONT, STYLES, _apply_styles, _build_footer, _build_header


class PostprocessTests(unittest.TestCase):
    """postprocess() on a tiny document built with python-docx (no Pandoc or Word needed)."""

    def run_postprocess(self, refresh=False):
        doc = Document()
        doc.styles.add_style("Table Caption", WD_STYLE_TYPE.PARAGRAPH)
        caption = doc.add_paragraph(style="Table Caption")
        caption.add_run("Table 1")
        caption.add_run(": My title")
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Head"
        table.cell(1, 0).text = "Body"
        doc.add_paragraph("after the table")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.docx"
            doc.save(path)
            count = postprocess(path, refresh_fields_on_open=refresh)
            return count, Document(str(path))

    def test_returns_the_table_count(self):
        count, _ = self.run_postprocess()
        self.assertEqual(count, 1)

    def test_table_gets_borders_and_a_shaded_bold_header(self):
        _, doc = self.run_postprocess()
        table = doc.tables[0]
        self.assertIn("w:tblBorders", table._tbl.xml)
        header = table.cell(0, 0)
        self.assertIn('w:fill="EDEDED"', header._tc.xml)
        self.assertTrue(header.paragraphs[0].runs[0].font.bold)
        self.assertEqual(table.cell(1, 0).paragraphs[0].runs[0].font.size, Pt(9))

    def test_rows_do_not_split_across_pages(self):
        _, doc = self.run_postprocess()
        self.assertIn("w:cantSplit", doc.tables[0].rows[0]._tr.xml)

    def test_caption_punctuation_matches_the_report_style(self):
        _, doc = self.run_postprocess()
        caption = [p for p in doc.paragraphs if p.style.name == "Table Caption"][0]
        self.assertEqual(caption.text, "Table 1. My title")

    def test_paragraph_after_a_table_gets_space(self):
        _, doc = self.run_postprocess()
        after = [p for p in doc.paragraphs if p.text == "after the table"][0]
        self.assertEqual(after.paragraph_format.space_before, Pt(8))

    def test_field_refresh_on_open_is_optional(self):
        _, without = self.run_postprocess(refresh=False)
        _, with_refresh = self.run_postprocess(refresh=True)
        self.assertIsNone(without.settings.element.find(qn("w:updateFields")))
        self.assertIsNotNone(with_refresh.settings.element.find(qn("w:updateFields")))


class StyleTableTests(unittest.TestCase):
    def test_style_names_are_unique(self):
        names = [spec.name for spec in STYLES]
        self.assertEqual(len(names), len(set(names)))

    def test_styles_are_applied_to_a_document(self):
        doc = Document()
        _apply_styles(doc)
        heading = doc.styles["Heading 1"]
        self.assertEqual(heading.font.size, Pt(14))
        self.assertEqual(heading.font.name, FONT)
        self.assertFalse(heading.font.bold)
        self.assertTrue(doc.styles["Heading 2"].font.italic)

    def test_missing_custom_styles_are_created(self):
        doc = Document()
        _apply_styles(doc)
        cover = doc.styles["Cover Title"]
        self.assertEqual(cover.paragraph_format.alignment, WD_ALIGN_PARAGRAPH.CENTER)
        self.assertEqual(cover.font.size, Pt(24))

    def test_optional_styles_are_not_invented(self):
        doc = Document()
        _apply_styles(doc)
        self.assertNotIn("Compact", [s.name for s in doc.styles])  # create=False in STYLES


class HeaderFooterTests(unittest.TestCase):
    def test_header_shows_the_marking(self):
        doc = Document()
        _build_header(doc.sections[0], "FOR OFFICIAL USE ONLY")
        self.assertEqual(doc.sections[0].header.paragraphs[0].text, "FOR OFFICIAL USE ONLY")

    def test_footer_has_id_marking_and_page_fields(self):
        doc = Document()
        _build_footer(doc.sections[0], "ENG-1", "MARK")
        footer = doc.sections[0].footer.paragraphs[0]
        self.assertIn("ENG-1", footer.text)
        self.assertIn("MARK", footer.text)
        xml = footer._p.xml
        self.assertIn(" PAGE ", xml)
        self.assertIn(" NUMPAGES ", xml)


if __name__ == "__main__":
    unittest.main()
