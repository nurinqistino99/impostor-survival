# Builds the Windows installer:  dist\ImpostorSurvival-Setup-<version>.exe
# Run from the repository root in PowerShell:  .\installer\build_windows.ps1 -Version 1.0.0
param([string]$Version = "1.0.0")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "1/4 Building the page (nuxt generate)"
Push-Location "$Root\frontend"
npm install
npm run generate
Pop-Location

Write-Host "2/4 Installing Python packages and PyInstaller"
python -m pip install --upgrade pip
python -m pip install -r "$Root\backend\requirements.txt" pyinstaller

Write-Host "3/4 Bundling the game with PyInstaller"
Push-Location $Root
python -m PyInstaller installer\impostor.spec --noconfirm --distpath build\dist --workpath build\work
Pop-Location

Write-Host "4/4 Building the installer with Inno Setup"
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) { $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { throw "Inno Setup 6 not found. Install it from https://jrsoftware.org/isdl.php" }
& $iscc "$Root\installer\windows\ImpostorSurvival.iss" "/DAppVersion=$Version"

Write-Host "Done: $Root\dist\ImpostorSurvival-Setup-$Version.exe"
