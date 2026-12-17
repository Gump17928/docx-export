"""Finding the tools the export needs (Python, Pandoc, pandoc-crossref, MiKTeX, Word) and proving they run.

Public API:
    discover()                  -> Toolchain   (looks in override variables, bin, PATH, install folders)
    Toolchain.env()             environment for child processes, tool folders first on PATH
    resolve_command(cmd, env)   full path of the program so Windows can launch it
    print_report(tc, tool_dir)  the `doctor` command

Depends on: paths only. Nothing else in docxexport is needed to use or test this package.
"""
from .finders import discover
from .model import Tool, Toolchain, resolve_command
from .report import print_report

__all__ = ["discover", "Tool", "Toolchain", "resolve_command", "print_report"]
