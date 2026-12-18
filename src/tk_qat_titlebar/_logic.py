"""Pure helper functions (no Tk, no Win32), so they can be unit-tested anywhere."""
from __future__ import annotations

from typing import Optional, Tuple

Rect = Tuple[int, int, int, int]  # left, top, right, bottom


def pack_point(x: int, y: int) -> int:
    """Pack screen coordinates into an LPARAM (MAKELPARAM). Negative values are kept as 16-bit."""
    return ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)


def unpack_point(lparam: int) -> Tuple[int, int]:
    """Inverse of pack_point (GET_X_LPARAM / GET_Y_LPARAM), sign-extending each half."""
    x = lparam & 0xFFFF
    y = (lparam >> 16) & 0xFFFF
    if x & 0x8000:
        x -= 0x10000
    if y & 0x8000:
        y -= 0x10000
    return x, y


def maximized_geometry(work: Rect, monitor: Rect, border: Tuple[int, int]) -> Tuple[int, int, int, int]:
    """Position and size for MINMAXINFO.ptMaxPosition / ptMaxSize.

    A window without a caption would cover the whole monitor (including the taskbar)
    when maximized. Answer the work area instead, grown by the resize border on each
    side so that the client area fills the work area exactly.
    Position is relative to the monitor's top-left corner.
    """
    bx, by = border
    wl, wt, wr, wb = work
    ml, mt, _, _ = monitor
    return (wl - ml - bx, wt - mt - by, (wr - wl) + 2 * bx, (wb - wt) + 2 * by)


def maximized_window_rect(work: Rect, border: Tuple[int, int]) -> Tuple[int, int, int, int]:
    """Absolute (x, y, width, height) of a maximized window on a monitor with this work area.

    The window is larger than the work area by the invisible resize border on each side,
    so that what is drawn (and the client area) matches the work area exactly.
    """
    bx, by = border
    wl, wt, wr, wb = work
    return (wl - bx, wt - by, (wr - wl) + 2 * bx, (wb - wt) + 2 * by)


def exceeds_drag(dx: float, dy: float, threshold_x: int, threshold_y: int) -> bool:
    """True when the pointer moved far enough from the press point to start a drag."""
    return abs(dx) >= threshold_x or abs(dy) >= threshold_y


def is_icon_double_click(opened_at: Optional[float], now: float, double_click_time: float,
                         cursor: Tuple[int, int], icon_rect: Rect, escape_down: bool) -> bool:
    """Decide whether the window menu, opened from the icon, was dismissed by a second
    click on the icon within the double-click time (Windows closes the window then)."""
    if opened_at is None or escape_down:
        return False
    if now - opened_at >= double_click_time:
        return False
    x, y = cursor
    left, top, right, bottom = icon_rect
    return left <= x < right and top <= y < bottom


def parse_mnemonic(label: str) -> Tuple[str, Optional[int]]:
    """'&File' -> ('File', 0). '&&' is a literal '&'. Returns (text, underline index or None)."""
    out = []
    underline = None
    i = 0
    while i < len(label):
        ch = label[i]
        if ch == "&" and i + 1 < len(label):
            nxt = label[i + 1]
            if nxt == "&":
                out.append("&")
                i += 2
                continue
            if underline is None:
                underline = len(out)
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out), underline


def adjust_size_request(geometry: str, delta_w: int, delta_h: int) -> str:
    """Shrink the size part of a Tk geometry string ('WxH', 'WxH+X+Y', '+X+Y').

    Tk keeps its own idea of the frame size (with a caption). After the caption is
    removed, Tk would make the window too large by (delta_w, delta_h); asking for a
    smaller size cancels that out.
    """
    import re

    m = re.match(r"^\s*(\d+)x(\d+)(.*)$", geometry)
    if not m:
        return geometry
    w = max(1, int(m.group(1)) - delta_w)
    h = max(1, int(m.group(2)) - delta_h)
    return f"{w}x{h}{m.group(3)}"
