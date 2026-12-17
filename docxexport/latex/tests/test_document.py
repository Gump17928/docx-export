import tempfile
import unittest
from pathlib import Path

from docxexport.errors import TexError
from docxexport.latex import document_body, extract_meta, read_flattened, read_labels


class FlattenTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_inlines_nested_inputs_without_extension_and_strips_comments(self):
        main = self.write("main.tex", "A % comment\n\\input{sections/one}\n")
        self.write("sections/one.tex", "B \\input{two}\n")
        self.write("sections/two.tex", "C\n")
        flat = read_flattened(main)
        self.assertEqual(flat.split(), ["A", "B", "C"])

    def test_circular_input_is_an_error(self):
        main = self.write("main.tex", "\\input{main}")
        with self.assertRaises(TexError):
            read_flattened(main)

    def test_missing_input_is_an_error(self):
        main = self.write("main.tex", "\\input{nowhere}")
        with self.assertRaises(TexError):
            read_flattened(main)


class MetaTests(unittest.TestCase):
    SOURCE = (
        "\\SetDocIdentity{My Title}{ENG-1}{v0.2}\n"
        "\\SetCompanyName{Acme}\n"
        "\\SetMarkingText{INTERNAL}\n"
        "\\SetDocPurpose{First line\n   second line.}\n"
        "\\begin{document}Body\\end{document}"
    )

    def test_identity_is_read_from_the_set_macros(self):
        meta = extract_meta(self.SOURCE)
        self.assertEqual((meta.title, meta.doc_id, meta.version), ("My Title", "ENG-1", "v0.2"))
        self.assertEqual((meta.company, meta.marking), ("Acme", "INTERNAL"))

    def test_purpose_whitespace_is_collapsed(self):
        self.assertEqual(extract_meta(self.SOURCE).purpose, "First line second line.")

    def test_missing_macros_keep_defaults(self):
        self.assertEqual(extract_meta("\\begin{document}\\end{document}").title, "Untitled Document")

    def test_document_body_is_the_text_between_begin_and_end(self):
        self.assertEqual(document_body(self.SOURCE), "Body")

    def test_document_without_body_is_an_error(self):
        with self.assertRaises(TexError):
            document_body("no document here")


class LabelTests(unittest.TestCase):
    def test_labels_map_to_printed_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            aux = Path(tmp) / "x.aux"
            aux.write_text("\\newlabel{sec:a}{{2.1}{5}{Title}{section.2.1}{}}\n\\newlabel{tbl:b}{{7}{9}{}{table.7}{}}\n",
                           encoding="utf-8")
            self.assertEqual(read_labels(aux), {"sec:a": "2.1", "tbl:b": "7"})

    def test_missing_aux_gives_no_labels(self):
        self.assertEqual(read_labels(None), {})
        self.assertEqual(read_labels(Path("does-not-exist.aux")), {})


if __name__ == "__main__":
    unittest.main()
