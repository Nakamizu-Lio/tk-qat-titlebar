# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## 0.1.0 — unreleased
First version.
- `TitleBar`: replaces the Windows caption; keeps move, Snap, resize, minimize, maximize (stopping at the taskbar), the taskbar button and the standard window menu.
- Menus with Alt access keys.
- Quick Access Toolbar with a customize menu and an `on_qat_change` callback.
- `DARK` / `LIGHT` themes, `TEXTS_EN` / `TEXTS_JA`.
- Falls back to a plain strip on macOS / Linux.
- Maximized windows fit the work area of the monitor they are on, also when it is not the primary monitor (Windows adjusts `WM_GETMINMAXINFO` values for other monitors, which made the window spill over; the rectangle is now fixed in `WM_WINDOWPOSCHANGING`).
- Fixed: the window could not be closed after a button's tooltip was cancelled (hovering a button and leaving or clicking it within 0.6 s). The timer was cancelled through another widget, leaving a stale Tcl command that made `destroy()` fail.
- Fixed: a 1-pixel gap at the left and top of a maximized window on a monitor whose scaling differs from the app's (e.g. 150 % next to a 100 % primary). Windows stretches the window there and the odd border landed on a half pixel; the window now starts one pixel further out, as native windows do.
- `tests/manual/multi_monitor_check.py` now works in physical pixels, so it also drives monitors with different scaling.
