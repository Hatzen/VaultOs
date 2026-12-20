<#
.SYNOPSIS
    Build a standalone single-file VaultOs GUI executable (.exe) using PyInstaller.
    Requires: pip install pyinstaller
#>
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $ScriptDir
try {
    python -m PyInstaller `
        --onefile `
        --windowed `
        --name "VaultOs-Installer" `
        --add-data "..\pipeline\extract_ota_images.py;pipeline" `
        --add-data "vaultos_installer.py;." `
        vaultos_gui.py
    Write-Host "Built -> $ScriptDir\dist\VaultOs-Installer.exe" -ForegroundColor Green
} finally {
    Pop-Location
}
