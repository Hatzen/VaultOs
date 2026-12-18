"""Thread-safe, per-step log store so each wizard step can show only its own log."""

from __future__ import annotations

import datetime
import threading
from dataclasses import dataclass
from typing import Callable

STEP_LABELS = {
    "download": "Download VaultOs",
    "step1_prep": "Schritt 1: Vorbereitung & Treiber",
    "step2_unlock": "Schritt 2: Bootloader entsperren",
    "step3_install": "Schritt 3: VaultOs installieren & testen",
    "step4_lock": "Schritt 4: Bootloader schliessen",
    "step5_done": "Schritt 5: Fertig",
    "shiftos_restore": "Werksreset & ShiftOS-L",
    "sd_prep": "SD-Karte vorbereiten",
}


@dataclass
class LogEntry:
    timestamp: str
    level: str
    step_id: str
    message: str

    def format(self) -> str:
        return f"{self.timestamp} [{self.level:<5}] {self.message}"


class StepLogStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: list[LogEntry] = []
        self._subscribers: list[Callable[[LogEntry], None]] = []

    def subscribe(self, callback: Callable[[LogEntry], None]) -> None:
        with self._lock:
            self._subscribers.append(callback)

    def append(self, step_id: str, message: str, level: str = "INFO") -> None:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entries = [
            LogEntry(ts, level.upper(), step_id, line)
            for line in (str(message).splitlines() or [""])
        ]
        with self._lock:
            self._entries.extend(entries)
            subs = list(self._subscribers)
        for entry in entries:
            for cb in subs:
                try:
                    cb(entry)
                except Exception:
                    pass

    def get_logs(self, step_id: str) -> list[LogEntry]:
        with self._lock:
            return [e for e in self._entries if e.step_id == step_id]

    def get_all_logs(self) -> list[LogEntry]:
        with self._lock:
            return list(self._entries)

    def export_text(self, step_id: str | None = None) -> str:
        entries = self.get_all_logs() if step_id is None else self.get_logs(step_id)
        header = "VaultOs Installer log"
        if step_id:
            header += f" - {STEP_LABELS.get(step_id, step_id)}"
        lines = [header, "=" * len(header)]
        for e in entries:
            prefix = f"[{e.step_id}] " if step_id is None else ""
            lines.append(prefix + e.format())
        return "\n".join(lines) + "\n"

    def logger_for(self, step_id: str) -> Callable[[str, str], None]:
        def _log(message: str, level: str = "INFO") -> None:
            self.append(step_id, message, level)

        return _log
