"""Keeps the packages independent: a lower layer must never import a higher one.

    errors, paths          no dependencies
    config                 errors, paths
    latex                  errors
    toolchain              paths
    word                   (nothing)
    translate              latex, toolchain, errors
    workflow               latex, translate, word, toolchain, errors, paths
    cli                    everything

So each package can be understood and tested on its own, and the only package that wires others together
is `workflow`.
"""
import ast
import unittest
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[1]

ALLOWED = {
    "errors": set(),
    "paths": set(),
    "config": {"errors", "paths"},
    "latex": {"errors"},
    "toolchain": {"paths"},
    "word": set(),
    "translate": {"latex", "toolchain", "errors"},
    "workflow": {"latex", "translate", "word", "toolchain", "errors", "paths"},
    "cli": {"latex", "translate", "word", "toolchain", "workflow", "config", "errors", "paths"},
}


def dependencies(file: Path) -> set[str]:
    """Top-level docxexport modules/packages that this file imports (relative imports only)."""
    relative = file.relative_to(PACKAGE_DIR).with_suffix("")
    parts = relative.parts[:-1]                      # the package the file lives in
    found = set()
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level:
            base = parts[: len(parts) - (node.level - 1)]
            target = base + tuple((node.module or "").split(".")) if node.module else base + (node.names[0].name,)
            found.add(target[0])
    return found


class LayeringTests(unittest.TestCase):
    def test_every_module_only_imports_allowed_packages(self):
        problems = []
        for file in sorted(PACKAGE_DIR.rglob("*.py")):
            if "tests" in file.relative_to(PACKAGE_DIR).parts or file.name == "__init__.py" and file.parent == PACKAGE_DIR:
                continue
            relative = file.relative_to(PACKAGE_DIR)
            owner = relative.parts[0] if len(relative.parts) > 1 else relative.stem
            if owner not in ALLOWED:
                problems.append(f"{relative}: unknown package '{owner}' (add it to ALLOWED)")
                continue
            for dependency in dependencies(file) - {owner}:
                if dependency not in ALLOWED[owner]:
                    problems.append(f"{relative}: '{owner}' must not import '{dependency}'")
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
