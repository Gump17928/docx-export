# TeX -> DOCX export

Converts LaTeX reports to Word so the `.docx` can become the working copy. Close to the MiKTeX PDF, not
identical. The original `.tex` / `.sty` files are never modified.

**What this is:** a custom pipeline (about 2,400 lines including tests, in five small packages) around **Pandoc**.
It is *not* the `tex2docx` library: that library is installed and can be run with `--engine tex2docx` for
comparison, but the default path is Pandoc plus the code in this folder. You maintain it like any small script
project.

Tools used: **MiKTeX** (builds the PDF, labels, TikZ figures), **Pandoc + pandoc-crossref** (conversion),
a **Python venv** (preprocessing, Word styling, checks), and **Microsoft Word** (optional: refreshes the TOC and
exports a comparison PDF). No admin rights, nothing installed system-wide.

**This folder is self-contained.** Copy it anywhere (or clone it as its own repo). The virtual environment, the
downloaded tools and the output all live inside it, and `examples\` carries a full copy of the report template so
the self-test works without any other repo.

---

## 0. Publishing this tool as its own git repo

Use the `tools\docx-export` folder (not the whole `tools` folder). This is the layout that was tested.

1. Make a new empty folder, e.g. `docx-export`.
2. Copy the *contents* of `tools\docx-export` into it, so `convert.cmd` sits at the top level of the new repo.
   Leave out `.venv\`, `bin\`, `build\`, `wheels\` and `docx-export.ini`: they are local state and git-ignored
   (a copied `.venv` would not work in a new location anyway).
3. `git init`, `git add .`, commit, push. About 75 files go in.
4. On any computer, after cloning or copying it: install MiKTeX, Python, Pandoc and pandoc-crossref, set up the
   `.venv`, then run `convert.cmd selftest` (section 1, manual setup).

Copying the whole `tools` folder also works (the `.gitignore` is inside `docx-export\`); every command is then
`tools\docx-export\convert.cmd` and the repo has an extra folder level.

**On a new computer you still need**
* **MiKTeX and Python 3.9 or newer**, installed. Python 3.9 itself is untested (3.12 is what this was built and
  tested on); older than 3.9 will fail.
* **Internet access once** for the Python packages (or an offline wheel folder, section 1). MiKTeX also downloads
  missing LaTeX packages the first time.
* **Pandoc and pandoc-crossref**: installed anywhere, or unzipped into `bin\` (section 1).
* **Your reports**: copy `docx-export.example.ini` to `docx-export.ini` and list them (section 2), or pass a `.tex`
  path on the command line. The `docx-export.ini` in the original project points at `../../documents/...`, which
  does not exist elsewhere.
* **A matching template**: if the new project's `.sty` files define macros the tool does not translate, conversion
  stops with an error naming them (see "Adding a macro" in section 6).

---

## 1. Setup (manual, no PowerShell scripts, no admin rights)

Run these in a Command Prompt in this folder. Nothing here needs PowerShell or an execution-policy change.

**1. Install the programs** (per-user installs are fine): **MiKTeX** and **Python 3.9+** (the Microsoft Store
`python.exe` stub does not count). **Pandoc** (any 3.x) and **pandoc-crossref** are either installed anywhere or
unzipped as in step 3. Word is optional.

**2. Create the Python environment** (internet once):
```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
If `python` is not on PATH, use the full path to `python.exe`. Behind a proxy or offline: on a connected machine run
`.venv\Scripts\python.exe -m pip download -r requirements.txt -d wheels`, copy `wheels\` over, then install with
`.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt`.

**3. Pandoc and pandoc-crossref.** The tool looks for each one itself, in this order: the environment variable
below, `bin\` in this folder (searched recursively), PATH, then the standard install folders. If yours are
already installed in one of those places there is nothing to do. Otherwise either:
* unzip them under `bin\` (any sub-folder): pandoc `https://github.com/jgm/pandoc/releases/download/3.14/pandoc-3.14-windows-x86_64.zip`,
  pandoc-crossref `https://github.com/lierdakil/pandoc-crossref/releases/download/v0.3.26b/pandoc-crossref-Windows-X64.7z`
  (the `.7z` opens with `tar -xf file.7z -C bin\pandoc-crossref` on Windows 10+, or with 7-Zip), or
