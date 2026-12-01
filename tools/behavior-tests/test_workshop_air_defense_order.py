"""Check the original paired Air Defense order lifecycle without original assets."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-air-defense-order"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
JET, SCOUT = 7, 0


class WorkshopAirDefenseOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, spec)
        cls.stock, cls.tactical = (outputs[case["id"]] for case in spec["cases"])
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

    def test_matched_original_fixture_uses_stock_and_authored_aircraft(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        self.assertEqual(self.plans[1], dict(self.plans[0], aircraft_prototype=65))
        self.assertEqual(self.plans[0]["fixture"]["gaian_added_technologies"], ["DocAir"])
        for field in ("opening", "workshop", "designs"):
            self.assertEqual(self.stock[field], self.tactical[field])
        stock, tactical = self.stock["designs"]
        for component in ("chassis_id", "armor_id", "weapon_id", "reactor_id"):
            self.assertEqual(stock[component], tactical[component])
        self.assertEqual((stock["ability_flags"], tactical["ability_flags"]), (0, 32))
        for output, prototype in ((self.stock, 64), (self.tactical, 65)):
            aircraft = output["placement"]["unit"]
            self.assertEqual(aircraft, self.actor(self.phases(output)["ready-at-home"]))
            self.assertEqual((aircraft["runtime_id"], aircraft["prototype_id"], aircraft["owner"],
                              aircraft["home_base_id"], aircraft["x"], aircraft["y"], aircraft["movement_spent"]),
                             (JET, prototype, 1, 0, 19, 67, 0))

    def test_assigning_the_order_spends_movement_and_the_order_survives_rollover(self):
        for output, spent in ((self.stock, 30), (self.tactical, 24)):
            phases = self.phases(output)
            before, root_menu, action_menu, order, scout, next_year = (phases[phase] for phase in (
                "ready-at-home", "main-menu", "action-menu", "air-defense-assigned", "scout-moved", "next-year-air-defense",
            ))
            self.assertEqual(before["world"], root_menu["world"])
            self.assertEqual(before["world"], action_menu["world"])
            self.assertEqual((before["selection"], order["selection"], scout["selection"], next_year["selection"]),
                             ([1, JET], [1, SCOUT], [0, -1], [1, SCOUT]))
            self.assertEqual(self.elements(action_menu)["action-row-7"]["label"], "AUTOMATE AIR DEFENSE")
            self.assertEqual(self.elements(action_menu)["action-row-7"]["tone"], "light")
            self.assertEqual(self.elements(action_menu)["action-row-7"]["bounds"], [140, 141, 418, 161])
            self.assertEqual(self.elements(action_menu)["action-row-7-shortcut"]["bounds"], [324, 145, 404, 157])
            wanted = deepcopy(before["world"])
            wanted["units"][JET].update(order_code=2, movement_spent=spent)
            self.assertEqual(order["world"], wanted)
            wanted["units"][SCOUT].update(x=21, movement_spent=3)
            self.assertEqual(scout["world"], wanted)
            self.assertEqual(self.actor(next_year), self.actor(order))
            self.assertEqual(next_year["world"]["turn"], 2)
            self.assertEqual(next_year["world"]["units"][SCOUT]["movement_spent"], 0)

    def test_city_garrison_cancel_clears_only_order_and_remains_available(self):
        for output, fuel in ((self.stock, "20/20"), (self.tactical, "16/16")):
            phases = self.phases(output)
            original = phases["next-year-air-defense"]
            for phase in ("home-city", "garrison-orders", "focus-cancel-orders"):
                self.assertEqual(phases[phase]["world"], original["world"])
            expected = deepcopy(original["world"])
            expected["units"][JET]["order_code"] = 0
            for phase in ("orders-cancelled", "map-after-cancel", "reopen-home-city", "reopen-garrison-orders",
                          "repeated-cancel", "return-to-map"):
                self.assertEqual(phases[phase]["world"], expected)
                self.assertEqual(phases[phase]["energy"], original["energy"])
                self.assertEqual(phases[phase]["native_minerals"], original["native_minerals"])
            for phase, focused, order in (("garrison-orders", False, "HOLD"),
                                          ("focus-cancel-orders", True, "HOLD"),
                                          ("reopen-garrison-orders", False, "NO")):
                painted = self.elements(phases[phase])
                self.assertEqual(painted["garrison-orders"]["bounds"], [268, 600, 451, 724])
                self.assertEqual([row["label"] for row in painted.values()
                                  if row["role"] == "option" and row["parent"] == "garrison-orders"],
                                 ["CANCEL ORDERS", "ACTIVATE UNIT", "SLEEP / BOARD TRANSPORT", "HOLD", "DISBAND"])
                cancel = painted["garrison-order-0"]
                self.assertEqual((cancel["label"], cancel["bounds"], cancel["selected"]),
                                 ("CANCEL ORDERS", [268, 602, 451, 622], focused))
                self.assertEqual(painted["automatic-marker"]["label"], "AUTOMATIC")
                self.assertEqual(painted["unit-order"]["label"], order)
                self.assertEqual(painted["unit-moves"]["label"], "ALREADY MOVED")
                self.assertEqual(painted["visible-fuel"]["label"], fuel)
            self.assertEqual(self.elements(phases["reopen-garrison-orders"])["unit-order-continuation"]["label"],
                             "ORDERS")

    def test_full_faction_snapshots_and_measured_viewport_scope(self):
        for output in (self.stock, self.tactical):
            for row in output["trace"]:
                snapshot = row["world"]
                self.assertEqual([p["id"] for p in snapshot["players"]], list(range(1, 8)))
                self.assertEqual(len(snapshot["bases"]), 7)
                self.assertEqual(len(snapshot["units"]), 8)
                self.assertEqual(set(row["energy"]), {str(i) for i in range(1, 8)})
                self.assertEqual(row["viewport_size"], [1024, 768])
                self.assertEqual(row["editor"], {"active": False, "used": True})
                self.assertEqual((self.actor(row)["x"], self.actor(row)["y"], self.actor(row)["damage"]), (19, 67, 0))
                self.assertEqual({(tile["x"], tile["y"]) for tile in row["tiles"]}, {(19, 67), (21, 67)})
            projected = []
            for kind, path, _, _, space, location in walk_geometry(output, ("rectangle", "point")):
                self.assertNotEqual(space, UNSPECIFIED, path)
                if space != VIEWPORT_SPACE:
                    continue
                self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768], path)
                if kind == "point" and path[-1] in ("aircraft_viewport_point", "scout_viewport_point"):
                    self.assertTrue(0 <= location[0] < 1024 and 0 <= location[1] < 768)
                    projected.append(path)
            self.assertEqual(len(projected), 2 * len(output["trace"]))


if __name__ == "__main__":
    unittest.main()
