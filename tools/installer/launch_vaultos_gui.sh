#!/usr/bin/env sh
# VaultOs GUI installer launcher (Linux). Needs python3 + tkinter (sudo apt install python3 python3-tk).
cd "$(dirname "$0")" || exit 1
exec python3 vaultos_gui.py "$@"
