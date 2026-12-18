"""The built-in "Reorder…" dialog of the Quick Access Toolbar."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:  # pragma: no cover
    from .titlebar import TitleBar


class ReorderDialog:
    """Choose which QAT buttons are shown and in which order.

    Left: the shown buttons (drag a row, or use Up / Down, to reorder). Right: the buttons
    that can be added. OK applies the choice and calls the bar's ``on_qat_change``;
    Cancel (or Esc) leaves everything as it was.
    """

    def __init__(self, bar: "TitleBar"):
        self.bar = bar
        t = bar.texts
        self.labels = {i.key: i.label for i in bar._qat_items}
        self.order = [i.key for i in bar._qat_items]
        self.shown: List[str] = list(bar.qat_visible)
        self._drag: Optional[int] = None

        top = self.top = tk.Toplevel(bar.window)
        top.title(t["reorder_title"])
        top.transient(bar.window)
        fr = ttk.Frame(top, padding=10)
        fr.pack(fill="both", expand=True)
        ttk.Label(fr, text=t["shown"]).grid(row=0, column=0, sticky="w")
        ttk.Label(fr, text=t["available"]).grid(row=0, column=2, sticky="w")
        self.lb_shown = tk.Listbox(fr, height=12, width=28, exportselection=False, activestyle="none")
        self.lb_shown.grid(row=1, column=0, sticky="nsew")
        self.lb_avail = tk.Listbox(fr, height=12, width=28, exportselection=False, activestyle="none")
        self.lb_avail.grid(row=1, column=2, sticky="nsew")
        fr.columnconfigure(0, weight=1)
        fr.columnconfigure(2, weight=1)
        fr.rowconfigure(1, weight=1)

        mid = ttk.Frame(fr)
        mid.grid(row=1, column=1, padx=8)
        for text, command, pady in ((t["add"], self.add, 2), (t["remove"], self.remove, 2),
                                    (t["up"], lambda: self.move(-1), (12, 2)), (t["down"], lambda: self.move(1), 2),
                                    (t["reset"], self.reset, (12, 2))):
            ttk.Button(mid, text=text, command=command).pack(fill="x", pady=pady)
        buttons = ttk.Frame(fr)
        buttons.grid(row=2, column=0, columnspan=3, sticky="e", pady=(8, 0))
        ttk.Button(buttons, text=t["cancel"], command=self.cancel).pack(side="right")
        ttk.Button(buttons, text=t["ok"], command=self.ok).pack(side="right", padx=6)

        lb = self.lb_shown
        lb.bind("<ButtonPress-1>", self._drag_start, add="+")
        lb.bind("<B1-Motion>", self._drag_move)
        lb.bind("<ButtonRelease-1>", self._drag_end, add="+")
        self.lb_avail.bind("<Double-Button-1>", lambda e: self.add())
        top.bind("<Escape>", lambda e: self.cancel())
        top.bind("<Return>", lambda e: self.ok())
        top.protocol("WM_DELETE_WINDOW", self.cancel)
        self.refill()

        top.update_idletasks()
        x = bar.window.winfo_rootx() + bar.px(40)
        y = bar.window.winfo_rooty() + bar.winfo_height() + bar.px(20)
        top.geometry(f"+{x}+{y}")
        top.focus_set()

    # ---------------------------------------------------------------- lists
    def available(self) -> List[str]:
        return [k for k in self.order if k not in self.shown]

    def refill(self, select: Optional[int] = None) -> None:
        for lb, keys in ((self.lb_shown, self.shown), (self.lb_avail, self.available())):
            first = lb.yview()[0]
            lb.delete(0, "end")
            for k in keys:
                lb.insert("end", self.labels[k])
            lb.yview_moveto(first)
        if select is not None and 0 <= select < len(self.shown):
            self.lb_shown.selection_clear(0, "end")
            self.lb_shown.selection_set(select)
            self.lb_shown.activate(select)
            self.lb_shown.see(select)

    def add(self) -> None:
        s = self.lb_avail.curselection()
        if s:
            self.shown.append(self.available()[s[0]])
            self.refill(select=len(self.shown) - 1)

    def remove(self) -> None:
        s = self.lb_shown.curselection()
        if s:
            del self.shown[s[0]]
            self.refill()

    def move(self, delta: int) -> None:
        s = self.lb_shown.curselection()
        if not s:
            return
        i, j = s[0], s[0] + delta
        if 0 <= j < len(self.shown):
            self.shown[i], self.shown[j] = self.shown[j], self.shown[i]
            self.refill(select=j)

    def reset(self) -> None:
        self.shown = list(self.bar._qat_default)
        self.refill()

    # ---------------------------------------------------------------- drag to reorder
    def _drag_start(self, event) -> None:
        lb = self.lb_shown
        i = lb.nearest(event.y)
        box = lb.bbox(i) if 0 <= i < lb.size() else None
        self._drag = i if box and box[1] <= event.y < box[1] + box[3] + 2 else None

    def _drag_move(self, event):
        i = self._drag
        if i is None:
            return None
        j = self.lb_shown.nearest(event.y)
        if j != i and 0 <= j < len(self.shown):
            self.shown.insert(j, self.shown.pop(i))
            self.refill(select=j)
            self._drag = j
        self.lb_shown.configure(cursor="sb_v_double_arrow")
        return "break"  # not the Listbox's own "move the selection" behaviour

    def _drag_end(self, _event) -> None:
        self._drag = None
        self.lb_shown.configure(cursor="")

    # ---------------------------------------------------------------- close
    def ok(self) -> None:
        changed = self.shown != self.bar.qat_visible
        self.bar.qat_visible = self.shown
        self._close()
        if changed:
            self.bar._notify_qat()

    def cancel(self) -> None:
        self._close()

    def _close(self) -> None:
        if self.bar._reorder_dialog is self:
            self.bar._reorder_dialog = None
        self.top.destroy()
