[CmdletBinding()]
param(
    [switch]$RunDashboard,
    [switch]$RebuildDatabase
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

Set-Location $ProjectRoot

if (-not (Test-Path $VenvPython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv .venv
    }
    else {
        python -m venv .venv
    }
}

if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment creation failed: $VenvPython was not created."
}

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r "$ProjectRoot\requirements.txt"
& $VenvPython -m pip install -r "$ProjectRoot\frontend\requirements.txt"

$DatabasePath = Join-Path $ProjectRoot "baseball_attendance.db"
if ($RebuildDatabase -or -not (Test-Path $DatabasePath)) {
    if ($RebuildDatabase) {
        & $VenvPython "$ProjectRoot\db_setup.py" --force
    }
    else {
        & $VenvPython "$ProjectRoot\db_setup.py"
    }
}

if ($RunDashboard) {
    Set-Location (Join-Path $ProjectRoot "frontend\src")
    & $VenvPython app.py
}
