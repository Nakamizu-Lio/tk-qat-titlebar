"""Check maximizing on a monitor that is not the primary one, with the real mouse.

    python tests/manual/multi_monitor_check.py

Needs two or more monitors. It starts examples/minimal.py and MOVES YOUR MOUSE for about
15 seconds: do not touch the mouse or keyboard meanwhile.

Background: Windows treats the maximized size answered in WM_GETMINMAXINFO as meant for
the primary monitor and adjusts it on other monitors; a captionless window then spilled
over onto the neighbouring monitor. The title bar fixes the rectangle in
WM_WINDOWPOSCHANGING; this script checks that.
"""
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

if sys.platform != "win32":
    sys.exit("Windows only")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mouse_check import find_window  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TITLE = "Minimal example"
ctypes.windll.shcore.SetProcessDpiAwareness(1)
u = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_uint32), ("mon", RECT), ("work", RECT), ("flags", ctypes.c_uint32)]


def monitors():
    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM)

    def cb(h, _dc, _r, _lp):
        m = MONITORINFO()
        m.cb = ctypes.sizeof(MONITORINFO)
        u.GetMonitorInfoW(h, ctypes.byref(m))
        out.append(((m.work.l, m.work.t, m.work.r, m.work.b), bool(m.flags & 1)))
        return 1

    u.EnumDisplayMonitors(None, None, proc(cb), 0)
    return out


def rect(h):
    r = RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r))
    return r.l, r.t, r.r, r.b


def at(x, y):
    u.SetCursorPos(int(x), int(y))


def ev(flag, pause=0.0):
    u.mouse_event(flag, 0, 0, 0, 0)
    time.sleep(pause)


def click(x, y):
    at(x, y)
    ev(2, .05)
    ev(4, .8)


def double_click(x, y):
    at(x, y)
    ev(2, .05)
    ev(4, .08)
    ev(2, .05)
    ev(4, .8)


def drag(x0, y0, x1, y1, steps=25):
    at(x0, y0)
    ev(2, .05)
    for i in range(1, steps + 1):
        at(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
        time.sleep(0.03)
    time.sleep(0.4)
    ev(4, .8)


def main():
    mons = monitors()
    if len(mons) < 2:
        sys.exit("needs two or more monitors")
    primary = [w for w, p in mons if p][0]
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "examples", "minimal.py")], env=env)
    results = []

    def check(name, got, want):
        results.append(got == want)
        print(f"{'OK  ' if got == want else 'FAIL'} {name}: {got} (expected {want})")

    try:
        h = 0
        for _ in range(50):
            h = find_window(p.pid, TITLE)
            if h:
                break
            time.sleep(0.1)
        if not h:
            sys.exit("window not found")
        time.sleep(0.8)
        l, t, r, b = rect(h)
        click(l + 300, t + 200)
        for work, is_primary in mons:
            if is_primary:
                continue
            cx, cy = (work[0] + work[2]) // 2, (work[1] + work[3]) // 2
            l, t, r, b = rect(h)
            drag(l + (r - l) * 0.6, t + 16, cx, cy)                 # move onto that monitor
            l, t, r, b = rect(h)
            double_click(l + (r - l) * 0.6, t + 16)
            check("double-click maximizes on that monitor", rect(h), work)
            double_click(cx, work[1] + 16)                         # restore
            l, t, r, b = rect(h)
            click(r - 70, t + 16)                                  # maximize button
            check("maximize button on that monitor", rect(h), work)
            click(work[2] - 70, work[1] + 16)                      # restore button
            l, t, r, b = rect(h)
            drag(l + (r - l) * 0.6, t + 16, cx, work[1] + 1)       # drag to the top edge
            check("drag to the top edge of that monitor", rect(h), work)
            drag(cx, work[1] + 16, (primary[0] + primary[2]) // 2, primary[1] + 1)
            check("drag back to the top edge of the primary monitor", rect(h), primary)
            double_click((primary[0] + primary[2]) // 2, primary[1] + 16)
    finally:
        if p.poll() is None:
            p.kill()
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
