"""Check original selection beside two map landmarks with opposite insertion orders."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-landmark-neighbors.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark-neighbors.json"
EAST = "crossfire-compact-landmark-two-neighbors-east-placed-first"
WEST = "crossfire-compact-landmark-two-neighbors-west-placed-first"
PEAK, BASIN = "TRACE PEAK", "TRACE BASIN"


class CrossfireCompactLandmarkNeighborsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, suite)
        cls.trace = {key: {stage["id"]: stage for stage in value["trace"]} for key, value in cls.outputs.items()}

    def test_repeats_pin_both_original_placement_routes(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(set(self.outputs), {EAST, WEST})
        self.assertEqual(self.outputs[EAST]["world"], self.outputs[WEST]["world"])
        for case, result in self.outputs.items():
            with self.subTest(case=case):
                self.assertEqual(result["size"], [800, 600])
                self.assertEqual(len(self.trace[case]), 22)
                self.assertEqual(result["opening_checkpoints"], 2)
                self.assertEqual([len(result["world"][key]) for key in ("players", "bases", "units")], [7, 7, 7])

    def test_same_original_label_is_selected_across_opposite_native_slot_orders(self):
        for case, order, cursor_point in ((EAST, [PEAK, BASIN], [528, 216]), (WEST, [BASIN, PEAK], [384, 192])):
            with self.subTest(case=case):
                scene = self.trace[case]["shared-cursor"]
                self.assertEqual(scene["input_viewport_point"], cursor_point)
                self.assertEqual(scene["native"]["cursor"], [20, 66])
                self.assertEqual(scene["native"]["camera"]["target_tile_xy"], [20, 66])
                self.assertEqual([row["label"] for row in scene["native"]["landmarks"]], order)
                selected = self.trace[case]["selected-name"]["paint"]["dialog"]
                self.assertEqual(selected["draft"]["label"], PEAK)
                self.assertEqual(selected["draft"]["bounds"], [226, 129, 309, 140])
                self.assertEqual(selected["selection_bounds"], [226, 126, 310, 143])
                self.assertEqual(self.trace[case]["name-canceled"]["native"]["landmarks"], scene["native"]["landmarks"])
                menu = self.trace[case]["erase-commands"]["paint"]["menu"]["cascade"]
                self.assertEqual(len(menu["rows"]), 24)
                self.assertEqual(menu["rows"][18]["glyph_bounds"], [151, 503, 242, 512])

    def test_native_erasure_and_visible_label_agree_for_both_inputs(self):
        for case, previous_basin_slot in ((EAST, 1), (WEST, 0)):
            with self.subTest(case=case):
                before = self.trace[case]["shared-cursor"]["paint"]["labels"]
                self.assertEqual({row["label"]: row["bounds"] for row in before}, {
                    PEAK: [443, 259, 518, 268], BASIN: [297, 235, 377, 244],
                })
                self.assertEqual(before[1]["native_slot"], previous_basin_slot)
                prompt = self.trace[case]["erase-default"]["paint"]["dialog"]
                self.assertEqual(prompt["prompt"]["label"], 'ERASE THE LANDMARK "TRACE PEAK"?')
                self.assertEqual(prompt["prompt"]["bounds"], [181, 125, 398, 136])
                self.assertTrue(prompt["choices"][0]["selected"])
                self.assertTrue(self.trace[case]["erase-selected"]["paint"]["dialog"]["choices"][1]["selected"])
                settled = self.trace[case]["surviving-label"]
                self.assertEqual(settled["native"]["landmarks"], [{"slot": 0, "tile": [18, 66], "label": BASIN}])
                self.assertEqual(settled["paint"]["labels"], [dict(before[1], native_slot=0)])
                geometry = walk_geometry(self.outputs[case], ("point", "rectangle"))
                survivor = {(row[0], row[4], tuple(row[5])) for row in geometry
                            if row[2:4] == (BASIN, "surviving-label")}
                self.assertEqual(survivor, {("point", MAP_TILE, (18, 66)),
                                            ("rectangle", VIEWPORT_SPACE, (297, 235, 377, 244))})


if __name__ == "__main__":
    unittest.main()
