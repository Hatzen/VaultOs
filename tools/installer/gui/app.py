"""VaultOs standalone installer GUI (tkinter, stdlib only; Windows + Linux)."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
import traceback
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import device_ops as ops
from . import sd_preparer, shiftos_restore, wiki_content
from .log_store import STEP_LABELS, StepLogStore
from .widgets import (ACCENT, BG, CARD, DANGER, FONT, FONT_BOLD, FONT_MONO, MUTED, OK, TEXT, WARN, LogViewer,
                      ScrollFrame, apply_theme, card, colored_label, paragraph)

WIZARD_STEPS = [
    ("step1_prep", "1  Vorbereitung"),
    ("step2_unlock", "2  Entsperren"),
    ("step3_install", "3  Installieren"),
    ("step4_lock", "4  Sperren"),
    ("step5_done", "5  Fertig"),
]
SECTIONS = [
    ("download", "1  VaultOs herunterladen"),
    ("install", "2  VaultOs installieren"),
    ("shiftos", "3  Werksreset & ShiftOS-L"),
    ("sd", "4  SD-Karte vorbereiten"),
    ("wiki", "Wiki & Glossar"),
]
OTA_NAME = "vaultos_otter-ota.zip"


class VaultOsInstallerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("VaultOs Installer - SHIFTphone 8")
        self.geometry("1220x820")
        self.minsize(1000, 680)
        apply_theme(self)

        self.logs = StepLogStore()
        self.ui_queue: queue.Queue = queue.Queue()
        self.logs.subscribe(lambda e: self.ui_queue.put(("log", e)))

        self.busy = False
        self.allow_other_device = False
        self.device = ops.DeviceInfo()
        self.prep_slot = ""
        self.sideloads = 0
        self.step_status: dict[str, str] = {sid: "pending" for sid, _ in WIZARD_STEPS}
        self.action_buttons: list[ttk.Button] = []
        self.sections: dict[str, tk.Misc] = {}
        self.side_buttons: dict[str, ttk.Button] = {}
        self.wiz_frames: dict[str, tk.Misc] = {}
        self.pills: dict[str, tk.Label] = {}
        self.shiftos_builds: list[shiftos_restore.ShiftOsBuild] = []
        self.sd_apks: list[dict] = []
        self.sd_files: list[dict] = []

        default_dir = Path.home() / ".vaultos" / "downloads" / "latest"
        self.work_dir = tk.StringVar(value=str(default_dir))
        self.tag_var = tk.StringVar(value="")
        self.device_var = tk.StringVar(value="Kein Geraet geprueft")
        self.status_var = tk.StringVar(value="Bereit")

        self._build_layout()
        self.after(80, self._poll)
        self.show_section("download")

    # ------------------------------------------------------------------ layout
    def _build_layout(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x", padx=14, pady=(10, 4))
        ttk.Label(header, text="VaultOs Installer", style="H1.TLabel").pack(side="left")
        ttk.Button(header, text="Alle Logs", command=lambda: self.open_logs(None)).pack(side="right")
        ttk.Button(header, text="Geraet pruefen", command=self.check_device).pack(side="right", padx=6)
        self.device_lbl = tk.Label(header, textvariable=self.device_var, bg=BG, fg=MUTED, font=FONT_BOLD)
        self.device_lbl.pack(side="right", padx=12)

        footer = ttk.Frame(self)
        footer.pack(side="bottom", fill="x", padx=14, pady=(4, 10))
        self.progress = ttk.Progressbar(footer, mode="determinate", maximum=100)
        self.progress.pack(fill="x")
        ttk.Label(footer, textvariable=self.status_var).pack(anchor="w", pady=(2, 4))
        self.live = tk.Text(footer, height=6, bg="#010409", fg=TEXT, font=FONT_MONO, state="disabled")
        self.live.pack(fill="x")
        self.live.tag_configure("ERROR", foreground=DANGER)
        self.live.tag_configure("WARN", foreground=WARN)
        self.live.tag_configure("CMD", foreground=ACCENT)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=14)
        side = ttk.Frame(body, width=230)
        side.pack(side="left", fill="y")
        self.content = ttk.Frame(body)
        self.content.pack(side="left", fill="both", expand=True, padx=(10, 0))
        for key, label in SECTIONS:
            btn = ttk.Button(side, text=label, style="Side.TButton", command=lambda k=key: self.show_section(k))
            btn.pack(fill="x", pady=1)
            self.side_buttons[key] = btn

        self.sections["download"] = self._build_download()
        self.sections["install"] = self._build_install()
        self.sections["shiftos"] = self._build_shiftos()
        self.sections["sd"] = self._build_sd()
        self.sections["wiki"] = self._build_wiki()

    def show_section(self, key: str) -> None:
        for k, frame in self.sections.items():
            frame.pack_forget()
            self.side_buttons[k].configure(style="Side.TButton")
        self.sections[key].pack(fill="both", expand=True)
        self.side_buttons[key].configure(style="SideActive.TButton")

    # ------------------------------------------------------------------ helpers
    def open_logs(self, step_id: str | None) -> None:
        LogViewer(self, self.logs, step_id)

    def log_button(self, parent: tk.Misc, step_id: str) -> ttk.Button:
        btn = ttk.Button(parent, text="Logs fuer diesen Schritt", command=lambda: self.open_logs(step_id))
        return btn

    def action(self, parent: tk.Misc, text: str, command, style: str = "TButton") -> ttk.Button:
        btn = ttk.Button(parent, text=text, command=command, style=style)
        self.action_buttons.append(btn)
        return btn

    def button_row(self, parent: tk.Misc) -> ttk.Frame:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=(8, 0))
        return row

    def checklist(self, parent: tk.Misc, items: list[str]) -> list[tk.BooleanVar]:
        vars_: list[tk.BooleanVar] = []
        for text in items:
            var = tk.BooleanVar(value=False)
            tk.Checkbutton(parent, text=text, variable=var, bg=CARD, fg=TEXT, selectcolor=BG,
                           activebackground=CARD, activeforeground=TEXT, wraplength=700, justify="left",
                           anchor="w", font=FONT).pack(anchor="w", pady=1, fill="x")
            vars_.append(var)
        return vars_

    def user_section(self, parent: tk.Misc, items: list[str]) -> list[tk.BooleanVar]:
        colored_label(parent, "DU MACHST (bitte abhaken):", WARN)
        return self.checklist(parent, items)

    def tool_section(self, parent: tk.Misc, items: list[str]) -> None:
        colored_label(parent, "DAS TOOL MACHT:", ACCENT)
        for item in items:
            paragraph(parent, "  \u2022 " + item)

    def work(self) -> Path:
        return Path(self.work_dir.get())

    def need_files(self, names: list[str]) -> None:
        missing = [n for n in names if not (self.work() / n).exists()]
        if missing:
            raise ops.OperationError(
                f"Im Ordner {self.work()} fehlen: {', '.join(missing)}. Bitte zuerst 'VaultOs herunterladen' ausfuehren."
            )

    def _device_ok_for_flash(self, info: ops.DeviceInfo) -> None:
        if not info.is_shiftphone8 and not self.allow_other_device:
            raise ops.OperationError(
                f"Geraet meldet '{info.product}', erwartet wird 'otter' (SHIFTphone 8). Abbruch. "
                "Bestaetige zuerst die Warnung ueber 'Geraet pruefen', wenn du das wirklich willst."
            )

    # ------------------------------------------------------------------ task runner
    def run_task(self, step_id: str, title: str, fn, on_success=None) -> None:
        if self.busy:
            messagebox.showinfo("Bitte warten", "Es laeuft bereits eine Aufgabe.")
            return
        self.busy = True
        self._set_buttons(False)
        self.status_var.set(f"{title} ...")
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        if step_id in self.step_status:
            self._set_step_status(step_id, "running")
        log = self.logs.logger_for(step_id)
        log(f"=== {title} ===")

        def progress(frac, text):
            self.ui_queue.put(("progress", frac, text))

        def worker() -> None:
            try:
                result = fn(log, progress)
                self.ui_queue.put(("done", step_id, title, True, result, on_success, ""))
            except ops.OperationError as exc:
                log(str(exc), "ERROR")
                self.ui_queue.put(("done", step_id, title, False, None, None, str(exc)))
            except Exception as exc:  # noqa: BLE001
                log(traceback.format_exc(), "ERROR")
                self.ui_queue.put(("done", step_id, title, False, None, None, f"Unerwarteter Fehler: {exc}"))

        threading.Thread(target=worker, daemon=True).start()

    def _set_buttons(self, enabled: bool) -> None:
        for btn in self.action_buttons:
            btn.configure(state="normal" if enabled else "disabled")

    def _poll(self) -> None:
        try:
            while True:
                item = self.ui_queue.get_nowait()
                kind = item[0]
                if kind == "log":
                    e = item[1]
                    self.live.configure(state="normal")
                    self.live.insert("end", e.format() + "\n", e.level)
                    self.live.see("end")
                    self.live.configure(state="disabled")
                elif kind == "progress":
                    _, frac, text = item
                    if frac is not None:
                        self.progress.stop()
                        self.progress.configure(mode="determinate", value=frac * 100)
                    elif str(self.progress.cget("mode")) != "indeterminate":
                        self.progress.configure(mode="indeterminate")
                        self.progress.start(12)
                    if text:
                        self.status_var.set(text)
                elif kind == "done":
                    _, step_id, title, ok, result, on_success, err = item
                    self._finish_task(step_id, title, ok, result, on_success, err)
        except queue.Empty:
            pass
        self.after(80, self._poll)

    def _finish_task(self, step_id, title, ok, result, on_success, err) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate", value=100 if ok else 0)
        self.busy = False
        self._set_buttons(True)
        self.status_var.set(f"{title}: fertig" if ok else f"{title}: FEHLER")
        if step_id in self.step_status:
            self._set_step_status(step_id, "ok" if ok else "failed")
        if ok:
            if on_success:
                on_success(result)
        else:
            if messagebox.askyesno("Fehler", f"{err}\n\nLogs fuer diesen Schritt jetzt anzeigen?"):
                self.open_logs(step_id)

    # ------------------------------------------------------------------ device
    def _set_device(self, info: ops.DeviceInfo) -> None:
        self.device = info
        self.device_var.set(info.summary())
        color = MUTED if info.mode == "none" else (OK if info.is_shiftphone8 else DANGER)
        self.device_lbl.configure(fg=color)

    def check_device(self, then=None) -> None:
        def fn(log, progress):
            tools = ops.check_platform_tools()
            log(f"adb: {tools['adb'] or 'NICHT GEFUNDEN'}")
            log(f"fastboot: {tools['fastboot'] or 'NICHT GEFUNDEN'}")
            info = ops.inspect_device(self.device.serial or None)
            log(info.summary())
            if info.driver_hint:
                log(info.driver_hint, "WARN")
            return tools, info

        def done(result):
            tools, info = result
            self._set_device(info)
            self._update_prep_labels(tools, info)
            if info.mode != "none" and not info.is_shiftphone8 and not self.allow_other_device:
                self._warn_other_device(info)
            if then:
                then()

        self.run_task("step1_prep", "Geraet und Werkzeuge pruefen", fn, done)

    def _warn_other_device(self, info: ops.DeviceInfo) -> None:
        ok = messagebox.askyesno(
            "ACHTUNG: Kein SHIFTphone 8!",
            f"Das angeschlossene Geraet meldet '{info.product or 'unbekannt'}', erwartet wird 'otter' (SHIFTphone 8).\n\n"
            "VaultOs-Images sind NUR fuer das SHIFTphone 8 gebaut. Auf anderen Geraeten kann das Handy dauerhaft "
            "unbrauchbar werden (Hard-Brick).\n\nTrotzdem auf eigene Gefahr fortfahren?",
            icon="warning", default="no",
        )
        self.allow_other_device = bool(ok)
        self.logs.append("step1_prep", "Anderes Geraet ausdruecklich erlaubt" if ok else "Anderes Geraet abgelehnt",
                         "WARN")

    # ------------------------------------------------------------------ section: download
    def _build_download(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        sf = ScrollFrame(frame)
        sf.pack(fill="both", expand=True)
        c = card(sf.inner, "VaultOs-Release herunterladen")
        paragraph(c, "Laedt die neueste VaultOs-Version von GitHub (Hatzen/VaultOs) mit allen Images, dem eigenen "
                     "AVB-Schluessel und den Pruefsummen. Jede Datei wird per SHA-256 geprueft; bei Abweichung wird nichts "
                     "weiterverwendet.")
        row = ttk.Frame(c, style="Card.TFrame")
        row.pack(fill="x", pady=6)
        ttk.Label(row, text="Zielordner:", style="Card.TLabel").pack(side="left")
        ttk.Entry(row, textvariable=self.work_dir, width=60).pack(side="left", padx=6)
        ttk.Button(row, text="Waehlen ...", command=self._pick_work_dir).pack(side="left")
        row2 = ttk.Frame(c, style="Card.TFrame")
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text="Release-Tag (leer = neueste):", style="Card.TLabel").pack(side="left")
        ttk.Entry(row2, textvariable=self.tag_var, width=14).pack(side="left", padx=6)
        r = self.button_row(c)
        self.action(r, "Herunterladen & pruefen", self.do_download, "Accent.TButton").pack(side="left")
        self.log_button(r, "download").pack(side="left", padx=8)
        self.download_result = colored_label(c, "", MUTED, bold=False)
        return frame

    def _pick_work_dir(self) -> None:
        path = filedialog.askdirectory(initialdir=self.work_dir.get() or str(Path.home()))
        if path:
            self.work_dir.set(path)

    def do_download(self) -> None:
        tag = self.tag_var.get().strip() or None

        def fn(log, progress):
            return ops.download_vaultos_release(tag, self.work(), log, progress)

        def done(release):
            supported, reason = ops.vi.read_release_flags(str(self.work()))
            msg = f"Release {release.get('tag_name')} heruntergeladen und geprueft.\n"
            msg += ("Dieses Release erlaubt einen geschlossenen Bootloader." if supported else
                    "Dieses Release ist NUR fuer entsperrten Bootloader freigegeben: " + (reason or "nicht sperren!"))
            self.download_result.configure(text=msg, fg=OK if supported else WARN)
            messagebox.showinfo("Download fertig", msg)

        self.run_task("download", "VaultOs herunterladen", fn, done)

    # ------------------------------------------------------------------ section: install wizard
    def _build_install(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        pill_row = ttk.Frame(frame)
        pill_row.pack(fill="x", pady=(0, 6))
        for sid, label in WIZARD_STEPS:
            lbl = tk.Label(pill_row, text=label, bg=CARD, fg=MUTED, font=FONT_BOLD, padx=12, pady=8, cursor="hand2")
            lbl.pack(side="left", padx=2)
            lbl.bind("<Button-1>", lambda _e, s=sid: self.show_wizard(s))
            self.pills[sid] = lbl
        self.wiz_container = ttk.Frame(frame)
        self.wiz_container.pack(fill="both", expand=True)
        builders = {
            "step1_prep": self._wiz_prep, "step2_unlock": self._wiz_unlock, "step3_install": self._wiz_install,
            "step4_lock": self._wiz_lock, "step5_done": self._wiz_done,
        }
        for sid, _ in WIZARD_STEPS:
            sf = ScrollFrame(self.wiz_container)
            builders[sid](sf.inner)
            self.wiz_frames[sid] = sf
        self.show_wizard("step1_prep")
        return frame

    def show_wizard(self, sid: str) -> None:
        for s, f in self.wiz_frames.items():
            f.pack_forget()
        self.wiz_frames[sid].pack(fill="both", expand=True)
        self.current_wizard = sid
        self._refresh_pills()

    def _set_step_status(self, sid: str, status: str) -> None:
        self.step_status[sid] = status
        self._refresh_pills()

    def _refresh_pills(self) -> None:
        marks = {"pending": "", "running": " \u23f3", "ok": " \u2714", "failed": " \u2716"}
        colors = {"pending": MUTED, "running": WARN, "ok": OK, "failed": DANGER}
        for sid, label in WIZARD_STEPS:
            st = self.step_status[sid]
            lbl = self.pills[sid]
            lbl.configure(text=label + marks[st], fg=colors[st],
                          bg="#2B3441" if getattr(self, "current_wizard", "") == sid else CARD)

    def _step_header(self, parent: tk.Misc, step_id: str, title: str, intro: str) -> ttk.Frame:
        c = card(parent, title)
        paragraph(c, intro)
        return c

    # step 1
    def _wiz_prep(self, p: tk.Misc) -> None:
        c = self._step_header(p, "step1_prep", "Schritt 1 von 5: Vorbereitung & Treiber",
                              "Wir pruefen, ob adb/fastboot auf deinem Rechner vorhanden sind und ob dein Handy erkannt "
                              "wird. Es wird noch nichts am Handy veraendert.")
        self.tools_lbl = colored_label(c, "Werkzeuge: noch nicht geprueft", MUTED)
        self.driver_lbl = colored_label(c, "", WARN, bold=False)
        self.phone_lbl = colored_label(c, "Handy: noch nicht geprueft", MUTED)
        c2 = card(p, "Werkzeuge installieren (falls fehlend)")
        paragraph(c2, "1. Lade die 'SDK Platform-Tools' fuer dein System herunter (Link unten).\n"
                      "2. Entpacke das ZIP an einen festen Ort (z.B. C:\\platform-tools oder ~/platform-tools).\n"
                      "3. Fuege den Ordner zur PATH-Umgebungsvariable hinzu ODER starte dieses Tool aus diesem Ordner.\n"
                      "4. Starte dieses Tool danach neu und klicke 'Geraet pruefen'.")
        ttk.Button(c2, text="Platform-Tools Download oeffnen", command=lambda: webbrowser.open(ops.PLATFORM_TOOLS_URL)).pack(anchor="w", pady=4)
        colored_label(c2, "Windows-Treiber (nur wenn das Handy im Fastboot nicht erkannt wird):", WARN)
        paragraph(c2, "Zeigt der Geraete-Manager beim Handy ein gelbes Ausrufezeichen (Code 28)?\n"
                      "Rechtsklick -> Treiber aktualisieren -> Auf dem Computer nach Treibern suchen -> Aus einer Liste "
                      "waehlen -> 'Android Device' -> 'Android Bootloader Interface'.\n"
                      "Tipp: Treiber haengen oft am USB-Port. Nutze danach immer denselben Port und ein Datenkabel.")
        c3 = card(p, "Handy vorbereiten")
        self.prep_checks = self.user_section(c3, wiki_content.PHONE_PREP_STEPS)
        self.tool_section(c3, ["Erkennt dein Geraet (Seriennummer, Modell, Bootloader-Status, Slot).",
                               "Warnt dich ausdruecklich, wenn es kein SHIFTphone 8 ist."])
        r = self.button_row(c3)
        self.action(r, "Geraet & Werkzeuge pruefen", self.check_device, "Accent.TButton").pack(side="left")
        self.log_button(r, "step1_prep").pack(side="left", padx=8)
        ttk.Button(r, text="Weiter zu Schritt 2", command=lambda: self.show_wizard("step2_unlock")).pack(side="right")

    def _update_prep_labels(self, tools: dict, info: ops.DeviceInfo) -> None:
        ok_tools = bool(tools["adb"] and tools["fastboot"])
        self.tools_lbl.configure(
            text=f"Werkzeuge: adb {'OK' if tools['adb'] else 'FEHLT'}, fastboot {'OK' if tools['fastboot'] else 'FEHLT'}",
            fg=OK if ok_tools else DANGER)
        self.driver_lbl.configure(text=info.driver_hint or "")
        if info.mode == "none":
            self.phone_lbl.configure(text="Handy: nicht erkannt. Kabel/Port/Treiber pruefen.", fg=DANGER)
        elif info.is_shiftphone8:
            self.phone_lbl.configure(text=f"Handy: SHIFTphone 8 erkannt - {info.summary()}", fg=OK)
        else:
            self.phone_lbl.configure(text=f"Handy: ANDERES GERAET '{info.product}' - {info.summary()}", fg=DANGER)

    # step 2
    def _wiz_unlock(self, p: tk.Misc) -> None:
        c = self._step_header(p, "step2_unlock", "Schritt 2 von 5: Bootloader entsperren",
                              "Der Bootloader ist die Tuer, die das Handy normalerweise nur fuer Hersteller-Software oeffnet. "
                              "Zum Installieren von VaultOs muss sie einmal geoeffnet werden.")
        colored_label(c, "WARUM & RISIKEN", DANGER)
        paragraph(c, "\u2022 Alle Daten auf dem Handy werden unwiderruflich geloescht.\n"
                     "\u2022 Solange der Bootloader offen ist, zeigt das Handy beim Start eine orange Warnung.\n"
                     "\u2022 Ohne aktivierte 'OEM-Entsperrung' ist Entsperren nicht moeglich (das Tool prueft das vorher).")
        self.unlock_checks = self.user_section(c, [
            "Ich habe meine Daten gesichert.",
            "OEM-Entsperrung ist in den Entwickleroptionen AN.",
            "Das Handy ist per Datenkabel verbunden und aufgeladen.",
            "Nach dem Klick auf 'Entsperren': Am Handy mit Lautstaerke-Tasten 'Unlock the bootloader' waehlen und mit Power bestaetigen.",
        ])
        self.tool_section(c, ["Startet das Handy bei Bedarf per ADB in den Bootloader.",
                              "Prueft 'get_unlock_ability' (muss 1 sein) und sendet 'fastboot flashing unlock'."])
        r = self.button_row(c)
        self.action(r, "Entsperren starten", self.do_unlock, "Danger.TButton").pack(side="left")
        self.action(r, "Status pruefen", self.recheck_unlock).pack(side="left", padx=8)
        self.log_button(r, "step2_unlock").pack(side="left")
        ttk.Button(r, text="Weiter zu Schritt 3", command=lambda: self.show_wizard("step3_install")).pack(side="right")

    def do_unlock(self) -> None:
        if not all(v.get() for v in self.unlock_checks[:3]):
            messagebox.showwarning("Bitte abhaken", "Bitte hake zuerst die ersten drei Punkte ab.")
            return
        if not messagebox.askyesno("Bootloader entsperren",
                                   "ALLE Daten auf dem Handy werden geloescht.\nBootloader jetzt entsperren?", icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked:
                log("Bootloader ist bereits entsperrt - nichts zu tun.")
                return info, False
            ops.trigger_bootloader_unlock(info.serial, log)
            return info, True

        def done(result):
            info, triggered = result
            if triggered:
                messagebox.showinfo("Jetzt am Handy bestaetigen",
                                    "Waehle am Handy mit den Lautstaerke-Tasten 'Unlock the bootloader' und bestaetige mit Power.\n\n"
                                    "Danach startet das Handy ggf. Android (Daten wurden geloescht). Starte es dann erneut in den "
                                    "Bootloader (Power + Lauter) und klicke 'Status pruefen'.")
            else:
                self._set_step_status("step2_unlock", "ok")
            self._set_device(info)

        self.run_task("step2_unlock", "Bootloader entsperren", fn, done)

    def recheck_unlock(self) -> None:
        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            log(info.summary())
            if info.unlocked is not True:
                raise ops.OperationError("Bootloader ist noch gesperrt. Bitte die Bestaetigung am Handy durchfuehren.")
            return info

        self.run_task("step2_unlock", "Entsperr-Status pruefen", fn, self._set_device)

    # step 3
    def _wiz_install(self, p: tk.Misc) -> None:
        c = self._step_header(p, "step3_install", "Schritt 3 von 5: VaultOs installieren & testen",
                              "VaultOs wird per ADB-Sideload in die Recovery geschickt und landet im inaktiven A/B-Slot. "
                              "Dein bisheriges System bleibt im anderen Slot als Rueckfall erhalten, solange der Bootloader offen ist.")
        paragraph(c, "Hinweis: Das normale VaultOs schaltet USB-Daten im Kernel ab. Damit die Recovery trotzdem per ADB "
                     "erreichbar ist, flasht das Tool kurz die mitgelieferten USB-Debug-Boot-Images in den aktuellen Slot. "
                     "Sie werden spaeter durch die Produktions-Images ersetzt (Slot-Sync unten).", muted=True)

        a = card(p, "3a  Recovery vorbereiten")
        self.tool_section(a, ["Prueft, dass der Bootloader entsperrt ist.",
                              "Flasht boot/vendor_boot (USB-Debug), dtbo und den eigenen AVB-Schluessel in den aktuellen Slot.",
                              "Startet das Handy in die Recovery neu."])
        r = self.button_row(a)
        self.action(r, "Recovery vorbereiten", self.do_prep_recovery, "Accent.TButton").pack(side="left")

        b = card(p, "3b  Installation per Sideload")
        self.user_section(b, wiki_content.RECOVERY_STEPS)
        colored_label(b, "Downgrade-Warnung? Kein Problem.", OK)
        paragraph(b, "Meldet die Recovery 'This package will downgrade your system', vergleicht sie nur Build-Zeitstempel "
                     "von ShiftOS und VaultOs. Das Tool hat den Anti-Rollback-Zaehler bereits geprueft. Mit 'Yes' bestaetigen. "
                     "Gefaehrlich waere nur eine Fehlermeldung zu Signatur/Verifizierung.")
        self.tool_section(b, ["Wartet, bis das Handy im Sideload-Modus ist, und sendet vaultos_otter-ota.zip.",
                              "Zeigt den Fortschritt live an (ca. 5-10 Minuten, bei ~47 % kann der Balken stehen)."])
        r = self.button_row(b)
        self.action(r, "Sideload starten", self.do_sideload, "Accent.TButton").pack(side="left")

        d = card(p, "3c  Erster Start & Test")
        self.user_section(d, ["Im Recovery 'Reboot system now' waehlen.", *wiki_content.POST_BOOT_CHECKLIST])
        colored_label(d, "Optional: RAM-Boot-Test", ACCENT)
        paragraph(d, "Laedt nur den Kernel in den Arbeitsspeicher (nichts wird geschrieben). Neustart stellt alles zurueck. "
                     "Testet nur den Kernel, nicht das ganze System.", muted=True)
        r = self.button_row(d)
        self.action(r, "RAM-Boot-Test", self.do_ram_boot).pack(side="left")

        e = card(p, "3d  Beide Slots angleichen (empfohlen vor dem Sperren)")
        paragraph(e, "Nach 3a-3c liegt VaultOs nur in einem Slot, der andere traegt noch das USB-Debug-Boot-Image. Vor dem "
                     "Sperren sollen beide Slots identische, signierte Produktions-Images haben:")
        paragraph(e, "1. Handy in den Bootloader starten, dann 3a und 3b noch einmal ausfuehren (installiert VaultOs in den "
                     "anderen Slot).\n2. Im Bootloader 'Produktions-Boot wiederherstellen' klicken.")
        r = self.button_row(e)
        self.action(r, "Produktions-Boot wiederherstellen", self.do_restore_boot).pack(side="left")
        self.log_button(r, "step3_install").pack(side="left", padx=8)
        ttk.Button(r, text="Weiter zu Schritt 4", command=lambda: self.show_wizard("step4_lock")).pack(side="right")

    def do_prep_recovery(self) -> None:
        def fn(log, progress):
            self.need_files(["boot-usb-debug.img", "vendor_boot-usb-debug.img", "dtbo.img", OTA_NAME])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked is not True:
                raise ops.OperationError("Bootloader ist gesperrt. Zuerst Schritt 2 abschliessen.")
            ops.flash_recovery_prep(info.serial, self.work(), log)
            return info

        def done(info):
            self.prep_slot = info.current_slot or "a"
            messagebox.showinfo("Recovery", "Das Handy startet in die Recovery. Waehle dort 'Apply update' -> "
                                            "'Apply from ADB' und klicke dann hier 'Sideload starten'.")

        self.run_task("step3_install", "Recovery vorbereiten", fn, done)

    def do_sideload(self) -> None:
        def fn(log, progress):
            self.need_files([OTA_NAME])
            info = ops.inspect_device(self.device.serial or None)
            if info.mode != "sideload":
                raise ops.OperationError("Das Handy ist nicht im Sideload-Modus. In der Recovery: 'Apply update' -> 'Apply from ADB'.")
            self._device_ok_for_flash(info)
            ops.sideload_zip(info.serial, self.work() / OTA_NAME, log, progress)

        def done(_):
            self.sideloads += 1
            messagebox.showinfo("Sideload fertig", "Installation uebertragen. Waehle am Handy 'Reboot system now' "
                                                   "(oder 'Advanced' -> 'Reboot to bootloader' fuer den Slot-Sync).")

        self.run_task("step3_install", "VaultOs per Sideload installieren", fn, done)

    def do_ram_boot(self) -> None:
        def fn(log, progress):
            self.need_files(["boot.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked is not True:
                raise ops.OperationError("RAM-Boot geht nur mit entsperrtem Bootloader.")
            ops.ram_boot_test(info.serial, self.work() / "boot.img", log)

        self.run_task("step3_install", "RAM-Boot-Test", fn,
                      lambda _: messagebox.showinfo("RAM-Boot", "Kernel wurde gestartet. Pruefe am Handy, ob VaultOs hochfaehrt."))

    def do_restore_boot(self) -> None:
        if self.sideloads < 2 and not messagebox.askyesno(
                "Slot-Sync noch nicht gemacht?",
                "VaultOs wurde bisher weniger als zweimal installiert. Ohne zweite Installation passt dieser Slot "
                "nicht zu seinen vbmeta-Daten. Trotzdem fortfahren?", icon="warning", default="no"):
            return

        def fn(log, progress):
            self.need_files(["boot.img", "vendor_boot.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            slot = self.prep_slot or info.current_slot or "a"
            log(f"Stelle Produktions-Boot in Slot {slot} wieder her.")
            ops.restore_slot_production_boot(info.serial, slot, self.work(), log)

        self.run_task("step3_install", "Produktions-Boot wiederherstellen", fn,
                      lambda _: messagebox.showinfo("Fertig", "Produktions-Boot-Images wurden geschrieben."))

    # step 4
    def _wiz_lock(self, p: tk.Misc) -> None:
        c = self._step_header(p, "step4_lock", "Schritt 4 von 5: Bootloader sperren (optional, empfohlen)",
                              "Ein gesperrter Bootloader startet nur noch Software, die zu deinem VaultOs-Schluessel passt. "
                              "Das schuetzt gegen Manipulation. Dieser Schritt ist optional - du kannst auch entsperrt bleiben.")
        colored_label(c, "RISIKO", DANGER)
        paragraph(c, "Passt etwas nicht zusammen, startet das Handy nicht mehr und kann ohne SHIFT-Reparaturservice "
                     "unbrauchbar sein. Darum sperrt das Tool nur, wenn ALLE Pruefungen bestehen, und loescht vorher die "
                     "Nutzerdaten (verhindert den Fehler 'init_user0_failed').")
        self.lock_checks = self.user_section(c, [
            "VaultOs ist bereits entsperrt gestartet und der CustomOtterControl-Check zeigt 0 Blocker.",
            "Beide Slots wurden angeglichen (Schritt 3d).",
            "OEM-Entsperrung bleibt in Android AN.",
            "Am Handy: 'Lock the bootloader' mit Lautstaerke-Tasten waehlen und mit Power bestaetigen.",
        ])
        r = self.button_row(c)
        self.action(r, "Sicherheitspruefung starten", self.do_audit, "Accent.TButton").pack(side="left")
        self.lock_btn = self.action(r, "Bootloader jetzt sperren", self.do_lock, "Danger.TButton")
        self.lock_btn.pack(side="left", padx=8)
        self.log_button(r, "step4_lock").pack(side="left")
        self.audit_tree = ttk.Treeview(c, columns=("ok", "detail"), height=8)
        self.audit_tree.heading("#0", text="Pruefung")
        self.audit_tree.heading("ok", text="Ergebnis")
        self.audit_tree.heading("detail", text="Details")
        self.audit_tree.column("#0", width=260)
        self.audit_tree.column("ok", width=80, anchor="center")
        self.audit_tree.column("detail", width=420)
        self.audit_tree.pack(fill="x", pady=8)
        self.audit_ok = False

        c2 = card(p, "Nach dem Sperren")
        paragraph(c2, "\u2022 Beim Start erscheint ein GELBER Bildschirm mit dem Anfang deines Schluessel-Fingerabdrucks - normal, "
                      "nicht abschaltbar.\n"
                      "\u2022 Zeigt die Recovery 'init_user0_failed': 'Factory data reset' waehlen und neu starten.\n"
                      "\u2022 Erst wenn VaultOs gesperrt bis zum Homescreen gestartet ist, darfst du die OEM-Entsperrung in "
                      "den Entwickleroptionen ausschalten (danach gibt es keinen Notausgang mehr).")
        ttk.Button(c2, text="Weiter zu Schritt 5", command=lambda: self.show_wizard("step5_done")).pack(anchor="e")

    def do_audit(self) -> None:
        def fn(log, progress):
            self.need_files(["vbmeta.img", "vbmeta_system.img", "avb_custom_key.bin", OTA_NAME, "release_flags.json"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            return ops.run_prelock_audit(info.serial, self.work(), log)

        def done(rows):
            self.audit_tree.delete(*self.audit_tree.get_children())
            for name, ok, detail in rows:
                self.audit_tree.insert("", "end", text=name, values=("OK" if ok else "FEHLER", detail))
            self.audit_ok = all(ok for _, ok, _ in rows)
            if not self.audit_ok:
                messagebox.showwarning("Nicht sperren!", "Mindestens eine Pruefung ist fehlgeschlagen. Das Tool sperrt nicht.")

        self.run_task("step4_lock", "Sicherheitspruefung vor dem Sperren", fn, done)

    def do_lock(self) -> None:
        if not self.audit_ok:
            messagebox.showwarning("Erst pruefen", "Bitte zuerst 'Sicherheitspruefung starten' - alle Punkte muessen OK sein.")
            return
        if not all(v.get() for v in self.lock_checks[:3]):
            messagebox.showwarning("Bitte abhaken", "Bitte hake die ersten drei Punkte ab.")
            return
        answer = simpledialog.askstring("Bootloader sperren",
                                        "Alle Daten werden geloescht und der Bootloader gesperrt.\nTippe LOCK zur Bestaetigung:",
                                        parent=self)
        if answer != "LOCK":
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            return ops.execute_gated_lock(info.serial, self.work(), log)

        def done(fingerprint):
            messagebox.showinfo("Am Handy bestaetigen",
                                "Bestaetige am Handy 'Lock the bootloader' (Lautstaerke + Power).\n\n"
                                f"Erwarteter gelber Fingerabdruck (SHA-256, Anfang):\n{fingerprint[:16]}...\n\n"
                                "Zeigt die Recovery 'init_user0_failed', waehle 'Factory data reset'.")

        self.run_task("step4_lock", "Bootloader sperren", fn, done)

    # step 5
    def _wiz_done(self, p: tk.Misc) -> None:
        c = card(p, "\U0001F389 Glueckwunsch - VaultOs laeuft!")
        paragraph(c, "Wenn dein SHIFTphone 8 jetzt bis zum Homescreen gestartet ist, ist die Installation abgeschlossen.")
        c2 = card(p, "Vorinstallierte Apps")
        for name, desc in wiki_content.INSTALL_APPS:
            paragraph(c2, f"\u2022 {name}: {desc}")
        c3 = card(p, "Naechste Schritte")
        for i, step in enumerate(wiki_content.NEXT_STEPS, 1):
            paragraph(c3, f"{i}. {step}")
        r = self.button_row(c3)
        ttk.Button(r, text="Wiki & Glossar oeffnen", command=lambda: self.show_section("wiki")).pack(side="left")
        ttk.Button(r, text="SD-Karte vorbereiten", command=lambda: self.show_section("sd")).pack(side="left", padx=8)
        self.log_button(r, "step5_done").pack(side="left")

    # ------------------------------------------------------------------ section: shiftos
    def _build_shiftos(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        sf = ScrollFrame(frame)
        sf.pack(fill="both", expand=True)
        c = card(sf.inner, "Werksreset & Original-ROM (ShiftOS) wiederherstellen")
        colored_label(c, "Hinweis: Dieser Ablauf wurde von uns noch nicht auf echter Hardware getestet.", WARN)
        paragraph(c, "Mit dem Bootloader entsperrt kannst du Daten loeschen (Werksreset) oder die originale ShiftOS-Version "
                     "von downloads.shiftphones.com/otter per Sideload installieren. Ist der Bootloader gesperrt, musst du "
                     "ihn zuerst entsperren (OEM-Entsperrung muss AN sein). Ein gesperrter Bootloader nimmt nur "
                     "Hersteller-signierte Software.")
        self.user_section(c, [
            "Handy per Datenkabel anschliessen, Bootloader entsperrt.",
            "Fuer den Sideload braucht die Recovery USB: dafuer das VaultOs-Release (Tab 1) herunterladen; das Tool flasht kurz die USB-Debug-Boot-Images.",
            "In der Recovery: 'Apply update' -> 'Apply from ADB'.",
        ])
        self.shiftos_combo = ttk.Combobox(c, state="readonly", width=90)
        self.shiftos_combo.pack(anchor="w", pady=6)
        r = self.button_row(c)
        self.action(r, "Verfuegbare Versionen laden", self.do_fetch_shiftos, "Accent.TButton").pack(side="left")
        self.action(r, "Download", self.do_download_shiftos).pack(side="left", padx=6)
        self.action(r, "Nur Werksreset (fastboot -w)", self.do_factory_reset, "Danger.TButton").pack(side="left", padx=6)
        r2 = self.button_row(c)
        self.action(r2, "Recovery vorbereiten", self.do_prep_recovery_shiftos).pack(side="left")
        self.action(r2, "ShiftOS per Sideload installieren", self.do_shiftos_sideload).pack(side="left", padx=6)
        self.log_button(r2, "shiftos_restore").pack(side="left")
        return frame

    def _selected_build(self):
        idx = self.shiftos_combo.current()
        if idx < 0 or idx >= len(self.shiftos_builds):
            raise ops.OperationError("Bitte zuerst eine ShiftOS-Version laden und auswaehlen.")
        return self.shiftos_builds[idx]

    def _shiftos_dir(self) -> Path:
        return Path.home() / ".vaultos" / "downloads" / "shiftos"

    def do_fetch_shiftos(self) -> None:
        def fn(log, progress):
            builds = shiftos_restore.fetch_shiftos_builds()
            log(f"{len(builds)} Builds gefunden.")
            return builds

        def done(builds):
            self.shiftos_builds = builds
            self.shiftos_combo["values"] = [b.label + "  (" + b.filename + ")" for b in builds]
            if builds:
                self.shiftos_combo.current(0)

        self.run_task("shiftos_restore", "ShiftOS-Versionen laden", fn, done)

    def do_download_shiftos(self) -> None:
        def fn(log, progress):
            build = self._selected_build()
            return shiftos_restore.download_shiftos_build(build, self._shiftos_dir(), log, progress)

        self.run_task("shiftos_restore", "ShiftOS herunterladen", fn,
                      lambda p: messagebox.showinfo("Download fertig", f"Gespeichert: {p}"))

    def do_factory_reset(self) -> None:
        if not messagebox.askyesno("Werksreset", "Alle Daten werden geloescht. Fortfahren?", icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            shiftos_restore.factory_reset_fastboot(info.serial, log)

        self.run_task("shiftos_restore", "Werksreset", fn, lambda _: messagebox.showinfo("Fertig", "Daten geloescht."))

    def do_prep_recovery_shiftos(self) -> None:
        def fn(log, progress):
            self.need_files(["boot-usb-debug.img", "vendor_boot-usb-debug.img", "dtbo.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            ops.flash_recovery_prep(info.serial, self.work(), log)

        self.run_task("shiftos_restore", "Recovery vorbereiten", fn, None)

    def do_shiftos_sideload(self) -> None:
        def fn(log, progress):
            build = self._selected_build()
            zip_path = self._shiftos_dir() / build.filename
            if not zip_path.exists():
                raise ops.OperationError("Bitte die ausgewaehlte Version zuerst herunterladen.")
            if not build.is_full_ota:
                log("Achtung: inkrementelles Update - funktioniert nur auf der passenden Vorversion.", "WARN")
            info = ops.inspect_device(self.device.serial or None)
            if info.mode != "sideload":
                raise ops.OperationError("Handy ist nicht im Sideload-Modus (Recovery -> Apply update -> Apply from ADB).")
            self._device_ok_for_flash(info)
            shiftos_restore.sideload_shiftos_ota(info.serial, zip_path, log, progress)

        self.run_task("shiftos_restore", "ShiftOS installieren", fn,
                      lambda _: messagebox.showinfo("Fertig", "ShiftOS uebertragen. 'Reboot system now' waehlen."))

    # ------------------------------------------------------------------ section: sd card
    def _build_sd(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        sf = ScrollFrame(frame)
        sf.pack(fill="both", expand=True)
        c = card(sf.inner, "SD-Karte fuer CustomOtterControl vorbereiten")
        paragraph(c, "Erstellt ein 'vaultos_bundle.zip' (mit manifest.json und SHA-256-Summen), das CustomOtterControl auf dem "
                     "Handy importieren und zum Aktualisieren der Apps nutzen kann. VaultOs hat kein Internet, deshalb "
                     "laufen Updates ueber die SD-Karte.")
        row = ttk.Frame(c, style="Card.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Ziel (SD-Karte/Ordner):", style="Card.TLabel").pack(side="left")
        self.sd_target = tk.StringVar()
        self.sd_combo = ttk.Combobox(row, textvariable=self.sd_target, width=48)
        self.sd_combo.pack(side="left", padx=6)
        ttk.Button(row, text="Laufwerke suchen", command=self.refresh_drives).pack(side="left")
        ttk.Button(row, text="Ordner ...", command=self._pick_sd_dir).pack(side="left", padx=6)
        row2 = ttk.Frame(c, style="Card.TFrame")
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text="Bundle-Name:", style="Card.TLabel").pack(side="left")
        self.sd_name = tk.StringVar(value="VaultOs Provisioning Bundle")
        ttk.Entry(row2, textvariable=self.sd_name, width=40).pack(side="left", padx=6)
        self.sd_copy_key = tk.BooleanVar(value=True)
        tk.Checkbutton(c, text="avb_custom_key.bin und SHA256SUMS aus dem Download mitkopieren", variable=self.sd_copy_key,
                       bg=CARD, fg=TEXT, selectcolor=BG, activebackground=CARD, activeforeground=TEXT).pack(anchor="w")

        a = card(sf.inner, "Apps (APK)")
        self.apk_list = tk.Listbox(a, height=5, bg=CARD_ALT_LIST, fg=TEXT, font=FONT_MONO)
        self.apk_list.pack(fill="x")
        r = self.button_row(a)
        ttk.Button(r, text="APK hinzufuegen ...", command=self.add_apk).pack(side="left")
        ttk.Button(r, text="Entfernen", command=lambda: self._remove_selected(self.apk_list, self.sd_apks)).pack(side="left", padx=6)

        f = card(sf.inner, "Dateien (Ziel auf dem Handy)")
        self.file_list = tk.Listbox(f, height=5, bg=CARD_ALT_LIST, fg=TEXT, font=FONT_MONO)
        self.file_list.pack(fill="x")
        r = self.button_row(f)
        ttk.Button(r, text="Datei hinzufuegen ...", command=self.add_file).pack(side="left")
        ttk.Button(r, text="Ordner hinzufuegen ...", command=lambda: self.add_file(True)).pack(side="left", padx=6)
        ttk.Button(r, text="Entfernen", command=lambda: self._remove_selected(self.file_list, self.sd_files)).pack(side="left")

        b = card(sf.inner)
        r = self.button_row(b)
        self.action(r, "Bundle erstellen", self.do_build_sd, "Accent.TButton").pack(side="left")
        self.log_button(r, "sd_prep").pack(side="left", padx=8)
        return frame

    def refresh_drives(self) -> None:
        drives = sd_preparer.detect_removable_drives()
        self.sd_combo["values"] = drives
        if drives and not self.sd_target.get():
            self.sd_target.set(drives[0])
        self.logs.append("sd_prep", f"Wechseldatentraeger: {drives or 'keine gefunden'}")

    def _pick_sd_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.sd_target.set(path)

    def _remove_selected(self, listbox: tk.Listbox, store: list) -> None:
        for idx in reversed(listbox.curselection()):
            listbox.delete(idx)
            del store[idx]

    def add_apk(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Android-App", "*.apk")])
        if not path:
            return
        pkg = simpledialog.askstring("Paketname", "Paketname der App (z.B. de.hartz.software.customottercontrol):", parent=self) or ""
        mandatory = messagebox.askyesno("Pflicht-Update?", "Soll diese App als Pflicht-Update (mandatory) markiert werden?")
        self.sd_apks.append({"path": Path(path), "package": pkg.strip(), "mandatory": mandatory})
        self.apk_list.insert("end", f"{Path(path).name}  [{pkg or '-'}]  {'Pflicht' if mandatory else 'optional'}")

    def add_file(self, directory: bool = False) -> None:
        path = filedialog.askdirectory() if directory else filedialog.askopenfilename()
        if not path:
            return
        target = simpledialog.askstring("Zielpfad auf dem Handy", "Absoluter Pfad auf dem Handy, z.B. /storage/emulated/0/Documents/VaultOs/datei.pdf:", parent=self)
        if not target or not target.startswith("/"):
            messagebox.showwarning("Ungueltig", "Der Zielpfad muss mit / beginnen.")
            return
        self.sd_files.append({"path": Path(path), "target_path": target, "overwrite": True})
        self.file_list.insert("end", f"{Path(path).name} -> {target}")

    def do_build_sd(self) -> None:
        target = self.sd_target.get().strip()
        if not target:
            messagebox.showwarning("Ziel fehlt", "Bitte SD-Karte oder Zielordner waehlen.")
            return
        if not self.sd_apks and not self.sd_files:
            messagebox.showwarning("Leer", "Bitte mindestens eine App oder Datei hinzufuegen.")
            return

        def fn(log, progress):
            extras = []
            if self.sd_copy_key.get():
                for name in ("avb_custom_key.bin",):
                    if (self.work() / name).exists():
                        extras.append(self.work() / name)
            return sd_preparer.build_sd_provisioning_bundle(Path(target), self.sd_name.get(), self.sd_apks,
                                                            self.sd_files, log, progress, extras)

        self.run_task("sd_prep", "SD-Bundle erstellen", fn,
                      lambda p: messagebox.showinfo("Fertig", f"Bundle erstellt:\n{p}\n\nSD-Karte sicher auswerfen und in CustomOtterControl importieren."))

    # ------------------------------------------------------------------ section: wiki
    def _build_wiki(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        nb = ttk.Notebook(frame)
        nb.pack(fill="both", expand=True)

        overview = ScrollFrame(nb)
        nb.add(overview, text="Ueberblick")
        c = card(overview.inner, "Was ist VaultOs?")
        paragraph(c, "VaultOs ist ein datensparsames Betriebssystem fuer das SHIFTphone 8 (LineageOS-Basis) mit abgeschalteten "
                     "USB-Daten, WLAN und Mobilfunk im Kernel, Root ueber KernelSU-Next und eigener Signatur.")
        c = card(overview.inner, "Die 5 Hauptschritte")
        for line in ("1. Vorbereitung: Werkzeuge, Treiber, Handy einstellen.",
                     "2. Bootloader entsperren (loescht alle Daten).",
                     "3. VaultOs per Recovery-Sideload installieren und testen.",
                     "4. Optional: Bootloader mit eigenem Schluessel sperren.",
                     "5. Fertig: Apps, Root, Backup, Updates."):
            paragraph(c, line)
        c = card(overview.inner, "Risiken & Fragen")
        for q, a in wiki_content.FAQ_RISKS:
            colored_label(c, q, ACCENT)
            paragraph(c, a)

        gloss = ttk.Frame(nb)
        nb.add(gloss, text="Glossar")
        bar = ttk.Frame(gloss)
        bar.pack(fill="x", padx=8, pady=6)
        ttk.Label(bar, text="Suche:").pack(side="left")
        self.gloss_query = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.gloss_query, width=40)
        entry.pack(side="left", padx=6)
        self.gloss_text = tk.Text(gloss, bg=CARD, fg=TEXT, font=FONT, wrap="word", state="disabled", padx=10, pady=10)
        self.gloss_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.gloss_text.tag_configure("term", foreground=ACCENT, font=FONT_BOLD)
        self.gloss_query.trace_add("write", lambda *_: self._render_glossary())
        self._render_glossary()

        post = ScrollFrame(nb)
        nb.add(post, text="Nach der Installation")
        c = card(post.inner, "Vorinstallierte Apps")
        for name, desc in wiki_content.INSTALL_APPS:
            paragraph(c, f"\u2022 {name}: {desc}")
        c = card(post.inner, "Naechste Schritte")
        for i, step in enumerate(wiki_content.NEXT_STEPS, 1):
            paragraph(c, f"{i}. {step}")
        return frame

    def _render_glossary(self) -> None:
        self.gloss_text.configure(state="normal")
        self.gloss_text.delete("1.0", "end")
        for term, desc in wiki_content.search_glossary(self.gloss_query.get()):
            self.gloss_text.insert("end", term + "\n", "term")
            self.gloss_text.insert("end", desc + "\n\n")
        self.gloss_text.configure(state="disabled")


CARD_ALT_LIST = "#1F2630"


def main() -> None:
    VaultOsInstallerApp().mainloop()
