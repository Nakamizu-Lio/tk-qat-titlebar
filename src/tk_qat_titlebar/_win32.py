"""Thin ctypes layer over the Win32 calls the title bar needs.

Importing this module is safe on every platform; the functions only work on Windows.

IMPORTANT: never call a Win32 function that blocks until some user interaction ends
(SendMessage of WM_NCLBUTTONDOWN, TrackPopupMenu, ...) from inside a Tk event handler.
While it blocks, Tk keeps dispatching events and calls back into Python, and Python
aborts with "PyEval_RestoreThread: ... the GIL is released". Use PostMessage instead.
"""
from __future__ import annotations

import ctypes
import logging
import sys
from typing import Callable, Optional, Tuple

log = logging.getLogger("tk_qat_titlebar")

IS_WINDOWS = sys.platform == "win32"

GWL_STYLE = -16
GWL_EXSTYLE = -20
GWLP_WNDPROC = -4
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE, SWP_FRAMECHANGED = 0x1, 0x2, 0x4, 0x10, 0x20
WM_GETMINMAXINFO = 0x0024
WM_WINDOWPOSCHANGING = 0x0046
WM_NCLBUTTONDOWN = 0x00A1
WM_SYSCOMMAND = 0x0112
WM_EXITMENULOOP = 0x0212
WM_POPUPSYSTEMMENU = 0x0313  # shows the standard window menu at the given screen point
HTCAPTION = 2
SC_CLOSE = 0xF060
VK_ESCAPE = 0x1B
SM_CXDRAG, SM_CYDRAG = 68, 69
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    def tuple(self) -> Tuple[int, int, int, int]:
        return (self.left, self.top, self.right, self.bottom)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", ctypes.c_uint32)]


class WINDOWPOS(ctypes.Structure):
    _fields_ = [("hwnd", ctypes.c_void_p), ("hwndInsertAfter", ctypes.c_void_p), ("x", ctypes.c_int),
                ("y", ctypes.c_int), ("cx", ctypes.c_int), ("cy", ctypes.c_int), ("flags", ctypes.c_uint)]


class MINMAXINFO(ctypes.Structure):
    _fields_ = [("ptReserved", POINT), ("ptMaxSize", POINT), ("ptMaxPosition", POINT),
                ("ptMinTrackSize", POINT), ("ptMaxTrackSize", POINT)]


