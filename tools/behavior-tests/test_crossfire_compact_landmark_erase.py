"""Check original compact landmark erase confirmation and locations."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-landmark-erase.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark-erase.json"
PREFIX = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark.json"


class CrossfireCompactLandmarkEraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def test_two_originals_replay_the_pinned_nineteen_checkpoint_prefix(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.record["reference"]["contract"], self.case["algorithm"])
        self.assertEqual(self.output["root_original_sha256"], sha256(PREFIX.read_bytes()).hexdigest())
        self.assertEqual(self.output["root_original_checkpoints"], 19)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        self.assertEqual([len(self.output["world"][key]) for key in ("players", "bases", "units")], [7, 7, 7])
        self.assertEqual({tuple(point["native"]["cursor"]) for point in self.trace.values()}, {(21, 67)})

    def test_all_map_commands_and_the_actual_erase_input_are_measured(self):
        original = self.trace["erase-commands"]["paint"]["menu"]["cascade"]
        self.assertEqual(original, self.trace["erase-reopen-commands"]["paint"]["menu"]["cascade"])
        self.assertEqual(original["frame_bounds"], [139, 247, 390, 585])
        rows = original["rows"]
        self.assertEqual([row["index"] for row in rows], list(range(24)))
        self.assertEqual([row["index"] for row in rows if row.get("separator")], [1, 8, 14, 20])
        self.assertEqual(rows[0]["label"], "MOVE UNITS")
        self.assertEqual(rows[18]["label"], "ERASE LANDMARK")
        self.assertEqual(rows[18]["glyph_bounds"], [151, 503, 242, 512])
        self.assertEqual(rows[18]["shortcut_bounds"], [314, 503, 378, 512])
        self.assertEqual(self.trace["erase-default-no"]["input_viewport_point"], [196, 507])

    def test_default_no_and_selected_yes_have_measured_focus(self):
        before = self.trace["erase-default-no"]["paint"]["dialog"]
        self.assertEqual(before, self.trace["erase-reopened-no"]["paint"]["dialog"])
        yes = self.trace["erase-selected-yes"]["paint"]["dialog"]
        self.assertEqual(before["caption"]["bounds"], [316, 98, 480, 108])
        self.assertEqual(before["prompt"]["bounds"], [181, 125, 398, 136])
        self.assertIn("TRACE PEAK", before["prompt"]["label"])
        self.assertEqual(before["ok"]["bounds"], [180, 197, 617, 217])
        self.assertEqual([(row["label"], row["selected"], row["bounds"]) for row in before["choices"]],
                         [("NO", True, [180, 147, 617, 166]), ("YES", False, [180, 169, 617, 188])])
        self.assertEqual([(row["label"], row["selected"]) for row in yes["choices"]], [("NO", False), ("YES", True)])

    def test_landmark_survives_no_and_vanishes_only_after_yes_commit(self):
        original = [{"slot": 0, "tile": [21, 67], "label": "TRACE PEAK"}]
        for name, stage in self.trace.items():
            with self.subTest(name=name):
                self.assertEqual(stage["native"]["landmarks"], original if name not in
                                 {"erase-confirmed-parent", "erased-map"} else [])
        declined = self.trace["erase-declined-map"]["paint"]["marker"]
        self.assertEqual(declined["bounds"], [395, 235, 470, 244])
        self.assertNotIn("marker", self.trace["erased-map"]["paint"])
        search = walk_geometry(self.output, ("rectangle", "point"))
        marker = {(row[0], row[4], tuple(row[5])) for row in search
                  if row[2:4] == ("TRACE PEAK", "erase-declined-map")}
        self.assertEqual(marker, {("point", MAP_TILE, (21, 67)),
                                  ("rectangle", VIEWPORT_SPACE, (395, 235, 470, 244))})


if __name__ == "__main__":
    unittest.main()
