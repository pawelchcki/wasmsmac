"""Check the original mixed ground-and-air Carrier Transport route."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-mixed-carrier"
CASE = "workshop-carrier-repair-mixed-cargo"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
SCOUT, CARRIER, JET = 0, 7, 8


class WorkshopMixedCarrierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        cls.output = validate_observations(cls.archive, spec)[CASE]
        cls.phases = {row["phase"]: row for row in cls.output["trace"]}
        cls.workshop = {row["phase"]: row for row in cls.output["workshop"]}
        cls.input = spec["cases"][0]["input"]

    @staticmethod
    def elements(row):
        return {part["id"]: part for part in row["locations"]["elements"]}

    def test_pinned_design_fixture_and_offers(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        fixture = self.input["fixture"]
        self.assertEqual(fixture["added_starting_technologies"], ["DocFlex", "DocAir", "Metal", "Neural"])
        self.assertEqual(self.output["opening"]["world"]["players"][0]["owned_tech_ids"], [6, 15, 36, 39, 52])
        first = self.elements(self.workshop["first-picker"])
        second = self.elements(self.workshop["second-picker"])
        initial_choices = [item["label"] for item in first.values() if item["role"] == "option"]
        second_choices = [item["label"] for item in second.values() if item["role"] == "option"]
        self.assertEqual(initial_choices, [
            "NO SPECIAL ABILITY", "DEEP PRESSURE HULL: OPERATES UNDERWATER",
            "CARRIER DECK: MOBILE AIRBASE", "REPAIR BAY: REPAIRS GROUND UNITS ON BOARD",
        ])
        self.assertEqual(second_choices, [initial_choices[0], initial_choices[1], initial_choices[3]])
        for phase in ("focus-repair", "reopen-focus-repair"):
            rows = self.elements(self.workshop[phase])
            self.assertTrue(rows["option-2"]["selected"])
            self.assertEqual(rows["option-2"]["bounds"], [211, 393, 811, 409])
        cancel = self.workshop["cancel-repair"]
        self.assertEqual(cancel["draft"], self.workshop["choose-carrier"]["draft"])
        self.assertEqual(cancel["designs"], self.output["initial_designs"])
        applied = self.workshop["apply-carrier-repair"]
        self.assertEqual(applied["designs"][-1], {
            "slot": 127, "name": "Carrier Transport", "chassis_id": 3, "weapon_id": 19, "armor_id": 0,
            "reactor_id": 1, "ability_flags": 2097280, "stored_cost": 5, "obsolete_for_player": False,
            "prototyped": True,
        })
        self.assertEqual(applied["designs"][:-1], self.output["initial_designs"])
        for phase, cost in (("select-stock-foil", 24), ("choose-carrier", 32),
                            ("draft-carrier-repair", 40), ("apply-carrier-repair", 40)):
            self.assertEqual(self.workshop[phase]["render"]["cost_minerals"], cost)
        layout = self.elements(applied)
        self.assertEqual(layout["ability-1-name"]["label"], "CARRIER DECK:")
        self.assertEqual(layout["ability-2-name"]["label"], "REPAIR BAY:")
        self.assertEqual(layout["draft-stats"]["label"], "0-1-3 CARRIER, REPAIR")

    def test_original_boarding_and_combined_travel(self):
        ground, boarded, travels = (self.phases[key] for key in ("scout-board-menu", "scout-boarded",
                                                               "scout-travels-with-ship"))
        self.assertEqual(self.elements(ground)["command-board"]["bounds"], [140, 361, 418, 381])
        self.assertEqual(boarded["boarding_words"], {"0": 7, "7": -1, "8": -1})
        expected = deepcopy(ground["world"])
        expected["units"][SCOUT]["order_code"] = 1
        self.assertEqual(boarded["world"], expected)
        self.assertEqual(self.elements(boarded)["cargo"]["label"], "CARGO: 1/2")
        self.assertEqual([travels["world"]["units"][i]["x"] for i in (SCOUT, CARRIER, JET)], [20, 20, 19])
        air = self.phases["aircraft-board-menu"]
        self.assertEqual(self.elements(air)["command-board"]["bounds"], [140, 381, 418, 401])
        sentry = self.phases["aircraft-sentry"]
        self.assertEqual(sentry["world"]["units"][JET]["order_code"], 1)
        self.assertEqual(sentry["boarding_words"]["8"], -1)
        attached, moved = (self.phases[key] for key in ("mixed-cargo-attached", "mixed-cargo-travels-east"))
        self.assertEqual(attached["boarding_words"], {"0": 7, "7": -1, "8": 7})
        self.assertEqual(self.elements(attached)["cargo"]["label"], "CARGO: 2/2")
        self.assertEqual(self.elements(moved)["cargo"]["label"], "CARGO: 2/2")
        expected = deepcopy(attached["world"])
        for i in (SCOUT, CARRIER, JET):
            expected["units"][i]["x"] = 22
        expected["units"][CARRIER]["movement_spent"] = 6
        self.assertEqual(moved["world"], expected)
        self.assertEqual(moved["boarding_words"], attached["boarding_words"])

    def test_mixed_unload_and_scout_reattachment(self):
        before, unload, departure, after = (self.phases[key] for key in (
            "mixed-unload-menu", "mixed-unload-activates-aircraft", "aircraft-departs-mixed-cargo",
            "scout-returns-to-cargo",
        ))
        orders = self.elements(before)
        self.assertEqual(orders["command-unload"]["tone"], "light")
        self.assertEqual(orders["command-unload"]["bounds"], [140, 272, 418, 292])
        self.assertEqual(orders["command-unload-shortcut"]["label"], "SHIFT+U")
        expected = deepcopy(before["world"])
        for i in (SCOUT, JET):
            expected["units"][i]["order_code"] = 0
        self.assertEqual(unload["world"], expected)
        self.assertEqual(unload["selection"], [1, JET])
        self.assertEqual(self.elements(unload)["fuel"]["label"], "19/20")
        expected["units"][JET].update(x=20, movement_spent=6)
        self.assertEqual(departure["world"], expected)
        self.assertEqual(self.elements(departure)["fuel"]["label"], "18/20")
        expected["units"][SCOUT]["order_code"] = 1
        self.assertEqual(after["world"], expected)
        self.assertEqual(after["selection"], [1, CARRIER])
        self.assertEqual(self.elements(after)["cargo"]["label"], "CARGO: 1/2")
        for row in (unload, departure, after):
            self.assertEqual(row["boarding_words"], before["boarding_words"])

    def test_real_stack_focus_and_physical_geometry(self):
        for name, count, focus, box, dialog in (
            ("three-unit-activation", 3, 0, [211, 324, 261, 362], [199, 281, 825, 489]),
            ("focus-carrier-in-three-unit-stack", 3, 2, [211, 404, 261, 442], [199, 281, 825, 489]),
            ("remaining-two-unit-activation", 2, 0, [211, 344, 261, 382], [199, 301, 825, 469]),
            ("focus-carrier-in-two-unit-stack", 2, 1, [211, 384, 261, 422], [199, 301, 825, 469]),
        ):
            layout = self.elements(self.phases[name])
            options = [item for item in layout.values()
                       if item["role"] == "option" and item["parent"] == "activate-list"]
            self.assertEqual(len(options), count)
            self.assertEqual([item["id"] for item in options if item["selected"]], [f"activate-{focus}"])
            self.assertEqual(layout["activate-focus"]["bounds"], box)
            self.assertEqual(layout["activate-dialog"]["bounds"], dialog)
        points = []
        for kind, path, _, _, space, point in walk_geometry(self.output, ("point",)):
            if kind == "point" and path[-1] in ("scout_viewport_point", "ship_viewport_point", "aircraft_viewport_point"):
                self.assertEqual(space, VIEWPORT_SPACE)
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [1024, 768])
                self.assertTrue(0 <= point[0] < 1024 and 0 <= point[1] < 768)
                points.append(path)
        self.assertEqual(len(points), 57)

    def test_no_other_native_actors_or_factions_change(self):
        baseline = self.output["opening"]
        self.assertEqual(len(self.phases), 19)
        for row in self.phases.values():
            self.assertEqual(row["editor"], {"active": False, "used": True})
            self.assertEqual(row["world"]["turn"], 1)
            self.assertEqual({player["id"] for player in row["world"]["players"]}, set(range(1, 8)))
            self.assertEqual(row["world"]["players"], baseline["world"]["players"])
            self.assertEqual(row["world"]["bases"], baseline["world"]["bases"])
            self.assertEqual(row["world"]["units"][1:7], baseline["world"]["units"][1:7])
            self.assertEqual(row["energy"], baseline["energy"])
            self.assertEqual(row["native_minerals"], baseline["native_minerals"])
        at_home = self.phases["at-home"]["world"]["units"]
        for role, index, prototype in (("ship", CARRIER, 127), ("aircraft", JET, 67)):
            actor = self.output["placement"][role]["unit"]
            self.assertEqual(actor, at_home[index])
            self.assertEqual((actor["runtime_id"], actor["prototype_id"], actor["owner"], actor["home_base_id"],
                              actor["x"], actor["y"], actor["movement_spent"]), (index, prototype, 1, 0, 19, 67, 0))


if __name__ == "__main__":
    unittest.main()
