"""A custom title bar for Tkinter windows on Windows, with menus and a Quick Access Toolbar."""
from __future__ import annotations

import logging
import time
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union

from . import _logic
from . import _win32 as w32

log = logging.getLogger("tk_qat_titlebar")

# Segoe Fluent Icons (Windows 11) / Segoe MDL2 Assets (Windows 10) code points
GLYPH_MINIMIZE = "\uE921"
GLYPH_MAXIMIZE = "\uE922"
GLYPH_RESTORE = "\uE923"
GLYPH_CLOSE = "\uE8BB"
GLYPH_CHEVRON = "\uE70D"
GLYPH_MENU = "\uE700"


@dataclass(frozen=True)
class Theme:
    """Colors and sizes of the title bar. Sizes are at 100 % scaling."""
    bg: str = "#202020"
    fg: str = "#e8e8e8"
    fg_inactive: str = "#8a8a8a"
    hover_bg: str = "#3a3a3a"
    pressed_bg: str = "#4a4a4a"
    close_hover_bg: str = "#c42b1c"
    close_hover_fg: str = "#ffffff"
    separator: str = "#444444"
    tooltip_bg: str = "#2b2b2b"
    tooltip_fg: str = "#ffffff"
    font: Tuple = ("Segoe UI", 9)
    height: int = 32


DARK = Theme()
LIGHT = Theme(bg="#f3f3f3", fg="#1b1b1b", fg_inactive="#9a9a9a", hover_bg="#e1e1e1", pressed_bg="#cfcfcf",
              separator="#d0d0d0", tooltip_bg="#ffffff", tooltip_fg="#1b1b1b")

TEXTS_EN: Dict[str, str] = {
    "customize": "Customize Quick Access Toolbar",
    "reset": "Reset to default",
    "minimize": "Minimize",
    "maximize": "Maximize",
    "restore": "Restore Down",
    "close": "Close",
    "reorder": "Reorder…",
    "reorder_title": "Quick Access Toolbar",
    "shown": "Shown (drag to reorder)",
    "available": "Available",
    "add": "← Add",
    "remove": "Remove →",
    "up": "↑ Move up",
    "down": "↓ Move down",
    "ok": "OK",
    "cancel": "Cancel",
}
TEXTS_JA: Dict[str, str] = {
    "customize": "クイック アクセス ツール バーのユーザー設定",
    "reset": "最初の状態に戻す",
    "minimize": "最小化",
    "maximize": "最大化",
    "restore": "元に戻す (縮小)",
    "close": "閉じる",
    "reorder": "並べ替え…",
    "reorder_title": "クイック アクセス ツール バー",
    "shown": "並んでいるもの (ドラッグで並べ替え)",
    "available": "足せるもの",
    "add": "← 足す",
    "remove": "外す →",
    "up": "↑ 上へ",
    "down": "↓ 下へ",
    "ok": "OK",
    "cancel": "キャンセル",
}


@dataclass
class QatItem:
    """A button of the Quick Access Toolbar."""
    key: str
    label: str                      # tooltip and name in the customize menu
    command: Callable[[], object]
    glyph: Optional[str] = None     # a character, e.g. "\uE74E" (Segoe icon font)
    image: Optional[tk.PhotoImage] = None


class _Tooltip:
    def __init__(self, bar: "TitleBar"):
        self.bar = bar
        self.win: Optional[tk.Toplevel] = None
        self._after = None

    def schedule(self, widget: tk.Widget, text: str) -> None:
        self.cancel()
        # Cancel later on the SAME widget: tkinter remembers the callback on the widget that
        # scheduled it, and cancelling through another widget leaves a stale entry behind,
        # which makes destroy() fail ("can't delete Tcl command") and the window unclosable.
        self._after = (widget, widget.after(600, lambda: self._fire(widget, text)))

    def _fire(self, widget: tk.Widget, text: str) -> None:
        self._after = None
        self.show(widget, text)

    def show(self, widget: tk.Widget, text: str) -> None:
        self.hide()
        th = self.bar.theme
        t = tk.Toplevel(widget)
        t.wm_overrideredirect(True)
        try:
            t.attributes("-topmost", True)
        except tk.TclError:
            pass
        tk.Label(t, text=text, bg=th.tooltip_bg, fg=th.tooltip_fg, font=th.font, bd=1, relief="solid",
                 padx=self.bar.px(6), pady=self.bar.px(2)).pack()
        t.geometry(f"+{widget.winfo_rootx()}+{widget.winfo_rooty() + widget.winfo_height() + self.bar.px(4)}")
        self.win = t

    def cancel(self) -> None:
        if self._after is not None:
            widget, after_id = self._after
            self._after = None
            try:
                widget.after_cancel(after_id)
            except tk.TclError:
                pass
        self.hide()

    def hide(self) -> None:
        if self.win is not None:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
            self.win = None


