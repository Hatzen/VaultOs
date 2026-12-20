"""Shared Tk widgets and theme for the VaultOs GUI."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, ttk

from .i18n import step_label, tr
from .log_store import StepLogStore

BG = "#0D1117"
CARD = "#161B22"
CARD_ALT = "#1F2630"
ACCENT = "#00D4C8"
OK = "#2EA043"
WARN = "#D29922"
DANGER = "#F85149"
TEXT = "#E6EDF3"
MUTED = "#8B949E"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_H1 = ("Segoe UI", 16, "bold")
FONT_H2 = ("Segoe UI", 12, "bold")
FONT_MONO = ("Consolas", 9)


def apply_theme(root: tk.Misc) -> ttk.Style:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    root.configure(bg=BG)
    style.configure(".", background=BG, foreground=TEXT, font=FONT)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)
    style.configure("Muted.TLabel", background=CARD, foreground=MUTED)
    style.configure("H1.TLabel", background=BG, foreground=ACCENT, font=FONT_H1)
    style.configure("H2.TLabel", background=CARD, foreground=ACCENT, font=FONT_H2)
    style.configure("TButton", background=CARD_ALT, foreground=TEXT, borderwidth=0, padding=(10, 6))
    style.map("TButton", background=[("active", "#2B3441"), ("disabled", CARD)],
              foreground=[("disabled", MUTED)])
    style.configure("Accent.TButton", background=ACCENT, foreground="#001B1A", font=FONT_BOLD)
    style.map("Accent.TButton", background=[("active", "#3EE6DB"), ("disabled", CARD)])
    style.configure("Danger.TButton", background=DANGER, foreground="#1A0000", font=FONT_BOLD)
    style.map("Danger.TButton", background=[("active", "#FF7B72"), ("disabled", CARD)])
    style.configure("Side.TButton", background=BG, foreground=TEXT, anchor="w", padding=(14, 10))
    style.map("Side.TButton", background=[("active", CARD_ALT)])
    style.configure("SideActive.TButton", background=CARD_ALT, foreground=ACCENT, anchor="w", padding=(14, 10))
    style.configure("TCheckbutton", background=CARD, foreground=TEXT)
    style.map("TCheckbutton", background=[("active", CARD)])
    style.configure("Horizontal.TProgressbar", troughcolor=CARD_ALT, background=ACCENT, borderwidth=0)
    style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, rowheight=24)
    style.configure("Treeview.Heading", background=CARD_ALT, foreground=TEXT)
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=CARD, foreground=TEXT, padding=(12, 6))
    style.map("TNotebook.Tab", background=[("selected", CARD_ALT)], foreground=[("selected", ACCENT)])
    style.configure("TEntry", fieldbackground=CARD_ALT, foreground=TEXT)
    style.configure("TCombobox", fieldbackground=CARD_ALT, foreground=TEXT)
    return style


class ScrollFrame(ttk.Frame):
    """Vertically scrollable frame; put children into `.inner`."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.bind("<Enter>", lambda _e: self._bind_wheel(True))
        self.canvas.bind("<Leave>", lambda _e: self._bind_wheel(False))

    def _bind_wheel(self, on: bool) -> None:
        if on:
            self.canvas.bind_all("<MouseWheel>", self._wheel)
            self.canvas.bind_all("<Button-4>", lambda _e: self.canvas.yview_scroll(-3, "units"))
            self.canvas.bind_all("<Button-5>", lambda _e: self.canvas.yview_scroll(3, "units"))
        else:
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.canvas.unbind_all(seq)

    def _wheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-event.delta / 120) * 3, "units")


def card(parent: tk.Misc, title: str | None = None) -> ttk.Frame:
    frame = ttk.Frame(parent, style="Card.TFrame", padding=14)
    frame.pack(fill="x", padx=14, pady=8)
    if title:
        ttk.Label(frame, text=title, style="H2.TLabel").pack(anchor="w", pady=(0, 6))
    return frame


def paragraph(parent: tk.Misc, text: str, muted: bool = False) -> ttk.Label:
    lbl = ttk.Label(parent, text=text, style="Muted.TLabel" if muted else "Card.TLabel",
                    wraplength=720, justify="left")
    lbl.pack(anchor="w", pady=2)
    return lbl


def colored_label(parent: tk.Misc, text: str, color: str, bold: bool = True) -> tk.Label:
    lbl = tk.Label(parent, text=text, bg=CARD, fg=color, font=FONT_BOLD if bold else FONT,
                   wraplength=720, justify="left", anchor="w")
    lbl.pack(anchor="w", pady=(6, 2))
    return lbl


class LogViewer(tk.Toplevel):
    """Modal-ish window showing the log of exactly one step."""

    def __init__(self, parent: tk.Misc, store: StepLogStore, step_id: str | None, lang: str = "en") -> None:
        super().__init__(parent)
        self.store, self.step_id, self.lang = store, step_id, lang
        title = step_label(step_id, lang) if step_id else tr("all_steps", lang)
        self.title(tr("logs_title", lang, title=title))
        self.geometry("900x560")
        self.configure(bg=BG)
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=6)
        ttk.Button(bar, text=tr("btn_refresh", lang), command=self.refresh).pack(side="left")
        ttk.Button(bar, text=tr("btn_copy", lang), command=self.copy).pack(side="left", padx=6)
        ttk.Button(bar, text=tr("btn_export", lang), command=self.export).pack(side="left")
        self.text = tk.Text(self, bg="#010409", fg=TEXT, font=FONT_MONO, wrap="none", insertbackground=TEXT)
        sb = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.text.tag_configure("ERROR", foreground=DANGER)
        self.text.tag_configure("WARN", foreground=WARN)
        self.text.tag_configure("CMD", foreground=ACCENT)
        self.refresh()

    def refresh(self) -> None:
        entries = self.store.get_all_logs() if self.step_id is None else self.store.get_logs(self.step_id)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        if not entries:
            self.text.insert("end", tr("no_logs_yet", self.lang) + "\n")
        for e in entries:
            self.text.insert("end", e.format() + "\n", e.level)
        self.text.configure(state="disabled")
        self.text.see("end")

    def copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.store.export_text(self.step_id))

    def export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".txt",
            initialfile=f"vaultos-log-{self.step_id or 'alle'}.txt",
            filetypes=[("Textdatei", "*.txt")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.store.export_text(self.step_id))
