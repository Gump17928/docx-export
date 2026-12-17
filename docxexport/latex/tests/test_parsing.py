import unittest

from docxexport.errors import TexError
from docxexport.latex import marker, parse_group, read_group, replace_macro, strip_comments


class ParseGroupTests(unittest.TestCase):
    def test_returns_content_and_end_index(self):
        self.assertEqual(parse_group("{a{b}c} rest", 0), ("a{b}c", 7))

    def test_escaped_brace_does_not_count(self):
        self.assertEqual(parse_group(r"{a\}b}", 0), (r"a\}b", 6))

    def test_unbalanced_braces_raise(self):
        with self.assertRaises(TexError):
            parse_group("{abc", 0)

    def test_text_that_is_not_a_group_raises(self):
        with self.assertRaises(TexError):
            parse_group("abc", 0)

    def test_read_group_allows_leading_whitespace(self):
        self.assertEqual(read_group("  \n{x}", 0), ("x", 6))


class ReplaceMacroTests(unittest.TestCase):
    def show(self, opt, args):
        return f"<{opt}|{'|'.join(args)}>"

    def test_optional_argument_and_arguments(self):
        out = replace_macro(r"\Sec[lab]{Title} tail", "Sec", 1, self.show, optional=True)
        self.assertEqual(out, "<lab|Title> tail")

    def test_missing_optional_argument_is_empty(self):
        self.assertEqual(replace_macro(r"\Sec{Title}", "Sec", 1, self.show, optional=True), "<|Title>")

    def test_whitespace_allowed_between_arguments(self):
        self.assertEqual(replace_macro(r"\Link{a} {b}", "Link", 2, self.show), "<|a|b>")

    def test_nested_braces_inside_an_argument(self):
        self.assertEqual(replace_macro(r"\Bold{a \emph{b}}", "Bold", 1, self.show), r"<|a \emph{b}>")

    def test_does_not_touch_a_longer_macro_name(self):
        self.assertEqual(replace_macro(r"\SectionX{a}", "Section", 1, self.show), r"\SectionX{a}")

    def test_replaces_every_occurrence(self):
        self.assertEqual(replace_macro(r"\M{a} and \M{b}", "M", 1, self.show), "<|a> and <|b>")


class SmallHelperTests(unittest.TestCase):
    def test_strip_comments_keeps_escaped_percent(self):
        self.assertEqual(strip_comments("a % note\nb 50\\% c"), "a \nb 50\\% c")

    def test_marker_block_shape(self):
        self.assertEqual(marker("Cover", "text"), "\n\\begin{Cover}\ntext\n\\end{Cover}\n")


if __name__ == "__main__":
    unittest.main()