class _BarButton(tk.Label):
    """A flat button of the title bar that highlights on hover."""

    def __init__(self, bar: "TitleBar", parent: tk.Widget, command: Callable[["_BarButton"], object], *,
                 text: str = "", image=None, font=None, tooltip: Union[str, Callable[[], str], None] = None,
                 kind: str = "normal", underline: Optional[int] = None):
        super().__init__(parent, text=text, image=image, font=font or bar.theme.font, bd=0,
                         underline=-1 if underline is None else underline, padx=bar.px(8))
        self.bar = bar
        self.command = command
        self.tooltip = tooltip
        self.kind = kind
        self.hover = False
        self.pressed = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        bar._buttons.append(self)
        self.refresh()

    def _tip_text(self) -> Optional[str]:
        return self.tooltip() if callable(self.tooltip) else self.tooltip

    def _enter(self, _e=None):
        self.hover = True
        self.refresh()
        tip = self._tip_text()
        if tip:
            self.bar._tooltip.schedule(self, tip)

    def _leave(self, _e=None):
        self.hover = False
        self.pressed = False
        self.refresh()
        self.bar._tooltip.cancel()

    def _press(self, _e=None):
        self.pressed = True
        self.refresh()
        self.bar._tooltip.cancel()

    def _release(self, e):
        was = self.pressed
        self.pressed = False
        self.refresh()
        if was and 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height():
            self.command(self)

    def refresh(self) -> None:
        th = self.bar.theme
        fg = th.fg if self.bar.active else th.fg_inactive
        bg = th.bg
        if self.kind == "close" and (self.hover or self.pressed):
            bg, fg = th.close_hover_bg, th.close_hover_fg
        elif self.pressed:
            bg = th.pressed_bg
        elif self.hover:
            bg = th.hover_bg
        self.configure(bg=bg, fg=fg)


_size_error_cache: Dict[float, Tuple[int, int]] = {}


def _tk_size_error(window) -> Tuple[int, int]:
    """How much larger than asked Tk makes the client area of a captionless window.

    Measured once per scaling on a hidden, transparent, off-screen window (Tk's error
    depends on its version and on Windows metrics, so it is measured, not computed).
    """
    key = round(window.winfo_fpixels("1i"), 2)
    if key in _size_error_cache:
        return _size_error_cache[key]
    err = (0, 0)
    probe = tk.Toplevel(window)
    try:
        probe.title("tk_qat_titlebar size probe")
        probe.attributes("-alpha", 0.0)
        probe.wm_geometry("200x150-32000-32000")
        probe.update_idletasks()
        hwnd = w32.frame_hwnd(probe)
        w32.remove_caption(hwnd)
        probe.wm_geometry("240x180")
        probe.update_idletasks()
        probe.update()
        cw, ch = w32.client_size(hwnd)
        err = (cw - 240, ch - 180)
        if abs(err[0]) > 100 or abs(err[1]) > 100:  # something odd: do not correct
            log.warning("tk_qat_titlebar: unexpected size error %s, not corrected", err)
            err = (0, 0)
    except Exception:
        log.exception("tk_qat_titlebar: could not measure the size error")
    finally:
        probe.destroy()
    _size_error_cache[key] = err
    return err


