"""Check original compact landmark drafts, slot reuse and viewport geometry."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-landmark.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark.json"


class CrossfireCompactLandmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def test_two_pinned_originals_guard_every_faction_actor_and_tile(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.record["reference"]["contract"], self.case["algorithm"])
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        world = self.output["world"]
        self.assertEqual(world["turn"], 1)
        self.assertEqual([len(world[key]) for key in ("players", "bases", "units")], [7, 7, 7])
        tiles = self.output["world_locations"]
        self.assertEqual(tiles["native_tile_count"], 1600)
        self.assertEqual(len({tuple(row[1:3]) for row in tiles["tiles"]}), 1600)
        self.assertEqual(self.trace["east-map"]["input_viewport_point"], [528, 216])
        target = self.output["target_tile"]
        self.assertEqual((target["x"], target["y"], target["address_offset_bytes"]), (21, 67, 59400))
        self.assertEqual(target["territory_owner_slot"], 1)

    def test_original_name_dialog_measures_cancel_and_prefilled_selection(self):
        open_dialog = self.trace["name-blank"]["paint"]["dialog"]
        self.assertIsNone(open_dialog["draft"])
        self.assertEqual(open_dialog["caption"]["bounds"], [295, 98, 501, 108])
        self.assertEqual(open_dialog["field_label"]["bounds"], [183, 129, 219, 140])
        self.assertEqual(open_dialog["field_frame_bounds"], [176, 122, 622, 151])
        self.assertEqual(open_dialog["buttons"]["ok"]["bounds"], [179, 159, 397, 179])
        self.assertEqual(open_dialog["buttons"]["cancel"]["bounds"], [401, 159, 619, 179])
        self.assertEqual(self.trace["cancel-parent"]["input_viewport_point"], [510, 169])
        self.assertEqual(self.trace["cancel-parent"]["native"]["landmarks"], [])
        self.assertIsNone(self.trace["create-empty"]["paint"]["dialog"]["draft"])
        drafted = self.trace["cancel-draft"]["paint"]["dialog"]["draft"]
        prefill = self.trace["rename-prefilled"]["paint"]["dialog"]
        self.assertEqual(prefill["draft"], drafted)
        self.assertEqual(drafted["bounds"], [226, 129, 314, 140])
        self.assertEqual(prefill["selection_bounds"], [226, 126, 315, 143])
        rename = self.trace["rename-draft"]["paint"]["dialog"]
        self.assertIsNone(rename["selection_bounds"])
        self.assertEqual(rename["draft"]["bounds"], [226, 129, 309, 140])

    def test_original_commit_renames_same_native_landmark_and_changes_painted_width(self):
        phases = (
            ("created-map", "TRACE RIDGE", [392, 235, 474, 244]),
            ("renamed-map", "TRACE PEAK", [395, 235, 470, 244]),
        )
        for stage, name, bounds in phases:
            with self.subTest(stage=stage):
                point = self.trace[stage]
                self.assertEqual(point["native"]["landmarks"], [{"slot": 0, "tile": [21, 67], "label": name}])
                self.assertEqual(point["paint"]["marker"], {"bounds": bounds, "label": name, "tile_xy": [21, 67]})
        self.assertEqual(self.trace["rename-draft"]["native"]["landmarks"],
                         self.trace["created-map"]["native"]["landmarks"])
        self.assertEqual(self.trace["created-map"]["native"]["camera"], self.trace["renamed-map"]["native"]["camera"])

    def test_index_keeps_measured_commands_paint_and_native_positions(self):
        expected = {
            "MOVE UNITS": [139, 248, 390, 262],
            "NAME LANDMARK": [139, 486, 390, 500],
            "ERASE LANDMARK": [139, 500, 390, 514],
        }
        commands = self.trace["rename-commands"]["paint"]["commands"]
        self.assertEqual({name: row["bounds"] for name, row in commands.items()}, expected)
        entries = list(walk_geometry(self.output, ("rectangle", "point")))
        marker = [row for row in entries if row[3] == "renamed-map" and row[2] == "TRACE PEAK"]
        self.assertEqual({(row[0], row[4], tuple(row[5])) for row in marker}, {
            ("point", MAP_TILE, (21, 67)),
            ("rectangle", VIEWPORT_SPACE, (395, 235, 470, 244)),
        })
        self.assertEqual([row[4] for row in entries if row[1][-1] == "selection_bounds"], [VIEWPORT_SPACE])


if __name__ == "__main__":
    unittest.main()
