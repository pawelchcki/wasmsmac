"""Validate the repeat-verified original stationary outside Copter loss without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-copter-endurance.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-copter-endurance.json"
PRIOR_CASE = UI / "cases/design-workshop-copter-sortie.json"
PRIOR = UI / "observations/smacx-gog-2.0-design-workshop-copter-sortie.json"
AUTHORING = UI / "observations/smacx-gog-2.0-design-workshop-copter.json"
HOME = UI / "observations/smacx-gog-2.0-design-workshop-copter-recovery.json"
CROSSFIRE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"


def aircraft(world):
    return [unit for unit in world["units"] if unit["runtime_id"] == 7 or unit["prototype_id"] == 66]


class WorkshopCopterEnduranceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row["id"]: row for row in cls.original["trace"]}
        cls.prior = read_json(PRIOR)["observations"][0]["output"]
        cls.damaged_outside = cls.prior["trace"][-1]

    def elements(self, stage):
        return {item["id"]: item for item in self.trace[stage]["locations"]["elements"]}

    def test_original_fixture_and_prefix_are_pinned(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["executable_sha256"], CROSSFIRE)
        self.assertEqual(reference["contract"], "ui.workshop_copter_endurance.v1")
        self.assertEqual(reference["gaian_composed_fixture"], read_json(PRIOR)["reference"]["gaian_composed_fixture"])
        self.assertEqual(reference["authoring_observation_sha256"], sha256(AUTHORING.read_bytes()).hexdigest())
        self.assertEqual(reference["sortie_observation_sha256"], sha256(PRIOR.read_bytes()).hexdigest())
        self.assertEqual(self.suite["cases"][0]["input"]["fixture"],
                         read_json(PRIOR_CASE)["cases"][0]["input"]["fixture"])
        self.assertEqual(self.original["verified_authoring"], self.prior["verified_prefix"])
        self.assertEqual(self.original["verified_sortie"], [point["id"] for point in self.prior["trace"]])

    def test_stationary_aircraft_has_successive_damage_with_full_visible_fuel(self):
        damaged, = aircraft(self.damaged_outside["world"])
        self.assertEqual((damaged["x"], damaged["y"], damaged["damage"]), (21, 67, 3))
        for stage, year, native_damage, shown in (
            ("request-second-away-year", 3, 3, 30),
            ("settle-second-away-year", 4, 6, 60),
            ("settle-third-away-year", 5, 9, 60),
            ("dismiss-away-research", 5, 9, 90),
        ):
            point = self.trace[stage]
            self.assertEqual(point["world"]["turn"], year)
            self.assertEqual(aircraft(point["world"]), [{**damaged, "damage": native_damage}])
            self.assertEqual(point["map_selection"], {"mode": 1, "unit_runtime_id": 7})
            self.assertEqual(point["readouts"]["painted_damage_percent"], shown)
            self.assertEqual((point["readouts"]["moves"], point["readouts"]["fuel"]), (10, "10/10"))
            damage_glyph = self.elements(stage)["displayed-damage"]
            self.assertEqual(damage_glyph["bounds"], [75, 726, 99, 735])
            self.assertEqual(damage_glyph["rgb"], [255, 255 if shown == 30 else 0, 0])
            self.assertEqual(self.elements(stage)["visible-fuel"]["bounds"], [45, 712, 75, 721])

    def test_original_confirmations_and_research_paint_lag_are_guarded(self):
        for label, before in (("second", self.damaged_outside), ("third", self.trace["settle-second-away-year"]),
                              ("fourth", self.trace["dismiss-away-research"])):
            for stage, focus in ((f"request-{label}-away-year", "cancel"), (f"focus-{label}-away-yes", "yes")):
                point = self.trace[stage]
                self.assertEqual((point["world"], point["energy"]), (before["world"], before["energy"]))
                self.assertEqual(point["readouts"]["turn_focus"], focus)
                self.assertEqual(self.elements(stage)["confirmation"]["bounds"], [262, 255, 761, 546])
                active = [item["id"] for item in self.elements(stage).values()
                          if item.get("selected") and item["role"] == "option"]
                self.assertEqual(active, [focus])
        over = self.trace["settle-third-away-year"]
        dismissed = self.trace["dismiss-away-research"]
        expected = deepcopy(over["world"])
        next(row for row in expected["players"] if row["id"] == 1)["research_target"] = 4
        self.assertEqual(dismissed["world"], expected)
        self.assertEqual(dismissed["energy"], {**over["energy"], "1": 33})
        self.assertEqual((over["modal_state"], dismissed["modal_state"]), (1, 0))
        research = self.elements("settle-third-away-year")
        self.assertEqual(research["research"]["bounds"], [165, 259, 856, 462])
        self.assertEqual([research[f"priority-{i}-checkbox"]["checked"] for i in range(4)], [True, False, False, False])

    def test_fourth_away_year_removes_aircraft_and_preserves_its_active_design(self):
        final = self.trace["settle-fourth-away-year"]
        self.assertEqual((final["world"]["turn"], final["modal_state"]), (6, 0))
        self.assertEqual(aircraft(final["world"]), [])
        self.assertEqual([(u["runtime_id"], u["owner"], u["x"], u["y"]) for u in final["world"]["units"]],
                         [(0, 1, 19, 67), (1, 2, 7, 3), (2, 3, 18, 8), (3, 4, 3, 53),
                          (4, 5, 3, 19), (5, 6, 15, 13), (6, 7, 20, 60)])
        self.assertEqual(final["energy"], {"1": 34, "2": 11, "3": 15, "4": 97, "5": 11, "6": 15, "7": 15})
        self.assertEqual(final["map_selection"], {"mode": 0, "unit_runtime_id": -1})
        self.assertEqual(final["readouts"], {"active_unit_pane": False, "moves": None, "fuel": None,
                                             "painted_damage_percent": None, "painted_tile": [21, 67]})
        self.assertEqual(final["tile_anchors"][1]["xy"], [21, 67])
        self.assertFalse(final["tile_anchors"][1]["vehicle_present"])
        self.assertEqual(self.elements("settle-fourth-away-year")["world-city-project"]["label"], "(TRAINED GUN COPTER)")
        self.assertNotIn("displayed-damage", self.elements("settle-fourth-away-year"))
        for name, point in self.trace.items():
            alive = name != "settle-fourth-away-year"
            self.assertEqual(point["tile_anchors"][1]["vehicle_present"], alive)
            self.assertEqual(len(point["world"]["units"]), 8 if alive else 7)
            self.assertEqual(len(point["world"]["bases"]), 7)
            self.assertEqual([row["id"] for row in point["world"]["players"]], list(range(1, 8)))
            self.assertEqual(sorted(point["energy"]), list("1234567"))
            self.assertEqual(point["design"], self.damaged_outside["design"])
            self.assertEqual((point["human_base"]["project_id"], point["queue_size"], point["garrison"]), (66, 0, [0]))
            self.assertEqual(point["human_base"]["raw_minerals"], point["world"]["turn"] - 1)

    def test_prior_home_branch_has_distinct_actor_without_other_world_differences(self):
        home = {point["id"]: point for point in read_json(HOME)["observations"][0]["output"]["trace"]}
        for outside, inside, damage in (("settle-second-away-year", "settle-first-home-year", 6),
                                        ("dismiss-away-research", "dismiss-research-priorities", 9)):
            expected = deepcopy(home[inside]["world"])
            actor, = aircraft(expected)
            actor.update(x=21, damage=damage)
            actual = self.trace[outside]
            self.assertEqual(actual["world"], expected)
            self.assertEqual(actual["energy"], home[inside]["energy"])
            self.assertEqual(actual["garrison"], [0])
            self.assertEqual(home[inside]["garrison"], [0, 7])

    def test_locations_and_measured_turn_input_targets(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        for index, step in enumerate(steps):
            self.assertEqual(self.trace[step["id"]]["input"], step["input"])
            if "target" in step:
                previous = self.trace[steps[index - 1]["id"]] if index else self.damaged_outside
                target, = (row for row in previous["locations"]["elements"] if row["id"] == step["target"])
                x, y = step["input"]
                left, top, right, bottom = target["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
        geometry = list(walk_geometry(self.original, ("rectangle", "point")))
        rectangles = [entry for entry in geometry if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 256)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangles:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        tiles = [entry for entry in geometry if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(tiles), 179)
        self.assertEqual({row[3]: row[5] for row in tiles if row[1][-1] == "painted_tile"},
                         {name: step["readouts"]["painted_tile"] for name, step in self.trace.items()})
        self.assertTrue(any(entry[3] == "settle-fourth-away-year" and entry[5] == [21, 67] for entry in tiles))


if __name__ == "__main__":
    unittest.main()
