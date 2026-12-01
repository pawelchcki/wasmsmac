"""Check the exact original damaged Scout retrofit without installed game assets."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-fusion-retrofit"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"


class WorkshopFusionRetrofitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, spec)
        case, = spec["cases"]
        cls.fixture = case["input"]
        cls.output = outputs[case["id"]]
        cls.phases = {row["phase"]: row for row in cls.output["trace"]}

    def elements(self, phase):
        return {row["id"]: row for row in self.phases[phase]["locations"]["elements"]}

    def test_exact_refusal_and_same_components_fusion_target_after_apply(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        self.assertEqual(self.fixture["starting_energy_bonus"], 100)
        self.assertEqual(self.output["opening"]["world"]["players"][0]["owned_tech_ids"], [6, 10])
        base = self.phases["opening-scout"]
        refused = self.phases["missing-superior-prototype"]
        self.assertEqual(refused["world"], base["world"])
        self.assertEqual(refused["energy"], base["energy"])
        footer = self.elements("missing-superior-prototype")["refusal-line-0"]
        self.assertIn("NO PROTOTYPE OF A SUPERIOR MODEL", footer["label"])
        self.assertEqual(footer["bounds"], [180, 514, 839, 525])
        prior, later = self.output["designs_before"], self.output["designs_after"]
        source, = (row for row in prior if row["slot"] == 2)
        target, = (row for row in later if row["slot"] == 64)
        self.assertEqual([row for row in later if row["slot"] != 64], prior)
        self.assertEqual((source["name"], target["name"]), ("Scout Patrol", "Scout Infantry"))
        self.assertEqual((source["reactor_id"], target["reactor_id"]), (1, 2))
        for field in ("chassis_id", "weapon_id", "armor_id", "ability_flags"):
            self.assertEqual(source[field], target[field])
        self.assertTrue(target["prototyped"])
        self.assertEqual(self.elements("apply-fusion-design")["material-quote"]["label"], "COST: 24")
        picker = self.elements("reactor-picker")
        self.assertEqual(picker["reactor-1"]["label"], "FUSION REACTOR")
        self.assertTrue(picker["reactor-1"]["selected"])
        self.assertEqual(picker["reactor-1"]["bounds"], [351, 172, 456, 263])

    def test_genuine_editor_input_only_commits_damage_on_ok(self):
        open_, draft, done = (self.phases[phase] for phase in (
            "damage-input-open", "damage-input-draft", "damaged-fission-scout",
        ))
        self.assertEqual(open_["world"], draft["world"])
        self.assertEqual(draft["world"]["units"][0]["damage"], 0)
        self.assertEqual(draft["editor"], {"active": True, "used": True})
        for phase, value in (("damage-input-open", "0"), ("damage-input-draft", "05")):
            painted = self.elements(phase)
            self.assertEqual(painted["data-field-0"]["label"], value)
            self.assertEqual(painted["data-field-0-label"]["label"], "DAMAGE INCURRED (TIMES TEN):")
            self.assertEqual(painted["data-field-0-label"]["bounds"], [215, 298, 412, 313])
            self.assertEqual(painted["ok"]["bounds"], [211, 380, 508, 400])
            self.assertEqual(painted["cancel"]["bounds"], [514, 380, 811, 400])
        want = deepcopy(open_["world"])
        want["units"][0]["damage"] = 5
        self.assertEqual(done["world"], want)
        self.assertEqual(done["editor"], {"active": False, "used": True})
        self.assertEqual(self.elements("damaged-fission-scout")["damage-value"]["label"], "50%")

    def test_decline_and_reopen_then_confirm_30_credit_retrofit_at_the_same_damage(self):
        base = self.phases["damaged-fission-scout"]
        for phase in ("retrofit-quote", "cancel-retrofit", "reopen-retrofit-quote", "focus-confirm-retrofit"):
            self.assertEqual(self.phases[phase]["world"], base["world"])
            self.assertEqual(self.phases[phase]["energy"], base["energy"])
        for phase, focus in (("retrofit-quote", 0), ("reopen-retrofit-quote", 0), ("focus-confirm-retrofit", 1)):
            painted = self.elements(phase)
            self.assertIn("COST OF 30 ENERGY CREDITS. (111", painted["line-1"]["label"])
            self.assertEqual(painted["choice-0"]["bounds"], [183, 420, 838, 440])
            self.assertEqual(painted["choice-1"]["bounds"], [183, 442, 838, 462])
            self.assertEqual(painted["ok"]["bounds"], [183, 472, 838, 492])
            self.assertEqual([i for i in range(2) if painted[f"choice-{i}"]["selected"]], [focus])
        expected = deepcopy(base["world"])
        expected["units"][0].update(prototype_id=64, prototype_name="Scout Infantry", movement_spent=3)
        for phase in ("confirmed-retrofit", "inspect-fusion-scout"):
            row = self.phases[phase]
            self.assertEqual(row["world"], expected)
            self.assertEqual(row["selection"], [0, -1])
            self.assertEqual(row["energy"], dict(base["energy"], **{"1": 81}))
            self.assertEqual(row["native_minerals"], base["native_minerals"])
        readout = self.elements("inspect-fusion-scout")
        self.assertEqual(readout["unit-stats"]["label"], "(1-1-1*2)")
        self.assertEqual(readout["home-base"]["label"], "INDEPENDENT")
        self.assertEqual(readout["unit-moves"]["label"], "ALREADY MOVED")
        self.assertEqual((readout["damage-value"]["label"], readout["damage-value"]["bounds"]),
                         ("25%", [75, 712, 99, 721]))

    def test_all_native_factions_and_physical_geometry_resolve(self):
        initial = self.output["opening"]["world"]
        for row in self.output["trace"]:
            world = row["world"]
            self.assertEqual(world["players"], initial["players"])
            self.assertEqual(world["bases"], initial["bases"])
            self.assertEqual(world["units"][1:], initial["units"][1:])
            self.assertEqual([p["id"] for p in world["players"]], list(range(1, 8)))
            scout = world["units"][0]
            self.assertEqual((scout["runtime_id"], scout["owner"], scout["x"], scout["y"], scout["home_base_id"]),
                             (0, 1, 19, 67, -1))
            self.assertEqual(row["actor_viewport_point"], [528, 312])
        projected = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ("rectangle", "point")):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [1024, 768], path)
                if kind == "point" and path[-1] == "actor_viewport_point":
                    self.assertEqual(location, [528, 312])
                    projected.append(path)
        self.assertEqual(len(projected), len(self.output["trace"]))


if __name__ == "__main__":
    unittest.main()
