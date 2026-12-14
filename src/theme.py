from __future__ import annotations

import tkinter as tk
from tkinter import DISABLED, NORMAL, ttk

THEMES: dict[str, dict[str, str]] = {
    "다크": {
        "bg": "#181A1F",
        "panel": "#21252B",
        "btn": "#2B3038",
        "hover": "#353B45",
        "accent": "#4F9CF9",
        "accent_fg": "#FFFFFF",
        "fg": "#E2E6ED",
        "muted": "#8B949E",
        "border": "#2D323B",
        "input": "#1E2228",
    },
    "노드 오로라": {
        "bg": "#1E242E",
        "panel": "#29313E",
        "btn": "#323C4C",
        "hover": "#3E4A5E",
        "accent": "#38BDF8",
        "accent_fg": "#FFFFFF",
        "fg": "#ECEFF4",
        "muted": "#94A3B8",
        "border": "#434C5E",
        "input": "#232A36",
    },
    "웜 차콜": {
        "bg": "#191817",
        "panel": "#242220",
        "btn": "#302D2A",
        "hover": "#3D3935",
        "accent": "#10B981",
        "accent_fg": "#FFFFFF",
        "fg": "#F5F3EF",
        "muted": "#A8A29E",
        "border": "#44403C",
        "input": "#1F1D1B",
    },
    "세피아": {
        "bg": "#F6F0E4",
        "panel": "#EFE7D6",
        "btn": "#EAE0CC",
        "hover": "#E8D3A2",
        "accent": "#8C5A2B",
        "accent_fg": "#FFFFFF",
        "fg": "#2D241C",
        "muted": "#8B7E6D",
        "border": "#D8CCB8",
        "input": "#FBF7EE",
    },
    "라이트": {
        "bg": "#FFFFFF",
        "panel": "#F6F8FA",
        "btn": "#F0F3F6",
        "hover": "#DDEEFF",
        "accent": "#2563EB",
        "accent_fg": "#FFFFFF",
        "fg": "#1F2328",
        "muted": "#656D76",
        "border": "#D8DEE4",
        "input": "#FFFFFF",
    },
}


def get_theme(name: str) -> dict[str, str]:
    return THEMES.get(name, THEMES["다크"])


def apply_ttk_theme(root, theme_name: str) -> dict[str, str]:
    t = get_theme(theme_name)
    root.configure(bg=t["bg"])
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure("TFrame", background=t["bg"])
    style.configure("TLabel", background=t["bg"], foreground=t["fg"], font=("Malgun Gothic", 9))
    style.configure("Muted.TLabel", background=t["bg"], foreground=t["muted"], font=("Malgun Gothic", 9))
    style.configure("TCheckbutton", background=t["bg"], foreground=t["fg"], font=("Malgun Gothic", 9.5))
    style.map("TCheckbutton", background=[("active", t["bg"])])
    style.configure("TPanedwindow", background=t["border"])
    style.configure(
        "TSpinbox",
        fieldbackground=t["input"],
        background=t["btn"],
        foreground=t["fg"],
        bordercolor=t["border"],
        arrowcolor=t["fg"],
    )
    style.configure(
        "TProgressbar",
        background=t["accent"],
        troughcolor=t["input"],
        bordercolor=t["border"],
        lightcolor=t["accent"],
        darkcolor=t["accent"],
    )
    return t


class RoundedButton(tk.Canvas):
    def __init__(
        self,
        master,
        text: str = "",
        command=None,
        *,
        accent: bool = False,
        state: str = NORMAL,
        width: int = 112,
        height: int = 28,
        radius: int = 8,
        parent_bg: str = "#181A1F",
        menu=None,
    ):
        super().__init__(
            master,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2" if state == NORMAL else "arrow",
        )
        self._text = text
        self._command = command
        self._accent = accent
        self._state = state
        self._btn_w = width
        self._btn_h = height
        self._radius = radius
        self._menu = menu
        self._hovered = False
        self._colors = THEMES["다크"]
        self._ready = True

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self.bind("<Configure>", self._on_resize)
        self._redraw()

    def apply_theme(self, colors: dict[str, str], parent_bg: str | None = None) -> None:
        self._colors = colors
        super().configure(bg=parent_bg or colors["bg"])
        self._redraw()

    def cget(self, key: str):
        if key == "text":
            return self._text
        if key == "state":
            return self._state
        return super().cget(key)

    def invoke(self) -> None:
        self._on_click()

    def config(self, cnf=None, **kwargs):
        return self.configure(cnf, **kwargs)

    def configure(self, cnf=None, **kwargs):
        if not getattr(self, "_ready", False):
            return super().configure(cnf, **kwargs)
        redraw = False
        if "text" in kwargs:
            self._text = str(kwargs.pop("text"))
            redraw = True
        if "state" in kwargs:
            self._state = str(kwargs.pop("state"))
            super().configure(cursor="hand2" if self._state == NORMAL else "arrow")
            redraw = True
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        res = super().configure(cnf, **kwargs) if (cnf is not None or kwargs) else None
        if redraw:
            self._redraw()
        return res

    def _on_enter(self, _event=None) -> None:
        if self._state == NORMAL:
            self._hovered = True
            self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        self._redraw()

    def _on_click(self, _event=None) -> None:
        if self._state != NORMAL:
            return
        if self._menu is not None:
            x = self.winfo_rootx()
            y = self.winfo_rooty() + self.winfo_height()
            try:
                self._menu.tk_popup(x, y)
            finally:
                self._menu.grab_release()
        elif self._command is not None:
            self._command()

    def _on_resize(self, event) -> None:
        if event.width > 4 and event.height > 4:
            self._btn_w = event.width
            self._btn_h = event.height
            self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w, h = self._btn_w, self._btn_h
        r = min(self._radius, w // 2, h // 2)
        c = self._colors
        if self._state == DISABLED:
            fill, fg, border = c["panel"], c["muted"], c["border"]
        elif self._accent:
            fill, fg, border = c["accent"], c["accent_fg"], c["accent"]
        else:
            fill = c["hover"] if self._hovered else c["btn"]
            fg = c["fg"]
            border = c["accent"] if self._hovered else c["border"]

        d = r * 2
        self.create_rectangle(r, 1, w - r, h - 1, fill=fill, outline=fill)
        self.create_rectangle(1, r, w - 1, h - r, fill=fill, outline=fill)
        for x0, y0 in ((1, 1), (w - d - 1, 1), (1, h - d - 1), (w - d - 1, h - d - 1)):
            self.create_oval(x0, y0, x0 + d, y0 + d, fill=fill, outline=fill)

        self.create_arc(1, 1, 1 + d, 1 + d, start=90, extent=90, style="arc", outline=border, width=1)
        self.create_arc(w - d - 1, 1, w - 1, 1 + d, start=0, extent=90, style="arc", outline=border, width=1)
        self.create_arc(w - d - 1, h - d - 1, w - 1, h - 1, start=270, extent=90, style="arc", outline=border, width=1)
        self.create_arc(1, h - d - 1, 1 + d, h - 1, start=180, extent=90, style="arc", outline=border, width=1)
        self.create_line(1 + r, 1, w - r - 1, 1, fill=border, width=1)
        self.create_line(1 + r, h - 1, w - r - 1, h - 1, fill=border, width=1)
        self.create_line(1, 1 + r, 1, h - r - 1, fill=border, width=1)
        self.create_line(w - 1, 1 + r, w - 1, h - r - 1, fill=border, width=1)

        font_weight = "bold" if self._accent else "normal"
        self.create_text(w // 2, h // 2, text=self._text, fill=fg, font=("Malgun Gothic", 9, font_weight))
