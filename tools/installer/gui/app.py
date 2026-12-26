"""VAU7OS standalone installer GUI (English default, optional DE switcher; stdlib only)."""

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
from .i18n import load_lang, save_lang, tr
from .log_store import StepLogStore
from .widgets import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    CARD_ALT,
    DANGER,
    FONT,
    FONT_BOLD,
    FONT_MONO,
    MUTED,
    OK,
    TEXT,
    WARN,
    LogViewer,
    ScrollFrame,
    apply_theme,
    card,
    colored_label,
    enable_windows_dpi_awareness,
    get_dpi_scale,
    paragraph,
)

WIZARD_STEP_KEYS = [
    ("step1_prep", "wiz_1"),
    ("step2_unlock", "wiz_2"),
    ("step3_install", "wiz_3"),
    ("step4_lock", "wiz_4"),
    ("step5_done", "wiz_5"),
]
UNINSTALL_STEP_KEYS = [
    ("un_step1", "un_1"),
    ("un_step2", "un_2"),
    ("un_step3", "un_3"),
    ("un_step4", "un_4"),
]
SECTION_KEYS = [
    ("download", "sec_download"),
    ("install", "sec_install"),
    ("sd", "sec_sd"),
    ("shiftos", "sec_shiftos"),
    ("wiki", "sec_wiki"),
]
OTA_NAME = "vau7os_otter-ota.zip"
CARD_ALT_LIST = CARD_ALT


