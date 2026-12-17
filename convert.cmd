@echo off
rem TeX -> DOCX launcher. Needs no PowerShell execution-policy change.
rem   convert.cmd [FILE.tex ...] [--no-word]   convert (default: the reports listed in docx-export.ini)
rem   convert.cmd doctor                       show what was found / what is missing
rem   convert.cmd selftest [--quick]           verify this computer end to end with the bundled examples
rem   convert.cmd test [latex|translate|word|toolchain|workflow]   unit tests (fast; no Word/MiKTeX/Pandoc needed)
rem   convert.cmd setup [-DownloadTools] [-MakeWheelhouse]
setlocal
set "HERE=%~dp0"
if /i "%~1"=="setup" goto :setup

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%HERE%Setup-DocxEnv.ps1" -Quiet
if errorlevel 1 exit /b 1
set "CMD=convert"
for %%C in (convert doctor selftest env compare test) do if /i "%~1"=="%%C" set "CMD=%%C"
if /i "%~1"=="%CMD%" shift
"%HERE%.venv\Scripts\python.exe" "%HERE%docx_export.py" %CMD% %1 %2 %3 %4 %5 %6 %7 %8 %9
exit /b %ERRORLEVEL%

:setup
shift
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%HERE%Setup-DocxEnv.ps1" %1 %2 %3 %4
exit /b %ERRORLEVEL%
