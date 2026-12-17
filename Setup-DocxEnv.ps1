<#
.SYNOPSIS
  Prepares THIS computer for the TeX -> DOCX export: finds a real Python, builds the virtual
  environment from the pinned requirements, and maps Pandoc / pandoc-crossref / MiKTeX into
  the current session's environment.

.DESCRIPTION
  Dot-source to keep the environment in your own PowerShell window:
      . .\tools\docx-export\Setup-DocxEnv.ps1
  convert.cmd runs this automatically (quietly), so running it by hand is optional.

  No admin rights, nothing system-wide. Tool discovery lives in docx_export.py (one place);
  this script only bootstraps Python and applies what it reports.

.PARAMETER DownloadTools
  Download portable pandoc-crossref (and Pandoc, if none is installed) into the bin folder next to this script.
.PARAMETER MakeWheelhouse
  Download all Python packages into the wheels folder next to this script so other computers can install
  with no internet access. Setup uses that folder automatically when it exists.
.PARAMETER PersistUserPath
  Also add the tool folders to the *user* PATH (survives new windows).
.PARAMETER Quiet
  Only print problems.
#>
[CmdletBinding()]
param(
    [switch]$DownloadTools,
    [switch]$MakeWheelhouse,
    [switch]$PersistUserPath,
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'
$toolsDir = if ($PSScriptRoot) { $PSScriptRoot } else { $env:DOCX_TOOL_DIR }   # DOCX_TOOL_DIR: set by convert.cmd, which runs this script from memory
$toolsDir = $toolsDir.TrimEnd('\')           # everything lives under the tool folder, so it can be copied anywhere
$venvDir  = Join-Path $toolsDir '.venv'
$venvPy   = Join-Path $venvDir 'Scripts\python.exe'
$binDir   = Join-Path $toolsDir 'bin'
$wheels   = Join-Path $toolsDir 'wheels'

# Pinned downloads (crossref must be built with the same Pandoc major.minor).
$PandocVersion    = '3.14'
$CrossrefTag      = 'v0.3.26b'
$PandocZipUrl     = "https://github.com/jgm/pandoc/releases/download/$PandocVersion/pandoc-$PandocVersion-windows-x86_64.zip"
$CrossrefUrl      = "https://github.com/lierdakil/pandoc-crossref/releases/download/$CrossrefTag/pandoc-crossref-Windows-X64.7z"

function Say([string]$m) { if (-not $Quiet) { Write-Host $m } }

function Test-Python([string]$Path) {
    # Runs it: the Microsoft Store "python.exe" stub exists on PATH but only prints an install hint.
    if (-not $Path -or -not (Test-Path -LiteralPath $Path) -or $Path -match '\\WindowsApps\\') { return $false }
    try {
        $v = & $Path -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        return ($LASTEXITCODE -eq 0 -and $v -match '^3\.(\d+)$' -and [int]$Matches[1] -ge 9)
    } catch { return $false }
}

function Find-Python {
    $c = @()
    $c += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
    $c += Get-ChildItem "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
    foreach ($hive in 'HKCU:\Software\Python\PythonCore', 'HKLM:\Software\Python\PythonCore') {
        Get-ChildItem $hive -ErrorAction SilentlyContinue | ForEach-Object {
            $e = (Get-ItemProperty (Join-Path $_.PSPath 'InstallPath') -ErrorAction SilentlyContinue).ExecutablePath
            if ($e) { $c += $e }
        }
    }
    $c += Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object Source
    foreach ($p in $c | Select-Object -Unique) { if (Test-Python $p) { return $p } }
    return $null
}

function Expand-Archive7z([string]$Archive, [string]$Dest) {
    New-Item -ItemType Directory -Force $Dest | Out-Null
    tar -xf $Archive -C $Dest            # bsdtar ships with Windows 10+ and reads .7z
    if ($LASTEXITCODE -ne 0) { throw "Could not extract $Archive (needs Windows 10+ tar, or extract it manually into $Dest)." }
}

# --- 1. Python + venv ------------------------------------------------------
if (-not (Test-Python $venvPy)) {
    $py = Find-Python
    if (-not $py) { throw 'No usable Python 3.9+ found (the Microsoft Store stub does not count). Install Python from python.org (per-user is fine).' }
    if (Test-Path $venvDir) { Remove-Item $venvDir -Recurse -Force }
    Say "Creating virtual environment with $py"
    & $py -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed.' }
}

$req   = Join-Path $toolsDir 'requirements.txt'
$stamp = Join-Path $venvDir '.requirements.sha256'
$hash  = (Get-FileHash $req -Algorithm SHA256).Hash
if ($MakeWheelhouse) {
    New-Item -ItemType Directory -Force $wheels | Out-Null
    & $venvPy -m pip download --disable-pip-version-check -q -r $req -d $wheels
    if ($LASTEXITCODE -ne 0) { throw 'pip download failed.' }
    Say "Wheelhouse ready: $wheels"
}
if (-not (Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $hash) {
    Say 'Installing pinned Python packages...'
    $pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '-q', '-r', $req)
    if (Test-Path (Join-Path $wheels '*.whl')) { $pipArgs += @('--no-index', '--find-links', $wheels) }
    & $venvPy @pipArgs
    if ($LASTEXITCODE -ne 0) { throw 'pip install failed (network/proxy? see -MakeWheelhouse for offline installs).' }
    Set-Content $stamp $hash
}

# --- 2. Optional portable downloads into bin ---------------------------------
if ($DownloadTools) {
    $tmp = Join-Path $env:TEMP "docx-tools-$PID"
    New-Item -ItemType Directory -Force $tmp | Out-Null
    if (-not (Get-ChildItem $binDir -Filter pandoc-crossref.exe -Recurse -ErrorAction SilentlyContinue)) {
        Say "Downloading pandoc-crossref $CrossrefTag ..."
        curl.exe -sSL --fail -o "$tmp\cr.7z" $CrossrefUrl
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $CrossrefUrl" }
        Expand-Archive7z "$tmp\cr.7z" (Join-Path $binDir 'pandoc-crossref')
    }
    $haveStatus = & $venvPy (Join-Path $toolsDir 'docx_export.py') env | ConvertFrom-Json
    if ($haveStatus.missing -contains 'Pandoc') {
        Say "Downloading portable Pandoc $PandocVersion ..."
        curl.exe -sSL --fail -o "$tmp\pandoc.zip" $PandocZipUrl
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $PandocZipUrl" }
        Expand-Archive "$tmp\pandoc.zip" (Join-Path $binDir 'pandoc') -Force
    }
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

# --- 3. Map the environment for this session --------------------------------
$info = & $venvPy (Join-Path $toolsDir 'docx_export.py') env | ConvertFrom-Json
foreach ($d in $info.path_dirs) {
    if (($env:PATH -split ';') -notcontains $d) { $env:PATH = "$d;$env:PATH" }
}
foreach ($p in $info.vars.PSObject.Properties) { if ($p.Value) { Set-Item "env:$($p.Name)" $p.Value } }
$env:DOCX_VENV_PYTHON = $venvPy

if ($PersistUserPath) {
    $cur = ([Environment]::GetEnvironmentVariable('PATH', 'User') -split ';') | Where-Object { $_ }
    foreach ($d in $info.path_dirs) { if ($cur -notcontains $d) { $cur += $d } }
    [Environment]::SetEnvironmentVariable('PATH', ($cur -join ';'), 'User')
}

if (-not $Quiet) { & $venvPy (Join-Path $toolsDir 'docx_export.py') doctor }
elseif ($info.missing.Count) { Write-Host "Missing: $($info.missing -join ', '). Run Setup-DocxEnv.ps1 for details." -ForegroundColor Red }
