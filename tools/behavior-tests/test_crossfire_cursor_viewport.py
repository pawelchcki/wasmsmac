"""Check measured original compact pointer positions, clipping, and target focus."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import LOCAL, VIEWPORT_SPACE, element_metadata, walk_geometry
from ui.original_xfixes_cursor import geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-cursor-viewport.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-cursor-viewport.json"


class CursorProjectionTests(unittest.TestCase):
    def test_projects_nontransparent_pixels_from_measured_hotspot_and_clips_to_viewport(self):
        pixels = [
            0, 0x01FFFFFF, 0,
            0xFF000000, 0, 0x80000000,
            0, 0xFF000000, 0,
        ]
        cursor = geometry((2, 2), (3, 3), (1, 1), pixels, (3, 3))
        self.assertEqual(cursor["bitmap_origin_viewport_point"], [1, 1])
        self.assertEqual(cursor["hotspot_viewport_point"], [2, 2])
        self.assertEqual(cursor["visible_bounds"], [1, 1, 3, 3])
        self.assertEqual(cursor["visible_nontransparent_pixels"], 2)
        self.assertEqual(cursor["bitmap"]["bounds"], [0, 0, 3, 3])
        self.assertEqual(cursor["bitmap"]["nontransparent_pixels"], 4)
        self.assertTrue(cursor["visible"])
        self.assertTrue(cursor["clipped"])

    def test_transparent_cursor_has_no_painted_bounds(self):
        cursor = geometry((0, 0), (2, 1), (1, 0), [0xFFFFFF, 0], (3, 3))
        self.assertEqual(cursor["bitmap_origin_viewport_point"], [-1, 0])
        self.assertIsNone(cursor["bitmap"]["bounds"])
        self.assertIsNone(cursor["visible_bounds"])
        self.assertEqual(cursor["visible_nontransparent_pixels"], 0)
        self.assertFalse(cursor["visible"])
        self.assertFalse(cursor["clipped"])


class CrossfireCursorViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {step["id"]: step for step in cls.output["trace"]}

    def test_two_fresh_captures_preserve_full_original_opening_and_selection(self):
        reference = self.record["reference"]
        self.assertEqual(reference["contract"], self.case["algorithm"])
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(reference["cursor_source"], "XFixesGetCursorImage on the original private X display")
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        world = self.output["world"]
        self.assertEqual(world["turn"], 1)
        self.assertEqual(len(world["bases"]), 7)
        self.assertEqual(len(world["units"]), 7)
        first = next(iter(self.trace.values()))
        for point in self.trace.values():
            self.assertEqual(point["camera"], first["camera"])
            self.assertEqual(point["native_selection"], {"mode": 1, "unit_runtime_id": 0})
            self.assertEqual(point["native_modal"], int(point["overlay"] is not None))

    def test_original_pointer_bitmap_and_hotspot_are_stable_across_sampled_targets(self):
        bitmap = {
            "space": LOCAL, "size": [24, 24], "bounds": [1, 1, 17, 24], "hotspot_local_point": [3, 1],
            "nontransparent_pixels": 272,
            "argb32_le_sha256": "849af2466ad1de9b620436d70a30686967b46aeea7300a7abdbda9445573f14f",
        }
        for step in self.case["input"]["steps"]:
            with self.subTest(step=step["id"]):
                cursor = self.trace[step["id"]]["cursor"]
                x, y = step["pointer"]
                self.assertEqual(cursor["hotspot_viewport_point"], [x, y])
                self.assertEqual(cursor["bitmap_origin_viewport_point"], [x - 3, y - 1])
                self.assertEqual(cursor["bitmap"], bitmap)
                self.assertTrue(cursor["visible"])
                if step["id"] != "clipped-bottom":
                    self.assertFalse(cursor["clipped"])
                    self.assertEqual(cursor["visible_bounds"], [x - 2, y, x + 14, y + 23])
                    self.assertEqual(cursor["visible_nontransparent_pixels"], 272)
        clipped = self.trace["clipped-bottom"]["cursor"]
        self.assertTrue(clipped["clipped"])
        self.assertEqual(clipped["visible_bounds"], [613, 581, 629, 600])
        self.assertEqual(clipped["visible_nontransparent_pixels"], 230)

    def test_hover_targets_are_observed_and_escape_restores_the_map(self):
        expected = {
            "city-caption": ("GAIA'S LANDING", [392, 235, 473, 246]),
            "scout-highlight": ("Scout Patrol highlight", [423, 177, 436, 204]),
            "hud-menu": ("MENU", [43, 365, 83, 375]),
            "popup-action": ("ACTION...", [529, 260, 731, 274]),
            "upgrade-row": ("UPGRADE UNIT", [573, 478, 795, 492]),
            "clipped-bottom": ("SKIP TURN", [573, 576, 795, 590]),
        }
        for step, (name, bounds) in expected.items():
            with self.subTest(step=step):
                point = self.trace[step]
                self.assertEqual((point["target"]["label"], point["target"]["bounds"]), (name, bounds))
                if point["overlay"]:
                    self.assertTrue(point["target"]["selected"])
        hud = self.trace["hud-menu"]["target"]
        self.assertTrue(hud["hovered"])
        self.assertEqual(hud["tooltip"], {
            "label": "ACTIVATE THE MAIN GAME MENU", "bounds": [0, 349, 169, 363],
            "glyph_bounds": [3, 352, 162, 361], "viewport_edges": ["left"],
        })
        self.assertEqual(self.trace["popup-open"]["overlay"]["bounds"], [529, 218, 731, 386])
        self.assertEqual(self.trace["action-open"]["overlay"]["bounds"], [573, 268, 795, 590])
        self.assertIsNone(self.trace["map-restored"]["overlay"])
        self.assertEqual(self.trace["map-restored"]["target"], self.trace["city-caption"]["target"])
        self.assertEqual(self.trace["map-restored"]["cursor"], self.trace["city-caption"]["cursor"])

    def test_location_index_includes_viewport_and_bitmap_local_pointer_geometry(self):
        entries = [entry for entry in walk_geometry(self.output, ("rectangle", "point"))
                   if entry[2] == "X server mouse cursor"]
        self.assertEqual(len(entries), 50)
        for _, path, _, step, space, geometry_value in entries:
            cursor = self.trace[step]["cursor"]
            expected = cursor["bitmap"][path[-1]] if "bitmap" in path else cursor[path[-1]]
            self.assertEqual(geometry_value, expected)
            self.assertEqual(space, LOCAL if "bitmap" in path else VIEWPORT_SPACE)
            metadata = element_metadata(self.output, path, space)
            if space == VIEWPORT_SPACE:
                self.assertEqual(metadata["viewport_size"], [800, 600])
                self.assertEqual(metadata["element_state"], {"visible": True, "clipped": step == "clipped-bottom"})


if __name__ == "__main__":
    unittest.main()
