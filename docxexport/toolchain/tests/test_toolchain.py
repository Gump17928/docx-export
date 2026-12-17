import os
import sys
import tempfile
import unittest
from pathlib import Path

from docxexport.toolchain import Tool, Toolchain, discover, resolve_command
from docxexport.toolchain.finders import first_working
from docxexport.toolchain.report import crossref_mismatch


def tool(name, path, version="v", required=True):
    return Tool(name, Path(path) if path else None, version, required, "hint")


class ToolchainTests(unittest.TestCase):
    def test_env_puts_discovered_tool_folders_first_without_duplicates(self):
        toolchain = Toolchain({
            "pandoc": tool("Pandoc", r"C:\tools\pandoc.exe"),
            "pandoc-crossref": tool("crossref", r"C:\tools\pandoc-crossref.exe"),
            "pdflatex": tool("MiKTeX", r"C:\tex\bin\pdflatex.exe"),
        })
        old = os.environ.get("PATH")
        os.environ["PATH"] = r"C:\other;C:\tools"
        try:
            parts = toolchain.env()["PATH"].split(os.pathsep)
        finally:
            os.environ["PATH"] = old
        self.assertEqual(parts[:2], [r"C:\tools", r"C:\tex\bin"])
        self.assertEqual(parts.count(r"C:\tools"), 1)
        self.assertIn(r"C:\other", parts)

    def test_env_forces_utf8_for_python_children(self):
        self.assertEqual(Toolchain().env()["PYTHONUTF8"], "1")

    def test_only_required_tools_are_reported_missing(self):
        toolchain = Toolchain({"a": tool("A", None), "b": tool("B", None, required=False), "c": tool("C", "x")})
        self.assertEqual([t.name for t in toolchain.missing_required()], ["A"])


class ResolveCommandTests(unittest.TestCase):
    def test_program_is_looked_up_on_the_given_env_not_the_parents_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "faketool.cmd").write_text("@echo off\n", encoding="utf-8")
            resolved = resolve_command(["faketool", "arg"], {"PATH": tmp})
        self.assertTrue(resolved[0].lower().endswith("faketool.cmd"))
        self.assertEqual(resolved[1:], ["arg"])

    def test_unknown_program_is_left_as_given(self):
        self.assertEqual(resolve_command(["no-such-tool-xyz"], {"PATH": ""}), ["no-such-tool-xyz"])


class FirstWorkingTests(unittest.TestCase):
    def test_skips_missing_files_and_empty_candidates(self):
        self.assertEqual(first_working([None, "", Path("does/not/exist.exe")]), (None, None))

    def test_returns_the_first_candidate_that_runs(self):
        path, version = first_working([Path("nope.exe"), sys.executable])
        self.assertEqual(path, Path(sys.executable))
        self.assertTrue(version.startswith("Python"))

    def test_folder_candidates_use_the_exe_name(self):
        path, _ = first_working([Path(sys.executable).parent], Path(sys.executable).name)
        self.assertEqual(path, Path(sys.executable))


class DiscoverTests(unittest.TestCase):
    def test_reports_every_tool_the_export_uses(self):
        self.assertEqual(set(discover().tools), {"python", "pandoc", "pandoc-crossref", "pdflatex", "word"})


class CrossrefMismatchTests(unittest.TestCase):
    def toolchain(self, pandoc, crossref):
        return Toolchain({"pandoc": tool("Pandoc", "p", pandoc), "pandoc-crossref": tool("cr", "c", crossref)})

    def test_matching_versions_are_fine(self):
        self.assertIsNone(crossref_mismatch(self.toolchain("pandoc 3.14", "pandoc-crossref v0.3.26 built with Pandoc v3.14, x")))

    def test_different_versions_are_reported(self):
        message = crossref_mismatch(self.toolchain("pandoc 3.14", "pandoc-crossref v0.3.20 built with Pandoc v3.6, x"))
        self.assertIn("3.6", message)


if __name__ == "__main__":
    unittest.main()
