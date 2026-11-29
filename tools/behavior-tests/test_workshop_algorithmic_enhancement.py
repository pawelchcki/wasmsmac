"""Check the paired original Probe Team quote and mission outcomes offline."""

from collections import Counter
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-algorithmic-enhancement.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-algorithmic-enhancement.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
TRUCE, VENDETTA = 0xC801000C, 0xC8000118


class WorkshopAlgorithmicEnhancementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite, cls.document = read_json(CASES), read_json(RECORD)
        records = validate_observations(cls.document, cls.suite)
        cls.cases = {case["input"]["variant"]: (case["input"], records[case["id"]])
                     for case in cls.suite["cases"]}
        cls.trace = {slot: {row["id"]: row for row in output["trace"]}
                     for slot, (_, output) in cls.cases.items()}

    def elements(self, design, stage):
        return {row["id"]: row for row in self.trace[design][stage]["locations"]["elements"]}

    def test_repeat_pinned_source_and_all_factions(self):
        ref = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual((ref["contract"], ref["executable_sha256"]),
                         ("ui.workshop_algorithmic_hive_hq.v1", ORIGINAL))
        self.assertEqual({6, 127}, self.cases.keys())
        self.assertEqual(self.cases[6][0]["fixture"], self.cases[127][0]["fixture"])
        self.assertEqual(ref["gaian_effective_source_sha256"],
                         "87146a80279b918bba2b7596e26e44f397dd5158423f11a6ea65e29926522fa8")
        self.assertEqual(self.trace[6]["opening"]["world"], self.trace[127]["opening"]["world"])
        for trace in self.trace.values():
            initial = trace["opening"]
            self.assertEqual(initial["world"]["players"][0]["owned_tech_ids"], [5, 6, 32, 42])
            self.assertEqual(len(initial["world"]["units"]), 7)
            for row in trace.values():
                self.assertEqual([player["id"] for player in row["world"]["players"]], list(range(1, 8)))
                self.assertEqual(row["world"]["bases"], initial["world"]["bases"])
                self.assertEqual(row["world"]["units"][:7], initial["world"]["units"])
                self.assertEqual(row["energy"], initial["energy"])

    def test_real_workshop_ability_changes_price_and_commits_a_matching_recipe(self):
        for slot, trace in self.trace.items():
            draft = trace["choose-stock-probe"]["draft"]
            self.assertEqual((draft["slot"], draft["ability_flags"]), (6, 0))
            self.assertEqual(trace["choose-stock-probe"]["readouts"]["cost_minerals"], 24)
            for name, focus in (("open-algorithmic", 0), ("focus-algorithmic", 1)):
                self.assertEqual(trace[name]["readouts"], {"add_on_cost": 1, "focus": focus})
                picker = self.elements(slot, name)
                self.assertTrue(picker[f"option-{focus}"]["selected"])
                self.assertEqual(picker["option-1-cost"]["bounds"], [760, 386, 805, 398])
            self.assertEqual(trace["choose-algorithmic"]["draft"], {**draft, "ability_flags": 0x10000000})
            applied = trace["apply-algorithmic"]
            self.assertEqual(applied["draft"], {**draft, "slot": 127, "ability_flags": 0x10000000})
            self.assertEqual(applied["readouts"]["cost_minerals"], 32)
            designs = {row["slot"]: row for row in applied["prototypes"]}
            expected = {**designs[6], "name": "Enhanced Rover Probe Team", "slot": 127, "stored_cost": 4,
                        "prototyped": True, "ability_flags": 0x10000000}
            self.assertEqual(designs[127], expected)

    def test_equal_placement_different_quotes_and_same_verified_widespread_result(self):
        for slot, odds in ((6, [[100, 50], [50, 0]]), (127, [[100, 75], [75, 50]])):
            trace = self.trace[slot]
            placed = trace["place-original-probe"]
            stage = placed["world"]["units"][-1]
            self.assertEqual((stage["runtime_id"], stage["owner"], stage["x"], stage["y"], stage["prototype_id"]),
                             (7, 1, 1, 5, slot))
            self.assertEqual((placed["diplomacy"]["session"], placed["diplomacy"]["peer_slot"]), (1, 2))
            self.assertEqual(trace["editor-off"]["editor"], {"active": False, "used": True})
            warning = self.elements(slot, "focus-accept-risk")
            self.assertTrue(warning["mission-option-1"]["selected"])
            offer = trace["sabotage-scope"]
            self.assertEqual(offer["readouts"], {"percentages": odds, "focus": 0})
            self.assertEqual((trace["active-probe"]["probe"]["native_morale"],
                              trace["active-probe"]["probe"]["probe_action"]), (2, 0))
            self.assertEqual((offer["probe"]["native_morale"], offer["probe"]["probe_action"]), (2, 2))
            self.assertTrue(self.elements(slot, "sabotage-scope")["mission-option-0"]["selected"])
            virus = trace["virus-activated"]
            self.assertIn("PERIMETER DEFENSE DISABLED AT THE HIVE",
                          self.elements(slot, "virus-activated")["message-0"]["label"])
            before, after = offer["production"][1], virus["production"][1]
            self.assertEqual(after["facility_ids"], [value for value in before["facility_ids"] if value != 4])
            self.assertIn(4, before["facility_ids"])
            self.assertEqual(before["minerals"], 5)
            self.assertEqual(after["minerals"], 5)
            self.assertEqual(virus["world"]["units"][-1], stage)
            expected = {**stage, "x": 19, "y": 67, "movement_spent": 6}
            for key in ("probe-promoted", "hive-vendetta", "resolved"):
                self.assertEqual(trace[key]["world"]["units"][-1], expected)
            self.assertIn("HARDENED", " ".join(row["label"] for row in self.elements(slot, "probe-promoted").values()
                                              if row["id"].startswith("message-")))
            self.assertEqual(trace["resolved"]["map_selection"], {"mode": 1, "unit_runtime_id": 0})
            self.assertEqual(trace["resolved"]["probe"]["native_morale"], 3)
            for key, flags in (("close-channel", TRUCE), ("sabotage-scope", TRUCE), ("resolved", VENDETTA)):
                pair = trace[key]["diplomacy"]["relationships"]
                self.assertEqual((pair["player:1"]["status"][2], pair["player:2"]["status"][1]), (flags, flags))

    def test_the_index_has_physical_geometry_and_actual_input_anchors(self):
        for slot, (case, output) in self.cases.items():
            trace = self.trace[slot]
            self.assertEqual(output["viewport_size"], [1024, 768])
            self.assertEqual(list(trace), [step["id"] for step in case["steps"]])
            preceding = None
            for step, point in zip(case["steps"], trace.values(), strict=True):
                self.assertEqual(point["input"], step["input"])
                items = self.elements(slot, step["id"])
                self.assertEqual(len(items), len(point["locations"]["elements"]))
                for row in items.values():
                    left, top, right, bottom = row["bounds"]
                    self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
                    self.assertIn(row["parent"], {None, *items})
                if "target" in step:
                    x, y = step["input"]
                    left, top, right, bottom = preceding[step["target"]]["bounds"]
                    self.assertTrue(left <= x < right and top <= y < bottom)
                preceding = items
            index = list(walk_geometry(output, ("rectangle", "point")))
            counts = Counter((row[0], row[4]) for row in index)
            self.assertEqual(counts[("rectangle", VIEWPORT_SPACE)], {6: 697, 127: 741}[slot])
            self.assertEqual(counts[("point", MAP_TILE)], {6: 622, 127: 660}[slot])
            projected = [row for row in index if row[1][-1] == "staging_viewport_point"]
            self.assertTrue(projected)
            for _, path, _, _, space, position in projected:
                self.assertEqual(space, VIEWPORT_SPACE)
                self.assertEqual(element_metadata(output, path, space).get("viewport_size"), [1024, 768])
                self.assertTrue(0 <= position[0] < 1024 and 0 <= position[1] < 768)
            self.assertTrue(any(row[4] == MAP_TILE and row[5] == [1, 5] for row in index))


if __name__ == "__main__":
    unittest.main()
