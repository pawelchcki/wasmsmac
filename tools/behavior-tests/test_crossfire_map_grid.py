"""Check the original compact map and base grid settings and painted locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-map-grid.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-map-grid.json"


class CrossfireMapGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}

    def test_two_original_captures_follow_all_four_native_grid_states(self):
        ref = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(ref["contract"], self.case["algorithm"])
        self.assertEqual(ref["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(ref["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["map_paint_scope_bounds"], [0, 0, 800, 342])
        world = self.output["world"]
        self.assertEqual(world["turn"], 1)
        self.assertEqual([len(world[key]) for key in ("players", "bases", "units")], [7, 7, 7])
        expected = self.case["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in expected])
        opening = self.trace["grids-off"]
        for step in expected:
            point = self.trace[step["id"]]
            self.assertEqual(point["native_preferences"], {
                "map_grid_hidden_bit": not step["map_grid"], "base_grid_shown_bit": step["base_grid"],
            })
            self.assertEqual(point["camera"], opening["camera"])
            self.assertEqual(point["hud"], opening["hud"])
        self.assertEqual(opening["camera"]["target_tile_xy"], [19, 67])
        self.assertEqual(opening["camera"]["pixels_per_tile_xy"], [96, 48])
        restored = self.trace["grids-restored"]
        self.assertEqual(opening["native_preferences"], restored["native_preferences"])
        self.assertEqual(opening["grid_paint"], {})
        self.assertEqual(restored["grid_paint"], {})
        self.assertTrue(self.output["scoped_off_paint_restored"])
        self.assertEqual(self.case["input"]["volatile_paint_region"], [401, 172, 420, 198])

    def test_original_map_grid_controls_are_measured_before_the_grid_is_shown(self):
        cascade = self.trace["map-cascade"]["menu"]["cascade"]
        self.assertEqual(cascade["heading"], "map")
        first, second = cascade["rows"]
        self.assertEqual((first["label"], first["shortcut"], first["bounds"]),
                         ("TOGGLE MAP GRID", "CTRL+G", [139, 388, 390, 402]))
        self.assertEqual((second["label"], second["shortcut"], second["bounds"]),
                         ("TOGGLE BASE GRID", "CTRL+SHIFT+G", [139, 402, 390, 416]))
        self.assertFalse(first["selected"])
        focused, base = self.trace["map-grid-focus"]["menu"]["cascade"]["rows"]
        self.assertTrue(focused["selected"])
        self.assertFalse(base["selected"])
        parent = self.trace["map-grid-click-returns-parent"]
        self.assertEqual(parent["input_viewport_point"], [194, 396])
        self.assertIsNone(parent["menu"]["cascade"])
        self.assertFalse(parent["native_preferences"]["map_grid_hidden_bit"])
        self.assertIsNone(self.trace["map-grid-on"]["menu"])

    def test_original_grid_ink_keeps_exact_row_locations_in_the_map_crop(self):
        def pixels(paint):
            all_pixels = []
            for left, top, right, bottom in paint["pixel_row_bounds"]:
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 342)
                self.assertEqual(bottom - top, 1)
                all_pixels.extend((x, top) for x in range(left, right))
            self.assertEqual(len(all_pixels), len(set(all_pixels)))
            self.assertEqual(len(all_pixels), paint["ink_pixel_count"])
            return set(all_pixels)

        map_once = self.trace["map-grid-on"]["grid_paint"]["map_grid"]
        both = self.trace["both-grids-on"]["grid_paint"]
        base_once = self.trace["base-grid-on"]["grid_paint"]["base_grid"]
        self.assertEqual(map_once, both["map_grid"])
        map_pixels = pixels(map_once)
        self.assertEqual(map_once["bounds"], [289, 145, 576, 288])
        self.assertEqual(len(map_pixels), 1363)
        self.assertEqual(sum(row[-1] for row in map_once["paint_rgb_counts"]), 1363)
        red_both = pixels(both["base_grid"])
        red_base = pixels(base_once)
        self.assertEqual(both["base_grid"]["bounds"], [242, 120, 624, 240])
        self.assertEqual(base_once["bounds"], [242, 120, 624, 240])
        self.assertEqual((len(red_both), len(red_base)), (477, 473))
        self.assertEqual(red_both - red_base, {(289, 168), (432, 144), (337, 144), (433, 144)})
        self.assertFalse(red_base - red_both)
        self.assertTrue(map_pixels.isdisjoint(red_both))

    def test_index_exposes_every_measured_ink_run_in_viewport_coordinates(self):
        found = [entry for entry in walk_geometry(self.output, ("rectangle",))
                 if "pixel_row_bounds" in entry[1]]
        expected = sum(len(group["pixel_row_bounds"]) for point in self.trace.values()
                       for group in point["grid_paint"].values())
        self.assertEqual(len(found), expected)
        self.assertTrue(found)
        self.assertEqual({entry[4] for entry in found}, {VIEWPORT_SPACE})
        self.assertEqual({entry[3] for entry in found}, {"map-grid-on", "both-grids-on", "base-grid-on"})


if __name__ == "__main__":
    unittest.main()