if IS_WINDOWS:
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    dwmapi = ctypes.windll.dwmapi
    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowLongW.restype = ctypes.c_long
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_void_p
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
    user32.SetWindowLongPtrW.restype = ctypes.c_void_p
    user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                       wintypes.LPARAM]
    user32.CallWindowProcW.restype = LRESULT
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, wintypes.UINT]
    user32.AdjustWindowRectEx.argtypes = [ctypes.POINTER(RECT), wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.IsZoomed.argtypes = [wintypes.HWND]
    user32.MonitorFromRect.argtypes = [ctypes.POINTER(RECT), wintypes.DWORD]
    user32.MonitorFromRect.restype = wintypes.HANDLE
    user32.MonitorFromPoint.argtypes = [POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HANDLE
    user32.GetWindowPlacement.argtypes = [wintypes.HWND, ctypes.c_void_p]
    if hasattr(user32, "SetThreadDpiAwarenessContext"):
        user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        user32.GetDpiForWindow.argtypes = [wintypes.HWND]
        user32.GetDpiForWindow.restype = wintypes.UINT
    user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
else:  # pragma: no cover - other platforms
    user32 = dwmapi = None
    WNDPROC = None


def enable_dpi_awareness() -> None:
    """Make the process DPI aware so that Tk draws sharply at 125 %, 150 %, ...

    Call it before creating ``tk.Tk()``. Does nothing outside Windows.
    """
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system DPI aware
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def frame_hwnd(window) -> int:
    """The Win32 handle of a Tk toplevel's outer (wrapper) window."""
    return int(window.wm_frame(), 16)


def get_style(hwnd: int) -> int:
    return user32.GetWindowLongW(hwnd, GWL_STYLE) & 0xFFFFFFFF


def get_exstyle(hwnd: int) -> int:
    return user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & 0xFFFFFFFF


def frame_extents(style: int, exstyle: int) -> RECT:
    """Non-client sizes for a style (negative left/top, positive right/bottom)."""
    r = RECT()
    user32.AdjustWindowRectEx(ctypes.byref(r), style & 0xFFFFFFFF, False, exstyle & 0xFFFFFFFF)
    return r


def remove_caption(hwnd: int) -> Tuple[int, int]:
    """Drop the caption but keep the resize frame, window menu and min/max boxes.

    Returns (delta_w, delta_h): how much smaller the frame became.
    """
    old = get_style(hwnd)
    ex = get_exstyle(hwnd)
    new = (old & ~WS_CAPTION) | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
    a, b = frame_extents(old, ex), frame_extents(new, ex)
    delta_w = (a.right - a.left) - (b.right - b.left)
    delta_h = (a.bottom - a.top) - (b.bottom - b.top)
    user32.SetWindowLongW(hwnd, GWL_STYLE, ctypes.c_long(new & 0xFFFFFFFF).value)
    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)
    try:
        v = ctypes.c_int(DWMWCP_ROUND)  # Windows 11 rounded corners (ignored on Windows 10)
        dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass
    return delta_w, delta_h


def shrink_window(hwnd: int, dw: int, dh: int) -> None:
    """Make the outer window smaller by (dw, dh), keeping its position."""
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    user32.SetWindowPos(hwnd, None, 0, 0, (r.right - r.left) - dw, (r.bottom - r.top) - dh,
                        SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE)


def resize_border(hwnd: int) -> Tuple[int, int]:
    r = frame_extents(get_style(hwnd), get_exstyle(hwnd))
    return -r.left, -r.top


def monitor_rects(hwnd: int):
    """(work area, monitor) rectangles of the monitor nearest to the window, or None."""
    mon = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return None
    return mi.rcWork.tuple(), mi.rcMonitor.tuple()


def visible_rect(hwnd: int) -> Tuple[int, int, int, int]:
    """The window rectangle as drawn (without the invisible resize border)."""
    r = RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.tuple()


def client_size(hwnd: int) -> Tuple[int, int]:
    r = RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    return r.right, r.bottom


def post_start_move(hwnd: int, lparam: int) -> None:
    """Ask Windows to start moving the window (it then also handles snapping)."""
    user32.ReleaseCapture()
    user32.PostMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, lparam)


def post_window_menu(hwnd: int, lparam: int) -> None:
    """Ask Windows to show the standard window menu at a screen point."""
    user32.ReleaseCapture()
    user32.PostMessageW(hwnd, WM_POPUPSYSTEMMENU, 0, lparam)


def post_close(hwnd: int) -> None:
    user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_CLOSE, 0)


def cursor_pos() -> Tuple[int, int]:
    p = POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def double_click_time() -> float:
    return user32.GetDoubleClickTime() / 1000.0


def drag_threshold() -> Tuple[int, int]:
    return user32.GetSystemMetrics(SM_CXDRAG), user32.GetSystemMetrics(SM_CYDRAG)


def key_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


# Hooks that were removed are kept alive here: Windows may still be inside one of them.
_retired = []