* point to the exact file, once, with a per-user variable (no admin; open a new Command Prompt afterwards):
  ```
  setx DOCX_PANDOC "C:\where\you\put\pandoc.exe"
  setx DOCX_PANDOC_CROSSREF "C:\where\you\put\pandoc-crossref.exe"
  setx DOCX_MIKTEX_BIN "C:\where\miktex\bin\x64"
  ```
  (`DOCX_MIKTEX_BIN` is the folder that holds `pdflatex.exe`.) Use `set` instead of `setx` for the current window only.

A different Pandoc major.minor needs a matching pandoc-crossref (`doctor` warns).

**4. Check:** `convert.cmd doctor` lists what was found and where. `convert.cmd selftest` converts the bundled
sample and the bundled full example report and checks both (a few minutes with Word; `--quick` is the small
sample only).

**5.** Tell it which reports to convert (section 2), then run `convert.cmd`.

Each tool found is run once to prove it works, and the result is passed to every child process, so a wrong PATH
does not fail silently.

**Package versions:** only the top-level Python packages are pinned (`requirements.txt`); their dependencies
float. The unit tests also pass on the newest unpinned releases (checked when this was written), so a different
version is unlikely to break it. A different Pandoc major.minor needs a matching pandoc-crossref (`doctor` warns).

---

## 2. Choosing which reports to convert

Copy `docx-export.example.ini` to `docx-export.ini` and fill it in. Your `docx-export.ini` stays local (it is
git-ignored); the example is what is committed.

```ini
[export]
reports =
    ../my-project/documents/01-report/report.tex
    ../my-project/documents/02-other/other.tex
output_dir = ../my-project/build/docx
```

Paths are relative to the ini file. Or skip the file and pass a report on the command line:
`convert.cmd C:\path\to\report.tex`. A report's own `\input` files and `\usepackage{...}` styles are found relative to
that report, exactly as LaTeX does. Use `--config OTHER.ini` for a different settings file.

