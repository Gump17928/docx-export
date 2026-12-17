"""`compare`: side-by-side page images of the LaTeX PDF and the DOCX as Word renders it."""
from __future__ import annotations

from pathlib import Path

DPI = 80
GAP = 10


def compare_pages(reference_pdf: Path, word_pdf: Path, out_png: Path, pages: list[int]) -> str:
    import pymupdf

    with pymupdf.open(reference_pdf) as latex, pymupdf.open(word_pdf) as word:
        rows = [[doc[n - 1].get_pixmap(dpi=DPI) if n <= len(doc) else None for doc in (latex, word)] for n in pages]
        tile_w = max(pm.width for row in rows for pm in row if pm)
        tile_h = max(pm.height for row in rows for pm in row if pm)
        sheet = pymupdf.open()
        page = sheet.new_page(width=2 * tile_w + GAP, height=tile_h * len(rows))
        for r, row in enumerate(rows):
            for c, pixmap in enumerate(row):
                if pixmap:
                    x = c * (tile_w + GAP)
                    page.insert_image(pymupdf.Rect(x, r * tile_h, x + pixmap.width, r * tile_h + pixmap.height),
                                      pixmap=pixmap)
        sheet[0].get_pixmap(dpi=72).save(out_png)
        return f"{out_png}  (left = LaTeX PDF {len(latex)}p, right = DOCX via Word {len(word)}p)"
