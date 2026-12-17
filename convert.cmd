@echo off
rem TeX -> DOCX launcher. Runs docx_export.py with the .venv Python. No PowerShell is used. Setup: README section 1.
rem   convert.cmd [FILE.tex ...] [--no-word]   convert (default: the reports listed in docx-export.ini)
rem   convert.cmd doctor                       show what was found / what is missing
rem   convert.cmd selftest [--quick]           verify this computer end to end with the bundled examples
rem   convert.cmd test [latex|translate|word|toolchain|workflow]   unit tests (fast; no Word/MiKTeX/Pandoc needed)
setlocal
set "HERE=%~dp0"
set "PY=%HERE%.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo The Python environment is not set up yet. Follow README.md section 1 ^(3 commands^).
    exit /b 1
)
set "CMD=convert"
for %%C in (convert doctor selftest env compare test) do if /i "%~1"=="%%C" set "CMD=%%C"
if /i "%~1"=="%CMD%" shift
"%PY%" "%HERE%docx_export.py" %CMD% %1 %2 %3 %4 %5 %6 %7 %8 %9
exit /b %ERRORLEVEL%
