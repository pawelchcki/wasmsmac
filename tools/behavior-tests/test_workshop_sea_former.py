"""Validate the repeat-verified original Sea Former and Kelp Farm route without assets."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import CAMERA_PIXEL, MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-sea-former.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-sea-former.json"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
DESIGN = {"slot": 68, "name": "Sea Formers", "chassis_id": 3, "weapon_id": 18, "armor_id": 1, "reactor_id": 1,
          "ability_flags": 0, "stored_cost": 5, "obsolete_for_player": False, "prototyped": True}
HOME = [19, 67]
SHELF = [21, 67]


def sea_former(point):
    ship, = (unit for unit in point["world"]["units"] if unit["prototype_id"] == 68 and unit["owner"] == 1)
    return ship


class WorkshopSeaFormerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.observation, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {point["id"]: point for point in cls.observation["trace"]}

    def elements(self, checkpoint):
        return {item["id"]: item for item in self.trace[checkpoint]["locations"]["elements"]}

    def test_original_identity_and_declared_starting_source(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual((reference["executable_sha256"], reference["contract"]), (EXE, "ui.workshop_sea_former.v1"))
        self.assertEqual(reference["map_sha256"], "5d65f2340473c37369dcb9dbaad7c6ffe51fe8e48b450f594a7dd6c7fd61341c")
        self.assertEqual(reference["gaian_source"], {
            "original_sha256": "6c25fe3492f83a9ac3a8da7c7e2ddc0a62134c46e244f8872e1e9067b2564cf2",
            "overridden_sha256": "9282b43c16d661b837ba1d525ddcf21679a89c61ea45197533a92a1eb3a74803",
        })
        fixture = self.suite["cases"][0]["input"]["fixture"]
        self.assertEqual(fixture["added_starting_technologies"], ["DocFlex", "Indust"])
        self.assertEqual(fixture["added_starting_energy_bonus"], 250)
        first = self.trace["native-ready"]
        self.assertEqual(first["world"]["players"][0]["owned_tech_ids"], [1, 6, 36])
        self.assertEqual(first["energy"]["1"], 261)
        for point in self.trace.values():
            self.assertEqual([row["id"] for row in point["world"]["players"]], list(range(1, 8)))
            self.assertEqual(len(point["world"]["bases"]), 7)
            self.assertEqual(sorted(point["energy"]), list("1234567"))
            self.assertEqual(point["queue_size"], 0)
            home, water = point["tile_anchors"]
            self.assertEqual((home["xy"], home["base_present"]), (HOME, True))
            self.assertEqual((water["xy"], water["contour"], water["region"], water["base_present"]),
                             (SHELF, 50, 65, False))

    def test_authored_foil_and_duplicate_production_name_preserve_identity(self):
        for stage, name, cost, weapon, armor in (
            ("open-workshop", "SEA COLONY POD", 56, 17, 0),
            ("choose-terraforming-unit", "SEA FORMERS", 32, 18, 0),
            ("choose-synthmetal", "SEA FORMERS", 40, 18, 1),
            ("apply-sea-former", "SEA FORMERS", 40, 18, 1),
        ):
            point = self.trace[stage]
            self.assertEqual((point["readouts"]["preview_name"], point["readouts"]["cost_minerals"]), (name, cost))
            self.assertEqual((point["draft"]["slot"], point["draft"]["chassis_id"],
                              point["draft"]["weapon_id"], point["draft"]["armor_id"]), (68, 3, weapon, armor))
        self.assertEqual(self.elements("open-equipment")["cell-3-3"]["label"], "TERRAFORMING UNIT")
        self.assertEqual(self.elements("open-armor")["cell-0-1"]["label"], "SYNTHMETAL ARMOR")
        self.assertIsNone(self.trace["choose-synthmetal"]["design"])
        self.assertEqual(self.trace["apply-sea-former"]["design"], DESIGN)
        self.assertEqual(self.trace["apply-sea-former"]["world"], self.trace["native-ready"]["world"])
        chooser = self.trace["focus-authored-former"]["picker"]
        self.assertEqual(chooser["selected_index"], 7)
        self.assertEqual(chooser["items"][7:9], [
            {"native_id": 68, "label": "Sea Formers", "details": ["31 turns", "0-2-4"]},
            {"native_id": 66, "label": "Sea Formers", "details": ["23 turns", "0-1-4"]},
        ])
        cells = self.elements("focus-authored-former")
        self.assertEqual((cells["option-7"]["native_id"], cells["option-7"]["selected"]), (68, True))
        self.assertEqual((cells["option-8"]["native_id"], cells["option-8"]["selected"]), (66, False))
        self.assertEqual(cells["option-7-turns"]["label"], "31 TURNS")
        self.assertEqual(cells["option-8-turns"]["label"], "23 TURNS")

    def test_original_full_hurry_and_birth_spend_only_real_original_controls(self):
        selected = self.trace["confirm-authored-former"]
        self.assertEqual(selected["human_base"]["project_id"], 68)
        self.assertEqual(selected["human_base"]["raw_minerals"], 9)
        for focus, stage in enumerate(("open-former-hurry", "focus-full-former-payment")):
            quote = self.trace[stage]
            self.assertEqual(quote["readouts"], {"full_cost_energy": 220, "available_energy": 261, "selected": focus})
            self.assertEqual((quote["world"], quote["energy"]), (selected["world"], selected["energy"]))
        paid = self.trace["pay-former-hurry"]
        self.assertEqual(paid["readouts"], {"project": "SEA FORMERS", "turns": 0, "credits": 41})
        self.assertEqual(paid["energy"], {**selected["energy"], "1": 41})
        expected = deepcopy(selected["world"])
        next(base for base in expected["bases"] if base["owner"] == 1)["raw_minerals"] = 40
        self.assertEqual(paid["world"], expected)
        built = self.trace["produce-sea-former"]
        launched = self.trace["launch-sea-former"]
        self.assertEqual((built["world"]["turn"], built["human_base"]["raw_minerals"], built["garrison"]), (2, 1, [0, 7]))
        ship = sea_former(built)
        self.assertEqual((ship["runtime_id"], ship["home_base_id"], ship["x"], ship["y"]), (7, 0, *HOME))
        self.assertEqual(sea_former(launched), {**ship, "x": 21, "movement_spent": 3})
        self.assertEqual(launched["garrison"], [0])
        self.assertEqual(self.elements("launch-sea-former")["water-depth"]["label"], "DEPTH: 488M")
        self.assertTrue(launched["tile_anchors"][1]["vehicle_present"])

    def test_original_terraform_menu_work_and_actual_completed_tile(self):
        original = self.elements("open-sea-terraform")
        self.assertEqual(original["menu-5"]["label"], "TERRAFORM")
        self.assertEqual(original["terraform"]["bounds"], [140, 452, 450, 732])
        self.assertEqual(original["terrain-row-0"]["label"], "CULTIVATE KELP FARM (4 TURNS)")
        self.assertEqual(original["terrain-row-1"]["label"], "CONSTRUCT MINING PLATFORM (8 TURNS)")
        self.assertEqual(original["terrain-row-2"]["label"], "CONSTRUCT TIDAL HARNESS (4 TURNS)")
        self.assertTrue(original["terrain-row-0"]["enabled"])
        self.assertFalse(original["terrain-row-8"]["enabled"])
        self.assertFalse(original["terrain-row-10"]["enabled"])
        for name, native, visible in (("start-kelp-farm", 2, 4), ("work-year-2103", 4, 3),
                                      ("work-year-2104", 6, 2), ("work-year-2105", 6, 2)):
            point = self.trace[name]
            ship = sea_former(point)
            self.assertEqual((ship["x"], ship["y"], ship["work"], ship["order_code"], ship["movement_spent"]),
                             (*SHELF, native, 4, 0 if name == "work-year-2105" else 12))
            self.assertEqual(point["readouts"]["work_turns_remaining"], visible)
            self.assertFalse(point["tile_anchors"][1]["items"] & 0x8000)
        pending = self.trace["work-year-2105"]
        complete = self.trace["dismiss-sea-research"]
        self.assertEqual((pending["world"]["turn"], pending["modal_state"], complete["modal_state"]), (5, 1, 0))
        self.assertEqual(sea_former(complete), {**sea_former(pending), "order_code": 0, "work": 0, "movement_spent": 12})
        self.assertEqual(complete["map_selection"], {"mode": 0, "unit_runtime_id": -1})
        before, after = pending["tile_anchors"][1], complete["tile_anchors"][1]
        self.assertEqual(after, {**before, "items": before["items"] | 0x8000})
        self.assertTrue(complete["readouts"]["kelp_caption"])
        self.assertEqual(self.elements("dismiss-sea-research")["kelp-improvement"]["label"], "KELP FARM")
        self.assertEqual(complete["design"], DESIGN)

    def test_locations_include_live_click_targets_and_map_positions(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        for index, step in enumerate(steps):
            self.assertEqual(self.trace[step["id"]]["input"], step["input"])
            if "target" in step:
                x, y = step["input"]
                left, top, right, bottom = self.elements(steps[index - 1]["id"])[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
        locations = list(walk_geometry(self.observation, ("rectangle", "point")))
        rectangles = [entry for entry in locations if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 567)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangles:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        native = [entry for entry in locations if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(native), 430)
        self.assertTrue(any(entry[3] == "dismiss-sea-research" and entry[5] == SHELF for entry in native))
        camera = [entry for entry in locations if entry[0] == "point" and entry[4] == CAMERA_PIXEL]
        self.assertEqual(len(camera), 5)


if __name__ == "__main__":
    unittest.main()
