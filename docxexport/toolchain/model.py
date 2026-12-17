"""What a tool is, and the set of tools found on this computer."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Tool:
    name: str
    path: Path | None
    version: str | None
    required: bool
    hint: str


@dataclass
class Toolchain:
    tools: dict[str, Tool] = field(default_factory=dict)

    def path(self, key: str) -> Path | None:
        tool = self.tools.get(key)
        return tool.path if tool else None

    def missing_required(self) -> list[Tool]:
        return [tool for tool in self.tools.values() if tool.required and not tool.path]

    def path_dirs(self) -> list[str]:
        """Folders of the discovered tools, without duplicates."""
        dirs: list[str] = []
        for key in ("pandoc", "pandoc-crossref", "pdflatex"):
            path = self.path(key)
            if path and str(path.parent) not in dirs:
                dirs.append(str(path.parent))
        return dirs

    def env(self) -> dict[str, str]:
        """Environment for child processes: the discovered tool folders come first on PATH."""
        env = dict(os.environ)
        dirs = self.path_dirs()
        rest = [d for d in env.get("PATH", "").split(os.pathsep) if d and d not in dirs]
        env["PATH"] = os.pathsep.join(dirs + rest)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        return env


def resolve_command(command, env: dict) -> list[str]:
    """Spell out the program's full path. On Windows, subprocess finds a bare program name on the
    parent's PATH, not on env["PATH"], so a tool this package found would still not be launched."""
    program = shutil.which(str(command[0]), path=env.get("PATH")) or str(command[0])
    return [program, *map(str, command[1:])]
