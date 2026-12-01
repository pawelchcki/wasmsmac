"""Check the matched original targeted production attempt without original assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = UI / "cases/design-workshop-algorithmic-target.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-algorithmic-target.json"
PREFIX_CASE = UI / "cases/design-workshop-algorithmic-enhancement.json"
PREFIX_RECORD = UI / "observations/smacx-gog-2.0-design-workshop-algorithmic-enhancement.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
TRUCE, VENDETTA = 0xC801000C, 0xC8000118


class WorkshopAlgorithmicTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite, cls.document = read_json(CASE), read_json(RECORD)
        output = validate_observations(cls.document, cls.suite)
        cls.cases = {case["input"]["prototype_slot"]: (case["input"], output[case["id"]])
                     for case in cls.suite["cases"]}
        cls.trace = {slot: {row["id"]: row for row in record["trace"]}
                     for slot, (_, record) in cls.cases.items()}

    @staticmethod
    def items(point):
        return {item["id"]: item for item in point["locations"]["elements"]}

    def test_original_fixture_seed_and_frozen_workshop_prefix(self):
        reference = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual((reference["contract"], reference["executable_sha256"]),
                         ("ui.workshop_algorithmic_hive_hq_target.v1", ORIGINAL))
        self.assertEqual(set(self.cases), {6, 127})
        prefix = read_json(PREFIX_RECORD)
        observed = validate_observations(prefix, read_json(PREFIX_CASE))
        self.assertEqual(reference["frozen_prefix_sha256"], sha256(PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ("assets_sha256", "map_sha256", "gaian_effective_source_sha256", "engine_version"):
            self.assertEqual(reference[key], prefix["reference"][key])
        for slot, (case, output) in self.cases.items():
            self.assertEqual(output["rng_setup_readback"], {"crt": 1, "game": 1})
            if slot == 6:
                self.assertEqual(case["activation_rng"], {"after_checkpoint": "select-proceed", "seed": 1})
                self.assertEqual(output["rng_activation_readback"], {"crt": 1, "game": 1})
            else:
                self.assertNotIn("activation_rng", case)
                self.assertIsNone(output["rng_activation_readback"])
                self.assertEqual(output["trace"][-1]["id"], "select-proceed")
            self.assertEqual(output["matched_prefix_checkpoints"], {6: 28, 127: 30}[slot])
            prelude = observed[case["prefix_case"]]["trace"][output["matched_prefix_checkpoints"] - 1]
            self.assertEqual(output["trace"][0], prelude)
            actor = prelude["world"]["units"][-1]
            self.assertEqual((actor["runtime_id"], actor["owner"], actor["x"], actor["y"], actor["prototype_id"]),
                             (7, 1, 1, 5, slot))
            roster = {row["slot"]: row for row in prelude["prototypes"]}
            self.assertEqual(roster[slot]["ability_flags"], {6: 0, 127: 0x10000000}[slot])

    def test_target_options_focus_and_actual_signed_security_quotes(self):
        for slot, trace in self.trace.items():
            scope_odds = {6: [[100, 50], [50, 0]], 127: [[100, 75], [75, 50]]}[slot]
            self.assertEqual(trace["select-specific-target"]["readouts"], {"focus": 1, "percentages": scope_odds})
            self.assertTrue(self.items(trace["select-specific-target"])["mission-option-1"]["selected"])
            for name, focus in (("open-target-chooser", 0), ("select-scout-patrol-production", 1)):
                items = self.items(trace[name])
                rows = [items[f"target-option-{index}"] for index in range(3)]
                self.assertEqual([row["label"] for row in rows],
                                 ["PERIMETER DEFENSE", "SCOUT PATROL (PRODUCTION)", "ATTEMPT TO ABORT MISSION"])
                self.assertEqual([row["bounds"] for row in rows],
                                 [[182, 340, 839, 360], [182, 362, 839, 382], [182, 384, 839, 404]])
                self.assertEqual([index for index, row in enumerate(rows) if row["selected"]], [focus])
            quote = {6: [0, -50], 127: [50, 25]}[slot]
            for name, focus in (("headquarters-security-warning", 0), ("select-proceed", 1)):
                self.assertEqual(trace[name]["readouts"], {"focus": focus, "percentages": quote})
                items = self.items(trace[name])
                self.assertTrue(items[f"target-option-{focus}"]["selected"])
                self.assertEqual(items["security-quote"]["bounds"], [508, 446, {6: 581, 127: 584}[slot], 461])
                if slot == 6:
                    self.assertEqual(items["security-quote-minus"]["bounds"], [543, 453, 548, 455])
                else:
                    self.assertNotIn("security-quote-minus", items)

    def test_compromise_removes_only_the_same_probe_and_hive_keeps_production(self):
        trace = self.trace[6]
        opening, report = trace["sabotage-scope"], trace["team-compromised"]
        self.assertEqual([row["id"] for row in opening["world"]["players"]], list(range(1, 8)))
        self.assertEqual(report["world"]["units"], opening["world"]["units"])
        self.assertEqual(report["probe"]["probe_action"], 10)
        self.assertIn("COMPROMISED", self.items(report)["message-1"]["label"])
        self.assertIn("ELIMINATED", self.items(report)["message-2"]["label"])
        self.assertEqual(self.items(report)["ok"]["bounds"], [182, 422, 840, 442])
        hive = opening["production"][1]
        self.assertEqual((hive["id"], hive["owner"], hive["minerals"], hive["mineral_mirror"], hive["facility_ids"]),
                         (1, 2, 5, 5, [1, 4]))
        self.assertEqual((opening["cities"][1]["current"], opening["cities"][1]["waiting"]), (2, []))
        expected_world = deepcopy(opening["world"])
        expected_tiles = deepcopy(opening["tile_anchors"])
        staging, = [tile for tile in expected_tiles if tile["xy"] == [1, 5]]
        self.assertTrue(staging["vehicle_present"])
        for name, row in trace.items():
            if name == "hive-vendetta":
                expected_world["units"].pop()
                staging["vehicle_present"] = False
                self.assertIsNone(row["probe"])
                self.assertEqual(row["map_selection"], {"mode": 1, "unit_runtime_id": -1})
            self.assertEqual(row["world"], expected_world)
            self.assertEqual(row["tile_anchors"], expected_tiles)
            for key in ("production", "energy", "cities", "prototypes"):
                self.assertEqual(row[key], opening[key])
            relationships = deepcopy(opening["diplomacy"]["relationships"])
            for owner, peer in ((1, 2), (2, 1)):
                flag = relationships[f"player:{owner}"]["status"][peer]
                self.assertEqual(flag, TRUCE)
                if name == "resolved":
                    relationships[f"player:{owner}"]["status"][peer] = VENDETTA
            self.assertEqual(row["diplomacy"]["relationships"], relationships)
        self.assertEqual(trace["resolved"]["map_selection"], {"mode": 1, "unit_runtime_id": 0})
        self.assertEqual(trace["resolved"]["camera"]["target_tile_xy"], [19, 67])
        self.assertEqual(self.items(trace["resolved"])["tile-coordinates"]["label"], "(19,67)")

    def test_enhanced_quote_preserves_all_seven_factions_and_the_staged_probe(self):
        trace = self.trace[127]
        initial = trace["sabotage-scope"]
        self.assertEqual([player["id"] for player in initial["world"]["players"]], list(range(1, 8)))
        keys = ("world", "tile_anchors", "production", "energy", "diplomacy", "cities", "prototypes", "map_selection")
        for point in trace.values():
            for key in keys:
                self.assertEqual(point[key], initial[key])
        self.assertEqual(trace["select-proceed"]["probe"]["probe_action"], 10)

    def test_location_corpus_indexes_measured_anchors_and_click_targets(self):
        for slot, (case, output) in self.cases.items():
            rows = output["trace"]
            self.assertEqual([row["id"] for row in rows],
                             ["sabotage-scope", *(step["id"] for step in case["steps"])])
            for previous, point, step in zip(rows[:-1], rows[1:], case["steps"], strict=True):
                self.assertEqual(point["input"], step["input"])
                if "target" in step:
                    x, y = step["input"]
                    left, top, right, bottom = self.items(previous)[step["target"]]["bounds"]
                    self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertEqual(output["viewport_size"], [1024, 768])
            for row in rows:
                items = self.items(row)
                self.assertEqual(len(items), len(row["locations"]["elements"]))
                for item in items.values():
                    left, top, right, bottom = item["bounds"]
                    self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
                    self.assertIn(item["parent"], {None, *items})
            index = list(walk_geometry(output, ("rectangle", "point")))
            rectangles = [entry for entry in index if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
            self.assertEqual(len(rectangles), {6: 103, 127: 82}[slot])
            projected = [entry for entry in index if entry[1][-1] == "staging_viewport_point"]
            self.assertEqual(len(projected), {6: 8, 127: 6}[slot])
            for _, path, _, _, space, point in projected:
                self.assertEqual((space, point), (VIEWPORT_SPACE, [528, 168]))
                self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768])
            map_points = [entry for entry in index if entry[0] == "point" and entry[4] == MAP_TILE]
            self.assertEqual(len(map_points), {6: 178, 127: 120}[slot])
            self.assertTrue(any(entry[5] == [1, 5] for entry in map_points))


if __name__ == "__main__":
    unittest.main()
