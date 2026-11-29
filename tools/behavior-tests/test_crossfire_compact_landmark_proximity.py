"""Check original compact landmark proximity, independent placement and compaction."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-landmark-proximity.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark-proximity.json"


class CrossfireCompactLandmarkProximityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def native(self, phase):
        return self.trace[phase]["native"]

    def markers(self, phase):
        return self.trace[phase]["paint"]["markers"]

    def test_repeat_keeps_original_fixture_identity_and_all_checkpoints(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["root_original_sha256"], self.case["input"]["prefix_sha256"])
        self.assertEqual(self.output["root_original_checkpoints"], 19)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        self.assertEqual([len(self.output["world"][key]) for key in ("players", "bases", "units")], [7, 7, 7])

    def test_adjacent_selection_opens_the_existing_designation(self):
        adjacent = self.native("adjacent-prefilled")
        self.assertEqual(adjacent["cursor"], [22, 66])
        self.assertEqual(adjacent["landmarks"], [{"slot": 0, "tile": [21, 67], "label": "TRACE PEAK"}])
        self.assertEqual(self.trace["adjacent-map"]["input_viewport_point"], [480, 192])
        dialog = self.trace["adjacent-prefilled"]["paint"]["dialog"]
        self.assertEqual(dialog["draft"]["label"], "TRACE PEAK")
        self.assertEqual(dialog["draft"]["bounds"], [226, 129, 309, 140])
        self.assertIsNotNone(dialog["selection_bounds"])
        self.assertEqual(self.native("adjacent-renamed-map")["landmarks"],
                         [{"slot": 0, "tile": [21, 67], "label": "TRACE HOLLOW"}])
        self.assertEqual(self.markers("adjacent-renamed-map")[0]["bounds"], [337, 259, 433, 268])

    def test_distant_name_creates_two_independent_painted_labels(self):
        before = self.trace["distant-blank"]
        self.assertEqual(before["native"]["cursor"], [16, 68])
        self.assertIsNone(before["paint"]["dialog"]["draft"])
        both = self.markers("distant-two-labels")
        self.assertEqual([(row["native_slot"], row["tile_xy"], row["bounds"]) for row in both], [
            (0, [21, 67], [625, 211, 721, 220]),
            (1, [16, 68], [393, 235, 473, 244]),
        ])

    def test_confirmed_erasure_compacts_only_the_slot_of_the_survivor(self):
        before = self.markers("return-to-first")
        after, = self.markers("remaining-map-label")
        self.assertEqual(self.native("erase-selected-yes")["landmarks"], self.native("return-to-first")["landmarks"])
        prompt = self.trace["erase-default-no"]["paint"]["dialog"]["prompt"]
        self.assertEqual(prompt["bounds"], [181, 125, 417, 136])
        self.assertEqual(prompt["label"], 'ERASE THE LANDMARK "TRACE HOLLOW"?')
        self.assertEqual(after, dict(before[1], native_slot=0))
        self.assertEqual(self.native("remaining-map-label")["landmarks"],
                         [{"slot": 0, "tile": [16, 68], "label": "TRACE BASIN"}])
        geometry = walk_geometry(self.output, ("point", "rectangle"))
        basin = {(row[0], row[4], tuple(row[5])) for row in geometry
                 if row[2:4] == ("TRACE BASIN", "remaining-map-label")}
        self.assertEqual(basin, {("point", MAP_TILE, (16, 68)),
                                   ("rectangle", VIEWPORT_SPACE, (153, 259, 233, 268))})


if __name__ == "__main__":
    unittest.main()
