"""Optional Microsoft Word step: refresh the table of contents / fields and export a PDF for comparison."""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

WD_EXPORT_PDF = 17
WD_STATISTIC_PAGES = 2


def _word_pids() -> set[int]:
    result = subprocess.run(["tasklist", "/FI", "IMAGENAME eq WINWORD.EXE", "/FO", "CSV", "/NH"],
                            capture_output=True, text=True)
    return {int(m.group(1)) for m in re.finditer(r'"WINWORD\.EXE","(\d+)"', result.stdout)}


def _attempt(log, step: str, action):
    """Word occasionally drops the COM link part-way; later steps may still work, so only warn."""
    try:
        return action()
    except Exception as error:
        log(f"WARNING: Word step '{step}' failed: {error}")


def refresh_with_word(docx: Path, pdf: Path | None, log) -> int | None:
    """Update fields and optionally export a PDF. Returns the page count, or None if Word is unusable."""
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        log("Word step skipped: pywin32 is not installed in the venv.")
        return None

    pythoncom.CoInitialize()
    already_running = _word_pids()
    app = None
    pages = None
    try:
        # A private hidden instance: Word windows you have open are never touched.
        app = win32com.client.DispatchEx("Word.Application")
        app.Visible = False
        app.DisplayAlerts = 0
        doc = app.Documents.Open(str(docx), False, False)

        def update_fields():
            doc.Fields.Update()
            for toc in list(doc.TablesOfContents):
                toc.Update()
            doc.Fields.Update()

        _attempt(log, "update fields", update_fields)
        _attempt(log, "save", doc.Save)
        pages = _attempt(log, "page count", lambda: doc.ComputeStatistics(WD_STATISTIC_PAGES))
        if pdf:
            pdf.unlink(missing_ok=True)
            _attempt(log, "export pdf", lambda: doc.ExportAsFixedFormat(str(pdf), WD_EXPORT_PDF))
        try:
            doc.Close(False)
        except Exception:
            pass
    except Exception as error:
        log(f"WARNING: Word automation failed: {error}")
    finally:
        try:
            if app is not None:
                app.Quit()
        except Exception:
            pass
        time.sleep(1.5)
        for pid in _word_pids() - already_running:  # a dropped link can leave our hidden Word holding the file
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
        pythoncom.CoUninitialize()
    return pages
