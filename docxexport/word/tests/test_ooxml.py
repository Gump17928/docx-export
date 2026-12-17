import unittest

from docx import Document
from docx.oxml.ns import qn
from docxexport.word.ooxml import TBLPR_ORDER, add_field, element, insert_ordered, paragraph_border


def tags(parent):
    return [child.tag.split("}")[1] for child in parent]


class InsertOrderedTests(unittest.TestCase):
    def test_child_goes_where_the_schema_requires(self):
        props = element("w:tblPr", children=[element("w:tblW"), element("w:tblLook")])
        insert_ordered(props, element("w:tblBorders"), TBLPR_ORDER)
        self.assertEqual(tags(props), ["tblW", "tblBorders", "tblLook"])

    def test_appends_when_nothing_must_follow(self):
        props = element("w:tblPr", children=[element("w:tblW")])
        insert_ordered(props, element("w:tblLook"), TBLPR_ORDER)
        self.assertEqual(tags(props), ["tblW", "tblLook"])

    def test_replaces_an_existing_element_of_the_same_kind(self):
        props = element("w:tblPr", children=[element("w:tblBorders", {"w:val": "old"})])
        insert_ordered(props, element("w:tblBorders", {"w:val": "new"}), TBLPR_ORDER)
        self.assertEqual(len(props), 1)


class ElementTests(unittest.TestCase):
    def test_attributes_and_children(self):
        el = element("w:shd", {"w:val": "clear", "w:fill": "EDEDED"}, children=[element("w:t")])
        self.assertEqual(el.get(qn("w:fill")), "EDEDED")
        self.assertEqual(len(el), 1)


class ParagraphHelpersTests(unittest.TestCase):
    def test_border_is_added_to_the_paragraph(self):
        paragraph = Document().add_paragraph("x")
        paragraph_border(paragraph, ["bottom"], space=4)
        xml = paragraph._p.xml
        self.assertIn("<w:pBdr>", xml)
        self.assertIn('w:space="4"', xml)

    def test_border_is_replaced_not_duplicated(self):
        paragraph = Document().add_paragraph("x")
        paragraph_border(paragraph, ["top"])
        paragraph_border(paragraph, ["bottom"])
        self.assertEqual(paragraph._p.xml.count("<w:pBdr>"), 1)

    def test_field_has_instruction_and_placeholder(self):
        paragraph = Document().add_paragraph()
        add_field(paragraph, "PAGE")
        xml = paragraph._p.xml
        self.assertIn(" PAGE ", xml)
        self.assertEqual(xml.count("w:fldCharType"), 3)


if __name__ == "__main__":
    unittest.main()
