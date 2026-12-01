"""Validate the repeat-verified original home-base Copter repair without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-copter-recovery.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-copter-recovery.json"
PRIOR_CASE = UI / "cases/design-workshop-copter-sortie.json"
PRIOR = UI / "observations/smacx-gog-2.0-design-workshop-copter-sortie.json"
AUTHORING = UI / "observations/smacx-gog-2.0-design-workshop-copter.json"
CROSSFIRE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
FIXTURE = "016c32fa115dfbf1d86e3f0597edcad4c4e55fd852a562190f876688d2354ed3"


def aircraft(world):
    actor, = (unit for unit in world["units"] if unit["runtime_id"] == 7)
    return actor


class WorkshopCopterRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row["id"]: row for row in cls.original["trace"]}
        cls.previous = read_json(PRIOR)["observations"][0]["output"]
        cls.damaged_outside = cls.previous["trace"][-1]

    def elements(self, stage):
        return {item["id"]: item for item in self.trace[stage]["locations"]["elements"]}

    def test_original_identity_and_existing_composed_fixture(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["executable_sha256"], CROSSFIRE)
        self.assertEqual(reference["contract"], "ui.workshop_copter_recovery.v1")
        self.assertEqual(reference["gaian_composed_fixture"]["overridden_sha256"], FIXTURE)
        self.assertEqual(reference["authoring_observation_sha256"], sha256(AUTHORING.read_bytes()).hexdigest())
        self.assertEqual(reference["sortie_observation_sha256"], sha256(PRIOR.read_bytes()).hexdigest())
        self.assertEqual(self.suite["cases"][0]["input"]["fixture"],
                         read_json(PRIOR_CASE)["cases"][0]["input"]["fixture"])
        self.assertEqual(self.original["verified_authoring"], self.previous["verified_prefix"])
        self.assertEqual(self.original["verified_sortie"], [point["id"] for point in self.previous["trace"]])
        for point in self.trace.values():
            self.assertEqual([row["id"] for row in point["world"]["players"]], list(range(1, 8)))
            self.assertEqual(sorted(point["energy"]), list("1234567"))
            self.assertEqual((len(point["world"]["units"]), len(point["world"]["bases"])), (8, 7))
            self.assertEqual(point["design"], self.damaged_outside["design"])
            self.assertEqual((point["human_base"]["project_id"], point["queue_size"]), (66, 0))

    def test_westward_landing_consumes_movement_and_clears_selection_without_repair(self):
        landed = self.trace["return-home"]
        expected_world = deepcopy(self.damaged_outside["world"])
        aircraft(expected_world).update(x=19, movement_spent=30)
        self.assertEqual((landed["world"], landed["energy"]), (expected_world, self.damaged_outside["energy"]))
        self.assertEqual(aircraft(landed["world"])["damage"], 3)
        self.assertEqual(landed["map_selection"], {"mode": 0, "unit_runtime_id": -1})
        self.assertEqual(landed["garrison"], [0, 7])
        self.assertFalse(landed["tile_anchors"][1]["vehicle_present"])
        self.assertEqual(landed["readouts"], {"active_unit_pane": False, "moves": None, "fuel": None,
                                              "painted_damage_percent": None, "painted_tile": [21, 67]})
        pane = self.elements("return-home")["selected-unit-pane"]
        self.assertEqual(pane["bounds"], [8, 571, 136, 759])
        self.assertFalse(pane["selected"])
        self.assertNotIn("displayed-damage", self.elements("return-home"))

    def test_first_home_year_and_confirmed_stationary_year_have_different_outcomes(self):
        first = self.trace["settle-first-home-year"]
        self.assertEqual((first["world"]["turn"], first["modal_state"], first["human_base"]["raw_minerals"]), (4, 0, 3))
        self.assertEqual(first["map_selection"], {"mode": 1, "unit_runtime_id": 7})
        self.assertEqual(aircraft(first["world"]), {**aircraft(self.trace["return-home"]["world"]), "movement_spent": 0})
        self.assertEqual(first["readouts"], {"active_unit_pane": True, "moves": 10, "fuel": "10/10",
                                             "painted_damage_percent": 30, "painted_tile": [19, 67]})
        for stage, focus in (("request-still-home-year", "cancel"), ("focus-still-home-yes", "yes")):
            point = self.trace[stage]
            self.assertEqual((point["world"], point["energy"]), (first["world"], first["energy"]))
            self.assertEqual(point["readouts"], {**first["readouts"], "turn_focus": focus})
            self.assertEqual(self.elements(stage)["confirmation"]["bounds"], [262, 255, 761, 546])
            self.assertEqual([item["id"] for item in self.elements(stage).values() if item.get("selected")
                              and item["role"] == "option"], [focus])
        research = self.trace["settle-still-home-year"]
        self.assertEqual((research["world"]["turn"], research["modal_state"], research["human_base"]["raw_minerals"]),
                         (5, 1, 4))
        self.assertEqual(aircraft(research["world"]), {**aircraft(first["world"]), "damage": 0})
        self.assertEqual(research["readouts"]["painted_damage_percent"], 30)
        rows = self.elements("settle-still-home-year")
        self.assertEqual(rows["research"]["bounds"], [165, 259, 856, 462])
        self.assertEqual(rows["research-caption"]["label"], "CONFIRM RESEARCH PRIORITIES")
        self.assertEqual([rows[f"priority-{i}-checkbox"]["checked"] for i in range(4)], [True, False, False, False])
        self.assertEqual(rows["research-ok"]["bounds"], [182, 436, 839, 456])

    def test_research_ok_refreshes_damage_display_and_actual_takeoff_works(self):
        prior = self.trace["settle-still-home-year"]
        ready = self.trace["dismiss-research-priorities"]
        self.assertEqual(ready["modal_state"], 0)
        self.assertEqual(aircraft(ready["world"]), aircraft(prior["world"]))
        expected = deepcopy(prior["world"])
        next(row for row in expected["players"] if row["id"] == 1)["research_target"] = 4
        self.assertEqual(ready["world"], expected)
        self.assertEqual(ready["energy"], {**prior["energy"], "1": 33})
        self.assertEqual(ready["readouts"], {"active_unit_pane": True, "moves": 10, "fuel": "10/10",
                                             "painted_damage_percent": None, "painted_tile": [19, 67]})
        self.assertNotIn("displayed-damage", self.elements("dismiss-research-priorities"))
        moved = self.trace["redeploy-repaired-copter"]
        aircraft(expected).update(x=21, movement_spent=3)
        self.assertEqual((moved["world"], moved["energy"]), (expected, ready["energy"]))
        self.assertEqual(moved["garrison"], [0])
        self.assertTrue(moved["tile_anchors"][1]["vehicle_present"])
        self.assertEqual(moved["readouts"], {**ready["readouts"], "moves": 9, "fuel": "9/10", "painted_tile": [21, 67]})

    def test_locations_and_actual_clicks(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        self.assertEqual(len(steps), 7)
        for i, step in enumerate(steps):
            self.assertEqual(self.trace[step["id"]]["input"], step["input"])
            if "target" in step:
                x, y = step["input"]
                left, top, right, bottom = self.elements(steps[i - 1]["id"])[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
        geometry = list(walk_geometry(self.original, ("rectangle", "point")))
        rectangles = [entry for entry in geometry if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 154)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangles:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        indexed_tiles = [entry for entry in geometry if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(indexed_tiles), 126)
        self.assertEqual({row[3]: row[5] for row in indexed_tiles if row[1][-1] == "painted_tile"},
                         {name: step["readouts"]["painted_tile"] for name, step in self.trace.items()})
        self.assertTrue(any(row[3] == "return-home" and row[5] == [19, 67] for row in indexed_tiles))
        self.assertTrue(any(row[3] == "redeploy-repaired-copter" and row[5] == [21, 67] for row in indexed_tiles))


if __name__ == "__main__":
    unittest.main()
