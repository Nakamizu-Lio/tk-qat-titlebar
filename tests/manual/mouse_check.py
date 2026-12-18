"""Check the title bar with the real mouse (Windows only).

    python tests/manual/mouse_check.py [output folder]

It starts examples/menus_and_qat.py, then MOVES YOUR MOUSE and clicks: do not touch the
mouse or keyboard for about 15 seconds. It drives the app from outside, because while a
window menu is open the app's own timers do not run.
Screenshots of the window menus are saved in the output folder (default: ./mouse_check_out).
"""
import ctypes
import os
import subprocess
import sys
import time

if sys.platform != "win32":
    sys.exit("Windows only")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "mouse_check_out")
TITLE = "Menus and QAT example"

ctypes.windll.shcore.SetProcessDpiAwareness(1)
u = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


def rect(hwnd):
    r = RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r))
    return r.l, r.t, r.r, r.b


def find_window(pid, title):
    """The top-level window with this title that belongs to our process (not another copy)."""
    found = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, _lp):
        owner = ctypes.c_ulong()
        u.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(owner))
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(ctypes.c_void_p(hwnd), buf, 256)
        if owner.value == pid and buf.value == title and u.IsWindowVisible(ctypes.c_void_p(hwnd)):
            found.append(hwnd)
        return 1

    u.EnumWindows(proc(cb), 0)
    # skip tiny or empty windows (the title bar briefly makes a hidden one to measure Tk)
    for hwnd in found:
        l, t, r, b = rect(hwnd)
        if r - l > 200 and b - t > 100:
            return hwnd
    return 0


def work_area():
    r = RECT()
    u.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
    return r.l, r.t, r.r, r.b


def at(x, y):
    u.SetCursorPos(int(x), int(y))


def ev(flag, pause=0.0):
    u.mouse_event(flag, 0, 0, 0, 0)
    time.sleep(pause)


DOWN, UP, RDOWN, RUP = 2, 4, 8, 16


def drag(x0, y0, dx, dy, steps=12):
    at(x0, y0)
    ev(DOWN, 0.05)
    for i in range(1, steps + 1):
        at(x0 + dx * i / steps, y0 + dy * i / steps)
        time.sleep(0.04)
    ev(UP, 0.6)


def esc():
    u.keybd_event(0x1B, 0, 0, 0)
    u.keybd_event(0x1B, 0, 2, 0)
    time.sleep(0.5)


def main():
    os.makedirs(OUT, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    settings = os.path.join(ROOT, "examples", "qat_settings.json")
    if os.path.exists(settings):
        os.remove(settings)
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "examples", "menus_and_qat.py")], env=env)
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok))
        print(f"{'OK  ' if ok else 'FAIL'} {name} {detail}")

    try:
        hwnd = 0
        for _ in range(50):
            hwnd = find_window(p.pid, TITLE)
            if hwnd:
                break
            time.sleep(0.1)
        if not hwnd:
            sys.exit("window not found")
        time.sleep(0.8)
        l, t, r, b = rect(hwnd)
        at(l + 300, t + 300)
        ev(DOWN, 0.02)
        ev(UP, 0.4)                                      # bring to front
        tx, ty = l + (r - l) * 0.6, t + 16               # empty part of the title bar
        drag(tx, ty, 150, 90)
        l2, t2, _, _ = rect(hwnd)
        check("drag moves the window", abs((l2 - l) - 150) <= 12 and abs((t2 - t) - 90) <= 12, f"moved {(l2 - l, t2 - t)}")

        l, t, r, b = rect(hwnd)
        tx, ty = l + (r - l) * 0.6, t + 16
        at(tx, ty)
        ev(DOWN, 0.05)
        ev(UP, 0.08)
        ev(DOWN, 0.05)
        ev(UP, 0.8)
        check("double-click maximizes to the work area", bool(u.IsZoomed(hwnd)) and rect(hwnd) == work_area(),
              f"{rect(hwnd)} vs {work_area()}")

        drag(800, 16, 100, 250)
        check("dragging a maximized window restores it", not u.IsZoomed(hwnd))

        l, t, r, b = rect(hwnd)
        drag(l + (r - l) * 0.6, t + 16, 0, -(t + 16) + 1, steps=15)
        check("dragging to the top edge snaps to maximized", bool(u.IsZoomed(hwnd)))

        at(800, 16)
        ev(DOWN, 0.05)
        ev(UP, 0.8)
        check("a single click does nothing", bool(u.IsZoomed(hwnd)))
        u.ShowWindow(hwnd, 9)  # SW_RESTORE
        time.sleep(0.6)

        from PIL import ImageGrab  # only for the screenshots
        l, t, r, b = rect(hwnd)
        at(l + 16, t + 16)
        ev(DOWN, 0.05)
        ev(UP, 0.8)
        ImageGrab.grab(bbox=(l, t, l + 500, t + 300), all_screens=True).save(os.path.join(OUT, "icon_menu.png"))
        esc()
        at(l + (r - l) * 0.6, t + 16)
        ev(RDOWN, 0.05)
        ev(RUP, 0.8)
        mx = int(l + (r - l) * 0.6)
        ImageGrab.grab(bbox=(mx - 20, t, mx + 300, t + 300), all_screens=True).save(os.path.join(OUT, "right_click_menu.png"))
        esc()
        check("still open after the window menus", p.poll() is None)

        at(l + 16, t + 16)
        ev(DOWN, 0.06)
        ev(UP, 0.08)
        ev(DOWN, 0.06)
        ev(UP, 1.5)
        check("double-click on the icon closes the window", p.poll() is not None)
    finally:
        if p.poll() is None:
            p.kill()
    print(f"screenshots: {OUT}")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
