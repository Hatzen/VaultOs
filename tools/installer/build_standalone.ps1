<#
.SYNOPSIS
    Build a standalone single-file VAU7OS GUI executable (.exe) using PyInstaller.
    Requires: pip install pyinstaller
#>
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $ScriptDir
try {
    python -m PyInstaller `
        --onefile `
        --windowed `
        --name "VAU7OS-Installer" `
        --add-data "..\pipeline\extract_ota_images.py;pipeline" `
        --add-data "vaultos_installer.py;." `
        vaultos_gui.py
    Write-Host "Built -> $ScriptDir\dist\VAU7OS-Installer.exe" -ForegroundColor Green
} finally {
    Pop-Location
}
