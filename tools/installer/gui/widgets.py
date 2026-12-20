"""Shared Tk widgets and theme for the VaultOs GUI."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import filedialog, ttk

from .i18n import step_label, tr
from .log_store import StepLogStore

BG = "#0D1117"
CARD = "#161B22"
CARD_ALT = "#1F2630"
BORDER = "#30363D"
SELECT_BG = "#1F3A3D"
SCROLL_THUMB = "#2B3441"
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


def enable_windows_dpi_awareness() -> None:
    """Enable sharp Per-Monitor DPI scaling on Windows (must run before creating Tk())."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def get_dpi_scale(root: tk.Misc) -> float:
    """Return effective DPI scaling factor relative to 96 DPI (minimum 1.0)."""
    try:
        return max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
    except tk.TclError:
        return 1.0


def apply_theme(root: tk.Misc) -> ttk.Style:
    scale = get_dpi_scale(root)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    px = lambda v: max(1, int(round(v * scale)))

    root.configure(bg=BG)
    style.configure(".", background=BG, foreground=TEXT, font=FONT, bordercolor=BORDER)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)
    style.configure("Muted.TLabel", background=CARD, foreground=MUTED)
    style.configure("H1.TLabel", background=BG, foreground=ACCENT, font=FONT_H1)
    style.configure("H2.TLabel", background=CARD, foreground=ACCENT, font=FONT_H2)
    style.configure("TSeparator", background=BORDER)

    # Buttons: clear semantic palette (Slate = utility, Teal = primary, Amber = caution, Red = destructive)
    style.configure(
        "TButton",
        background=CARD_ALT,
        foreground=TEXT,
        borderwidth=1,
        bordercolor=BORDER,
        lightcolor=CARD_ALT,
        darkcolor=CARD_ALT,
        focusthickness=0,
        padding=(px(11), px(6)),
    )
    style.map(
        "TButton",
        background=[("active", "#2B3441"), ("pressed", "#323D4D"), ("disabled", CARD)],
        foreground=[("disabled", MUTED)],
        bordercolor=[("active", "#484F58"), ("focus", ACCENT)],
    )
    style.configure(
        "Accent.TButton",
        background=ACCENT,
        foreground="#001B1A",
        borderwidth=1,
        bordercolor=ACCENT,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        focusthickness=0,
        font=FONT_BOLD,
        padding=(px(12), px(6)),
    )
    style.map(
        "Accent.TButton",
        background=[("active", "#3EE6DB"), ("pressed", "#00B8AD"), ("disabled", CARD)],
        foreground=[("disabled", MUTED)],
        bordercolor=[("disabled", BORDER)],
    )
    style.configure(
        "Warn.TButton",
        background=WARN,
        foreground="#1A1200",
        borderwidth=1,
        bordercolor=WARN,
        lightcolor=WARN,
        darkcolor=WARN,
        focusthickness=0,
        font=FONT_BOLD,
        padding=(px(12), px(6)),
    )
    style.map(
        "Warn.TButton",
        background=[("active", "#E3B341"), ("pressed", "#B88418"), ("disabled", CARD)],
        foreground=[("disabled", MUTED)],
        bordercolor=[("disabled", BORDER)],
    )
    style.configure(
        "Danger.TButton",
        background=DANGER,
        foreground="#1A0000",
        borderwidth=1,
        bordercolor=DANGER,
        lightcolor=DANGER,
        darkcolor=DANGER,
        focusthickness=0,
        font=FONT_BOLD,
        padding=(px(12), px(6)),
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#FF7B72"), ("pressed", "#DA3633"), ("disabled", CARD)],
        foreground=[("disabled", MUTED)],
        bordercolor=[("disabled", BORDER)],
    )

    # Sidebar navigation buttons
    style.configure(
        "Side.TButton",
        background=BG,
        foreground=TEXT,
        borderwidth=0,
        focusthickness=0,
        anchor="w",
        padding=(px(14), px(10)),
    )
    style.map("Side.TButton", background=[("active", CARD_ALT)], foreground=[("active", TEXT)])
    style.configure(
        "SideActive.TButton",
        background=CARD_ALT,
        foreground=ACCENT,
        borderwidth=0,
        focusthickness=0,
        anchor="w",
        font=FONT_BOLD,
        padding=(px(14), px(10)),
    )
    style.map("SideActive.TButton", background=[("active", "#2B3441")])

    style.configure("TCheckbutton", background=CARD, foreground=TEXT)
    style.map("TCheckbutton", background=[("active", CARD)])
    style.configure(
        "Horizontal.TProgressbar",
        troughcolor=CARD_ALT,
        background=ACCENT,
        borderwidth=0,
        thickness=px(10),
    )

    # Treeview
    style.configure(
        "Treeview",
        background=CARD,
        fieldbackground=CARD,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=CARD,
        darkcolor=CARD,
        rowheight=px(26),
    )
    style.map(
        "Treeview",
        background=[("selected", SELECT_BG)],
        foreground=[("selected", TEXT)],
    )
    style.configure(
        "Treeview.Heading",
        background=CARD_ALT,
        foreground=TEXT,
        bordercolor=BORDER,
        font=FONT_BOLD,
        padding=(px(6), px(4)),
    )
    style.map("Treeview.Heading", background=[("active", "#2B3441")])

    # Notebook tabs
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background=CARD,
        foreground=MUTED,
        bordercolor=BORDER,
        padding=(px(14), px(7)),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", CARD_ALT), ("active", "#1C222B")],
        foreground=[("selected", ACCENT), ("active", TEXT)],
    )

    # High-contrast Entry & Combobox (fixes clam readonly white-on-light-gray issue)
    style.configure(
        "TEntry",
        fieldbackground=CARD_ALT,
        background=CARD_ALT,
        foreground=TEXT,
        insertcolor=TEXT,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        selectbackground=ACCENT,
        selectforeground="#001B1A",
        padding=(px(6), px(4)),
    )
    style.map(
        "TEntry",
        fieldbackground=[("disabled", CARD)],
        foreground=[("disabled", MUTED)],
        bordercolor=[("focus", ACCENT)],
    )

    style.configure(
        "TCombobox",
        fieldbackground=CARD_ALT,
        background=CARD_ALT,
        foreground=TEXT,
        arrowcolor=ACCENT,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        insertcolor=TEXT,
        selectbackground=CARD_ALT,
        selectforeground=TEXT,
        padding=(px(6), px(4)),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CARD_ALT), ("focus", CARD_ALT), ("disabled", CARD)],
        background=[("readonly", CARD_ALT), ("active", "#2B3441"), ("disabled", CARD)],
        foreground=[("readonly", TEXT), ("focus", TEXT), ("disabled", MUTED)],
        selectbackground=[("readonly", CARD_ALT), ("focus", CARD_ALT)],
        selectforeground=[("readonly", TEXT), ("focus", TEXT)],
        arrowcolor=[("readonly", ACCENT), ("active", "#3EE6DB"), ("disabled", MUTED)],
        bordercolor=[("focus", ACCENT), ("active", "#484F58")],
    )
    root.option_add("*TCombobox*Listbox.background", CARD_ALT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "#001B1A")
    root.option_add("*TCombobox*Listbox.font", FONT)
    root.option_add("*TCombobox*Listbox.relief", "flat")
    root.option_add("*TCombobox*Listbox.borderWidth", 1)

    # Dark scrollbars
    for orient in ("Vertical", "Horizontal"):
        style.configure(
            f"{orient}.TScrollbar",
            troughcolor=BG,
            background=SCROLL_THUMB,
            bordercolor=BG,
            lightcolor=SCROLL_THUMB,
            darkcolor=SCROLL_THUMB,
            arrowcolor=TEXT,
            gripcount=0,
        )
        style.map(
            f"{orient}.TScrollbar",
            background=[("active", "#3D4856"), ("pressed", ACCENT)],
            arrowcolor=[("active", ACCENT)],
        )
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


