@echo off
rem TeX -> DOCX launcher. Needs no PowerShell execution-policy change.
rem   convert.cmd [FILE.tex ...] [--no-word]   convert (default: the reports listed in docx-export.ini)
rem   convert.cmd doctor                       show what was found / what is missing
rem   convert.cmd selftest [--quick]           verify this computer end to end with the bundled examples
rem   convert.cmd test [latex|translate|word|toolchain|workflow]   unit tests (fast; no Word/MiKTeX/Pandoc needed)
rem   convert.cmd setup [-DownloadTools] [-MakeWheelhouse]
setlocal
rem Setup-DocxEnv.ps1 is run from memory (not as a file) so a "scripts must be signed" policy cannot block it.
set "HERE=%~dp0"
set "DOCX_TOOL_DIR=%HERE%"
if /i "%~1"=="setup" goto :setup

set "DOCX_SETUP_ARGS=-Quiet"
call :runsetup
if errorlevel 1 exit /b 1
set "CMD=convert"
for %%C in (convert doctor selftest env compare test) do if /i "%~1"=="%%C" set "CMD=%%C"
if /i "%~1"=="%CMD%" shift
"%HERE%.venv\Scripts\python.exe" "%HERE%docx_export.py" %CMD% %1 %2 %3 %4 %5 %6 %7 %8 %9
exit /b %ERRORLEVEL%

:setup
shift
set "DOCX_SETUP_ARGS=%1 %2 %3 %4"
call :runsetup
exit /b %ERRORLEVEL%

:runsetup
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$h=@{}; foreach($a in $env:DOCX_SETUP_ARGS -split ' '){ if($a){ $h[$a.TrimStart('-')]=$true } }; $s=Get-Content -Raw -LiteralPath (Join-Path $env:DOCX_TOOL_DIR 'Setup-DocxEnv.ps1'); & ([scriptblock]::Create($s)) @h"
exit /b %ERRORLEVEL%