class TitleBar(tk.Frame):
    """A title bar that replaces the Windows caption of a Tk toplevel.

    Create it right after the window, then pack it at the top::

        root = tk.Tk()
        bar = TitleBar(root, title="My App")
        bar.pack(side="top", fill="x")

    On Windows the native caption is removed; the resize frame, the taskbar button,
    minimize / maximize / snap and the standard window menu keep working because
    Windows still handles them. On other platforms nothing is removed: the bar stays a
    plain strip with the menus and the Quick Access Toolbar under the native title.
    """

    def __init__(self, window: Union[tk.Tk, tk.Toplevel], *, title: Optional[str] = None,
                 icon: Union[str, tk.PhotoImage, None] = None, theme: Theme = DARK,
                 texts: Optional[Dict[str, str]] = None,
                 on_qat_change: Optional[Callable[[List[str]], object]] = None,
                 qat_customizable: bool = True, custom_frame: Optional[bool] = None,
                 qat_reorder: bool = True):
        self.window = window
        self.theme = theme
        self.texts = dict(TEXTS_EN)
        if texts:
            self.texts.update(texts)
        self.on_qat_change = on_qat_change
        self.qat_customizable = qat_customizable
        self.qat_reorder = qat_reorder
        self._reorder_dialog = None
        self.custom_frame = w32.IS_WINDOWS if custom_frame is None else (custom_frame and w32.IS_WINDOWS)
        self.active = True
        self._scale = window.winfo_fpixels("1i") / 96.0
        super().__init__(window, bg=theme.bg, height=self.px(theme.height))
        self.pack_propagate(False)
        self._buttons: List[_BarButton] = []
        self._tooltip = _Tooltip(self)
        self._menus: List[Tuple[_BarButton, tk.Menu]] = []
        self._qat_items: List[QatItem] = []
        self._qat_default: List[str] = []
        self._qat_visible: List[str] = []
        self._qat_menu_commands: List[Tuple[str, Callable[[], object]]] = []
        self._access_keys: Dict[str, int] = {}
        self._alt_bound = False
        self._hwnd: Optional[int] = None
        self._hook: Optional[w32.WndProcHook] = None
        self._delta = (0, 0)
        self._armed = False
        self._press_xy = (0, 0)
        self._icon_menu_opened: Optional[float] = None
        self._icon_rect = (0, 0, 0, 0)
        self._closing = False

        families = set(tkfont.families(window))
        icon_family = "Segoe Fluent Icons" if "Segoe Fluent Icons" in families else "Segoe MDL2 Assets"
        self._icon_font = (icon_family, 10)
        self._small_icon_font = (icon_family, 7)

        self._build(title, icon)
        window.bind("<Activate>", lambda e: self._set_active(True), add="+")
        window.bind("<Deactivate>", lambda e: self._set_active(False), add="+")
        window.bind("<Configure>", self._on_window_configure, add="+")
        window.bind("<Destroy>", self._on_window_destroy, add="+")
        if self.custom_frame:
            self._attach()

    # ------------------------------------------------------------------ public API
    def px(self, v: float) -> int:
        """Scale a size at 100 % to the current DPI."""
        return int(round(v * self._scale))

    def set_title(self, text: str) -> None:
        """Set the window title (taskbar, Alt+Tab) and the text in the bar."""
        self.window.title(text)
        self._title.configure(text=text)

    def add_menu(self, label: str, menu: tk.Menu, *, access_key: Optional[str] = None) -> _BarButton:
        """Add a menu button. Use '&' to mark the Alt access key, e.g. '&File'.

        ``access_key`` sets the Alt key without underlining anything, for labels with no
        Latin letter to mark (e.g. ``add_menu("ファイル", m, access_key="f")``).
        """
        text, underline = _logic.parse_mnemonic(label)
        btn = _BarButton(self, self._menu_frame, lambda b, m=menu: self._post_menu(b, m), text=text,
                         underline=underline)
        btn.configure(padx=self.px(7))
        btn.pack(side="left", fill="y")
        self._menus.append((btn, menu))
        key = access_key or (text[underline] if underline is not None else None)
        if key:
            self._access_keys.setdefault(key.lower(), len(self._menus) - 1)
            if not self._alt_bound:
                self.window.bind("<Alt-KeyPress>", self._on_alt_key, add="+")
                self._alt_bound = True
        self._update_separator()
        return btn

    def clear_menus(self) -> None:
        """Remove all menu buttons (and their Alt keys)."""
        for btn, _menu in self._menus:
            if btn in self._buttons:
                self._buttons.remove(btn)
            btn.destroy()
        self._menus = []
        self._access_keys = {}
        self._update_separator()

    def set_menubar(self, menubar: tk.Menu, access_keys: Optional[Dict[str, str]] = None) -> None:
        """Show the cascades of an existing menu bar (the tk.Menu you would pass to
        ``window.config(menu=...)``) as the bar's menus, replacing the current ones.
        A cascade's ``underline`` option marks its Alt key; ``access_keys`` maps a label
        to an Alt key for labels without one, e.g. ``{"ファイル": "f"}``.
        """
        self.clear_menus()
        access_keys = access_keys or {}
        try:
            end = menubar.index("end")
        except tk.TclError:
            end = None
        for i in range(0 if end is None else end + 1):
            if menubar.type(i) != "cascade":
                continue
            label = str(menubar.entrycget(i, "label"))
            sub = menubar.nametowidget(menubar.entrycget(i, "menu"))
            raw = menubar.entrycget(i, "underline")
            try:
                underline = int(raw)
            except (TypeError, ValueError):
                underline = -1
            shown = label.replace("&", "&&")
            if 0 <= underline < len(label):
                shown = label[:underline].replace("&", "&&") + "&" + label[underline:].replace("&", "&&")
            self.add_menu(shown, sub, access_key=access_keys.get(label))

    def open_menu(self, index: int):
        """Open the menu at ``index`` (as added with add_menu)."""
        btn, menu = self._menus[index]
        self._post_menu(btn, menu)
        return "break"

    def _on_alt_key(self, event):
        idx = self._access_keys.get((event.keysym or "").lower())
        if idx is None or idx >= len(self._menus):
            return None
        return self.open_menu(idx)

    def add_qat_button(self, key: str, label: str, command: Callable[[], object], *, glyph: Optional[str] = None,
                       image: Optional[tk.PhotoImage] = None, visible: bool = True) -> QatItem:
        """Add a button to the Quick Access Toolbar.

        ``visible`` sets whether it is shown by default (the user can change it with the
        ▾ button). Pass ``glyph`` (an icon-font character) or ``image``.
        """
        if any(i.key == key for i in self._qat_items):
            raise ValueError(f"duplicate QAT key: {key!r}")
        item = QatItem(key, label, command, glyph, image)
        self._qat_items.append(item)
        if visible:
            self._qat_default.append(key)
            self._qat_visible.append(key)
        self._build_qat()
        return item

    @property
    def qat_visible(self) -> List[str]:
        """Keys of the QAT buttons currently shown, in order."""
        return list(self._qat_visible)

    @qat_visible.setter
    def qat_visible(self, keys: Sequence[str]) -> None:
        """Show these buttons, in this order (unknown keys and repeats are ignored)."""
        known = {i.key for i in self._qat_items}
        out: List[str] = []
        for k in keys:
            if k in known and k not in out:
                out.append(k)
        self._qat_visible = out
        self._build_qat()

    def open_qat_reorder(self):
        """Open the built-in Reorder dialog (it is also in the ▾ menu unless ``qat_reorder=False``).
        Returns the dialog. If one is already open, it is brought to the front instead."""
        from ._reorder import ReorderDialog
        dlg = self._reorder_dialog
        if dlg is not None and dlg.top.winfo_exists():
            dlg.top.lift()
            return dlg
        self._reorder_dialog = ReorderDialog(self)
        return self._reorder_dialog

    def add_qat_menu_command(self, label: str, command: Callable[[], object]) -> None:
        """Add a command at the end of the ▾ (customize) menu, e.g. an app's own
        'Reorder…' dialog."""
        self._qat_menu_commands.append((label, command))

    def set_theme(self, theme: Theme) -> None:
        self.theme = theme
        self.configure(bg=theme.bg)
        for w in self._plain:
            w.configure(bg=theme.bg)
        self._sep.configure(bg=theme.separator)
        self._title.configure(fg=theme.fg if self.active else theme.fg_inactive, font=theme.font)
        self._icon.configure(fg=theme.fg if self.active else theme.fg_inactive)
        for b in list(self._buttons):
            if b.winfo_exists():
                b.refresh()

    def detach(self) -> None:
        """Stop handling window messages (called automatically when the window is destroyed)."""
        if self._hook is not None:
            self._hook.uninstall()
            self._hook = None

    # ------------------------------------------------------------------ building
    def _build(self, title: Optional[str], icon) -> None:
        th = self.theme
        self._plain: List[tk.Widget] = []

        if self.custom_frame:
            right = tk.Frame(self, bg=th.bg)
            right.pack(side="right", fill="y")
            self._plain.append(right)
            w = self.px(46)
            self._btn_close = self._caption_button(right, GLYPH_CLOSE, lambda b: w32.post_close(self._hwnd),
                                                   "close", w, kind="close")
            self._btn_max = self._caption_button(right, GLYPH_MAXIMIZE, lambda b: self.toggle_maximize(),
                                                 lambda: self.texts["restore" if self._zoomed() else "maximize"], w)
            self._btn_min = self._caption_button(right, GLYPH_MINIMIZE, lambda b: self.window.iconify(),
                                                 "minimize", w)

        if isinstance(icon, tk.PhotoImage):
            self._icon = tk.Label(self, image=icon, bg=th.bg, padx=self.px(10))
        else:
            self._icon = tk.Label(self, text=icon or GLYPH_MENU, bg=th.bg, fg=th.fg,
                                  font=th.font if icon else self._icon_font, padx=self.px(10))
        self._plain.append(self._icon)
        if self.custom_frame:
            self._icon.pack(side="left", fill="y")
            self._icon.bind("<ButtonPress-1>", lambda e: self._icon_click())
            self._icon.bind("<ButtonPress-3>", self._window_menu_at_pointer)
            self.window.bind("<Alt-space>", lambda e: self._icon_click(), add="+")

        self._menu_frame = tk.Frame(self, bg=th.bg)
        self._menu_frame.pack(side="left", fill="y")
        self._plain.append(self._menu_frame)
        self._sep = tk.Frame(self, bg=th.separator, width=1)
        self._qat_frame = tk.Frame(self, bg=th.bg)
        self._qat_frame.pack(side="left", fill="y")
        self._plain.append(self._qat_frame)

        self._title = tk.Label(self, text=title if title is not None else self.window.title(), bg=th.bg, fg=th.fg,
                               font=th.font, anchor="center")
        self._plain.append(self._title)
        if title is not None:
            self.window.title(title)
        if self.custom_frame:
            self._title.pack(side="left", fill="both", expand=True)
            for w in (self, self._title):
                w.bind("<ButtonPress-1>", self._title_press)
                w.bind("<B1-Motion>", self._title_motion)
                w.bind("<ButtonRelease-1>", lambda e: setattr(self, "_armed", False))
                w.bind("<Double-Button-1>", self._title_double)
                w.bind("<ButtonPress-3>", self._window_menu_at_pointer)

    def _caption_button(self, parent, glyph, command, tip, width, kind="normal") -> _BarButton:
        tooltip = (lambda k=tip: self.texts[k]) if isinstance(tip, str) else tip
        holder = tk.Frame(parent, width=width, bg=self.theme.bg)
        holder.pack(side="right", fill="y")
        holder.pack_propagate(False)
        self._plain.append(holder)
        b = _BarButton(self, holder, command, text=glyph, font=self._icon_font, tooltip=tooltip, kind=kind)
        b.pack(fill="both", expand=True)
        return b

    def _build_qat(self) -> None:
        for b in list(self._buttons):
            if b.master is self._qat_frame:
                self._buttons.remove(b)
                b.destroy()
        items = {i.key: i for i in self._qat_items}
        for key in self._qat_visible:
            item = items.get(key)
            if item is not None:
                _BarButton(self, self._qat_frame, lambda b, it=item: it.command(), text=item.glyph or "",
                           image=item.image, font=self._icon_font, tooltip=item.label).pack(side="left", fill="y")
        if self.qat_customizable and self._qat_items:
            _BarButton(self, self._qat_frame, self._post_qat_menu, text=GLYPH_CHEVRON, font=self._small_icon_font,
                       tooltip=lambda: self.texts["customize"]).pack(side="left", fill="y")
        self._update_separator()

    def _update_separator(self) -> None:
        if self._menus and self._qat_items:
            self._sep.pack(side="left", fill="y", pady=self.px(8), padx=self.px(4), after=self._menu_frame)
        else:
            self._sep.pack_forget()

    # ------------------------------------------------------------------ menus
    def _post_menu(self, widget: tk.Widget, menu: tk.Menu) -> None:
        self._tooltip.cancel()
        try:
            menu.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())
        finally:
            menu.grab_release()

    def _post_qat_menu(self, widget: tk.Widget) -> None:
        m = tk.Menu(self, tearoff=0)
        m.add_command(label=self.texts["customize"], state="disabled")
        m.add_separator()
        self._qat_vars = {}
        for item in self._qat_items:
            v = tk.BooleanVar(self, value=item.key in self._qat_visible)
            self._qat_vars[item.key] = v
            m.add_checkbutton(label=item.label, variable=v, command=lambda k=item.key: self._toggle_qat(k))
        m.add_separator()
        m.add_command(label=self.texts["reset"], command=self._reset_qat)
        if self.qat_reorder:
            m.add_command(label=self.texts["reorder"], command=self.open_qat_reorder)
        for label, command in self._qat_menu_commands:
            m.add_command(label=label, command=command)
        self._post_menu(widget, m)

    def _toggle_qat(self, key: str) -> None:
        keys = [k for k in self._qat_visible if k != key]
        if self._qat_vars[key].get():
            keys.append(key)  # a button switched on goes to the end
        self.qat_visible = keys
        self._notify_qat()

    def _reset_qat(self) -> None:
        self.qat_visible = self._qat_default
        self._notify_qat()

    def _notify_qat(self) -> None:
        if self.on_qat_change:
            self.on_qat_change(self.qat_visible)

    # ------------------------------------------------------------------ window state
    def _zoomed(self) -> bool:
        try:
            return self.window.state() == "zoomed"
        except tk.TclError:
            return False

    def toggle_maximize(self) -> None:
        self.window.state("normal" if self._zoomed() else "zoomed")

    def _on_window_configure(self, e) -> None:
        if e.widget is self.window and self.custom_frame:
            self._btn_max.configure(text=GLYPH_RESTORE if self._zoomed() else GLYPH_MAXIMIZE)

    def _set_active(self, on: bool) -> None:
        if self.active == on:
            return
        self.active = on
        fg = self.theme.fg if on else self.theme.fg_inactive
        self._title.configure(fg=fg)
        self._icon.configure(fg=fg)
        for b in self._buttons:
            b.refresh()

    def _on_window_destroy(self, e) -> None:
        if e.widget is self.window:
            self._tooltip.cancel()
            self.detach()

    # ------------------------------------------------------------------ Windows frame
    def _attach(self) -> None:
        win = self.window
        win.update_idletasks()
        self._hwnd = w32.frame_hwnd(win)
        before = w32.client_size(self._hwnd)
        self._delta = w32.remove_caption(self._hwnd)
        after = w32.client_size(self._hwnd)
        # Removing the caption makes the client area larger; keep the size the app asked for.
        grow_w, grow_h = after[0] - before[0], after[1] - before[1]
        if (grow_w or grow_h) and not self._zoomed():
            w32.shrink_window(self._hwnd, grow_w, grow_h)
        self._wrap_geometry()
        self._hook = w32.WndProcHook(self._hwnd, self._on_message)

    def _wrap_geometry(self) -> None:
        """Tk still computes the frame as if the caption were there, so 'WxH' (and minsize /
        maxsize) come out a little off. Wrap this window's methods to cancel the error."""
        win = self.window
        ex, ey = _tk_size_error(win)
        self._tk_error = (ex, ey)
        if not (ex or ey):
            return
        geo, mins, maxs = win.wm_geometry, win.wm_minsize, win.wm_maxsize

        def geometry(newGeometry=None):
            if newGeometry is None:
                return geo()
            return geo(_logic.adjust_size_request(newGeometry, ex, ey))

        def minsize(width=None, height=None):
            if width is None and height is None:
                w, h = mins()
                return (w + ex, h + ey)
            return mins(max(1, int(width) - ex), max(1, int(height) - ey))

        def maxsize(width=None, height=None):
            if width is None and height is None:
                w, h = maxs()
                return (w + ex, h + ey)
            return maxs(max(1, int(width) - ex), max(1, int(height) - ey))

        win.wm_geometry = win.geometry = geometry
        win.wm_minsize = win.minsize = minsize
        win.wm_maxsize = win.maxsize = maxsize

    def _on_message(self, hwnd: int, msg: int, wparam: int, lparam: int) -> None:
        # Runs inside the Windows message dispatch: do not touch Tk here.
        if msg == w32.WM_GETMINMAXINFO:
            info = w32.minmax_info(lparam)
            rects = w32.monitor_rects(hwnd)
            if info is None or rects is None:
                return
            work, monitor = rects
            x, y, w, h = _logic.maximized_geometry(work, monitor, w32.resize_border(hwnd))
            info.ptMaxPosition.x, info.ptMaxPosition.y = x, y
            info.ptMaxSize.x, info.ptMaxSize.y = w, h
        elif msg == w32.WM_WINDOWPOSCHANGING and w32.is_zoomed(hwnd):
            # Windows treats the MINMAXINFO values as meant for the primary monitor and
            # "compensates" on other monitors, which can make the window spill over onto
            # the next monitor. Set the final rectangle of a maximized window here instead.
            # The monitor is the one under the centre of the window's restore rectangle
            # (where it was before maximizing; Windows moves it along on Win+Shift+Arrow).
            pos = w32.window_pos(lparam)
            if pos is None or (pos.flags & w32.SWP_NOMOVE and pos.flags & w32.SWP_NOSIZE):
                return
            normal = w32.normal_rect(hwnd)
            if normal is None:
                return
            work = w32.work_area_at_point((normal[0] + normal[2]) // 2, (normal[1] + normal[3]) // 2)
            if work is None:
                return
            pos.x, pos.y, pos.cx, pos.cy = _logic.maximized_window_rect(work, w32.resize_border(hwnd))
            # On a monitor whose scaling differs from the app's (e.g. 150% next to a 100%
            # primary), Windows stretches the window and the odd border lands on a half
            # pixel, leaving a 1-pixel gap at the left and top. Start one pixel further out
            # there, as native windows do; the right and bottom edges stay where they are.
            if w32.is_scaled_at(hwnd, (work[0] + work[2]) // 2, (work[1] + work[3]) // 2):
                pos.x -= 1
                pos.y -= 1
                pos.cx += 1
                pos.cy += 1
            pos.flags &= ~(w32.SWP_NOMOVE | w32.SWP_NOSIZE)
        elif msg == w32.WM_EXITMENULOOP and self._icon_menu_opened is not None:
            opened, self._icon_menu_opened = self._icon_menu_opened, None
            if _logic.is_icon_double_click(opened, time.monotonic(), w32.double_click_time(), w32.cursor_pos(),
                                           self._icon_rect, w32.key_down(w32.VK_ESCAPE)):
                self._closing = True
                w32.post_close(hwnd)

    def _title_press(self, e) -> None:
        self._armed = True
        self._press_xy = (e.x_root, e.y_root)
        self._tooltip.cancel()

    def _title_motion(self, e) -> None:
        # Hand the move to Windows only once the pointer really moved. Starting on the press
        # would put Windows in keyboard-move mode after a quick click, eating the next click.
        if not self._armed:
            return
        tx, ty = w32.drag_threshold()
        if not _logic.exceeds_drag(e.x_root - self._press_xy[0], e.y_root - self._press_xy[1], tx, ty):
            return
        self._armed = False
        w32.post_start_move(self._hwnd, _logic.pack_point(e.x_root, e.y_root))

    def _title_double(self, _e=None) -> None:
        self._armed = False
        self.toggle_maximize()

    def _window_menu_at_pointer(self, e) -> str:
        self._tooltip.cancel()
        w32.post_window_menu(self._hwnd, _logic.pack_point(e.x_root, e.y_root))
        return "break"

    def _icon_click(self) -> str:
        if self._closing:
            return "break"
        ic = self._icon
        left, top = ic.winfo_rootx(), ic.winfo_rooty()
        self._icon_rect = (left, top, left + ic.winfo_width(), top + ic.winfo_height())
        self._icon_menu_opened = time.monotonic()
        self._tooltip.cancel()
        w32.post_window_menu(self._hwnd, _logic.pack_point(left, top + ic.winfo_height()))
        return "break"
