"""Tests that create real Tk windows. They do not move the mouse.

On Windows they also check the frame: caption removed, sizes, maximize, unhooking.
"""
import sys
import tkinter as tk
import unittest

import tk_qat_titlebar as tq
from tk_qat_titlebar import _win32 as w32


def make_root():
    try:
        root = tk.Tk()
    except tk.TclError as e:  # no display (e.g. Linux without X)
        raise unittest.SkipTest(f"no display: {e}")
    root.withdraw()
    return root


def pump(root, ms=150):
    done = []
    root.after(ms, lambda: done.append(1))
    while not done:
        root.update()


class Api(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.root.geometry("600x400+100+100")
        self.root.deiconify()

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def test_title_and_menus_and_qat(self):
        changes = []
        bar = tq.TitleBar(self.root, title="Hello", on_qat_change=changes.append)
        bar.pack(side="top", fill="x")
        self.assertEqual(self.root.title(), "Hello")
        bar.set_title("World")
        self.assertEqual(self.root.title(), "World")

        m = tk.Menu(self.root, tearoff=0)
        b = bar.add_menu("&File", m)
        self.assertEqual(b.cget("text"), "File")
        self.assertEqual(int(b.cget("underline")), 0)

        bar.add_qat_button("a", "A", lambda: None, glyph="A")
        bar.add_qat_button("b", "B", lambda: None, glyph="B", visible=False)
        bar.add_qat_button("c", "C", lambda: None, glyph="C")
        self.assertEqual(bar.qat_visible, ["a", "c"])
        bar.qat_visible = ["c", "b", "zzz"]
        self.assertEqual(bar.qat_visible, ["b", "c"])        # known keys, in the order they were added
        with self.assertRaises(ValueError):
            bar.add_qat_button("a", "again", lambda: None)
        bar._reset_qat()
        self.assertEqual(bar.qat_visible, ["a", "c"])
        self.assertEqual(changes, [["a", "c"]])

    def test_destroy_after_tooltip_cancelled(self):
        # Hovering a button and leaving (or clicking) before the tooltip shows cancels the
        # tooltip timer. That used to leave a stale Tcl command, so destroy() failed and the
        # window could not be closed.
        bar = tq.TitleBar(self.root, title="x")
        bar.pack(side="top", fill="x")
        bar.add_qat_button("a", "A", lambda: None, glyph="A")
        pump(self.root)
        for b in list(bar._buttons):
            b._enter()
            b._leave()
            b._enter()
            b._press()
        self.root.destroy()  # must not raise
        with self.assertRaises(tk.TclError):
            self.root.winfo_exists()

    def test_themes(self):
        bar = tq.TitleBar(self.root, theme=tq.LIGHT, texts=tq.TEXTS_JA)
        bar.pack(side="top", fill="x")
        bar.set_theme(tq.DARK)
        self.assertEqual(bar.cget("bg"), tq.DARK.bg)
        self.assertEqual(bar.texts["close"], "閉じる")


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class WindowsFrame(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.root.geometry("600x400+100+100")
        self.root.deiconify()
        pump(self.root)

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def attach(self, **kw):
        bar = tq.TitleBar(self.root, **kw)
        bar.pack(side="top", fill="x")
        pump(self.root)
        return bar

    def test_caption_removed_and_size_kept(self):
        bar = self.attach()
        style = w32.get_style(bar._hwnd)
        self.assertFalse(style & w32.WS_CAPTION == w32.WS_CAPTION)
        self.assertTrue(style & w32.WS_THICKFRAME)
        self.assertEqual(w32.client_size(bar._hwnd), (600, 400))

    def test_geometry_after_attach(self):
        bar = self.attach()
        self.root.geometry("700x450")
        pump(self.root, 300)
        self.assertEqual(w32.client_size(bar._hwnd), (700, 450))

    def test_maximize_fits_work_area(self):
        bar = self.attach()
        self.root.state("zoomed")
        pump(self.root, 500)
        work, _monitor = w32.monitor_rects(bar._hwnd)
        self.assertEqual(w32.visible_rect(bar._hwnd), work)
        self.root.state("normal")
        pump(self.root, 300)
        self.assertEqual(w32.client_size(bar._hwnd), (600, 400))

    def test_maximize_on_every_monitor(self):
        # Needs two or more monitors; on one monitor this is the same as the test above.
        import ctypes
        from ctypes import wintypes
        monitors = []
        proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(w32.RECT),
                                  wintypes.LPARAM)

        def cb(h, _dc, _r, _lp):
            mi = w32.MONITORINFO()
            mi.cbSize = ctypes.sizeof(w32.MONITORINFO)
            ctypes.windll.user32.GetMonitorInfoW(h, ctypes.byref(mi))
            monitors.append(mi.rcWork.tuple())
            return 1

        ctypes.windll.user32.EnumDisplayMonitors(None, None, proc(cb), 0)
        bar = self.attach()
        for work in monitors:
            with self.subTest(work=work):
                self.root.geometry(f"600x400+{work[0] + 50}+{work[1] + 50}")
                pump(self.root, 300)
                self.root.state("zoomed")
                pump(self.root, 500)
                # Compare in this process's own coordinates (on a monitor with another
                # scaling, DWM's visible rectangle is in physical pixels instead).
                x, y, w, h = tq.titlebar._logic.maximized_window_rect(work, w32.resize_border(bar._hwnd))
                if w32.is_scaled_at(bar._hwnd, (work[0] + work[2]) // 2, (work[1] + work[3]) // 2):
                    x, y, w, h = x - 1, y - 1, w + 1, h + 1  # one pixel further out (see _on_message)
                self.assertEqual(w32.window_rect(bar._hwnd), (x, y, x + w, y + h))
                self.root.state("normal")
                pump(self.root, 300)
                self.assertEqual(w32.client_size(bar._hwnd), (600, 400))
                l, t, _, _ = w32.window_rect(bar._hwnd)
                self.assertTrue(work[0] <= l + 10 and work[1] <= t + 10, "restored on the same monitor")

    def test_minsize(self):
        bar = self.attach()
        self.root.minsize(300, 200)
        self.root.geometry("100x100")
        pump(self.root, 300)
        self.assertEqual(w32.client_size(bar._hwnd), (300, 200))

    def test_detach_on_destroy(self):
        bar = self.attach()
        hook = bar._hook
        self.assertTrue(hook.installed)
        self.root.destroy()
        self.assertFalse(hook.installed)

    def test_two_windows(self):
        a = self.attach()
        top = tk.Toplevel(self.root)
        top.geometry("300x200+200+200")
        b = tq.TitleBar(top, title="Second")
        b.pack(side="top", fill="x")
        pump(self.root)
        self.assertNotEqual(a._hwnd, b._hwnd)
        self.assertEqual(w32.client_size(b._hwnd), (300, 200))
        top.destroy()
        pump(self.root)
        self.assertTrue(a._hook.installed)

    def test_custom_frame_off(self):
        bar = self.attach(custom_frame=False)
        self.assertIsNone(bar._hook)
        hwnd = w32.frame_hwnd(self.root)
        self.assertTrue(w32.get_style(hwnd) & w32.WS_CAPTION == w32.WS_CAPTION)


if __name__ == "__main__":
    unittest.main()
