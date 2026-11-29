"""Verify the original Copter chassis, ability reset and project confirmation offline."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-copter.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-copter.json"
CROSSFIRE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
TECHNOLOGIES = [6, 37, 39, 41]
AIR = ("NO SPECIAL ABILITY", "AIR SUPERIORITY: ATTACKS AIR UNITS", "HIGH MORALE: GAINS MORALE UPGRADE")


class WorkshopCopterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row["id"]: row for row in cls.original["trace"]}

    def elements(self, stage):
        return {item["id"]: item for item in self.trace[stage]["locations"]["elements"]}

    def test_original_executable_private_source_and_preexisting_aircraft(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["executable_sha256"], CROSSFIRE)
        self.assertEqual(reference["contract"], "ui.workshop_copter.v1")
        self.assertEqual(reference["gaian_source"], {
            "original_sha256": "6c25fe3492f83a9ac3a8da7c7e2ddc0a62134c46e244f8872e1e9067b2564cf2",
            "overridden_sha256": "4dcbb295e57df944a3d177bdbaa738353e53416cd900c628edd0d66d116c9dec",
        })
        self.assertEqual((self.original["space"], self.original["size"]), (VIEWPORT_SPACE, [1024, 768]))
        fixture = self.suite["cases"][0]["input"]["fixture"]
        self.assertEqual(fixture["added_starting_technologies"], ["DocAir", "MindMac", "Integ"])
        world = self.trace["native-ready"]["world"]
        player, = (row for row in world["players"] if row["is_human"])
        self.assertEqual((player["id"], player["owned_tech_ids"]), (1, TECHNOLOGIES))
        before = {row["slot"]: row for row in self.original["initial_prototypes"]}
        self.assertEqual([(before[slot]["name"], before[slot]["chassis_id"]) for slot in (64, 65)],
                         [("Gun Needlejet", 5), ("Gun Copter", 6)])
        self.assertNotIn(66, before)

    def test_chassis_choice_clears_and_does_not_restore_drop_pods(self):
        start = self.trace["open-workshop"]["draft"]
        self.assertEqual(start, {"slot": 66, "chassis_id": 0, "weapon_id": 0, "armor_id": 0,
                                 "reactor_id": 1, "ability_flags": 16, "custom_name": ""})
        copter = {**start, "chassis_id": 6, "ability_flags": 0}
        for stage in ("choose-copter", "cancel-copter-ability", "hover-needlejet", "cancel-needlejet-hover",
                      "choose-copter-again"):
            self.assertEqual(self.trace[stage]["draft"], copter)
        self.assertEqual(self.trace["return-infantry"]["draft"], {**start, "ability_flags": 0})
        self.assertEqual(self.trace["focus-drop-pods"]["draft"], self.trace["return-infantry"]["draft"])
        self.assertEqual(self.trace["restore-drop-pods"]["draft"], start)
        for stage, value in (("open-workshop", 16), ("choose-copter", 16), ("return-infantry", 8),
                             ("restore-drop-pods", 16), ("choose-high-morale", 24)):
            self.assertEqual(self.trace[stage]["quote"]["cost_minerals"], value)

    def test_chassis_frames_glyphs_and_independent_selection_and_hover(self):
        original = self.elements("open-chassis")
        self.assertEqual([row["label"] for row in original.values() if row["role"] == "option"],
                         ["INFANTRY", None, None, None, None, "NEEDLEJET", "COPTER", None, None])
        graphics = [row for row in original.values() if row.get("painted_graphic_visible")]
        self.assertEqual(len(graphics), 9)
        self.assertEqual([row["label"] for row in graphics if row["label"]],
                         ["INFANTRY", "NEEDLEJET", "COPTER"])
        for key, label, rect in (("cell-0-0", "INFANTRY", [243, 172, 348, 263]),
                                 ("cell-1-0", "NEEDLEJET", [243, 266, 348, 357]),
                                 ("cell-1-1", "COPTER", [351, 266, 456, 357])):
            self.assertEqual((original[key]["label"], original[key]["bounds"]), (label, rect))
        self.assertEqual((original["cell-1-1-domain"]["label"], original["cell-1-1-movement"]["label"]), ("AIR", "8"))
        hover = [row for row in self.elements("hover-needlejet").values() if row["role"] == "option"]
        self.assertEqual([row["label"] for row in hover if row["selected"]], ["COPTER"])
        self.assertEqual([row["label"] for row in hover if row["highlighted"]], ["NEEDLEJET"])
        self.assertEqual(self.elements("choose-copter")["chassis-movement"]["bounds"], [302, 251, 306, 258])

    def test_ability_list_has_chassis_dependent_rows_costs_and_actual_focus(self):
        for stage, names, dialog, selected in (
            ("copter-ability", AIR, [199, 315, 825, 454], "NO SPECIAL ABILITY"),
            ("focus-high-morale", AIR, [199, 315, 825, 454], AIR[-1]),
            ("focus-drop-pods", (AIR[0], "DROP PODS: MAKES AIR DROPS", AIR[1], AIR[2],
                                 "NON-LETHAL METHODS: X2 POLICE POWERS"),
             [199, 296, 825, 473], "DROP PODS: MAKES AIR DROPS"),
        ):
            elements = self.elements(stage)
            self.assertEqual(elements["dialog"]["bounds"], dialog)
            rows = [item for item in elements.values() if item["role"] == "option"]
            self.assertEqual(tuple(row["label"] for row in rows), names)
            self.assertEqual([row["label"] for row in rows if row["selected"]], [selected])
        infantry = self.elements("focus-drop-pods")
        air = self.elements("focus-high-morale")
        self.assertEqual(infantry["option-1-cost"]["label"], "COST: 2")
        self.assertEqual(air["option-2-cost"]["label"], "COST: 1")
        self.assertEqual(self.trace["focus-high-morale"]["draft"]["ability_flags"], 0)
        self.assertEqual(self.trace["choose-high-morale"]["draft"]["ability_flags"], 16384)

    def test_original_apply_and_reopen_preserve_one_actual_copter_design(self):
        design = {"slot": 66, "name": "Trained Gun Copter", "chassis_id": 6, "weapon_id": 0,
                  "armor_id": 0, "reactor_id": 1, "ability_flags": 16384, "stored_cost": 3,
                  "obsolete_for_player": False, "prototyped": True}
        seen = False
        for name, point in self.trace.items():
            seen = seen or name == "apply-copter"
            self.assertEqual(point["design"], design if seen else None)
        selected = self.trace["reselect-trained-copter"]
        self.assertEqual(selected["draft"], self.trace["apply-copter"]["draft"])
        self.assertEqual(selected["quote"], {
            "status": "EXAMINING PREVIOUS DESIGN", "preview_name": "TRAINED GUN COPTER", "cost_minerals": 24,
        })
        self.assertEqual(self.trace["workshop-reopen"]["draft"]["slot"], 67)
        self.assertEqual(self.elements("workshop-reopen")["roster-4"]["label"], "3. TRAINED")

    def test_only_confirm_changes_project_with_all_actors_and_stock_guarded(self):
        before = self.trace["native-ready"]["world"]
        after = deepcopy(before)
        base = after["bases"][0]
        self.assertEqual((base["runtime_id"], base["owner"], base["x"], base["y"], base["raw_minerals"]),
                         (0, 1, 19, 67, 9))
        base["project_id"] = 66
        self.assertEqual((len(before["bases"]), len(before["units"]), len(before["players"])), (7, 7, 7))
        committed = False
        for stage, result in self.trace.items():
            committed = committed or stage == "confirm-production"
            self.assertEqual(result["world"], after if committed else before)
            self.assertEqual(result["queue"], {"size": 0, "current": 66 if committed else 1, "waiting": []})
        opened = self.trace["open-production"]["picker"]
        selected = self.trace["focus-copter-confirm"]["picker"]
        self.assertEqual((opened["selected_index"], selected["selected_index"]), (5, 2))
        self.assertEqual(self.trace["reopen-production"]["picker"], opened)
        self.assertEqual(opened["options"], selected["options"])
        self.assertEqual([row["native_id"] for row in selected["options"][:3]], [64, 65, 66])
        self.assertEqual([row["details"][0] for row in selected["options"][:3]], ["7 turns", "7 turns", "15 turns"])
        self.assertEqual(selected["options"][2], {
            "native_id": 66, "label": "Trained Gun Copter", "details": ["15 turns", "1-1-10"],
        })
        view = self.elements("focus-copter-confirm")
        self.assertEqual(view["option-2"]["bounds"], [446, 69, 578, 174])
        self.assertTrue(view["option-2"]["painted_title_visible"])
        self.assertEqual(view["focus-outline"]["bounds"], [447, 70, 577, 173])
        self.assertEqual(self.elements("cancel-production")["project-name"]["label"], "FORMERS")
        self.assertEqual(self.elements("confirm-production")["project-turns"]["label"], "TURNS: 15")

    def test_location_index_preserves_viewport_and_tile_geometry(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        entries = list(walk_geometry(self.original, ("rectangle", "point")))
        rectangles = [entry for entry in entries if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 1333)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangles:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        native = [entry for entry in entries if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(native), 462)
        self.assertTrue(any(entry[3] == "confirm-production" and entry[5] == [19, 67] for entry in native))


if __name__ == "__main__":
    unittest.main()
