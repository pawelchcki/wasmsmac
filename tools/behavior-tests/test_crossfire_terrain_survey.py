"""Check original Terrain Survey indicators and linked map locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-terrain-survey.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-terrain-survey.json"


class CrossfireTerrainSurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def test_pinned_repeat_guards_all_original_players_and_native_map_locations(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["contract"], self.case["algorithm"])
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        world = self.output["world"]
        self.assertEqual(world["turn"], 1)
        self.assertEqual([len(world[k]) for k in ("players", "bases", "units")], [7, 7, 7])
        census = self.output["world_locations"]
        self.assertEqual(census["native_tile_count"], 1600)
        self.assertEqual(len({tuple(row[1:3]) for row in census["tiles"]}), 1600)
        opening = self.trace["opening"]
        for checkpoint in self.trace.values():
            self.assertEqual(checkpoint["camera"], opening["camera"])
            self.assertEqual(checkpoint["hud"], opening["hud"])
            self.assertEqual(checkpoint["native_selection"], {"mode": 1, "unit_runtime_id": 0})
            self.assertTrue(checkpoint["native_preferences"]["show_base_names"])
        self.assertEqual(opening["camera"]["target_tile_xy"], [19, 67])

    def test_survey_and_recenter_hide_paint_while_flatten_toggle_redraws_it(self):
        steps = self.case["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        self.assertEqual(steps[2]["wait_seconds"], 3)
        opening = self.trace["opening"]["indicators"]
        self.assertEqual({k: v["bounds"] for k, v in opening.items()}, {
            "base_label": [392, 235, 473, 246],
            "production_label": [393, 249, 473, 260],
            "scout_highlight": [423, 177, 436, 204],
        })
        self.assertEqual(opening["base_label"]["ink_pixel_count"], 226)
        self.assertEqual(opening["production_label"]["ink_pixel_count"], 199)
        for step in steps:
            with self.subTest(step=step["id"]):
                point = self.trace[step["id"]]
                self.assertEqual(point["native_preferences"]["flattened_terrain"], step.get("flatten", False))
                if step["indicators"]:
                    self.assertEqual(point["indicators"], opening)
                else:
                    for key, actor in point["indicators"].items():
                        self.assertEqual(actor["entity_id"], opening[key]["entity_id"])
                        self.assertEqual(actor["tile_xy"], [19, 67])
                        self.assertFalse(actor["visible"])
                        self.assertIsNone(actor["bounds"])
                    for key in ("base_label", "production_label"):
                        self.assertEqual(point["indicators"][key]["ink_pixel_count"], 0)

    def test_scoped_map_paint_and_native_tiles_keep_distinct_indexed_coordinates(self):
        difference = self.trace["terrain-survey"]["survey_paint_difference"]
        self.assertEqual(difference["bounds"], [285, 121, 474, 261])
        self.assertEqual(difference["ink_pixel_count"], 2862)
        hits = set()
        for left, top, right, bottom in difference["pixel_row_bounds"]:
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 342)
            self.assertEqual(bottom - top, 1)
            next_run = {(x, top) for x in range(left, right)}
            self.assertTrue(hits.isdisjoint(next_run))
            hits.update(next_run)
        self.assertEqual(len(hits), difference["ink_pixel_count"])
        self.assertFalse(any(401 <= x < 420 and 172 <= y < 198 for x, y in hits))

        entries = list(walk_geometry(self.output, ("rectangle", "point")))
        observed = [row for row in entries if "survey_paint_difference" in row[1]]
        self.assertEqual(len(observed), len(difference["pixel_row_bounds"]) + 1)
        self.assertEqual({(row[3], row[4]) for row in observed}, {("terrain-survey", VIEWPORT_SPACE)})
        native_tiles = [row for row in entries if row[0] == "point" and "tiles" in row[1]]
        self.assertEqual(len(native_tiles), 1600)
        self.assertEqual({row[4] for row in native_tiles}, {MAP_TILE})


if __name__ == "__main__":
    unittest.main()
