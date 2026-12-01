"""Check the original ground-platform Air Superiority encounter and stock denial."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-ground-sam"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
ATTACKER, DEFENDER = 7, 1
FORECAST = {"sam": {"strength": "1.75", "power": "10"},
            "needlejet": {"strength": "0.87", "power": "10"}}


class WorkshopGroundSamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, spec)
        cls.stock, cls.sam = (outputs[case["id"]] for case in spec["cases"])
        cls.plans = [case["input"] for case in spec["cases"]]

    @staticmethod
    def phases(output):
        return {row["phase"]: row for row in output["trace"]}

    @staticmethod
    def elements(point):
        return {row["id"]: row for row in point["locations"]["elements"]}

    def test_matched_original_authoring_and_scenario_placement(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        self.assertEqual(self.plans[1], dict(self.plans[0], attacker_prototype=127))
        self.assertEqual(self.plans[0]["fixture"]["gaian_added_technologies"], ["DocAir"])
        for key in ("opening", "workshop", "designs"):
            self.assertEqual(self.stock[key], self.sam[key])
        stages = {row["phase"]: row for row in self.sam["workshop"]}
        self.assertEqual(stages["select-stock-scout"]["draft"], {
            "slot": 2, "chassis_id": 0, "weapon_id": 0, "armor_id": 0, "reactor_id": 1,
            "custom_name": "", "ability_flags": 0,
        })
        self.assertEqual(stages["choose-sam"]["draft"], dict(
            stages["select-stock-scout"]["draft"], ability_flags=32,
        ))
        for phase in ("select-stock-scout", "choose-sam", "apply-sam"):
            self.assertEqual(stages[phase]["render"]["cost_minerals"], 8)
        self.assertEqual(self.sam["designs"][-1], {
            "slot": 127, "name": "SAM Scout Infantry", "chassis_id": 0, "weapon_id": 0, "armor_id": 0,
            "reactor_id": 1, "ability_flags": 32, "stored_cost": 1, "obsolete_for_player": False, "prototyped": True,
        })
        for phase, focus in (("open-sam-picker", 0), ("focus-sam", 1)):
            menu = [item for item in self.elements(stages[phase]).values() if item["role"] == "option"]
            self.assertEqual([item["label"] for item in menu], [
                "NO SPECIAL ABILITY", "AIR SUPERIORITY: ATTACKS AIR UNITS",
            ])
            self.assertEqual([item["row"] for item in menu if item["selected"]], [focus])
        for output, slot in ((self.stock, 2), (self.sam, 127)):
            at_home = self.phases(output)["placed-and-guarded"]["world"]["units"]
            actor = output["placement"]["unit"]
            self.assertEqual(actor, at_home[ATTACKER])
            self.assertEqual((actor["runtime_id"], actor["x"], actor["y"], actor["owner"],
                              actor["home_base_id"], actor["prototype_id"], actor["movement_spent"]),
                             (ATTACKER, 19, 67, 1, 0, slot, 0))
            target = at_home[DEFENDER]
            self.assertEqual((target["owner"], target["x"], target["y"], target["prototype_id"], target["home_base_id"]),
                             (2, 20, 68, 64, -1))

    def test_stock_refusal_leaves_selection_movement_and_all_actors(self):
        phases = self.phases(self.stock)
        active, refused, cleared = (phases[key] for key in (
            "activate-infantry", "stock-refusal", "stock-refusal-cleared",
        ))
        self.assertEqual(active["world"], refused["world"])
        self.assertEqual(refused["world"], cleared["world"])
        self.assertEqual(refused["selection"], [1, ATTACKER])
        self.assertEqual((refused["modal"], refused["battle_view"]["hud_mode"]), (0, 0))
        self.assertEqual(refused["relations"], active["relations"])
        notice = self.elements(refused)["airborne-refusal"]
        self.assertIn("MAY NOT ATTACK AIR UNITS IN FLIGHT", notice["label"])
        self.assertEqual(notice["bounds"], [306, 528, 714, 539])
        self.assertNotIn("airborne-refusal", self.elements(cleared))

    def test_sam_odds_cancel_and_actual_confirmed_combat(self):
        phases = self.phases(self.sam)
        initial = phases["activate-infantry"]
        first, cancelled, again, focused = (phases[key] for key in (
            "odds-open", "cancel-attack", "odds-reopen", "proceed-focused",
        ))
        expected = deepcopy(initial["world"])
        expected["units"][ATTACKER]["movement_spent"] = 3
        for row, choice in ((first, 0), (again, 0), (focused, 1)):
            self.assertEqual(row["world"], expected)
            self.assertEqual(row["odds"], [14, 7])
            self.assertEqual(row["combat_values"], FORECAST)
            self.assertEqual(row["selected"], choice)
            self.assertEqual(row["modal"], 1)
        self.assertEqual(cancelled["world"], initial["world"])
        self.assertEqual(cancelled["selection"], [1, ATTACKER])
        combat = phases["aircraft-defeated-promotion"]
        expected["units"][ATTACKER]["damage"] = 2
        expected["units"][DEFENDER]["damage"] = 10
        self.assertEqual(combat["world"], expected)
        self.assertEqual(combat["combat_values"], {
            "sam": {"strength": "1.75", "power": "8"}, "needlejet": {"strength": "0.87", "power": "0"},
        })
        paint = self.elements(combat)
        self.assertEqual(paint["promotion-line-2"]["label"], "NOW ACHIEVED DISCIPLINED STATUS.")
        self.assertEqual(paint["destroyed"]["label"], "DESTROYED")
        self.assertEqual(paint["destroyed"]["bounds"], [528, 603, 619, 612])
        self.assertNotIn("battle_view", phases["milestone"])
        self.assertEqual(combat["battle_view"]["hud_mode"], 10)
        self.assertEqual(phases["gallery"]["battle_view"]["hud_mode"], 0)
        resolved = phases["resolved"]
        expected["units"].pop(DEFENDER)
        for row in expected["units"][DEFENDER:]:
            row["runtime_id"] -= 1
        self.assertEqual(resolved["world"], expected)
        self.assertEqual(resolved["actor_morale"], initial["actor_morale"] + 1)
        self.assertEqual(resolved["selection"], [0, -1])
        self.assertEqual(self.elements(resolved)["tile-coordinates"]["label"], "(20,68)")
        observed_tile = next(tile for tile in resolved["tiles"] if tile["tile_xy"] == [20, 68])
        self.assertEqual(observed_tile["items"] & 2, 0)

    def test_all_factions_and_indexed_physical_projections(self):
        for output, count in ((self.stock, 5), (self.sam, 11)):
            self.assertEqual(len(output["trace"]), count)
            for row in output["trace"]:
                world = row["world"]
                self.assertEqual(row["viewport_size"], [1024, 768])
                self.assertEqual(row["editor"], {"active": False, "used": True})
                self.assertEqual(world["turn"], 1)
                self.assertEqual({player["id"] for player in world["players"]}, set(range(1, 8)))
                self.assertEqual(world["players"], output["opening"]["world"]["players"])
                self.assertEqual(world["bases"], output["opening"]["world"]["bases"])
                self.assertEqual(row["energy"], output["opening"]["energy"])
                self.assertEqual(row["native_minerals"], output["opening"]["native_minerals"])
            projected = []
            for kind, path, _, _, space, point in walk_geometry(output, ("point",)):
                if kind == "point" and path[-1] in ("attacker_viewport_point", "target_viewport_point"):
                    self.assertEqual(space, VIEWPORT_SPACE)
                    self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768])
                    self.assertTrue(0 <= point[0] < 1024 and 0 <= point[1] < 768)
                    projected.append(path)
            self.assertEqual(len(projected), 2 * count)


if __name__ == "__main__":
    unittest.main()
