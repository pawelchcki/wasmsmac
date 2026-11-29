"""Check original timed Hold countdown, research interruptions and reactivation."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-hold-ten.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-hold-ten.json"


class CrossfireHoldTenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case = suite["cases"][0]
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, suite)
        cls.output = cls.outputs[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def test_actual_original_countdown_keeps_scout_stationary_and_reactivates_it(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["contract"], self.case["algorithm"])
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [stage["id"] for stage in self.case["input"]["steps"]])
        self.assertEqual(self.trace["opening"]["scout_order"]["signed_word_at_offset_28"], -1)
        self.assertFalse(self.trace["opening"]["pause_at_end"])
        self.assertFalse(self.trace["pause-draft"]["pause_at_end"])
        self.assertTrue(self.trace["pause-committed"]["pause_at_end"])
        active_phases = [self.trace["hold-applied"], *[self.trace[f"MY{year}"] for year in range(2102, 2112)]]
        self.assertEqual([point["scout_order"]["signed_word_at_offset_28"] for point in active_phases],
                         list(range(10, -1, -1)))
        self.assertEqual([point["scout_order"]["order_code"] for point in active_phases], [2] * 10 + [0])
        for point in self.trace.values():
            world = point["world"]
            self.assertEqual([p["id"] for p in world["players"]], list(range(1, 8)))
            scout = next(actor for actor in world["units"] if actor["runtime_id"] == 0)
            self.assertEqual((scout["x"], scout["y"], scout["movement_spent"]), (19, 67, 0))
            self.assertEqual(point["scout_order"]["tile_xy"], [19, 67])
        self.assertEqual(active_phases[-1]["native_selection"], {"mode": 1, "unit_runtime_id": 0})

    def test_original_research_dialogs_preserve_countdown_and_expose_measured_controls(self):
        about = self.trace["research-about"]["dialog"]
        self.assertEqual(about["title"], {"label": "ABOUT RESEARCH", "bounds": [334, 250, 461, 260]})
        self.assertEqual(about["ok"], {"label": "OK", "bounds": [199, 335, 599, 355],
                                       "glyph_bounds": [389, 339, 408, 351]})
        priorities = self.trace["research-priorities"]["dialog"]
        self.assertEqual(priorities["title"], {
            "label": "CONFIRM RESEARCH PRIORITIES", "bounds": [285, 98, 512, 108],
        })
        self.assertEqual(priorities["ok"], {"label": "OK", "bounds": [180, 258, 617, 278],
                                            "glyph_bounds": [389, 262, 408, 274]})
        self.assertEqual([row["label"] for row in priorities["rows"]], ["EXPLORE", "DISCOVER", "BUILD", "CONQUER"])
        self.assertEqual([row["label"] for row in priorities["rows"] if row["focused"]], ["EXPLORE"])
        for key in ("research-about", "research-priorities", "MY2106"):
            self.assertEqual(self.trace[key]["world"]["turn"], 6)
            self.assertEqual(self.trace[key]["scout_order"]["signed_word_at_offset_28"], 5)
        self.assertEqual(self.trace["MY2106"]["mission_year"]["label"], "MISSION YEAR 2106")

    def test_former_skips_preserve_same_year_and_scout_hold(self):
        for year in range(2108, 2111):
            ready = self.trace[f"MY{year}"]
            skipped = self.trace[f"MY{year}-former-skipped"]
            self.assertEqual(ready["native_selection"], {"mode": 1, "unit_runtime_id": 7})
            self.assertEqual(skipped["native_selection"], {"mode": 0, "unit_runtime_id": -1})
            self.assertEqual(ready["scout_order"], skipped["scout_order"])
            self.assertEqual(ready["world"]["turn"], skipped["world"]["turn"])
            former = next(actor for actor in skipped["world"]["units"] if actor["runtime_id"] == 7)
            self.assertEqual((former["owner"], former["prototype_name"]), (1, "Formers"))

    def test_explicit_activation_distinguishes_stored_word_from_active_order(self):
        other = self.outputs["crossfire-compact-hold-activate-and-reapply-800"]
        trace = {point["id"]: point for point in other["trace"]}
        expected = {
            "timed": (1, 2, 10, -1), "timed-next-year": (2, 2, 9, -1),
            "reactivated": (2, 0, 9, 0), "indefinite": (2, 2, 0, -1),
            "indefinite-next-year": (3, 2, 0, -1), "indefinite-reactivated": (3, 0, 0, 0),
            "timed-again": (3, 2, 10, -1),
        }
        for phase, (turn, code, word, selected) in expected.items():
            point = trace[phase]
            self.assertEqual(point["world"]["turn"], turn)
            self.assertEqual(point["native_selection"]["unit_runtime_id"], selected)
            self.assertEqual(point["scout_order"], {"label": "Scout Patrol", "tile_xy": [19, 67],
                                                  "order_code": code, "signed_word_at_offset_28": word})
        self.assertEqual(trace["reactivated"]["world"]["players"], trace["timed-next-year"]["world"]["players"])
        self.assertEqual(trace["timed-again"]["mission_year"]["label"], "MISSION YEAR 2103")

    def test_map_tiles_and_hud_bounds_are_indexed_per_original_year(self):
        entries = list(walk_geometry(self.output, ("rectangle", "point")))
        for year in range(2102, 2112):
            phase = f"MY{year}"
            tiles = [row for row in entries if row[3] == phase and row[1][-2:] == ("scout_order", "tile_xy")]
            self.assertEqual([(row[4], row[5]) for row in tiles], [(MAP_TILE, [19, 67])])
            year_bounds = [row for row in entries if row[3] == phase and row[1][-2:] == ("mission_year", "bounds")]
            self.assertEqual(len(year_bounds), 1)
            self.assertEqual(year_bounds[0][4], VIEWPORT_SPACE)


if __name__ == "__main__":
    unittest.main()
