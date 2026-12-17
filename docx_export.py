"""Entry point: python docx_export.py [doctor | env | convert | selftest | compare]. See README.md."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docxexport.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