def _bind_dynamic_wrap(lbl: tk.Widget, parent: tk.Misc, min_wrap: int = 280, margin: int = 36) -> None:
    def _on_cfg(event: tk.Event) -> None:
        if not lbl.winfo_exists():
            return
        w = max(min_wrap, int(event.width) - margin)
        try:
            if int(lbl.cget("wraplength")) != w:
                lbl.configure(wraplength=w)
        except (tk.TclError, ValueError):
            pass

    parent.bind("<Configure>", _on_cfg, add="+")


def card(parent: tk.Misc, title: str | None = None) -> ttk.Frame:
    scale = get_dpi_scale(parent)
    outer = tk.Frame(parent, bg=BORDER, bd=0, highlightthickness=0)
    outer.pack(fill="x", padx=int(round(14 * scale)), pady=int(round(7 * scale)))
    frame = ttk.Frame(outer, style="Card.TFrame", padding=int(round(14 * scale)))
    frame.pack(fill="x", padx=1, pady=1)
    if title:
        ttk.Label(frame, text=title, style="H2.TLabel").pack(anchor="w", pady=(0, int(round(6 * scale))))
    return frame


def paragraph(parent: tk.Misc, text: str, muted: bool = False) -> ttk.Label:
    init_wrap = int(round(760 * get_dpi_scale(parent)))
    lbl = ttk.Label(
        parent,
        text=text,
        style="Muted.TLabel" if muted else "Card.TLabel",
        wraplength=init_wrap,
        justify="left",
    )
    lbl.pack(anchor="w", fill="x", pady=2)
    _bind_dynamic_wrap(lbl, parent, min_wrap=280, margin=int(round(36 * get_dpi_scale(parent))))
    return lbl


def colored_label(parent: tk.Misc, text: str, color: str, bold: bool = True) -> tk.Label:
    init_wrap = int(round(760 * get_dpi_scale(parent)))
    lbl = tk.Label(
        parent,
        text=text,
        bg=CARD,
        fg=color,
        font=FONT_BOLD if bold else FONT,
        wraplength=init_wrap,
        justify="left",
        anchor="w",
    )
    lbl.pack(anchor="w", fill="x", pady=(6, 2))
    _bind_dynamic_wrap(lbl, parent, min_wrap=280, margin=int(round(36 * get_dpi_scale(parent))))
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
