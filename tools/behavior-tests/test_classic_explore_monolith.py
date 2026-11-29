"""Verify a real original Classic Monolith discovery and its measured locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-explore-monolith.json"
OBSERVATION = UI / "observations/smac-gog-classic-explore-monolith.json"
EXPLORE_CASES = UI / "cases/classic-explore-viewport.json"
EXPLORE_RECORD = UI / "observations/smac-gog-classic-explore-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicExploreMonolithTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.explore, = validate_observations(read_json(EXPLORE_RECORD), read_json(EXPLORE_CASES)).values()
        cls.trace = {row["id"]: row for row in cls.output["trace"]}

    def test_two_fresh_originals_match_the_verified_explore_command_source(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["matched_explore_checkpoints"], 4)
        self.assertEqual(self.output["rng"], {"seed": 3, "readback": {"crt": 3, "game": 3}})

    def test_actual_rover_path_spends_movement_without_adding_an_actor(self):
        found = self.trace["monolith-notice"]
        self.assertEqual(found["movement"], [
            {"tile_xy": [26, 20], "moves_spent": 0},
            {"tile_xy": [26, 18], "moves_spent": 3},
            {"tile_xy": [28, 18], "moves_spent": 6},
        ])
        before = self.explore["trace"][3]["world"]
        world = found["world"]
        self.assertEqual(len(world["players"]), 7)
        self.assertEqual(len(world["units"]), 9)
        self.assertEqual(world["bases"], before["bases"])
        self.assertEqual(world["units"][:6] + world["units"][7:], before["units"][:6] + before["units"][7:])
        actor = world["units"][6]
        self.assertEqual((actor["x"], actor["y"], actor["home_slot"], actor["moves_spent"], actor["damage"], actor["order"]),
                         (28, 18, 2, 6, 0, 0))
        for phase in ("notice-acknowledged", "rover-reselected"):
            self.assertEqual(self.trace[phase]["world"], world)
        for phase, active in (("monolith-notice", True), ("notice-acknowledged", True), ("rover-reselected", False)):
            with self.subTest(phase=phase):
                enabled = [row["slot"] for row in self.trace[phase]["exploration_flags"] if row["explore_flag_0x4000"]]
                self.assertEqual(enabled, [6] if active else [])


    def test_destination_tile_words_change_and_survive_notice_and_reselection(self):
        target = [28, 18]
        before = next(row for row in self.output["before_discovery"] if row["tile_xy"] == target)
        after = next(row for row in self.trace["monolith-notice"]["tile_fields"] if row["tile_xy"] == target)
        self.assertEqual((before["offset"], after["offset"]), (19624, 19624))
        self.assertEqual((before["item_word"], after["item_word"], after["word_at_32"]), (0x10001000, 0x10103002, 0x10103002))
        for phase in ("notice-acknowledged", "rover-reselected"):
            self.assertEqual(self.trace[phase]["tile_fields"], self.trace["monolith-notice"]["tile_fields"])

    def test_acknowledgment_and_reselected_tile_panel_have_measured_locations(self):
        found = self.trace["monolith-notice"]["locations"]
        self.assertEqual(found["discovery"], "Monolith")
        ok, = [row for row in found["elements"] if row["id"] == "ok"]
        self.assertEqual(ok["bounds"], [153, 322, 644, 342])
        selected = self.trace["rover-reselected"]
        self.assertEqual(selected["input_viewport_point"], [432, 110])
        self.assertEqual(selected["locations"]["tile_xy"], [28, 18])
        caption, = [row for row in selected["locations"]["elements"] if row["id"] == "monolith"]
        self.assertEqual((caption["label"], caption["bounds"]), ("MONOLITH", [147, 479, 187, 486]))
        energy, = [row["label"] for row in selected["locations"]["elements"] if row["id"] == "energy"]
        self.assertEqual(energy, "ENERGY: 91")
        geometry = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                    for row in walk_geometry(self.output, ("point", "rectangle"))}
        note = ("rectangle", "Monolith discovery line 1", "monolith-notice", VIEWPORT_SPACE, (357, 125, 577, 137))
        self.assertTrue(note in geometry, note)
        actor = ("point", "Unity Rover", "rover-reselected", MAP_TILE, (28, 18))
        self.assertTrue(actor in geometry, actor)


if __name__ == "__main__":
    unittest.main()