class WndProcHook:
    """Subclass a window: every message goes to the original procedure first, then
    ``handler(hwnd, msg, wparam, lparam)`` may inspect or modify it.

    The handler runs inside the Windows message dispatch: it must not touch Tk.
    """

    def __init__(self, hwnd: int, handler: Callable[[int, int, int, int], None]):
        self.hwnd = hwnd
        self.handler = handler
        self._proc = WNDPROC(self._dispatch)
        self._old = user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, ctypes.cast(self._proc, ctypes.c_void_p).value)
        self.installed = True

    def _dispatch(self, hwnd, msg, wparam, lparam):
        result = user32.CallWindowProcW(self._old, hwnd, msg, wparam, lparam)
        if self.installed:
            try:
                self.handler(hwnd, msg, wparam, lparam)
            except Exception:
                log.exception("tk_qat_titlebar: error while handling window message 0x%04x", msg)
        return result

    def uninstall(self) -> None:
        if not self.installed:
            return
        self.installed = False
        current = user32.GetWindowLongPtrW(self.hwnd, GWLP_WNDPROC)
        mine = ctypes.cast(self._proc, ctypes.c_void_p).value
        if current == mine:
            user32.SetWindowLongPtrW(self.hwnd, GWLP_WNDPROC, self._old)
        _retired.append(self)


def window_pos(lparam: int) -> Optional[WINDOWPOS]:
    if not lparam:
        return None
    return ctypes.cast(lparam, ctypes.POINTER(WINDOWPOS)).contents


def is_zoomed(hwnd: int) -> bool:
    return bool(user32.IsZoomed(hwnd))


def window_rect(hwnd: int) -> Tuple[int, int, int, int]:
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.tuple()


def work_area_at(rect: Tuple[int, int, int, int]):
    """Work area of the monitor that a rectangle mostly lies on (nearest if none)."""
    r = RECT(*rect)
    mon = user32.MonitorFromRect(ctypes.byref(r), 2)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return None
    return mi.rcWork.tuple()


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint), ("showCmd", ctypes.c_uint),
                ("ptMinPosition", POINT), ("ptMaxPosition", POINT), ("rcNormalPosition", RECT)]


def normal_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    """Screen rectangle the window has when not maximized (its 'restore' rectangle).

    GetWindowPlacement gives it in workspace coordinates (relative to the primary
    monitor's work area) unless the window is a tool window.
    """
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(WINDOWPLACEMENT)
    if not user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
        return None
    l, t, r, b = wp.rcNormalPosition.tuple()
    if not get_exstyle(hwnd) & 0x00000080:  # WS_EX_TOOLWINDOW
        wa = RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(wa), 0)  # SPI_GETWORKAREA (primary)
        l, t, r, b = l + wa.left, t + wa.top, r + wa.left, b + wa.top
    return l, t, r, b


def work_area_at_point(x: int, y: int):
    mon = user32.MonitorFromPoint(POINT(int(x), int(y)), 2)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return None
    return mi.rcWork.tuple()


_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)


def is_scaled_at(hwnd: int, x: int, y: int) -> bool:
    """True when Windows stretches this window on the monitor at (x, y) (in this process's
    coordinates), because that monitor's scaling differs from the one the window is drawn at.
    The monitor's real scaling is only visible to a per-monitor-aware thread, so the thread is
    switched for the query and switched back."""
    try:
        set_ctx = user32.SetThreadDpiAwarenessContext
        window_dpi = user32.GetDpiForWindow(hwnd)
        mon = user32.MonitorFromPoint(POINT(int(x), int(y)), 2)
        old = set_ctx(_PER_MONITOR_AWARE_V2)
    except (AttributeError, OSError):
        return False  # Windows older than 10 version 1607
    if not old:
        return False
    try:
        dx, dy = ctypes.c_uint(), ctypes.c_uint()
        if ctypes.windll.shcore.GetDpiForMonitor(mon, 0, ctypes.byref(dx), ctypes.byref(dy)) != 0:
            return False
        return bool(window_dpi) and dx.value != window_dpi
    finally:
        set_ctx(ctypes.c_void_p(old))


def minmax_info(lparam: int) -> Optional[MINMAXINFO]:
    if not lparam:
        return None
    return ctypes.cast(lparam, ctypes.POINTER(MINMAXINFO)).contents
