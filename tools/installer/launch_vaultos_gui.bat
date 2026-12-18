@echo off
rem VaultOs GUI installer launcher (Windows). Requires Python 3.8+ (python.org) - no other install needed.
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
  python vaultos_gui.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 vaultos_gui.py
  ) else (
    echo Python 3 wurde nicht gefunden. Bitte von https://www.python.org/downloads/ installieren.
    pause
  )
)
