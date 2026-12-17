"""Errors that are reported to the user as a plain message (no traceback)."""


class ExportError(RuntimeError):
    """A step of the export failed; the message says what to do about it."""


class TexError(ExportError):
    """The LaTeX source could not be understood or converted."""
