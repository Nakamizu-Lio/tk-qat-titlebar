"""Tests of the pure helpers. They need neither Tk nor Windows."""
import unittest

from tk_qat_titlebar import _logic as L


class PackPoint(unittest.TestCase):
    def test_round_trip(self):
        for x, y in [(0, 0), (100, 200), (-7, -7), (-1920, 50), (3839, 2159), (-32768, 32767)]:
            self.assertEqual(L.unpack_point(L.pack_point(x, y)), (x, y))

    def test_layout(self):
        self.assertEqual(L.pack_point(1, 2), 0x00020001)


class MaximizedGeometry(unittest.TestCase):
    def test_taskbar_at_bottom(self):
        self.assertEqual(L.maximized_geometry((0, 0, 1920, 1032), (0, 0, 1920, 1080), (7, 7)),
                         (-7, -7, 1934, 1046))

    def test_second_monitor_with_taskbar_on_left(self):
        # monitor to the right of the primary one; taskbar takes 48 px on its left
        self.assertEqual(L.maximized_geometry((1968, 0, 4480, 1440), (1920, 0, 4480, 1440), (8, 8)),
                         (40, -8, 2528, 1456))


class MaximizedWindowRect(unittest.TestCase):
    def test_secondary_monitor_left_of_primary(self):
        self.assertEqual(L.maximized_window_rect((-3840, -1080, 0, 1032), (7, 7)),
                         (-3847, -1087, 3854, 2126))


class Drag(unittest.TestCase):
    def test_threshold(self):
        self.assertFalse(L.exceeds_drag(3, -3, 4, 4))
        self.assertTrue(L.exceeds_drag(4, 0, 4, 4))
        self.assertTrue(L.exceeds_drag(0, -5, 4, 4))


class IconDoubleClick(unittest.TestCase):
    rect = (10, 10, 40, 40)

    def test_second_click_on_icon(self):
        self.assertTrue(L.is_icon_double_click(100.0, 100.2, 0.5, (20, 20), self.rect, False))

    def test_too_late(self):
        self.assertFalse(L.is_icon_double_click(100.0, 100.6, 0.5, (20, 20), self.rect, False))

    def test_elsewhere(self):
        self.assertFalse(L.is_icon_double_click(100.0, 100.2, 0.5, (60, 20), self.rect, False))

    def test_escape(self):
        self.assertFalse(L.is_icon_double_click(100.0, 100.2, 0.5, (20, 20), self.rect, True))

    def test_not_opened_from_icon(self):
        self.assertFalse(L.is_icon_double_click(None, 100.2, 0.5, (20, 20), self.rect, False))


class Mnemonic(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(L.parse_mnemonic("&File"), ("File", 0))
        self.assertEqual(L.parse_mnemonic("E&xit"), ("Exit", 1))
        self.assertEqual(L.parse_mnemonic("ファイル(&F)"), ("ファイル(F)", 5))
        self.assertEqual(L.parse_mnemonic("Save && Close"), ("Save & Close", None))
        self.assertEqual(L.parse_mnemonic("Plain"), ("Plain", None))


class GeometryRequest(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(L.adjust_size_request("800x600", 2, 25), "798x575")
        self.assertEqual(L.adjust_size_request("800x600+10+20", 2, 25), "798x575+10+20")
        self.assertEqual(L.adjust_size_request("800x600-0+-5", 0, 31), "800x569-0+-5")
        self.assertEqual(L.adjust_size_request("+10+20", 2, 25), "+10+20")


if __name__ == "__main__":
    unittest.main()