To use the tool inside another repo, put this folder (or clone it) at e.g. `<repo>\tools\docx-export`, write the
ini with `../../documents/...` paths, and keep `docx-export.ini` with that repo (`git add -f` in the repo that
needs it, since this tool's `.gitignore` ignores it).

The bundled `examples\` folder is a snapshot of one project's template (`examples\shared\*.sty`) and its most
complex report. When you change the template in your project, copy the `.sty` files to `examples\shared\` (a unit
test notices if they drift, when the tool sits inside that project).

## 3. Everyday use

```
convert.cmd                          the reports listed in docx-export.ini  -> <output_dir>\*.docx
convert.cmd path\to\x.tex            one report
convert.cmd --no-word                skip the Word refresh / comparison PDF
convert.cmd doctor                   what was found / what is missing on this computer
convert.cmd selftest [--quick]       end-to-end check of this computer with the bundled examples
convert.cmd test [package]           unit tests (fast; no Word/MiKTeX/Pandoc needed)
convert.cmd compare REF.pdf WORD.pdf out.png 4 5   side-by-side page images
```

Outputs in the output folder: `<name>.docx`, `<name>.reference.pdf` (the LaTeX PDF), `<name>.word.pdf` (the DOCX as
Word renders it), `<name>.convert.log` (every command and its output). The intermediate converted LaTeX is in
`_work\<name>\docx-input.tex` (useful for debugging). Reports are built (`pdflatex`) in their own folder, like a
normal LaTeX build, so the `.aux`/`.pdf` files appear next to the `.tex`.

---

## 4. What it handles

### Template macros (from `shared\intake-style.sty` and `shared\report-components.sty`)

| Source | Result in Word |
|---|---|
| `\CoverPage` | Cover (company, title, ID/version, "Purpose of This Document" + text), page break, **table of contents** (Word field), page break |
| `\ReportSection`, `\ReportSubsection` (with optional label) | Heading 1 / Heading 2, auto-numbered (1, 1.1) |
| `\IntakeSection` | Unnumbered Heading 1 |
| `\ReportControlBlock`, `\RevisionHistory` | "Document Control" heading, the status table and the revision-history table |
| `\TableTitle`, `\FigureTitle` | Real Word captions ("Table 3. ..." with a `SEQ` field) that renumber if you add/remove tables in Word. Tables get the caption above; figures below |
| `\ref{sec:..}`, `\ref{tbl:..}`, `\ref{fig:..}` | The number, resolved by pandoc-crossref (checked against the PDF) |
| other `\ref{..}` | Static number taken from the LaTeX `.aux` |
| `\TodoAnchor`, `\TodoLink` | Bookmark and internal link (the "(p. 8)" page number is dropped) |
| `\begin{ReportNote}{Title}` | "Callout Note" style (bold title, rules above and below) |
| `\Guidance{..}`, `\PH{..}` | Italic text; `\PH` keeps its brackets |
| `\newpage`, `\clearpage`, `\phantomsection`, `\ContinuationNote`, `\pageref` | Removed |

### Document content

| Source | Result in Word |
|---|---|
| `\input{sections/...}` | Flattened into one document, recursively |
| `xltabular`, `tabularx` | Native Word tables. `Y{w}` weights become column widths; `l`/`r`/`c` columns get left/right/center cell styles; header row marked as a header row; header shading, 9 pt text, thin borders, rows kept from splitting across pages, header kept with first row |
| `tikzpicture` | Rendered by MiKTeX to a PNG and inserted as a picture (not editable) |
| `itemize`, `enumerate`, `\textbf`, `\emph`, `\texttt`, `center`, `\[ .. \]` | Native Word lists, formatting, centering, equations |
| Inline math such as `$\times$`, `$\square$`, `$\to$`, `$\approx$`, `$\geq$`, `$^\dagger$` | Plain Unicode characters. Real math (fractions, etc.) becomes a Word equation |
| `\SetDocIdentity`, `\SetCompanyName`, `\SetMarkingText`, `\SetDocPurpose` | Read into the cover page, header and footer |

### Page and style (generated `reference.docx`, see `reference_docx.py`)

US Letter, 1" margins; Times New Roman 11 pt; headings in the report's thin-rule style; header with the marking
text; footer with document ID, marking and "Page X of Y"; opens in current Word mode (not Compatibility Mode).

### Checks printed after every run

Headings, tables and figures versus the source; number of Word caption fields versus `\TableTitle`/`\FigureTitle`;
no unresolved `??`; no leftover template markup; TOC present; and (with Word) every "Section/Table/Figure N"
mention compared with the LaTeX PDF. A hard failure returns a non-zero exit code.

### Fails loudly on

A macro or environment defined in a `shared\*.sty` file that a document uses but this tool does not translate:
conversion stops with an error naming it (see "Adding a macro").

---

## 5. What it does not do (known differences)

* **Not pixel-identical.** Page breaks fall differently (AoA: 26 pages both; Business Justification: 17 LaTeX vs 16 Word).
  Fonts are Times New Roman rather than the PDF's Nimbus Roman.
* **TikZ figure is a picture**, not editable shapes. Edit the LaTeX and re-export, or redraw in Word.
* **Figure captions are below** the figure (Word convention); the PDF has them above.
* **Cross-references are static numbers**, not Word cross-reference fields. Caption numbers do update in Word.
* **Company logo** (`\SetCompanyLogo`) is ignored; the cover uses the company name text.
* **TOC** is built by Word. Without Word it fills in when the file is first opened (you may be asked to update fields).
* **Only built from the two current reports' feature set.** Not handled or not tested: footnotes, bibliography/`\cite`,
  landscape pages, `multirow`/`multicolumn`, cell colors, floats other than the figure above, XeLaTeX-only fonts.
  `\includegraphics` and `\href` should pass through Pandoc but are untested here.
* **Only the Pandoc engine is styled.** `--engine tex2docx` runs the same Pandoc + pandoc-crossref via the
  library, without the cover/TOC/table styling, so its checklist reports differences (e.g. no TOC) by design.

---

## 6. How it works and where to change things

The code is split into small packages. Each has a docstring in its `__init__.py` (what it does, what it exposes,
what it depends on) and its own `tests\` folder. Lower layers never import higher ones; a test enforces it.

```
convert.cmd            launcher; runs docx_export.py with the .venv Python (no PowerShell)
docx_export.py         7-line entry point; calls docxexport.cli
requirements.txt       pinned Python packages
docx-export.example.ini  template for your settings (copy to docx-export.ini)
examples/              full template styles + a full report: what `selftest` converts

docxexport/
  cli.py  config.py  paths.py  errors.py   command line; reads docx-export.ini; folder layout; error types

  latex/        READ the source     (depends on: errors)
    parsing.py    braces, macro calls, comments           document.py   flatten \input, identity, .aux labels

  translate/    LaTeX -> plain LaTeX   (depends on: latex, toolchain)
    runner.py     the whole step in ~10 lines: calls the modules below in order
    macros.py     template macros -> plain LaTeX           <- add new template macros here
    tables.py     xltabular/tabularx -> longtable          captions.py   \TableTitle/\FigureTitle -> real captions
    figures.py    TikZ -> PNG via MiKTeX                   references.py \ref / \pageref
    symbols.py    $\times$ etc. -> Unicode                 guard.py      stop on untranslated template macros

  word/         the DOCX itself     (depends on: nothing in docxexport)
    reference_docx.py  page, fonts, STYLES table, header/footer   <- change the look here
    postprocess.py     table look, caption punctuation, spacing   ooxml.py   Word XML helpers
    filter.lua         Pandoc filter: marker blocks -> Word styles, TOC field, bookmarks
    crossref.yaml      pandoc-crossref caption settings           automation.py   optional: Word refreshes the TOC

  toolchain/    FIND the tools      (depends on: paths)
    finders.py    one finder per tool                      model.py   Toolchain, env(), resolve_command
    report.py     the `doctor` report

  workflow/     RUN it              (depends on: all of the above; nothing depends on it)
    pipeline.py   per-report steps (PDF build, Pandoc/tex2docx, styling, Word, checks)
    validate.py   the checks printed after each run        selftest.py   sample report for `selftest`
    compare.py    side-by-side page images
```

Pipeline per report (`workflow.pipeline.convert_one`): (1) MiKTeX builds the PDF (repeated until stable) for labels
and the reference PDF -> (2) `translate.prepare()` writes `docx-input.tex` -> (3) Pandoc with
`docx+native_numbering`, pandoc-crossref and `filter.lua` writes the DOCX -> (4) `word.postprocess()` styles tables
and fixes captions -> (5) Word updates fields and exports the comparison PDF -> (6) `validate` prints the checks.

| I want to change... | Edit |
|---|---|
| Fonts, sizes, spacing, heading/cover/caption look | the `STYLES` table in `word/reference_docx.py` |
| Page size/margins, header and footer | `word/reference_docx.py` (`_set_page`, `_build_header`, `_build_footer`) |
| Table look (borders, shading, text size) | `word/postprocess.py` |
| How a template macro converts, or add a new one | `MACRO_RULES` in `translate/macros.py` |
| Column widths / alignment from LaTeX column specs | `translate/tables.py` |
| Which Word style a marker block gets | `word/filter.lua` (and the style in `STYLES`) |
| Which tools/folders are searched | the `_find_*` functions in `toolchain/finders.py` |
| Pinned versions | `requirements.txt`; the Pandoc / pandoc-crossref versions in the download links in section 1 |

### Tests

```
convert.cmd test                  all packages (about 110 tests, under a second)
convert.cmd test translate        one package: latex | translate | word | toolchain | workflow
```

The tests need no MiKTeX, Pandoc or Word, so they run anywhere the venv exists. Change a package, run its tests,
then `convert.cmd selftest` for the end-to-end check. Each package's tests live in its own `tests\` folder.

### Adding a macro

If you add or change a macro or environment in your template's `.sty` files and a document uses it, conversion stops
with an error naming it. Add a row to `MACRO_RULES` in `translate/macros.py` (or list an environment in
`KEPT_ENVIRONMENTS` in `translate/guard.py` if a Word style handles it), copy the updated `.sty` into
`examples/shared/`, and add a use of the macro to `SAMPLE_REPORT` in `workflow/selftest.py`. A test fails if the
sample does not use every translated macro. Then run `convert.cmd test` and `convert.cmd selftest`.

### Versions tested

Windows, Python 3.12, MiKTeX 24.4, Pandoc 3.14, pandoc-crossref 0.3.26 (built for Pandoc 3.14; `doctor` warns if
they differ), Word 2016+/365.
