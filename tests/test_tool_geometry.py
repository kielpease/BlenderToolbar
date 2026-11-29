"""Pure regression tests for decoding bundled Blender tool icon geometry."""

import unittest

from blender_toolbar.icons.tool_geometry import decode_tool_geometry, rasterize_tool_geometry


def triangle():
    return b'VCO\x00' + bytes((255, 255, 0, 0)) + bytes((0, 0, 255, 0, 0, 255)) + bytes((255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 128))


class ToolGeometryTests(unittest.TestCase):
    def test_antialiased_pixels_keep_edges_and_color(self):
        pixels = rasterize_tool_geometry(decode_tool_geometry(triangle()), 16)
        self.assertEqual(len(pixels), 16 * 16 * 4)
        self.assertTrue(any(0 < alpha < 1 for alpha in pixels[3::4]))
        self.assertTrue(all(0 <= channel <= 1 for channel in pixels))
        self.assertGreater(sum(pixels[3::4]), 40)
        with self.assertRaises(ValueError):
            rasterize_tool_geometry(decode_tool_geometry(triangle()), 512)
    def test_normalized_triangle_and_rgba(self):
        geometry = decode_tool_geometry(triangle())
        self.assertEqual(geometry.positions, ((0, 0), (1, 0), (0, 1)))
        self.assertEqual(geometry.colors[0], (1, 0, 0, 1))
        self.assertAlmostEqual(geometry.colors[2][3], 128 / 255)

    def test_unknown_truncated_empty_and_zero_range_fail(self):
        valid = triangle()
        candidates = (b'', valid[:8], b'BAD\x00' + valid[4:], valid[:-1], valid[:4] + bytes((0, 255, 0, 0)) + valid[8:])
        for candidate in candidates:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                decode_tool_geometry(candidate)


if __name__ == '__main__':
    unittest.main()