class Vau7OsInstallerApp(tk.Tk):
    def __init__(self) -> None:
        enable_windows_dpi_awareness()
        super().__init__()
        self.lang = load_lang()
        self.title(self._t("app_title"))
        scale = get_dpi_scale(self)
        win_w = min(int(round(1260 * scale)), max(1020, self.winfo_screenwidth() - 80))
        win_h = min(int(round(860 * scale)), max(700, self.winfo_screenheight() - 90))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(min(1020, win_w), min(700, win_h))
        apply_theme(self)

        self.logs = StepLogStore()
        self.ui_queue: queue.Queue = queue.Queue()
        self.logs.subscribe(lambda e: self.ui_queue.put(("log", e)))

        self.busy = False
        self.allow_other_device = False
        self.verified_otter_serials: set[str] = set()
        self.device = ops.DeviceInfo()
        self.prep_slot = ""
        self.sideloads = 0
        self.audit_ok = False
        self.current_section = "download"
        self.current_wizard = "step1_prep"
        self.current_uninstall = "un_step1"
        self.install_mode = tk.StringVar(value="production")
        self.rom_source = tk.StringVar(value="shiftos")
        self.custom_rom_zip = tk.StringVar(value="")
        self.custom_rom_zip.trace_add("write", lambda *_: self._apply_uninstall_source_state())
        self.selected_shiftos_idx = 0
        self.step_status: dict[str, str] = {sid: "pending" for sid, _ in WIZARD_STEP_KEYS}
        self.uninstall_status: dict[str, str] = {sid: "pending" for sid, _ in UNINSTALL_STEP_KEYS}
        self.shiftos_builds: list[shiftos_restore.ShiftOsBuild] = []
        self.sd_apks: list[dict] = []
        self.sd_files: list[dict] = []

        default_dir = Path.home() / ".vau7os" / "downloads" / "latest"
        self.work_dir = tk.StringVar(value=str(default_dir))
        self.tag_var = tk.StringVar(value="")
        self.device_var = tk.StringVar(value=self._t("no_device_checked"))
        self.status_var = tk.StringVar(value=self._t("ready"))
        self.sd_target = tk.StringVar()
        self.sd_name = tk.StringVar(value="VAU7OS Provisioning Bundle")
        self.sd_copy_key = tk.BooleanVar(value=True)
        self.gloss_query = tk.StringVar()

        self.root_container: ttk.Frame | None = None
        self._build_ui()
        self.after(80, self._poll)

    # ------------------------------------------------------------------ i18n
    def _t(self, key: str, **kwargs) -> str:
        return tr(key, self.lang, **kwargs)

    def _c(self, name: str):
        return wiki_content.get_content(name, self.lang)

    def set_language(self, lang: str) -> None:
        if lang == self.lang or self.busy:
            return
        self.lang = lang
        save_lang(lang)
        self.title(self._t("app_title"))
        if self.device.mode == "none":
            self.device_var.set(self._t("no_device_checked"))
        else:
            self.device_var.set(self._device_summary(self.device))
        self.status_var.set(self._t("ready"))
        self._build_ui()

    def _device_summary(self, info: ops.DeviceInfo) -> str:
        if info.mode == "none":
            if info.usb_hint_state == "driver_missing":
                return self._t("dev_bar_driver")
            if info.usb_hint_state == "adb_unauthorized":
                return self._t("dev_bar_unauth")
            if info.usb_hint_state == "mtp_normal":
                return self._t("dev_bar_mtp")
            return self._t("dev_bar_waiting")
        state = {True: self._t("unlocked_word"), False: self._t("locked_word"), None: "?"}[info.unlocked]
        return f"{info.serial} | {info.product or '?'} | {info.mode} | Bootloader {state} | Slot {info.current_slot or '?'}"

    def _device_bar_color(self, info: ops.DeviceInfo) -> str:
        if info.mode == "none":
            if info.usb_hint_state in ("driver_missing", "adb_unauthorized"):
                return WARN
            if info.usb_hint_state == "mtp_normal":
                return ACCENT
            return MUTED
        return OK if info.is_shiftphone8 else DANGER

    # ------------------------------------------------------------------ layout
    def _build_ui(self) -> None:
        if self.root_container is not None:
            self.root_container.destroy()

        self.action_buttons: list[ttk.Button] = []
        self.sections: dict[str, tk.Misc] = {}
        self.side_buttons: dict[str, ttk.Button] = {}
        self.wiz_frames: dict[str, tk.Misc] = {}
        self.pills: dict[str, tk.Label] = {}
        self.uninstall_frames: dict[str, tk.Misc] = {}
        self.uninstall_pills: dict[str, tk.Label] = {}

        self.root_container = ttk.Frame(self)
        self.root_container.pack(fill="both", expand=True)

        header = ttk.Frame(self.root_container)
        header.pack(fill="x", padx=14, pady=(10, 4))
        ttk.Label(header, text="VAU7OS Installer", style="H1.TLabel").pack(side="left")
        ttk.Button(header, text=self._t("btn_cleanup"), style="Warn.TButton", command=self.do_cleanup_files).pack(side="right", padx=(6, 0))
        ttk.Button(header, text=self._t("all_logs"), command=lambda: self.open_logs(None)).pack(side="right")
        ttk.Button(header, text=self._t("check_device"), command=self.check_device).pack(side="right", padx=6)
        dev_color = self._device_bar_color(self.device)
        self.device_lbl = tk.Label(header, textvariable=self.device_var, bg=BG, fg=dev_color, font=FONT_BOLD)
        self.device_lbl.pack(side="right", padx=12)

        footer = ttk.Frame(self.root_container)
        footer.pack(side="bottom", fill="x", padx=14, pady=(4, 10))
        self.progress = ttk.Progressbar(footer, mode="determinate", maximum=100)
        self.progress.pack(fill="x")
        ttk.Label(footer, textvariable=self.status_var).pack(anchor="w", pady=(2, 4))
        self.live = tk.Text(
            footer,
            height=6,
            bg="#010409",
            fg=TEXT,
            font=FONT_MONO,
            state="disabled",
            insertbackground=TEXT,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            relief="flat",
            padx=6,
            pady=4,
        )
        self.live.pack(fill="x")
        self.live.tag_configure("ERROR", foreground=DANGER)
        self.live.tag_configure("WARN", foreground=WARN)
        self.live.tag_configure("CMD", foreground=ACCENT)
        for e in self.logs.get_all_logs()[-40:]:
            self._append_live(e)

        body = ttk.Frame(self.root_container)
        body.pack(fill="both", expand=True, padx=14)
        side = ttk.Frame(body, width=235)
        side.pack(side="left", fill="y")
        self.content = ttk.Frame(body)
        self.content.pack(side="left", fill="both", expand=True, padx=(10, 0))

        for key, label_key in SECTION_KEYS:
            if key == "shiftos":
                ttk.Separator(side, orient="horizontal").pack(fill="x", padx=12, pady=10)
            btn = ttk.Button(
                side,
                text=self._t(label_key),
                style="Side.TButton",
                command=lambda k=key: self.show_section(k),
            )
            btn.pack(fill="x", pady=1)
            self.side_buttons[key] = btn

        # Unobtrusive side language selector (EN default, DE optional)
        lang_box = ttk.Frame(side)
        lang_box.pack(side="bottom", fill="x", pady=10, padx=8)
        ttk.Label(lang_box, text=self._t("lang_label"), foreground=MUTED).pack(side="left")
        for code, lbl in (("en", "EN"), ("de", "DE")):
            style = "Accent.TButton" if self.lang == code else "TButton"
            ttk.Button(lang_box, text=lbl, style=style, width=4, command=lambda c=code: self.set_language(c)).pack(
                side="left", padx=3
            )

        self.sections["download"] = self._build_download()
        self.sections["install"] = self._build_install()
        self.sections["sd"] = self._build_sd()
        self.sections["shiftos"] = self._build_shiftos()
        self.sections["wiki"] = self._build_wiki()
        self.show_section(self.current_section)
        self._apply_install_mode_state()
        self._apply_uninstall_source_state()

    def _append_live(self, e) -> None:
        self.live.configure(state="normal")
        self.live.insert("end", e.format() + "\n", e.level)
        self.live.see("end")
        self.live.configure(state="disabled")

    def show_section(self, key: str) -> None:
        self.current_section = key
        for k, frame in self.sections.items():
            frame.pack_forget()
            self.side_buttons[k].configure(style="Side.TButton")
        self.sections[key].pack(fill="both", expand=True)
        self.side_buttons[key].configure(style="SideActive.TButton")

    # ------------------------------------------------------------------ helpers
    def open_logs(self, step_id: str | None) -> None:
        LogViewer(self, self.logs, step_id, lang=self.lang)

    def log_button(self, parent: tk.Misc, step_id: str) -> ttk.Button:
        return ttk.Button(parent, text=self._t("btn_logs_step"), command=lambda: self.open_logs(step_id))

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
        init_wrap = int(round(720 * get_dpi_scale(parent)))
        for text in items:
            var = tk.BooleanVar(value=False)
            cb = tk.Checkbutton(
                parent,
                text=text,
                variable=var,
                bg=CARD,
                fg=TEXT,
                selectcolor=BG,
                activebackground=CARD,
                activeforeground=TEXT,
                wraplength=init_wrap,
                justify="left",
                anchor="w",
                font=FONT,
            )
            cb.pack(anchor="w", pady=1, fill="x")

            def _cfg(event: tk.Event, w=cb) -> None:
                if w.winfo_exists():
                    target = max(260, int(event.width) - 44)
                    try:
                        if int(w.cget("wraplength")) != target:
                            w.configure(wraplength=target)
                    except (tk.TclError, ValueError):
                        pass

            parent.bind("<Configure>", _cfg, add="+")
            vars_.append(var)
        return vars_

    def user_section(self, parent: tk.Misc, items: list[str]) -> list[tk.BooleanVar]:
        colored_label(parent, self._t("you_do"), WARN)
        return self.checklist(parent, items)

    def tool_section(self, parent: tk.Misc, items: list[str]) -> None:
        colored_label(parent, self._t("tool_does"), ACCENT)
        for item in items:
            paragraph(parent, "  \u2022 " + item)

    def work(self) -> Path:
        return Path(self.work_dir.get())

    def need_files(self, names: list[str]) -> None:
        missing = [n for n in names if not (self.work() / n).exists()]
        if missing:
            raise ops.OperationError(f"Missing in {self.work()}: {', '.join(missing)}.")

    def _device_ok_for_flash(self, info: ops.DeviceInfo) -> None:
        if info.is_shiftphone8 or self.allow_other_device:
            return
        if info.mode == "sideload" and not info.product and info.serial in self.verified_otter_serials:
            return
        if info.mode == "sideload" and not info.product:
            raise ops.OperationError(
                f"Device {info.serial} is in ADB sideload mode, where Android hides the model name. "
                "Click 'Check Device' in the top bar first to confirm it is a SHIFTphone 8 ('otter')."
            )
        raise ops.OperationError(f"Device reports '{info.product}', expected 'otter' (SHIFTphone 8).")

    # ------------------------------------------------------------------ task runner
    def run_task(self, step_id: str, title: str, fn, on_success=None) -> None:
        if self.busy:
            messagebox.showinfo(self._t("please_wait_title"), self._t("please_wait_msg"))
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
                self.ui_queue.put(("done", step_id, title, False, None, None, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _set_buttons(self, enabled: bool) -> None:
        for btn in self.action_buttons:
            btn.configure(state="normal" if enabled else "disabled")
        if enabled:
            self._apply_install_mode_state()
            self._apply_uninstall_source_state()

    def _poll(self) -> None:
        try:
            while True:
                item = self.ui_queue.get_nowait()
                kind = item[0]
                if kind == "log":
                    self._append_live(item[1])
                elif kind == "uninstall_status":
                    _, pill_id, st = item
                    self._set_uninstall_status(pill_id, st)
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
        self.status_var.set(self._t("task_done" if ok else "task_failed", title=title))
        if step_id in self.step_status:
            self._set_step_status(step_id, "ok" if ok else "failed")
        if ok:
            if on_success:
                on_success(result)
        else:
            if messagebox.askyesno(self._t("err_title"), self._t("err_show_logs", err=err)):
                self.open_logs(step_id)

    # ------------------------------------------------------------------ device
    def _set_device(self, info: ops.DeviceInfo) -> None:
        if info.is_shiftphone8 and info.serial:
            self.verified_otter_serials.add(info.serial)
        self.device = info
        self.device_var.set(self._device_summary(info))
        self.device_lbl.configure(fg=self._device_bar_color(info))
        self._refresh_prereq_labels(info=info)

    def _refresh_prereq_labels(self, tools: dict | None = None, info: ops.DeviceInfo | None = None) -> None:
        if tools is not None:
            ok_tools = bool(tools["adb"] and tools["fastboot"])
            t_txt = self._t(
                "s1_tools_status",
                adb=self._t("s1_tools_ok" if tools["adb"] else "s1_tools_missing"),
                fb=self._t("s1_tools_ok" if tools["fastboot"] else "s1_tools_missing"),
            )
            for attr in ("tools_lbl", "un_tools_lbl"):
                if hasattr(self, attr):
                    getattr(self, attr).configure(text=t_txt, fg=OK if ok_tools else DANGER)
        if info is not None:
            summary = self._device_summary(info)
            for attr in ("driver_lbl", "un_driver_lbl"):
                if hasattr(self, attr):
                    getattr(self, attr).configure(text=info.driver_hint or "")
            if info.mode == "none":
                if info.usb_hint_state == "driver_missing":
                    p_txt, p_col = self._t("s1_phone_driver"), WARN
                elif info.usb_hint_state == "adb_unauthorized":
                    p_txt = self._t("s1_phone_unauth", serial=info.usb_device_label or "?")
                    p_col = WARN
                elif info.usb_hint_state == "mtp_normal":
                    p_txt = self._t("s1_phone_mtp", name=info.usb_device_label or "Android")
                    p_col = ACCENT
                else:
                    p_txt, p_col = self._t("s1_phone_none"), MUTED
            elif info.is_shiftphone8:
                p_txt, p_col = self._t("s1_phone_sp8", summary=summary), OK
            else:
                p_txt, p_col = self._t("s1_phone_other", product=info.product, summary=summary), DANGER
            for attr in ("phone_lbl", "un_phone_lbl"):
                if hasattr(self, attr):
                    getattr(self, attr).configure(text=p_txt, fg=p_col)

    def check_device(self, then=None) -> None:
        def fn(log, progress):
            tools = ops.check_platform_tools()
            log(f"adb: {tools['adb'] or 'MISSING'}")
            log(f"fastboot: {tools['fastboot'] or 'MISSING'}")
            info = ops.inspect_device(self.device.serial or None, self.verified_otter_serials)
            log(self._device_summary(info))
            if info.usb_hint_state:
                log(f"USB hint: {info.usb_hint_state} ({info.usb_device_label or 'n/a'})")
            if info.driver_hint:
                log(info.driver_hint, "WARN")
            return tools, info

        def done(result):
            tools, info = result
            if info.mode == "sideload" and not info.product and info.serial not in self.verified_otter_serials:
                if messagebox.askyesno(
                    self._t("sideload_verify_title"),
                    self._t("sideload_verify_body", serial=info.serial),
                    icon="question",
                ):
                    self.verified_otter_serials.add(info.serial)
                    info.product = ops.EXPECTED_PRODUCT
                    info.verified_via_session = True
            self._set_device(info)
            self._update_prep_labels(tools, info)
            if info.mode != "none" and not info.is_shiftphone8 and not self.allow_other_device:
                self._warn_other_device(info)
            if then:
                then()

        self.run_task("step1_prep", self._t("check_device"), fn, done)

    def do_auto_tools(self) -> None:
        def fn(log, progress):
            return ops.download_platform_tools(log, progress)

        def done(tools):
            self._refresh_prereq_labels(tools=tools)
            messagebox.showinfo(self._t("s1_tools_card"), f"{tools['adb']}\n{tools['fastboot']}")

        self.run_task("step1_prep", self._t("s1_btn_auto_tools"), fn, done)

    def do_install_usb_driver(self) -> None:
        def fn(log, progress):
            return ops.install_google_usb_driver(log, progress)

        def done(inf_path):
            messagebox.showinfo(self._t("s1_btn_driver"), self._t("s1_driver_done", path=str(inf_path)))

        self.run_task("step1_prep", self._t("s1_btn_driver"), fn, done)

    def do_open_devmgmt(self) -> None:
        try:
            ops.open_windows_device_manager()
        except ops.OperationError as exc:
            messagebox.showinfo(self._t("s1_btn_devmgmt"), str(exc))

    def _fmt_bytes(self, n: int) -> str:
        if n >= 1024 ** 3:
            return f"{n / (1024 ** 3):.2f} GB"
        if n >= 1024 ** 2:
            return f"{n / (1024 ** 2):.1f} MB"
        if n >= 1024:
            return f"{n / 1024:.1f} KB"
        return f"{n} B"

    def do_cleanup_files(self) -> None:
        if self.busy:
            messagebox.showinfo(self._t("please_wait_title"), self._t("please_wait_msg"))
            return
        targets = ops.scan_cleanup_targets(self.work())
        if not targets:
            messagebox.showinfo(self._t("cleanup_title"), self._t("cleanup_empty"))
            return
        total_bytes = sum(t["bytes"] for t in targets)
        total_files = sum(t["files"] for t in targets)
        lines = []
        for t in targets:
            label = self._t(f"cleanup_lbl_{t['key']}")
            lines.append(f"• {label}\n   {t['path']}\n   ({t['files']} file(s), {self._fmt_bytes(t['bytes'])})")
        summary = "\n".join(lines)

        dlg = tk.Toplevel(self)
        dlg.title(self._t("cleanup_title"))
        dlg.configure(bg=BG)
        dlg.transient(self)
        dlg.grab_set()
        dlg.resizable(True, True)

        # Pack button bar FIRST so high-DPI / Windows 4K scaling can never clip the buttons.
        btns = tk.Frame(dlg, bg=BG)
        btns.pack(side="bottom", fill="x", padx=14, pady=(4, 14))
        ttk.Button(btns, text=self._t("btn_cancel"), command=dlg.destroy).pack(side="left")

        def confirm() -> None:
            dlg.destroy()

            def fn(log, progress):
                return ops.delete_cleanup_targets(targets, log)

            def done(res):
                df, fb = res
                messagebox.showinfo(self._t("cleanup_title"), self._t("cleanup_done", files=df, total=self._fmt_bytes(fb)))

            self.run_task("download", self._t("cleanup_title"), fn, done)

        ttk.Button(btns, text=self._t("btn_cleanup"), style="Danger.TButton", command=confirm).pack(side="right")

        body = card(dlg, self._t("cleanup_title"))
        body.pack(side="top", fill="both", expand=True, padx=12, pady=(12, 4))
        colored_label(
            body,
            self._t("cleanup_warn", total=self._fmt_bytes(total_bytes), files=total_files),
            WARN,
        )
        txt_frame = tk.Frame(body, bg=CARD)
        txt_frame.pack(fill="both", expand=True, pady=(8, 4))
        txt_rows = min(12, max(6, len(targets) * 3))
        txt = tk.Text(
            txt_frame,
            height=txt_rows,
            bg="#010409",
            fg=TEXT,
            font=FONT_MONO,
            relief="flat",
            wrap="word",
            padx=8,
            pady=6,
        )
        sb = ttk.Scrollbar(txt_frame, command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)
        txt.insert("end", summary)
        txt.configure(state="disabled")

        dlg.update_idletasks()
        sw = dlg.winfo_screenwidth()
        sh = dlg.winfo_screenheight()
        w = min(max(720, dlg.winfo_reqwidth() + 28), max(480, sw - 80))
        h = min(max(560, dlg.winfo_reqheight() + 28), max(400, sh - 100))
        dlg.minsize(min(w, 640), min(h, 480))
        px = self.winfo_rootx() + max(0, (self.winfo_width() - w) // 2)
        py = self.winfo_rooty() + max(0, (self.winfo_height() - h) // 2)
        px = max(0, min(px, sw - w))
        py = max(0, min(py, sh - h))
        dlg.geometry(f"{w}x{h}+{px}+{py}")

    def _warn_other_device(self, info: ops.DeviceInfo) -> None:
        ok = messagebox.askyesno(
            self._t("not_sp8_title"),
            self._t("not_sp8_body", product=info.product or "?"),
            icon="warning",
            default="no",
        )
        self.allow_other_device = bool(ok)
        self.logs.append("step1_prep", f"Non-otter device override: {ok}", "WARN")

    # ------------------------------------------------------------------ download
    def _build_download(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        sf = ScrollFrame(frame)
        sf.pack(fill="both", expand=True)
        c = card(sf.inner, self._t("dl_title"))
        paragraph(c, self._t("dl_intro"))
        row = ttk.Frame(c, style="Card.TFrame")
        row.pack(fill="x", pady=6)
        ttk.Label(row, text=self._t("dl_dest"), style="Card.TLabel").pack(side="left")
        ttk.Entry(row, textvariable=self.work_dir, width=58).pack(side="left", padx=6)
        ttk.Button(row, text=self._t("btn_browse"), command=self._pick_work_dir).pack(side="left")
        row2 = ttk.Frame(c, style="Card.TFrame")
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text=self._t("dl_tag"), style="Card.TLabel").pack(side="left")
        ttk.Entry(row2, textvariable=self.tag_var, width=16).pack(side="left", padx=6)
        r = self.button_row(c)
        self.action(r, self._t("dl_btn"), self.do_download, "Accent.TButton").pack(side="left")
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
            return ops.download_vau7os_release(tag, self.work(), log, progress)

        def done(release):
            supported, reason = ops.vi.read_release_flags(str(self.work()))
            rtag = release.get("tag_name")
            msg = self._t("dl_done_locked_ok" if supported else "dl_done_locked_no", tag=rtag, reason=reason)
            self.download_result.configure(text=msg, fg=OK if supported else WARN)
            messagebox.showinfo(self._t("dl_done_title"), msg)

        self.run_task("download", self._t("dl_title"), fn, done)

    # ------------------------------------------------------------------ install wizard
    def _build_install(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        pill_row = ttk.Frame(frame)
        pill_row.pack(fill="x", pady=(0, 6))
        for sid, label_key in WIZARD_STEP_KEYS:
            lbl = tk.Label(pill_row, text=self._t(label_key), bg=CARD, fg=MUTED, font=FONT_BOLD, padx=12, pady=8, cursor="hand2")
            lbl.pack(side="left", padx=2)
            lbl.bind("<Button-1>", lambda _e, s=sid: self.show_wizard(s))
            self.pills[sid] = lbl
        self.wiz_container = ttk.Frame(frame)
        self.wiz_container.pack(fill="both", expand=True)
        builders = {
            "step1_prep": self._wiz_prep,
            "step2_unlock": self._wiz_unlock,
            "step3_install": self._wiz_install,
            "step4_lock": self._wiz_lock,
            "step5_done": self._wiz_done,
        }
        for sid, _ in WIZARD_STEP_KEYS:
            sf = ScrollFrame(self.wiz_container)
            builders[sid](sf.inner)
            self.wiz_frames[sid] = sf
        self.show_wizard(self.current_wizard)
        return frame

    def show_wizard(self, sid: str) -> None:
        self.current_wizard = sid
        for s, f in self.wiz_frames.items():
            f.pack_forget()
        self.wiz_frames[sid].pack(fill="both", expand=True)
        self._refresh_pills()

    def _set_step_status(self, sid: str, status: str) -> None:
        self.step_status[sid] = status
        self._refresh_pills()

    def _refresh_pills(self) -> None:
        marks = {"pending": "", "running": " \u23f3", "ok": " \u2714", "failed": " \u2716"}
        colors = {"pending": MUTED, "running": WARN, "ok": OK, "failed": DANGER}
        for sid, label_key in WIZARD_STEP_KEYS:
            st = self.step_status[sid]
            self.pills[sid].configure(
                text=self._t(label_key) + marks[st],
                fg=colors[st],
                bg="#2B3441" if self.current_wizard == sid else CARD,
            )

    def _apply_install_mode_state(self) -> None:
        is_debug = self.install_mode.get() == "debug"
        if hasattr(self, "s4_debug_lbl"):
            self.s4_debug_lbl.configure(text=self._t("s4_debug_blocked") if is_debug else "")
        if hasattr(self, "lock_btn") and not self.busy:
            self.lock_btn.configure(state="disabled" if is_debug else "normal")
        if hasattr(self, "audit_btn") and not self.busy:
            self.audit_btn.configure(state="disabled" if is_debug else "normal")

    # Step 1
    def _wiz_prep(self, p: tk.Misc) -> None:
        c = card(p, self._t("s1_title"))
        paragraph(c, self._t("s1_intro"))
        colored_label(c, self._t("s1_how_title"), ACCENT)
        paragraph(c, self._t("s1_how_desc"), muted=True)
        self.tools_lbl = colored_label(c, self._t("s1_tools_unknown"), MUTED)
        self.driver_lbl = colored_label(c, "", WARN, bold=False)
        self.phone_lbl = colored_label(c, self._t("s1_phone_unknown"), MUTED)
        r1 = self.button_row(c)
        self.action(r1, self._t("s1_btn_check"), self.check_device, "Accent.TButton").pack(side="left")
        self.log_button(r1, "step1_prep").pack(side="left", padx=8)
        paragraph(c, self._t("s1_check_hint"), muted=True)

        c2 = card(p, self._t("s1_tools_card"))
        paragraph(c2, self._t("s1_tools_desc"))
        r2 = self.button_row(c2)
        self.action(r2, self._t("s1_btn_auto_tools"), self.do_auto_tools, "Accent.TButton").pack(side="left")
        ttk.Button(r2, text=self._t("s1_btn_manual_tools"), command=lambda: webbrowser.open(ops.PLATFORM_TOOLS_URL)).pack(
            side="left", padx=8
        )
        colored_label(c2, self._t("s1_driver_title"), WARN)
        paragraph(c2, self._t("s1_driver_desc"))
        rd = self.button_row(c2)
        self.action(rd, self._t("s1_btn_driver"), self.do_install_usb_driver, "Accent.TButton").pack(side="left")
        ttk.Button(rd, text=self._t("s1_btn_devmgmt"), command=self.do_open_devmgmt).pack(side="left", padx=8)

        c3 = card(p, self._t("s1_prep_card"))
        self.user_section(c3, self._c("phone_prep"))
        self.tool_section(c3, [self._t("s1_tool_list_1"), self._t("s1_tool_list_2")])
        r = self.button_row(c3)
        self.action(r, self._t("s1_btn_check"), self.check_device, "Accent.TButton").pack(side="left")
        self.log_button(r, "step1_prep").pack(side="left", padx=8)
        ttk.Button(r, text=self._t("btn_next_2"), command=lambda: self.show_wizard("step2_unlock")).pack(side="right")

    def _update_prep_labels(self, tools: dict, info: ops.DeviceInfo) -> None:
        self._refresh_prereq_labels(tools=tools, info=info)

    # Step 2
    def _wiz_unlock(self, p: tk.Misc) -> None:
        c = card(p, self._t("s2_title"))
        paragraph(c, self._t("s2_intro"))
        colored_label(c, self._t("s2_risk_title"), DANGER)
        paragraph(c, self._t("s2_risk_desc"))
        self.unlock_checks = self.user_section(c, [self._t(f"s2_chk_{i}") for i in range(1, 5)])
        self.tool_section(c, [self._t("s2_tool_1"), self._t("s2_tool_2")])
        r = self.button_row(c)
        self.action(r, self._t("s2_btn_unlock"), self.do_unlock, "Danger.TButton").pack(side="left")
        self.action(r, self._t("s2_btn_recheck"), self.recheck_unlock).pack(side="left", padx=8)
        self.log_button(r, "step2_unlock").pack(side="left")
        ttk.Button(r, text=self._t("btn_next_3"), command=lambda: self.show_wizard("step3_install")).pack(side="right")

    def do_unlock(self) -> None:
        if not all(v.get() for v in self.unlock_checks[:3]):
            messagebox.showwarning(self._t("s2_confirm_title"), self._t("s2_warn_checks"))
            return
        if not messagebox.askyesno(self._t("s2_confirm_title"), self._t("s2_confirm_body"), icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked:
                log("Bootloader already unlocked.")
                return info, False
            ops.trigger_bootloader_unlock(info.serial, log)
            return info, True

        def done(result):
            info, triggered = result
            self._set_device(info)
            if triggered:
                messagebox.showinfo(self._t("s2_done_title"), self._t("s2_done_body"))
            else:
                self._set_step_status("step2_unlock", "ok")

        self.run_task("step2_unlock", self._t("s2_btn_unlock"), fn, done)

    def recheck_unlock(self) -> None:
        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            log(self._device_summary(info))
            if info.unlocked is not True:
                raise ops.OperationError("Bootloader is still locked.")
            return info

        self.run_task("step2_unlock", self._t("s2_btn_recheck"), fn, self._set_device)

    # Step 3
    def _wiz_install(self, p: tk.Misc) -> None:
        c = card(p, self._t("s3_title"))
        paragraph(c, self._t("s3_intro"))

        mc = card(p, self._t("s3_mode_card"))
        for val, key in (("production", "s3_mode_prod"), ("debug", "s3_mode_debug")):
            tk.Radiobutton(
                mc,
                text=self._t(key),
                variable=self.install_mode,
                value=val,
                command=self._apply_install_mode_state,
                bg=CARD,
                fg=TEXT,
                selectcolor=BG,
                activebackground=CARD,
                activeforeground=TEXT,
                font=FONT_BOLD if val == "production" else FONT,
            ).pack(anchor="w", pady=1)
        paragraph(mc, self._t("s3_mode_note"), muted=True)
        colored_label(mc, self._t("s3_screen_title"), OK)
        paragraph(mc, self._t("s3_screen_desc"))

        a = card(p, self._t("s3_a_title"))
        self.tool_section(a, [self._t("s3_a_tool_1"), self._t("s3_a_tool_2")])
        self.action(self.button_row(a), self._t("s3_a_btn"), self.do_prep_recovery, "Accent.TButton").pack(side="left")

        b = card(p, self._t("s3_b_title"))
        self.user_section(b, self._c("recovery_steps"))
        self.tool_section(b, [self._t("s3_b_tool_1")])
        self.s3_sideload_lbl = colored_label(b, self._t("s3_sideload_count", count=self.sideloads), ACCENT, bold=False)
        self.action(self.button_row(b), self._t("s3_b_btn"), self.do_sideload, "Accent.TButton").pack(side="left")

        d = card(p, self._t("s3_c_title"))
        self.user_section(d, self._c("post_boot"))
        colored_label(d, self._t("s3_ram_title"), ACCENT)
        paragraph(d, self._t("s3_ram_desc"), muted=True)
        self.action(self.button_row(d), self._t("s3_ram_btn"), self.do_ram_boot).pack(side="left")

        e = card(p, self._t("s3_d_title"))
        paragraph(e, self._t("s3_d_desc"))
        r = self.button_row(e)
        self.action(r, self._t("s3_restore_btn"), self.do_restore_boot).pack(side="left")
        self.action(r, self._t("s3_debug_boot_btn"), self.do_flash_debug_boot).pack(side="left", padx=6)
        self.log_button(r, "step3_install").pack(side="left", padx=6)
        ttk.Button(r, text=self._t("btn_next_4"), command=lambda: self.show_wizard("step4_lock")).pack(side="right")

    def do_prep_recovery(self) -> None:
        def fn(log, progress):
            self.need_files(["boot-usb-debug.img", "vendor_boot-usb-debug.img", "dtbo.img", OTA_NAME])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked is not True:
                raise ops.OperationError("Bootloader must be unlocked first (Step 2).")
            ops.flash_recovery_prep(info.serial, self.work(), log)
            return info

        def done(info):
            self.prep_slot = info.current_slot or "a"
            messagebox.showinfo(self._t("s3_a_title"), self._t("s3_rec_msg"))

        self.run_task("step3_install", self._t("s3_a_btn"), fn, done)

    def do_sideload(self) -> None:
        def fn(log, progress):
            self.need_files([OTA_NAME])
            info = ops.inspect_device(self.device.serial or None, self.verified_otter_serials)
            if info.mode != "sideload":
                raise ops.OperationError("Phone is not in ADB sideload mode.")
            self._device_ok_for_flash(info)
            ops.sideload_zip(info.serial, self.work() / OTA_NAME, log, progress)

        def done(_):
            self.sideloads += 1
            if hasattr(self, "s3_sideload_lbl"):
                self.s3_sideload_lbl.configure(text=self._t("s3_sideload_count", count=self.sideloads), fg=OK if self.sideloads >= 2 else ACCENT)
            messagebox.showinfo(self._t("s3_b_title"), self._t("s3_sideload_msg"))

        self.run_task("step3_install", self._t("s3_b_btn"), fn, done)

    def do_ram_boot(self) -> None:
        def fn(log, progress):
            self.need_files(["boot.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked is not True:
                raise ops.OperationError("RAM boot requires an unlocked bootloader.")
            ops.ram_boot_test(info.serial, self.work() / "boot.img", log)

        self.run_task("step3_install", self._t("s3_ram_btn"), fn, lambda _: messagebox.showinfo("RAM-Boot", self._t("s3_ram_msg")))

    def do_restore_boot(self) -> None:
        if self.sideloads < 2 and not messagebox.askyesno(
            self._t("s3_restore_warn_title"), self._t("s3_restore_warn_body"), icon="warning", default="no"
        ):
            return

        def fn(log, progress):
            self.need_files(["boot.img", "vendor_boot.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            slot = self.prep_slot or info.current_slot or "a"
            ops.restore_slot_production_boot(info.serial, slot, self.work(), log)

        self.run_task("step3_install", self._t("s3_restore_btn"), fn, lambda _: messagebox.showinfo("OK", self._t("s3_restore_done")))

    def do_flash_debug_boot(self) -> None:
        def fn(log, progress):
            self.need_files(["boot-usb-debug.img", "vendor_boot-usb-debug.img"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            ops.flash_debug_boot(info.serial, info.current_slot or "a", self.work(), log)

        self.run_task("step3_install", self._t("s3_debug_boot_btn"), fn, lambda _: messagebox.showinfo("OK", self._t("s3_debug_done")))

    # Step 4
    def _wiz_lock(self, p: tk.Misc) -> None:
        c = card(p, self._t("s4_title"))
        paragraph(c, self._t("s4_intro"))
        self.s4_debug_lbl = colored_label(c, "", DANGER)
        colored_label(c, self._t("s4_risk_title"), DANGER)
        paragraph(c, self._t("s4_risk_desc"))
        self.lock_checks = self.user_section(c, [self._t(f"s4_chk_{i}") for i in range(1, 5)])
        r = self.button_row(c)
        self.audit_btn = self.action(r, self._t("s4_btn_audit"), self.do_audit, "Accent.TButton")
        self.audit_btn.pack(side="left")
        self.lock_btn = self.action(r, self._t("s4_btn_lock"), self.do_lock, "Danger.TButton")
        self.lock_btn.pack(side="left", padx=8)
        self.log_button(r, "step4_lock").pack(side="left")

        self.audit_tree = ttk.Treeview(c, columns=("ok", "detail"), height=8)
        self.audit_tree.heading("#0", text=self._t("s4_col_check"))
        self.audit_tree.heading("ok", text=self._t("s4_col_result"))
        self.audit_tree.heading("detail", text=self._t("s4_col_detail"))
        self.audit_tree.column("#0", width=270)
        self.audit_tree.column("ok", width=80, anchor="center")
        self.audit_tree.column("detail", width=420)
        self.audit_tree.pack(fill="x", pady=8)

        c2 = card(p, self._t("s4_after_title"))
        paragraph(c2, self._t("s4_after_desc"))
        ttk.Button(c2, text=self._t("btn_next_5"), command=lambda: self.show_wizard("step5_done")).pack(anchor="e")

    def do_audit(self) -> None:
        if self.install_mode.get() == "debug":
            messagebox.showwarning(self._t("s4_audit_fail_title"), self._t("s4_debug_blocked"))
            return

        def fn(log, progress):
            self.need_files(["vbmeta.img", "vbmeta_system.img", "avb_custom_key.bin", OTA_NAME, "release_flags.json"])
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            return ops.run_prelock_audit(info.serial, self.work(), log)

        def done(rows):
            self.audit_tree.delete(*self.audit_tree.get_children())
            for name, ok, detail in rows:
                self.audit_tree.insert("", "end", text=name, values=("OK" if ok else "FAIL", detail))
            self.audit_ok = all(ok for _, ok, _ in rows)
            if not self.audit_ok:
                messagebox.showwarning(self._t("s4_audit_fail_title"), self._t("s4_audit_fail_body"))

        self.run_task("step4_lock", self._t("s4_btn_audit"), fn, done)

    def do_lock(self) -> None:
        if self.install_mode.get() == "debug":
            messagebox.showwarning(self._t("s4_audit_fail_title"), self._t("s4_debug_blocked"))
            return
        if not self.audit_ok:
            messagebox.showwarning(self._t("s4_audit_fail_title"), self._t("s4_need_audit"))
            return
        if not all(v.get() for v in self.lock_checks[:3]):
            messagebox.showwarning(self._t("s4_lock_prompt_title"), self._t("s2_warn_checks"))
            return
        if simpledialog.askstring(self._t("s4_lock_prompt_title"), self._t("s4_lock_prompt_body"), parent=self) != "LOCK":
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            return ops.execute_gated_lock(info.serial, self.work(), log)

        self.run_task(
            "step4_lock",
            self._t("s4_btn_lock"),
            fn,
            lambda fp: messagebox.showinfo(self._t("s4_lock_done_title"), self._t("s4_lock_done_body", fp=fp[:16] + "...")),
        )

    # Step 5
    def _wiz_done(self, p: tk.Misc) -> None:
        c = card(p, "\U0001F389 " + self._t("s5_title"))
        paragraph(c, self._t("s5_intro"))
        c2 = card(p, self._t("s5_apps_title"))
        for name, desc in self._c("apps"):
            paragraph(c2, f"\u2022 {name}: {desc}")
        c3 = card(p, self._t("s5_next_title"))
        for i, step in enumerate(self._c("next_steps"), 1):
            paragraph(c3, f"{i}. {step}")
        r = self.button_row(c3)
        ttk.Button(r, text=self._t("s5_open_wiki"), command=lambda: self.show_section("wiki")).pack(side="left")
        ttk.Button(r, text=self._t("s5_open_sd"), command=lambda: self.show_section("sd")).pack(side="left", padx=8)
        self.log_button(r, "step5_done").pack(side="left")

    # ------------------------------------------------------------------ Uninstall VAU7OS (Optional) 4-step wizard
    def _build_shiftos(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        pill_row = ttk.Frame(frame)
        pill_row.pack(fill="x", pady=(0, 4))
        for sid, label_key in UNINSTALL_STEP_KEYS:
            lbl = tk.Label(
                pill_row,
                text=self._t(label_key),
                bg=CARD,
                fg=MUTED,
                font=FONT_BOLD,
                padx=12,
                pady=8,
                cursor="hand2",
            )
            lbl.pack(side="left", padx=2)
            lbl.bind("<Button-1>", lambda _e, s=sid: self.show_uninstall_step(s))
            self.uninstall_pills[sid] = lbl

        legend = ttk.Label(frame, text=self._t("un_color_legend"), foreground=MUTED, font=FONT)
        legend.pack(anchor="w", padx=4, pady=(0, 4))

        self.uninstall_container = ttk.Frame(frame)
        self.uninstall_container.pack(fill="both", expand=True)
        builders = {
            "un_step1": self._un_choose_rom,
            "un_step2": self._un_unlock_key,
            "un_step3": self._un_flash_rom,
            "un_step4": self._un_reset_lock,
        }
        for sid, _ in UNINSTALL_STEP_KEYS:
            sf = ScrollFrame(self.uninstall_container)
            builders[sid](sf.inner)
            self.uninstall_frames[sid] = sf
        self.show_uninstall_step(self.current_uninstall)
        return frame

    def show_uninstall_step(self, sid: str) -> None:
        self.current_uninstall = sid
        for s, f in self.uninstall_frames.items():
            f.pack_forget()
        self.uninstall_frames[sid].pack(fill="both", expand=True)
        self._refresh_uninstall_pills()
        self._apply_uninstall_source_state()

    def _set_uninstall_status(self, sid: str, status: str) -> None:
        self.uninstall_status[sid] = status
        if sid in self.uninstall_pills:
            self._refresh_uninstall_pills()

    def _refresh_uninstall_pills(self) -> None:
        marks = {"pending": "", "running": " \u23f3", "ok": " \u2714", "failed": " \u2716"}
        colors = {"pending": MUTED, "running": WARN, "ok": OK, "failed": DANGER}
        for sid, label_key in UNINSTALL_STEP_KEYS:
            st = self.uninstall_status[sid]
            self.uninstall_pills[sid].configure(
                text=self._t(label_key) + marks[st],
                fg=colors[st],
                bg="#2B3441" if self.current_uninstall == sid else CARD,
            )

    def _run_uninstall_task(self, pill_id: str, title: str, fn, on_success=None) -> None:
        if self.busy:
            messagebox.showinfo(self._t("please_wait_title"), self._t("please_wait_msg"))
            return
        self._set_uninstall_status(pill_id, "running")

        def wrapped(log, progress):
            try:
                res = fn(log, progress)
                self.ui_queue.put(("uninstall_status", pill_id, "ok"))
                return res
            except Exception:
                self.ui_queue.put(("uninstall_status", pill_id, "failed"))
                raise

        self.run_task("shiftos_restore", title, wrapped, on_success)

    def _un_choose_rom(self, p: tk.Misc) -> None:
        pre = card(p, self._t("un_prereq_title"))
        paragraph(pre, self._t("un_prereq_intro"), muted=True)
        self.un_tools_lbl = colored_label(pre, self._t("s1_tools_unknown"), MUTED)
        self.un_driver_lbl = colored_label(pre, "", WARN, bold=False)
        self.un_phone_lbl = colored_label(pre, self._t("s1_phone_unknown"), MUTED)
        self.un_prereq_checks = self.checklist(pre, [self._t(f"un_prereq_chk_{i}") for i in range(1, 4)])
        rp = self.button_row(pre)
        self.action(rp, self._t("s1_btn_auto_tools"), self.do_auto_tools, "Accent.TButton").pack(side="left")
        self.action(rp, self._t("s1_btn_driver"), self.do_install_usb_driver, "Accent.TButton").pack(side="left", padx=6)
        ttk.Button(rp, text=self._t("s1_btn_devmgmt"), command=self.do_open_devmgmt).pack(side="left")
        self.action(rp, self._t("s1_btn_check"), self.check_device).pack(side="left", padx=6)

        c = card(p, self._t("un_s1_title"))
        paragraph(c, self._t("sh_intro"))
        paragraph(c, self._t("un_s1_intro"), muted=True)
        self.un_rom_summary_lbl = colored_label(c, self._t("un_s1_no_rom"), MUTED)

        # Option A: Official ShiftOS-L / ShiftOS-G
        ca = card(p)
        tk.Radiobutton(
            ca,
            text=self._t("un_src_shiftos"),
            variable=self.rom_source,
            value="shiftos",
            command=self._apply_uninstall_source_state,
            bg=CARD,
            fg=TEXT,
            selectcolor=BG,
            activebackground=CARD,
            activeforeground=TEXT,
            font=FONT_BOLD,
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))
        self.tool_section(ca, [self._t("un_s1_tool_1"), self._t("un_s1_tool_2")])
        self.shiftos_combo = ttk.Combobox(ca, state="readonly", width=78)
        self.shiftos_combo.pack(anchor="w", fill="x", pady=6)
        if self.shiftos_builds:
            self.shiftos_combo["values"] = [f"{b.label}  ({b.filename})" for b in self.shiftos_builds]
            idx = max(0, min(self.selected_shiftos_idx, len(self.shiftos_builds) - 1))
            self.shiftos_combo.current(idx)
        self.shiftos_combo.bind("<<ComboboxSelected>>", self._on_shiftos_selected)
        ra = self.button_row(ca)
        self.un_fetch_btn = self.action(ra, self._t("sh_btn_fetch"), self.do_fetch_shiftos, "Accent.TButton")
        self.un_fetch_btn.pack(side="left")
        self.un_dl_btn = self.action(ra, self._t("sh_btn_dl"), self.do_download_shiftos)
        self.un_dl_btn.pack(side="left", padx=8)

        # Option B: Any local compatible ROM ZIP
        cb = card(p)
        tk.Radiobutton(
            cb,
            text=self._t("un_src_custom"),
            variable=self.rom_source,
            value="custom",
            command=self._apply_uninstall_source_state,
            bg=CARD,
            fg=TEXT,
            selectcolor=BG,
            activebackground=CARD,
            activeforeground=TEXT,
            font=FONT_BOLD,
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))
        row_b = ttk.Frame(cb, style="Card.TFrame")
        row_b.pack(fill="x", pady=6)
        ttk.Label(row_b, text=self._t("un_s1_custom_lbl"), style="Card.TLabel").pack(side="left")
        self.un_custom_entry = ttk.Entry(row_b, textvariable=self.custom_rom_zip)
        self.un_custom_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.un_browse_btn = ttk.Button(row_b, text=self._t("btn_browse"), command=self._pick_custom_rom_zip)
        self.un_browse_btn.pack(side="left")
        paragraph(cb, self._t("un_s1_custom_hint"), muted=True)

        nav = self.button_row(card(p))
        self.log_button(nav, "shiftos_restore").pack(side="left")
        ttk.Button(nav, text=self._t("un_next_2"), command=lambda: self.show_uninstall_step("un_step2")).pack(side="right")

    def _un_unlock_key(self, p: tk.Misc) -> None:
        c = card(p, self._t("un_s2_title"))
        paragraph(c, self._t("un_s2_intro"))
        self.user_section(c, [self._t(f"un_s2_chk_{i}") for i in range(1, 4)])
        self.tool_section(c, [self._t(f"un_s2_tool_{i}") for i in range(1, 4)])
        self.un_s2_status_lbl = colored_label(c, "", MUTED, bold=False)
        r = self.button_row(c)
        self.action(r, self._t("un_s2_btn_check"), self.do_uninstall_check_device).pack(side="left")
        self.action(r, self._t("un_s2_btn_unlock"), self.do_uninstall_unlock, "Danger.TButton").pack(side="left", padx=8)
        self.action(r, self._t("un_s2_btn_erase_key"), self.do_erase_avb_key, "Warn.TButton").pack(side="left")
        nav = self.button_row(card(p))
        self.log_button(nav, "shiftos_restore").pack(side="left")
        ttk.Button(nav, text=self._t("un_next_3"), command=lambda: self.show_uninstall_step("un_step3")).pack(side="right")

    def _un_flash_rom(self, p: tk.Misc) -> None:
        c = card(p, self._t("un_s3_title"))
        paragraph(c, self._t("un_s3_intro"))
        self.un_s3_rom_lbl = colored_label(c, self._t("un_s1_no_rom"), ACCENT)
        self.un_s3_custom_warn_lbl = colored_label(c, "", WARN, bold=False)

        ca = card(p, self._t("un_s3_a_title"))
        self.tool_section(ca, [self._t("un_s3_a_tool_new")])
        self.action(self.button_row(ca), self._t("un_s3_a_btn"), self.do_prep_recovery_shiftos, "Accent.TButton").pack(
            side="left"
        )

        cb = card(p, self._t("un_s3_b_title"))
        self.user_section(cb, [self._t(f"un_s3_b_chk_{i}") for i in range(1, 5)])
        self.tool_section(cb, [self._t("un_s3_b_tool")])
        colored_label(cb, self._t("sh_screen_title"), OK)
        paragraph(cb, self._t("sh_screen_desc"))
        rb = self.button_row(cb)
        self.action(rb, self._t("un_s3_b_btn"), self.do_shiftos_sideload, "Accent.TButton").pack(side="left")
        self.log_button(rb, "shiftos_restore").pack(side="left", padx=8)
        ttk.Button(rb, text=self._t("un_next_4"), command=lambda: self.show_uninstall_step("un_step4")).pack(side="right")

    def _un_reset_lock(self, p: tk.Misc) -> None:
        c = card(p, self._t("un_s4_title"))
        paragraph(c, self._t("un_s4_intro"))

        ca = card(p, self._t("un_s4_wipe_title"))
        paragraph(ca, self._t("un_s4_wipe_desc"))
        self.action(self.button_row(ca), self._t("sh_btn_wipe"), self.do_factory_reset, "Danger.TButton").pack(side="left")

        cb = card(p, self._t("un_s4_lock_title"))
        paragraph(cb, self._t("un_s4_lock_desc"))
        self.un_s4_custom_warn_lbl = colored_label(cb, "", DANGER)
        self.un_relock_checks = self.user_section(cb, [self._t(f"un_s4_chk_{i}") for i in range(1, 4)])
        rb = self.button_row(cb)
        self.action(rb, self._t("sh_btn_relock"), self.do_shiftos_relock, "Danger.TButton").pack(side="left")
        self.log_button(rb, "shiftos_restore").pack(side="left", padx=8)

    def _on_shiftos_selected(self, _event=None) -> None:
        if hasattr(self, "shiftos_combo"):
            idx = self.shiftos_combo.current()
            if idx >= 0:
                self.selected_shiftos_idx = idx
        self._apply_uninstall_source_state()

    def _pick_custom_rom_zip(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("un_s1_pick_title"),
            filetypes=[("ROM OTA ZIP", "*.zip"), ("All files", "*.*")],
        )
        if path:
            self.custom_rom_zip.set(path)
            self.rom_source.set("custom")
            self._apply_uninstall_source_state()

    def _uninstall_summary_text(self) -> tuple[str, str]:
        if self.rom_source.get() == "custom":
            raw = self.custom_rom_zip.get().strip()
            if raw and Path(raw).exists():
                return self._t("un_s1_selected_custom", path=raw), OK
            if raw:
                return self._t("un_s1_selected_custom", path=raw), WARN
            return self._t("un_s1_no_rom"), MUTED
        if self.shiftos_builds and 0 <= self.selected_shiftos_idx < len(self.shiftos_builds):
            b = self.shiftos_builds[self.selected_shiftos_idx]
            ready = (self._shiftos_dir() / b.filename).exists()
            st = self._t("un_s1_dl_ok" if ready else "un_s1_dl_no")
            return self._t("un_s1_selected_shiftos", label=b.label, status=st), OK if ready else WARN
        return self._t("un_s1_no_rom"), MUTED

    def _apply_uninstall_source_state(self) -> None:
        is_custom = self.rom_source.get() == "custom"
        summary, color = self._uninstall_summary_text()
        if hasattr(self, "un_rom_summary_lbl"):
            self.un_rom_summary_lbl.configure(text=summary, fg=color)
        if hasattr(self, "un_s3_rom_lbl"):
            self.un_s3_rom_lbl.configure(text=summary, fg=color if color != MUTED else ACCENT)
        if hasattr(self, "un_s3_custom_warn_lbl"):
            self.un_s3_custom_warn_lbl.configure(text=self._t("un_s3_custom_warn") if is_custom else "")
        if hasattr(self, "un_s4_custom_warn_lbl"):
            self.un_s4_custom_warn_lbl.configure(text=self._t("un_s4_custom_lock_warn") if is_custom else "")
        if hasattr(self, "shiftos_combo"):
            self.shiftos_combo.configure(state="disabled" if is_custom else "readonly")
        if hasattr(self, "un_fetch_btn") and not self.busy:
            self.un_fetch_btn.configure(state="disabled" if is_custom else "normal")
        if hasattr(self, "un_dl_btn") and not self.busy:
            self.un_dl_btn.configure(state="disabled" if is_custom else "normal")
        if hasattr(self, "un_custom_entry"):
            self.un_custom_entry.configure(state="normal" if is_custom else "disabled")
        if hasattr(self, "un_browse_btn"):
            self.un_browse_btn.configure(state="normal" if is_custom else "disabled")

    def _selected_build(self):
        idx = self.shiftos_combo.current() if hasattr(self, "shiftos_combo") else self.selected_shiftos_idx
        if idx < 0 or idx >= len(self.shiftos_builds):
            raise ops.OperationError("Load and select a ShiftOS build first.")
        self.selected_shiftos_idx = idx
        return self.shiftos_builds[idx]

    def _resolve_uninstall_zip(self) -> tuple[Path, bool]:
        if self.rom_source.get() == "custom":
            raw = self.custom_rom_zip.get().strip()
            if not raw:
                raise ops.OperationError("Select a local ROM ZIP file in Step 1 first.")
            zip_path = Path(raw)
            if not zip_path.exists():
                raise ops.OperationError(f"Selected ROM ZIP not found: {zip_path}")
            return zip_path, True
        build = self._selected_build()
        zip_path = self._shiftos_dir() / build.filename
        if not zip_path.exists():
            raise ops.OperationError("Download the selected ShiftOS build in Step 1 first.")
        return zip_path, False

    def _shiftos_dir(self) -> Path:
        return Path.home() / ".vau7os" / "downloads" / "shiftos"

    def do_fetch_shiftos(self) -> None:
        def fn(log, progress):
            builds = shiftos_restore.fetch_shiftos_builds()
            log(f"Found {len(builds)} builds.")
            return builds

        def done(builds):
            self.shiftos_builds = builds
            self.selected_shiftos_idx = 0
            self.shiftos_combo["values"] = [f"{b.label}  ({b.filename})" for b in builds]
            if builds:
                self.shiftos_combo.current(0)
            self._apply_uninstall_source_state()

        self._run_uninstall_task("un_step1", self._t("sh_btn_fetch"), fn, done)

    def do_download_shiftos(self) -> None:
        def done(p):
            self._apply_uninstall_source_state()
            messagebox.showinfo("OK", str(p))

        self._run_uninstall_task(
            "un_step1",
            self._t("sh_btn_dl"),
            lambda log, prog: shiftos_restore.download_shiftos_build(self._selected_build(), self._shiftos_dir(), log, prog),
            done,
        )

    def do_uninstall_check_device(self) -> None:
        def fn(log, progress):
            info = ops.inspect_device(self.device.serial or None, self.verified_otter_serials)
            log(self._device_summary(info))
            if info.driver_hint:
                log(info.driver_hint, "WARN")
            return info

        def done(info):
            if info.mode == "sideload" and not info.product and info.serial not in self.verified_otter_serials:
                if messagebox.askyesno(
                    self._t("sideload_verify_title"),
                    self._t("sideload_verify_body", serial=info.serial),
                    icon="question",
                ):
                    self.verified_otter_serials.add(info.serial)
                    info.product = ops.EXPECTED_PRODUCT
                    info.verified_via_session = True
            self._set_device(info)
            if hasattr(self, "un_s2_status_lbl"):
                color = MUTED if info.mode == "none" else (OK if info.is_shiftphone8 else DANGER)
                self.un_s2_status_lbl.configure(
                    text=self._t("un_s2_check_result", summary=self._device_summary(info)), fg=color
                )

        self._run_uninstall_task("un_step2", self._t("un_s2_btn_check"), fn, done)

    def do_uninstall_unlock(self) -> None:
        if not messagebox.askyesno(self._t("s2_confirm_title"), self._t("s2_confirm_body"), icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            if info.unlocked:
                log("Bootloader already unlocked.")
                return info, False
            ops.trigger_bootloader_unlock(info.serial, log)
            return info, True

        def done(result):
            info, triggered = result
            self._set_device(info)
            if triggered:
                messagebox.showinfo(self._t("s2_done_title"), self._t("s2_done_body"))
            else:
                messagebox.showinfo(self._t("un_s2_btn_unlock"), self._t("un_s2_already_unlocked"))

        self._run_uninstall_task("un_step2", self._t("un_s2_btn_unlock"), fn, done)

    def do_factory_reset(self) -> None:
        if not messagebox.askyesno(self._t("sh_btn_wipe"), self._t("sh_wipe_confirm"), icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            shiftos_restore.factory_reset_fastboot(info.serial, log)

        self._run_uninstall_task("un_step4", self._t("sh_btn_wipe"), fn, lambda _: messagebox.showinfo("OK", self._t("sh_wipe_done")))

    def do_erase_avb_key(self) -> None:
        if not messagebox.askyesno(self._t("sh_btn_erase_key"), self._t("sh_erase_confirm"), icon="warning"):
            return

        def fn(log, progress):
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            shiftos_restore.erase_vau7os_avb_key(info.serial, log)

        self._run_uninstall_task(
            "un_step2", self._t("sh_btn_erase_key"), fn, lambda _: messagebox.showinfo("OK", self._t("sh_erase_done"))
        )

    def do_prep_recovery_shiftos(self) -> None:
        def fn(log, progress):
            zip_path, _ = self._resolve_uninstall_zip()
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            ops.flash_uninstall_recovery_prep(info.serial, zip_path, self.work(), log)

        self._run_uninstall_task(
            "un_step3", self._t("un_s3_a_btn"), fn, lambda _: messagebox.showinfo(self._t("un_s3_a_title"), self._t("un_s3_rec_msg"))
        )

    def do_shiftos_sideload(self) -> None:
        def fn(log, progress):
            zip_path, is_custom = self._resolve_uninstall_zip()
            log(f"ROM source: {'local custom ZIP' if is_custom else 'official ShiftOS'} -> {zip_path}")
            info = ops.inspect_device(self.device.serial or None, self.verified_otter_serials)
            if info.mode != "sideload":
                raise ops.OperationError("Phone is not in ADB sideload mode.")
            self._device_ok_for_flash(info)
            shiftos_restore.sideload_shiftos_ota(info.serial, zip_path, log, progress)

        self._run_uninstall_task(
            "un_step3",
            self._t("un_s3_b_btn"),
            fn,
            lambda _: messagebox.showinfo(self._t("un_s3_b_title"), self._t("un_s3_sideload_done")),
        )

    def do_shiftos_relock(self) -> None:
        if hasattr(self, "un_relock_checks") and not all(v.get() for v in self.un_relock_checks):
            messagebox.showwarning(self._t("sh_btn_relock"), self._t("un_s4_need_checks"))
            return
        if self.rom_source.get() == "custom":
            if not messagebox.askyesno(
                self._t("sh_btn_relock"), self._t("un_s4_custom_lock_warn"), icon="warning", default="no"
            ):
                return
        if simpledialog.askstring(self._t("sh_btn_relock"), self._t("sh_relock_confirm"), parent=self) != "LOCK":
            return

        def fn(log, progress):
            zip_path, is_custom = self._resolve_uninstall_zip()
            log(f"Re-lock target ROM: {'local ZIP' if is_custom else 'official ShiftOS'} -> {zip_path}")
            info = ops.ensure_fastboot(self.device.serial or None, log)
            self._device_ok_for_flash(info)
            shiftos_restore.relock_stock_bootloader(info.serial, zip_path, log)

        self._run_uninstall_task(
            "un_step4", self._t("sh_btn_relock"), fn, lambda _: messagebox.showinfo("OK", self._t("sh_relock_done"))
        )

    # ------------------------------------------------------------------ SD card
    def _build_sd(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        sf = ScrollFrame(frame)
        sf.pack(fill="both", expand=True)
        c = card(sf.inner, self._t("sd_title"))
        paragraph(c, self._t("sd_intro"))
        row = ttk.Frame(c, style="Card.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=self._t("sd_target"), style="Card.TLabel").pack(side="left")
        self.sd_combo = ttk.Combobox(row, textvariable=self.sd_target, width=48)
        self.sd_combo.pack(side="left", padx=6)
        ttk.Button(row, text=self._t("sd_scan"), command=self.refresh_drives).pack(side="left")
        ttk.Button(row, text=self._t("btn_browse"), command=self._pick_sd_dir).pack(side="left", padx=6)
        row2 = ttk.Frame(c, style="Card.TFrame")
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text=self._t("sd_bundle_name"), style="Card.TLabel").pack(side="left")
        ttk.Entry(row2, textvariable=self.sd_name, width=40).pack(side="left", padx=6)
        tk.Checkbutton(
            c,
            text=self._t("sd_copy_key"),
            variable=self.sd_copy_key,
            bg=CARD,
            fg=TEXT,
            selectcolor=BG,
            activebackground=CARD,
            activeforeground=TEXT,
        ).pack(anchor="w")

        packs = card(sf.inner, self._t("sd_packs_card"))
        paragraph(packs, self._t("sd_packs_desc"), muted=True)
        paragraph(packs, self._t("sd_packs_model_note"), muted=True)
        rp = self.button_row(packs)
        self.action(rp, self._t("sd_btn_collabora"), self.do_download_collabora, "Accent.TButton").pack(side="left")
        rp2 = self.button_row(packs)
        self.action(rp2, self._t("sd_btn_rtranslator"), lambda: self.do_download_github_pack(
            "niedev/RTranslator", "nie.translator.rtranslator", ("arm64",), "RTranslator"
        )).pack(side="left")
        self.action(rp2, self._t("sd_btn_offline_translator"), lambda: self.do_download_github_pack(
            "DavidVentura/offline-translator", "dev.davidv.translator", ("arm64", "universal"), "offline-translator"
        )).pack(side="left", padx=8)

        a = card(sf.inner, self._t("sd_apps_card"))
        self.apk_list = tk.Listbox(
            a,
            height=5,
            bg=CARD_ALT_LIST,
            fg=TEXT,
            font=FONT_MONO,
            selectbackground=ACCENT,
            selectforeground="#001B1A",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            relief="flat",
        )
        self.apk_list.pack(fill="x")
        for item in self.sd_apks:
            self.apk_list.insert("end", f"{item['path'].name}  [{item['package'] or '-'}]  {'mandatory' if item['mandatory'] else 'optional'}")
        r = self.button_row(a)
        ttk.Button(r, text=self._t("sd_add_apk"), command=self.add_apk).pack(side="left")
        ttk.Button(r, text=self._t("sd_remove"), command=lambda: self._remove_selected(self.apk_list, self.sd_apks)).pack(side="left", padx=6)

        f = card(sf.inner, self._t("sd_files_card"))
        self.file_list = tk.Listbox(
            f,
            height=5,
            bg=CARD_ALT_LIST,
            fg=TEXT,
            font=FONT_MONO,
            selectbackground=ACCENT,
            selectforeground="#001B1A",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            relief="flat",
        )
        self.file_list.pack(fill="x")
        for item in self.sd_files:
            self.file_list.insert("end", f"{item['path'].name} -> {item['target_path']}")
        r = self.button_row(f)
        ttk.Button(r, text=self._t("sd_add_file"), command=self.add_file).pack(side="left")
        ttk.Button(r, text=self._t("sd_add_dir"), command=lambda: self.add_file(True)).pack(side="left", padx=6)
        ttk.Button(r, text=self._t("sd_remove"), command=lambda: self._remove_selected(self.file_list, self.sd_files)).pack(side="left")

        r = self.button_row(card(sf.inner))
        self.action(r, self._t("sd_build"), self.do_build_sd, "Accent.TButton").pack(side="left")
        self.log_button(r, "sd_prep").pack(side="left", padx=8)
        return frame

    def refresh_drives(self) -> None:
        drives = sd_preparer.detect_removable_drives()
        self.sd_combo["values"] = drives
        if drives and not self.sd_target.get():
            self.sd_target.set(drives[0])
        self.logs.append("sd_prep", f"Removable drives: {drives or 'none found'}")

    def _pick_sd_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.sd_target.set(path)

    def _remove_selected(self, listbox: tk.Listbox, store: list) -> None:
        for idx in reversed(listbox.curselection()):
            listbox.delete(idx)
            del store[idx]

    def add_apk(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Android APK", "*.apk")])
        if not path:
            return
        pkg = simpledialog.askstring("APK", self._t("sd_pkg_prompt"), parent=self) or ""
        mandatory = messagebox.askyesno("APK", self._t("sd_mandatory_prompt"))
        self.sd_apks.append({"path": Path(path), "package": pkg.strip(), "mandatory": mandatory})
        self.apk_list.insert("end", f"{Path(path).name}  [{pkg or '-'}]  {'mandatory' if mandatory else 'optional'}")

    def add_file(self, directory: bool = False) -> None:
        path = filedialog.askdirectory() if directory else filedialog.askopenfilename()
        if not path:
            return
        target = simpledialog.askstring("Target", self._t("sd_target_prompt"), parent=self)
        if not target or not target.startswith("/"):
            messagebox.showwarning("Target", self._t("sd_invalid_target"))
            return
        self.sd_files.append({"path": Path(path), "target_path": target, "overwrite": True})
        self.file_list.insert("end", f"{Path(path).name} -> {target}")

    def do_download_collabora(self) -> None:
        dest = Path.home() / ".vau7os" / "downloads" / "sd_packs"

        def fn(log, progress):
            return sd_preparer.download_collabora_fdroid_apk(dest, log, progress)

        def done(result):
            apk_path, pkg = result
            if not any(item["package"] == pkg and item["path"] == apk_path for item in self.sd_apks):
                self.sd_apks.append({"path": apk_path, "package": pkg, "mandatory": False})
                self.apk_list.insert("end", f"{apk_path.name}  [{pkg}]  optional")
            messagebox.showinfo("OK", self._t("sd_collabora_done", path=apk_path))

        self.run_task("sd_prep", self._t("sd_btn_collabora"), fn, done)

    def do_download_github_pack(
        self, repo: str, pkg: str, prefer_substrings: tuple[str, ...], display_name: str
    ) -> None:
        dest = Path.home() / ".vau7os" / "downloads" / "sd_packs"

        def fn(log, progress):
            return sd_preparer.download_github_release_apk(repo, pkg, prefer_substrings, dest, log, progress)

        def done(result):
            apk_path, resolved_pkg = result
            if not any(item["package"] == resolved_pkg and item["path"] == apk_path for item in self.sd_apks):
                self.sd_apks.append({"path": apk_path, "package": resolved_pkg, "mandatory": False})
                self.apk_list.insert("end", f"{apk_path.name}  [{resolved_pkg}]  optional")
            messagebox.showinfo("OK", self._t("sd_pack_added", name=display_name, path=apk_path))

        self.run_task("sd_prep", f"{display_name} ({repo})", fn, done)

    def do_build_sd(self) -> None:
        target = self.sd_target.get().strip()
        if not target:
            messagebox.showwarning("SD", self._t("sd_missing_target"))
            return
        if not self.sd_apks and not self.sd_files:
            messagebox.showwarning("SD", self._t("sd_empty"))
            return

        def fn(log, progress):
            extras = []
            if self.sd_copy_key.get() and (self.work() / "avb_custom_key.bin").exists():
                extras.append(self.work() / "avb_custom_key.bin")
            return sd_preparer.build_sd_provisioning_bundle(
                Path(target), self.sd_name.get(), self.sd_apks, self.sd_files, log, progress, extras
            )

        self.run_task("sd_prep", self._t("sd_build"), fn, lambda p: messagebox.showinfo("OK", self._t("sd_done", path=p)))

    # ------------------------------------------------------------------ wiki
    def _build_wiki(self) -> tk.Misc:
        frame = ttk.Frame(self.content)
        nb = ttk.Notebook(frame)
        nb.pack(fill="both", expand=True)

        overview = ScrollFrame(nb)
        nb.add(overview, text=self._t("wiki_tab_overview"))
        c = card(overview.inner, self._t("wiki_what_title"))
        paragraph(c, self._t("wiki_what_desc"))
        c = card(overview.inner, self._t("wiki_steps_title"))
        paragraph(c, self._t("wiki_steps_list"))
        c = card(overview.inner, self._t("wiki_faq_title"))
        for q, a in self._c("faq"):
            colored_label(c, q, ACCENT)
            paragraph(c, a)

        gloss = ttk.Frame(nb)
        nb.add(gloss, text=self._t("wiki_tab_glossary"))
        bar = ttk.Frame(gloss)
        bar.pack(fill="x", padx=8, pady=6)
        ttk.Label(bar, text=self._t("wiki_search")).pack(side="left")
        ttk.Entry(bar, textvariable=self.gloss_query, width=40).pack(side="left", padx=6)
        self.gloss_text = tk.Text(
            gloss,
            bg=CARD,
            fg=TEXT,
            font=FONT,
            wrap="word",
            state="disabled",
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            relief="flat",
        )
        self.gloss_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.gloss_text.tag_configure("term", foreground=ACCENT, font=FONT_BOLD)
        self.gloss_query.trace_add("write", lambda *_: self._render_glossary())
        self._render_glossary()

        post = ScrollFrame(nb)
        nb.add(post, text=self._t("wiki_tab_post"))
        c = card(post.inner, self._t("s5_apps_title"))
        for name, desc in self._c("apps"):
            paragraph(c, f"\u2022 {name}: {desc}")
        c = card(post.inner, self._t("s5_next_title"))
        for i, step in enumerate(self._c("next_steps"), 1):
            paragraph(c, f"{i}. {step}")
        return frame

    def _render_glossary(self) -> None:
        self.gloss_text.configure(state="normal")
        self.gloss_text.delete("1.0", "end")
        for term, desc in wiki_content.search_glossary(self.gloss_query.get(), self.lang):
            self.gloss_text.insert("end", term + "\n", "term")
            self.gloss_text.insert("end", desc + "\n\n")
        self.gloss_text.configure(state="disabled")


def main() -> None:
    Vau7OsInstallerApp().mainloop()
