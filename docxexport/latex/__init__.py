"""Reading LaTeX source text: braces, macro calls, \\input flattening, document identity, labels.

Public API:
    parse_group, read_group, replace_macro, strip_comments, skip_ws, marker    (parsing.py)
    read_flattened, document_body, extract_meta, read_labels, DocMeta          (document.py)

Depends on: errors only. Pure text in, text out: no tools, no Word.
"""
from .document import DocMeta, document_body, extract_meta, read_flattened, read_labels
from .parsing import marker, parse_group, read_group, replace_macro, skip_ws, strip_comments

__all__ = ["DocMeta", "document_body", "extract_meta", "read_flattened", "read_labels",
           "marker", "parse_group", "read_group", "replace_macro", "skip_ws", "strip_comments"]
