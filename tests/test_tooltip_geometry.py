"""Regression checks for tooltip occlusion by overlapping Blender regions."""

import unittest

from blender_toolbar.ui.tooltip_geometry import free_rectangles, place_box


class TooltipPlacementTests(unittest.TestCase):
    def test_overlapping_top_menus_and_sidebars(self):
        blocked = ((0, 370, 800, 400), (0, 0, 48, 370), (560, 0, 800, 370))
        free = free_rectangles((0, 0, 800, 400), blocked, 8)
        box = place_box(free, 250, 80, (780, 400))
        self.assertIsNotNone(box)
        self.assertLessEqual(box[2], 552)
        self.assertLessEqual(box[3], 362)
        self.assertGreaterEqual(box[0], 56)

    def test_floating_redo_panel(self):
        blocked = ((100, 180, 400, 300),)
        box = place_box(free_rectangles((0, 0, 600, 400), blocked, 8),
                        250, 60, (100, 280))
        self.assertIsNotNone(box)
        self.assertTrue(box[2] <= 92 or box[0] >= 408 or box[3] <= 172 or box[1] >= 308)

    def test_no_room_hides_instead_of_overlapping(self):
        self.assertIsNone(place_box(free_rectangles((0, 0, 200, 80), (), 8),
                                   190, 70, (0, 80)))

    def test_controls_outside_content_do_not_move_box(self):
        free = free_rectangles((0, 0, 500, 300), ((0, 320, 500, 350),), 8)
        self.assertEqual(place_box(free, 200, 60, (20, 280)), (20, 220, 220, 280))


if __name__ == '__main__':
    unittest.main()
