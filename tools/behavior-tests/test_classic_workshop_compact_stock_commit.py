"""Verify the recorded Classic compact Workshop and city production transition."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/classic-workshop-compact-stock-commit.json"
RECORD = UI / "observations/smac-gog-classic-workshop-compact-stock-commit.json"
SOURCE_CASES = UI / "cases/classic-conquer-save-resume.json"
SOURCE_RECORD = UI / "observations/smac-gog-classic-conquer-save-resume.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicWorkshopCompactStockCommitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {point["id"]: point for point in cls.original["trace"]}
        cls.source, = validate_observations(read_json(SOURCE_RECORD), read_json(SOURCE_CASES)).values()

    def view(self, stage):
        return self.trace[stage]["locations"]

    def elements(self, stage):
        return {item["id"]: item for item in self.view(stage)["elements"]}

    def test_fresh_original_and_unchanged_source(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["contract"], "ui.classic_workshop_compact_stock_commit.v1")
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual((self.original["space"], self.original["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.original["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "executable_sha256": CLASSIC,
            "launch_checkpoints": 7, "save_checkpoints": 5, "bytes_preserved": True,
        })
        self.assertEqual([row["id"] for row in self.original["prefix"]],
                         ["title", "load-focused", "load-selected"])
        selected = [item for item in self.original["prefix"][-1]["locations"]["elements"]
                    if item["id"] == "selected-file" and item["selected"]]
        self.assertEqual([item["label"] for item in selected], ["TRACE.SAV"])

    def test_weapon_choices_and_cancelled_draft(self):
        scout = self.view("workshop-open")
        self.assertEqual(scout["draft"], {
            "name": "SCOUT PATROL", "cost_minerals": 9, "chassis": "INFANTRY", "shielding": "NONE",
            "weapon": "HAND WEAPONS", "reactor": "FISSION PLANT", "ability_slots": [None, None],
            "combat_display": "1-1-1", "prototype_banner_visible": False,
        })
        picker = self.elements("cancel-weapon")
        options = [item for item in picker.values() if item["role"] == "option" and item["parent"] == "body"]
        self.assertEqual(len(options), 20)
        self.assertEqual([item["label"] for item in options if item["available"]],
                         ["HAND WEAPONS", "LASER", "PARTICLE IMPACTOR", "COLONY MODULE"])
        self.assertEqual([item["id"] for item in options if item["highlighted"]], ["weapon-0-0"])
        self.assertEqual(picker["weapon-2-4"]["bounds"], [563, 192, 668, 283])
        self.assertEqual(self.view("cancel-weapon"), self.view("apply-weapon"))

        draft = self.view("cancel-colony-draft")
        self.assertEqual(draft["status"], "NEW DESIGN BASED ON OLD")
        self.assertEqual(draft["selected_roster"], "* SCOUT")
        self.assertEqual(draft["draft"], {**scout["draft"], "name": "COLONY POD", "cost_minerals": 27,
                                         "weapon": "COLONY MODULE", "combat_display": "0-1-1"})
        self.assertEqual(draft, self.view("apply-colony-draft"))
        self.assertEqual(self.view("cancel-workshop")["selected_index"], 0)
        self.assertEqual(scout, self.view("apply-workshop"))

    def test_apply_selects_existing_stock_without_committing_city(self):
        applied = self.view("apply-colony")
        self.assertEqual(applied["draft"], self.view("apply-colony-draft")["draft"])
        self.assertEqual(applied["status"], "EXAMINING BASIC UNIT")
        self.assertEqual(applied["selected_roster"], "* COLON")
        bounds = self.elements("apply-colony")
        selected = [item for item in bounds.values() if item.get("selected")]
        self.assertEqual([(item["id"], item["label"]) for item in selected], [("roster-5", "* COLON")])
        self.assertEqual(bounds["draft-quote"]["bounds"], [371, 61, 427, 70])
        self.assertEqual(bounds["apply"]["bounds"], [131, 321, 236, 341])
        self.assertEqual(bounds["done"]["bounds"], [136, 347, 236, 367])
        self.assertEqual(bounds["cancel"]["bounds"], [563, 347, 667, 367])
        for stage in ("production-open", "cancel-workshop", "done-workshop", "reopen-before-ok"):
            view = self.view(stage)
            self.assertEqual((view["project"], view["turns"], view["selected_index"]), ("SCOUT PATROL", 9, 0))

    def test_city_cancel_and_ok_have_distinct_native_effects(self):
        before = self.source["trace"][4]["world"]
        self.assertEqual((len(before["players"]), len(before["bases"]), len(before["units"])), (7, 6, 9))
        self.assertEqual([player["slot"] for player in before["players"]], list(range(1, 8)))
        self.assertEqual([base["waiting_count"] for base in before["bases"]], [0] * 6)
        after = deepcopy(before)
        bunker = after["bases"][3]
        self.assertEqual((bunker["name"], bunker["owner"], bunker["x"], bunker["y"]), ("Bunker 118", 5, 30, 20))
        self.assertEqual((bunker["project"], bunker["project_name"], bunker["minerals"],
                          bunker["waiting_count"], bunker["supported_unit_slots"]), (2, "Scout Patrol", 0, 0, [2]))
        bunker.update(project=0, project_name="Colony Pod")
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        for step in steps:
            stage = step["id"]
            self.assertEqual(self.trace[stage]["world"], after if step.get("committed") else before, stage)
        self.assertEqual(self.view("cancel-production"), self.view("city-open"))
        self.assertEqual(self.view("confirm-production"), self.view("close-picker"))

        for stage in ("focus-cancel", "focus-confirm", "reopen-after-ok"):
            view = self.view(stage)
            self.assertEqual([card["label"] for card in view["cards"]], [
                "SCOUT PATROL", "COLONY POD", "(RELOCATE)", "RECYCLING TANKS", "NETWORK NODE",
                "COMMAND CENTER", "STOCKPILE ENERGY", *[None] * 8,
            ])
            focused, = [card for card in view["cards"] if card["selected"]]
            self.assertEqual((focused["label"], focused["focus_outline"]), ("COLONY POD", [200, 5, 330, 108]))
        for stage in ("confirm-production", "reopen-after-ok", "close-picker"):
            view = self.view(stage)
            self.assertEqual((view["project"], view["turns"]), ("COLONY POD", 27))
            self.assertEqual(len([e for e in view["elements"] if e["id"].startswith("queue-row-")]), 8)
        self.assertEqual(self.elements("close-city")["bunker-project"]["label"], "(GOV: COLONY POD)")
        self.assertEqual(self.elements("close-city")["credits-digits"]["label"], "91")

    def test_location_index_keeps_checkpoint_spaces(self):
        entries = list(walk_geometry(self.original, ("rectangle", "point")))
        stages = {*self.trace, *(row["id"] for row in self.original["prefix"])}
        rectangular = [entry for entry in entries if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangular), 1485)
        points = [entry for entry in entries if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(points), 360)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangular:
            self.assertIn(stage, stages)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertTrue(any(entry[4] == MAP_TILE and entry[3] == "confirm-production" and entry[5] == [30, 20]
                            for entry in entries if entry[0] == "point"))


if __name__ == "__main__":
    unittest.main()
