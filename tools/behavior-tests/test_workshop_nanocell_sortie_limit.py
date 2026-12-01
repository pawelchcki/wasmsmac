"""Check the original paired Needlejet sortie limit and automatic home order."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-nanocell-sortie-limit"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
JET = 7


class WorkshopNanocellSortieLimitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, spec)
        cls.stock, cls.nanocell = (outputs[case["id"]] for case in spec["cases"])
        cls.plans = [case["input"] for case in spec["cases"]]

    @staticmethod
    def phases(output):
        return {row["phase"]: row for row in output["trace"]}

    @staticmethod
    def elements(row):
        return {part["id"]: part for part in row["locations"]["elements"]}

    @staticmethod
    def actor(row):
        return row["world"]["units"][JET]

    def test_matched_original_fixture_and_designs(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        self.assertEqual(self.plans[1], dict(self.plans[0], aircraft_prototype=66))
        self.assertEqual(self.plans[0]["fixture"]["gaian_added_technologies"], ["DocAir", "MatComp"])
        self.assertEqual(len(self.plans[0]["movement"]), 13)
        for key in ("opening", "workshop", "designs"):
            self.assertEqual(self.stock[key], self.nanocell[key])
        stock, authored = (next(row for row in self.stock["designs"] if row["slot"] == slot) for slot in (65, 66))
        for field in ("chassis_id", "weapon_id", "armor_id", "reactor_id"):
            self.assertEqual(stock[field], authored[field])
        self.assertEqual((stock["ability_flags"], authored["ability_flags"]), (0, 134217728))
        for output, slot in ((self.stock, 65), (self.nanocell, 66)):
            actor = output["placement"]["unit"]
            self.assertEqual(actor, self.actor(self.phases(output)["at-home"]))
            self.assertEqual((actor["runtime_id"], actor["x"], actor["y"], actor["prototype_id"],
                              actor["owner"], actor["home_base_id"]), (JET, 19, 67, slot, 1, 0))

    def test_actually_flown_steps_and_automatic_order_assignment(self):
        for output, budget in ((self.stock, 10), (self.nanocell, 12)):
            phases = self.phases(output)
            for i in range(1, 14):
                row = phases[f"flight-{i:02d}"]
                used = min(i, budget)
                actor = self.actor(row)
                self.assertEqual((actor["x"], actor["y"], actor["movement_spent"]), (
                    21 if used % 2 else 23, 67, used * 3,
                ))
                if i < budget:
                    self.assertEqual((actor["order_code"], actor["work"], row["selection"]), (0, 0, [1, JET]))
                    values = self.elements(row)
                    self.assertEqual(values["unit-moves"]["label"], f"MOVES: {budget-i}")
                    self.assertEqual(values["visible-fuel"]["label"], f"{2*budget-i}/{2*budget}")
                    self.assertEqual(values["visible-fuel"]["rgb"], [0, 255, 0])
                else:
                    self.assertEqual((actor["order_code"], actor["work"], row["selection"]), (24, 1, [0, -1]))
                    self.assertNotIn("visible-fuel", self.elements(row))
                    self.assertEqual(self.elements(row)["tile-coordinates"]["label"],
                                     "(21,67)" if (i - budget) % 2 == 0 else "(19,67)")
        stock_11, advanced_11 = (self.phases(output)["flight-11"] for output in (self.stock, self.nanocell))
        self.assertEqual(self.actor(stock_11)["x"], 23)
        self.assertEqual(self.actor(advanced_11)["x"], 21)
        self.assertEqual(self.elements(stock_11)["viewed-unit"]["label"], "SCOUT PATROL")
        self.assertEqual(self.elements(stock_11)["viewed-unit-order"]["label"], "HOLD")
        self.assertNotEqual(stock_11["aircraft_viewport_point"], stock_11["viewed_tile_viewport_point"])
        self.assertEqual(advanced_11["aircraft_viewport_point"], advanced_11["viewed_tile_viewport_point"])

    def test_measured_automatic_order_modal_and_cancel_branch(self):
        for output, fuel, fuel_bounds in (
            (self.stock, "10/20", [45, 712, 75, 721]),
            (self.nanocell, "12/24", [45, 726, 75, 735]),
        ):
            phases = self.phases(output)
            before, opened, kept, reopened, focus, cancelled, denied = (phases[name] for name in (
                "flight-13", "inspect-home-order", "keep-home-order", "reopen-home-order",
                "focus-cancel-order", "cancel-home-order", "denied-after-cancel",
            ))
            for row, choice in ((opened, "never-mind"), (reopened, "never-mind"), (focus, "cancel-orders")):
                visible = self.elements(row)
                self.assertEqual(row["world"], before["world"])
                self.assertEqual(row["modal"], 1)
                self.assertEqual(visible["given-order"]["label"], "ORDERS: MOVE TO GAIA'S LANDING (19, 67)")
                self.assertEqual(visible["visible-fuel"]["label"], fuel)
                self.assertEqual(visible["visible-fuel"]["bounds"], fuel_bounds)
                self.assertEqual(visible["visible-fuel"]["rgb"], [255, 0, 0])
                self.assertEqual([item["id"] for item in visible.values()
                                  if item["role"] == "option" and item["parent"] == "orders-dialog" and item["selected"]],
                                 [choice])
                self.assertEqual(visible["never-mind"]["bounds"], [182, 340, 839, 360])
                self.assertEqual(visible["cancel-orders"]["bounds"], [182, 362, 839, 382])
                self.assertEqual(visible["always-cancel"]["bounds"], [182, 384, 839, 404])
                self.assertEqual(visible["ok"]["bounds"], [182, 414, 839, 434])
            self.assertEqual(kept["world"], before["world"])
            self.assertEqual(kept["modal"], 0)
            expected = deepcopy(before["world"])
            expected["units"][JET]["order_code"] = 0
            self.assertEqual(cancelled["world"], expected)
            self.assertEqual(cancelled["selection"], [1, JET])
            self.assertEqual(denied["world"], expected)
            self.assertEqual(denied["selection"], [0, -1])
            refusal = self.elements(denied)["movement-refusal"]
            self.assertEqual(refusal["label"], "THAT UNIT HAS ALREADY MOVED THIS TURN.")
            self.assertEqual(refusal["bounds"], [405, 528, 616, 539])

    def test_world_positions_and_physical_projections_are_always_available(self):
        for output in (self.stock, self.nanocell):
            baseline = output["opening"]
            self.assertEqual(len(output["trace"]), 20)
            for row in output["trace"]:
                world = row["world"]
                self.assertEqual(row["viewport_size"], [1024, 768])
                self.assertEqual(row["editor"], {"active": False, "used": True})
                self.assertEqual(world["turn"], 1)
                self.assertEqual({player["id"] for player in world["players"]}, set(range(1, 8)))
                self.assertEqual(world["players"], baseline["world"]["players"])
                self.assertEqual(world["bases"], baseline["world"]["bases"])
                self.assertEqual(world["units"][1:7], baseline["world"]["units"][1:7])
                self.assertEqual(row["energy"], baseline["energy"])
                self.assertEqual(row["native_minerals"], baseline["native_minerals"])
                self.assertEqual({(tile["x"], tile["y"]) for tile in row["tiles"]},
                                 {(19, 67), (21, 67), (23, 67)})
            projections = []
            for kind, path, _, _, space, point in walk_geometry(output, ("point",)):
                if kind == "point" and path[-1] in ("aircraft_viewport_point", "viewed_tile_viewport_point"):
                    self.assertEqual(space, VIEWPORT_SPACE)
                    self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768])
                    self.assertTrue(0 <= point[0] < 1024 and 0 <= point[1] < 768)
                    projections.append(path)
            self.assertEqual(len(projections), 40)


if __name__ == "__main__":
    unittest.main()
