"""Check the pinned original Sea Former eligibility and height side effects."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent / "ui"
SLUG = "design-workshop-sea-floor"
CASE = "workshop-armored-sea-former-height-refusal-and-lower"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
SEA_FORMER = "b24ad37ba87e299cba9815b7ffadc12a57ef4393e183016946dc0ddffb239f9b"


class WorkshopSeaFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        cls.output = validate_observations(cls.archive, spec)[CASE]
        cls.by_id = {row["id"]: row for row in cls.output["trace"]}
        cls.prefix = {row["id"]: row for row in cls.output["production_prefix"]}
        cls.input = spec["cases"][0]["input"]

    @staticmethod
    def elements(row):
        return {part["id"]: part for part in row["locations"]["elements"]}

    @staticmethod
    def actor(row):
        unit, = [unit for unit in row["world"]["units"] if unit["runtime_id"] == 7]
        return unit

    def test_exact_original_and_declared_workshop_inputs(self):
        self.assertEqual(self.archive["repeat"], 2)
        reference = self.archive["reference"]
        self.assertEqual(reference["executable_sha256"], EXE)
        self.assertEqual(reference["sealed_sea_former_sha256"], SEA_FORMER)
        fixture = self.input["fixture"]
        self.assertEqual(fixture["additional_starting_technology"], "EnvEcon")
        self.assertEqual(fixture["added_starting_technologies"], ["DocFlex", "Indust"])
        self.assertEqual(fixture["added_starting_energy_bonus"], 250)
        self.assertEqual(fixture["work_tile"], [21, 67])
        self.assertEqual(len(self.prefix), 21)
        original = self.prefix["native-ready"]["world"]["players"][0]
        self.assertEqual(original["owned_tech_ids"], [1, 6, 36, 59])
        design = self.prefix["apply-sea-former"]["design"]
        self.assertEqual((design["slot"], design["chassis_id"], design["weapon_id"], design["armor_id"],
                          design["reactor_id"], design["stored_cost"]), (68, 3, 18, 1, 1, 5))
        picker = self.prefix["focus-authored-former"]["picker"]
        self.assertEqual(picker["items"][picker["selected_index"]]["native_id"], 68)
        self.assertIn({"native_id": 13, "label": "Tree Farm", "details": ["87 turns", "Econ/Psych/Forest"]},
                      picker["items"])
        built = self.actor(self.prefix["produce-sea-former"])
        self.assertEqual((built["x"], built["y"], built["owner"], built["home_base_id"]), (19, 67, 1, 0))

    def test_real_height_rows_refusal_quote_cancel_and_focus(self):
        start = self.by_id["initial-height-menu"]
        menu = self.elements(start)
        for i, key, box in ((6, "]", [140, 250, 450, 270]), (7, "[", [140, 270, 450, 290])):
            row = menu[f"terrain-row-{i}"]
            self.assertTrue(row["enabled"])
            self.assertEqual(row["bounds"], box)
            self.assertEqual(menu[f"terrain-row-{i}-shortcut"]["label"], key)
        refusal = self.elements(self.by_id["raise-refused"])["raise-notice"]
        self.assertTrue(refusal["clipped"])
        self.assertEqual(refusal["bounds"], [200, 528, 820, 539])
        for name in ("raise-refused", "reopen-height-menu", "lower-quote", "cancel-lower",
                     "reopen-after-cancel", "reopen-lower", "focus-expenditure"):
            actual = self.by_id[name]
            for field in ("world", "energy", "local_tiles", "map_selection"):
                self.assertEqual(actual[field], start[field], name)
        first = self.elements(self.by_id["lower-quote"])
        second = self.elements(self.by_id["reopen-lower"])
        pay = self.elements(self.by_id["focus-expenditure"])
        for identity in ("cancel", "expend", "lower-verb", "cost-and-reserve"):
            self.assertEqual(first[identity], second[identity])
        self.assertEqual(pay["expend"]["label"], "EXPEND 36 CREDITS.")
        self.assertEqual(pay["expend"]["bounds"], [272, 362, 749, 382])
        self.assertEqual(first["lower-verb"]["bounds"], [439, 293, 475, 305])
        self.assertTrue(first["cancel"]["selected"])
        self.assertFalse(first["expend"]["selected"])
        self.assertFalse(pay["cancel"]["selected"])
        self.assertTrue(pay["expend"]["selected"])

    def test_payment_and_actual_yearly_work(self):
        before, started = (self.by_id[key] for key in ("focus-expenditure", "start-lower"))
        self.assertEqual(started["energy"], dict(before["energy"], **{"1": 6}))
        self.assertEqual(started["local_tiles"], before["local_tiles"])
        self.assertEqual(self.actor(started),
                         dict(self.actor(before), order_code=21, work=2, movement_spent=12))
        self.assertEqual(started["map_selection"], {"mode": 0, "unit_runtime_id": -1})
        working = [row for row in self.output["trace"] if row["screen"] == "work"]
        self.assertEqual([self.actor(row)["work"] for row in working], list(range(2, 24, 2)))
        self.assertEqual([self.elements(row)["turns-to-go"]["label"] for row in working],
                         [str(turns) for turns in range(12, 1, -1)])
        for prompt, work in (("research-2105", 6), ("biogenetics-2112", 20)):
            row = self.by_id[prompt]
            self.assertEqual(row["modal_state"], 1)
            self.assertEqual((self.actor(row)["work"], self.actor(row)["movement_spent"]), (work, 0))

    def test_actual_height_changes_under_work_site_and_occupied_city(self):
        before, complete, selected = (self.by_id[key] for key in (
            "continue-2112", "complete-2113", "inspect-lowered-site",
        ))
        self.assertEqual((self.actor(before)["order_code"], self.actor(before)["work"]), (21, 22))
        self.assertEqual((self.actor(complete)["order_code"], self.actor(complete)["work"]), (0, 0))
        all_sites = [{(tile["x"], tile["y"]): tile for tile in row["local_tiles"]} for row in (before, complete)]
        self.assertEqual({xy: (tile["contour"], all_sites[1][xy]["contour"])
                          for xy, tile in all_sites[0].items() if tile["contour"] != all_sites[1][xy]["contour"]},
                         {(19, 67): (64, 42), (21, 67): (50, 36)})
        self.assertEqual((all_sites[0][(19, 67)]["region"], all_sites[1][(19, 67)]["region"]), (1, 65))
        home_paint, site_paint = self.elements(complete), self.elements(selected)
        self.assertEqual((home_paint["water-kind"]["label"], home_paint["water-depth"]["label"]),
                         ("OCEAN SHELF", "DEPTH: 864M"))
        self.assertEqual((site_paint["water-kind"]["label"], site_paint["water-depth"]["label"]),
                         ("OCEAN", "DEPTH: 1188M"))
        self.assertEqual(complete["world"], selected["world"])
        self.assertEqual(complete["local_tiles"], selected["local_tiles"])
        self.assertEqual(selected["map_selection"], {"mode": 1, "unit_runtime_id": 7})
        city = selected["human_base"]
        self.assertEqual((city["x"], city["y"], city["owner"], city["project_id"], city["raw_minerals"]),
                         (19, 67, 1, 68, 12))

    def test_all_factions_and_bound_viewport_projections(self):
        self.assertEqual(len(self.by_id), 26)
        for row in self.output["trace"]:
            self.assertEqual({player["id"] for player in row["world"]["players"]}, set(range(1, 8)))
            self.assertEqual(set(row["energy"]), {str(slot) for slot in range(1, 8)})
            self.assertEqual(row["viewport_size"], [1024, 768])
            self.assertEqual(row["queue_size"], 0)
            self.assertEqual(len(row["local_tiles"]), 9)
            self.assertEqual([design["slot"] for design in row["new_design_rows"]],
                             [321] if row["world"]["turn"] >= 11 else [])
            self.assertEqual((self.actor(row)["x"], self.actor(row)["y"]), (21, 67))
        viewport = []
        for kind, path, _, _, space, point in walk_geometry(self.output, ("point",)):
            if kind == "point" and path[-1] in ("home_viewport_point", "shelf_viewport_point"):
                self.assertEqual(space, VIEWPORT_SPACE)
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [1024, 768])
                self.assertTrue(0 <= point[0] < 1024 and 0 <= point[1] < 768)
                viewport.append(path)
        self.assertEqual(len(viewport), 52)


if __name__ == "__main__":
    unittest.main()
