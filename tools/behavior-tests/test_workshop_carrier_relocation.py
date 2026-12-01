"""Check the original Carrier Deck transport and otherwise identical stock route."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import locations


DIRECTORY = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-carrier-relocation"
EXECUTABLE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
ADAPTER = "3f674f2aa4fccf625caaa1e6a8426d5242a6826fe6ef40bce2901a0a65088284"


class WorkshopCarrierRelocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(DIRECTORY / f"cases/{SLUG}.json")
        cls.archive = read_json(DIRECTORY / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, suite)
        cls.inputs = [case["input"] for case in suite["cases"]]
        cls.stock, cls.carrier = [outputs[case["id"]] for case in suite["cases"]]

    @staticmethod
    def phases(output):
        return {row["phase"]: row for row in output["trace"]}

    @staticmethod
    def elements(row):
        return {item["id"]: item for item in row["locations"]["elements"]}

    def test_exact_paired_fixture_and_authored_design(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXECUTABLE)
        self.assertEqual(self.inputs[1], dict(self.inputs[0], ship_prototype=127))
        for key in ("opening", "coast", "workshop", "designs"):
            self.assertEqual(self.stock[key], self.carrier[key])
        self.assertEqual(self.carrier["designs"][-1], {
            "slot": 127, "name": "Carrier Transport", "chassis_id": 3, "weapon_id": 19,
            "armor_id": 0, "reactor_id": 1, "ability_flags": 128, "stored_cost": 4,
            "obsolete_for_player": False, "prototyped": True,
        })
        for output, prototype in ((self.stock, 3), (self.carrier, 127)):
            ship = output["placement"]["ship"]["unit"]
            jet = output["placement"]["aircraft"]["unit"]
            self.assertEqual((ship["runtime_id"], ship["prototype_id"]), (7, prototype))
            self.assertEqual((jet["runtime_id"], jet["prototype_id"]), (8, 67))
            for actor in (ship, jet):
                self.assertEqual((actor["owner"], actor["x"], actor["y"], actor["home_base_id"]), (1, 19, 67, 0))

    def test_focusing_ship_clears_hold_and_confirming_attaches_only_on_carrier(self):
        for output, carrier in ((self.stock, False), (self.carrier, True)):
            phases = self.phases(output)
            board, opened, focused, active = (phases[key] for key in (
                "sentry-attempt", "stack-open", "ship-focused", "ship-activated",
            ))
            self.assertEqual(board["world"], opened["world"])
            self.assertEqual(board["world"]["units"][8]["order_code"], int(carrier))
            self.assertEqual(board["boarding_words"], {"7": -1, "8": -1})
            self.assertEqual(board["boarding_words"], focused["boarding_words"])
            before = deepcopy(opened["world"])
            before["units"][7]["order_code"] = 0
            self.assertEqual(before, focused["world"])
            self.assertEqual(focused["world"], active["world"])
            self.assertEqual(active["selection"], [1, 7])
            self.assertEqual(active["boarding_words"], {"7": -1, "8": 7 if carrier else -1})
            self.assertEqual(self.elements(active)["cargo"]["label"], f"CARGO: {int(carrier)}/2")
            chooser, new_focus = self.elements(opened), self.elements(focused)
            self.assertTrue(chooser["activate-0"]["selected"])
            self.assertFalse(chooser["activate-1"]["selected"])
            self.assertFalse(new_focus["activate-0"]["selected"])
            self.assertTrue(new_focus["activate-1"]["selected"])
            self.assertEqual(new_focus["activate-focus"]["bounds"], [211, 384, 261, 422])
            self.assertEqual(new_focus["ok"]["bounds"], [211, 439, 508, 459])
            self.assertEqual(new_focus["cancel"]["bounds"], [514, 439, 811, 459])

    def test_relocation_transport_and_unload_compare_original_controls(self):
        for output, carrier in ((self.stock, False), (self.carrier, True)):
            phases = self.phases(output)
            active, moved, action = (phases[key] for key in (
                "ship-activated", "ship-moved-east", "ship-action-menu",
            ))
            expected = deepcopy(active["world"])
            expected["units"][7].update(x=22, movement_spent=6)
            if carrier:
                expected["units"][8]["x"] = 22
            self.assertEqual(moved["world"], expected)
            self.assertEqual(action["world"], moved["world"])
            self.assertEqual(self.elements(moved)["tile-coordinates"]["label"], "(22,66)")
            self.assertEqual(self.elements(moved)["cargo"]["label"], f"CARGO: {int(carrier)}/2")
            menu = self.elements(action)
            self.assertEqual(menu["command-unload"]["tone"], "light")
            self.assertEqual(menu["command-unload"]["bounds"], [140, 272, 418, 292])
            self.assertEqual(menu["command-unload-shortcut"]["label"], "SHIFT+U")
            self.assertEqual(menu["command-unload-shortcut"]["bounds"], [357, 276, 404, 288])
        stock = self.phases(self.stock)
        self.assertEqual(stock["unload-unavailable"]["world"], stock["ship-moved-east"]["world"])
        self.assertEqual(stock["unload-unavailable"]["selection"], [1, 7])
        notice = self.elements(stock["unload-unavailable"])["unload-notice"]
        self.assertEqual(notice["label"], "NO UNITS TO UNLOAD.")
        self.assertEqual(notice["bounds"], [460, 528, 562, 537])
        carrier = self.phases(self.carrier)
        released, departed = (carrier[key] for key in ("unload-activated-aircraft", "aircraft-departure"))
        expected = deepcopy(carrier["ship-moved-east"]["world"])
        expected["units"][8]["order_code"] = 0
        self.assertEqual(released["world"], expected)
        self.assertEqual(released["selection"], [1, 8])
        self.assertEqual(self.elements(released)["fuel"]["label"], "19/20")
        expected["units"][8].update(x=20, movement_spent=6)
        self.assertEqual(departed["world"], expected)
        self.assertEqual(self.elements(departed)["fuel"]["label"], "18/20")
        self.assertEqual(released["boarding_words"], departed["boarding_words"])
        self.assertEqual(departed["boarding_words"]["8"], 7)

    def test_world_and_physical_projections_are_present_at_every_checkpoint(self):
        for output in (self.stock, self.carrier):
            opening = output["opening"]
            for row in output["trace"]:
                world = row["world"]
                self.assertEqual(row["viewport_size"], [1024, 768])
                self.assertEqual(row["editor"], {"active": False, "used": True})
                self.assertEqual(world["players"], opening["world"]["players"])
                self.assertEqual(world["bases"], opening["world"]["bases"])
                self.assertEqual(world["turn"], 1)
                self.assertEqual(row["energy"], opening["energy"])
                self.assertEqual(row["native_minerals"], opening["native_minerals"])
                self.assertEqual({player["id"] for player in world["players"]}, set(range(1, 8)))
                self.assertEqual(world["units"][1:7], opening["world"]["units"][1:7])
                self.assertEqual({(tile["x"], tile["y"], tile["contour"]) for tile in row["tiles"]
                                  if (tile["x"], tile["y"]) != (19, 67)}, {(20, 66, 50), (22, 66, 50)})
                first, second = (row["world"]["units"][i] for i in (7, 8))
                self.assertEqual(row["ship_viewport_point"] == row["aircraft_viewport_point"],
                                 (first["x"], first["y"]) == (second["x"], second["y"]))

    def test_adapter_fingerprint_and_corpus_viewport_index(self):
        self.assertEqual(self.archive["reference"]["adapter_sha256"], ADAPTER)
        indexed = [row for row in locations(DIRECTORY.parent, kinds=("point",))
                   if row["source"].endswith(f"{SLUG}.json") and
                   row["pointer"].endswith(("/ship_viewport_point", "/aircraft_viewport_point"))]
        self.assertEqual(len(indexed), 2 * sum(len(result["trace"]) for result in (self.stock, self.carrier)))
        self.assertTrue(all(row["viewport_size"] == [1024, 768] for row in indexed))


if __name__ == "__main__":
    unittest.main()
