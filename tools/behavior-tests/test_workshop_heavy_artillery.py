"""Check the repeat-verified original Heavy Artillery case without game assets."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-heavy-artillery.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-heavy-artillery.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"


class WorkshopHeavyArtilleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.document = read_json(RECORD)
        cls.record, = validate_observations(cls.document, cls.suite).values()
        cls.spec = cls.suite["cases"][0]["input"]
        cls.trace = {point["id"]: point for point in cls.record["trace"]}

    def elements(self, name):
        return {row["id"]: row for row in self.trace[name]["locations"]["elements"]}

    def test_repeat_and_declared_sources(self):
        ref = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual((ref["contract"], ref["executable_sha256"]), ("ui.workshop_heavy_artillery.v1", ORIGINAL))
        self.assertEqual(self.spec["fixture"]["added_starting_technologies"], ["Physic", "Poly"])
        self.assertEqual(self.spec["fixture"]["added_starting_energy_bonus"], 100)
        self.assertEqual(ref["map_sha256"], "b561f828c7bb1108cb02732d2e9ffcfcc9e920f93e48356dcca7ec85e37c7628")
        self.assertEqual(ref["gaian_composed_fixture"]["original_sha256"], ref["gaian_fixture_sha256"])
        self.assertEqual(ref["gaian_composed_fixture"]["overridden_sha256"],
                         "3c6a21e41b888c87894782d6335343ee4f8bcbb0caef50f89297503522688895")
        for point in self.trace.values():
            world = point["world"]
            self.assertEqual([row["id"] for row in world["players"]], list(range(1, 8)))
            self.assertEqual(sorted(row["owner"] for row in world["bases"]), list(range(1, 8)))
            self.assertEqual(sorted(point["energy"]), list("1234567"))
            self.assertEqual({unit["owner"] for unit in world["units"]}, set(range(1, 8)))
            self.assertEqual(world["players"][0]["owned_tech_ids"], [3, 6, 22])
        self.assertNotIn(65, {design["slot"] for design in self.record["other_designs"]})

    def test_picker_name_and_apply_reuse_existing_native_design(self):
        start = self.trace["open-artillery-workshop"]
        self.assertEqual(start["draft"]["slot"], 65)
        self.assertEqual((start["design"]["slot"], start["design"]["name"]), (64, "Laser Battery"))
        before = self.elements("open-initial-abilities")
        after = self.elements("focus-heavy-artillery")
        self.assertEqual([row["id"] for row in before.values() if row.get("selected")], ["ability-option-0"])
        self.assertEqual([row["id"] for row in after.values() if row.get("selected")], ["ability-option-1"])
        self.assertEqual(after["ability-option-1"]["bounds"], [211, 384, 811, 400])
        self.assertEqual(after["ability-option-1"]["label"], "HEAVY ARTILLERY: BOMBARDS")
        self.assertEqual(self.trace["focus-heavy-artillery"]["readouts"]["add_on_cost"], 0)
        chosen = self.trace["choose-heavy-artillery"]
        self.assertEqual(chosen["draft"], {**start["draft"], "ability_flags": 32768})
        typed = self.trace["typed-artillery-name"]
        self.assertEqual(typed["draft"], chosen["draft"])
        self.assertEqual(typed["readouts"]["value"], "FIELD GUN")
        self.assertEqual(self.elements("open-artillery-name")["name-selection"]["bounds"], [233, 370, 324, 390])
        self.assertEqual(self.elements("type-first-artillery-letter")["name-caret"]["bounds"], [242, 370, 243, 390])
        self.assertEqual(self.elements("typed-artillery-name")["name-caret"]["bounds"], [298, 370, 299, 390])
        renamed = self.trace["confirm-artillery-name"]
        self.assertEqual(renamed["design"], start["design"])
        self.assertEqual(renamed["draft"], {**chosen["draft"], "custom_name": "Field Gun"})
        applied = self.trace["apply-artillery-design"]
        self.assertEqual(applied["design"], {**start["design"], "name": "Field Gun"})
        self.assertEqual(applied["draft"], {**renamed["draft"], "slot": 64})
        self.assertEqual(applied["readouts"], {"status": "EXAMINING PREVIOUS DESIGN",
                                             "preview_name": "FIELD GUN", "cost_minerals": 16})
        self.assertEqual(applied["world"], start["world"])

    def test_genuine_city_offer_hurry_and_unit_birth(self):
        chooser = self.trace["open-artillery-production"]
        focus = self.trace["focus-field-gun-production"]
        self.assertEqual([chooser["picker"]["selected_index"], focus["picker"]["selected_index"]], [3, 0])
        self.assertEqual(focus["picker"]["items"][0],
                         {"native_id": 64, "label": "Field Gun", "details": ["7 turns", "(2)-1-1"]})
        self.assertEqual(self.elements("focus-field-gun-production")["option-0"]["bounds"], [176, 69, 308, 174])
        self.assertEqual(self.trace["focus-full-field-gun-payment"]["readouts"],
                         {"full_cost_energy": 32, "available_energy": 111, "selected": 1})
        confirmed = self.trace["confirm-field-gun-production"]
        paid = self.trace["pay-field-gun-hurry"]
        born = self.trace["produce-field-gun"]
        for point, minerals, energy, garrison in (
            (confirmed, 9, 111, [0]), (paid, 16, 79, [0]), (born, 1, 80, [0, 7])
        ):
            self.assertEqual((point["human_base"]["project_id"], point["queue_size"]), (64, 0))
            self.assertEqual((point["human_base"]["raw_minerals"], point["energy"]["1"], point["garrison"]),
                             (minerals, energy, garrison))
        self.assertEqual(paid["energy"], {**confirmed["energy"], "1": 79})
        self.assertEqual(born["world"]["turn"], 2)
        self.assertEqual(born["map_selection"], {"mode": 1, "unit_runtime_id": 7})
        unit, = (row for row in born["world"]["units"] if row["runtime_id"] == 7)
        self.assertEqual(unit, {"runtime_id": 7, "owner": 1, "x": 19, "y": 67, "prototype_id": 64,
                                "prototype_name": "Field Gun", "damage": 0, "order_code": 0, "movement_spent": 0,
                                "work": 0, "home_base_id": 0})

    def test_fire_command_and_failed_attempt_consume_move_only(self):
        action = self.elements("open-field-gun-action")
        self.assertEqual(action["action-row-1"]["label"], "LONG RANGE FIRE")
        self.assertTrue(action["action-row-1"]["enabled"])
        self.assertEqual(action["action-row-1"]["bounds"], [140, 21, 418, 41])
        self.assertEqual(action["action-row-1-shortcut"]["label"], "F")
        self.assertEqual(self.elements("aim-field-gun")["blocked-pointer"]["bounds"], [187, 19, 213, 45])
        self.assertEqual(self.elements("aim-empty-neighbor")["target-reticle"]["bounds"], [610, 298, 641, 329])
        before = self.trace["aim-empty-neighbor"]
        after = self.trace["attempt-empty-neighbor"]
        wanted = deepcopy(before["world"])
        next(unit for unit in wanted["units"] if unit["runtime_id"] == 7)["movement_spent"] = 3
        self.assertEqual(after["world"], wanted)
        self.assertEqual(after["energy"], before["energy"])
        self.assertEqual(after["tile_anchors"], before["tile_anchors"])
        self.assertEqual(after["map_selection"], {"mode": 0, "unit_runtime_id": -1})
        self.assertEqual(after["readouts"], {"moves_available": 0, "bombardment": "failed"})
        result = self.elements("attempt-empty-neighbor")
        self.assertEqual(result["moves"]["label"], "ALREADY MOVED")
        self.assertEqual(result["bombardment-notice"]["label"], "ARTILLERY BOMBARDMENT FAILED.")
        self.assertNotIn("target-reticle", result)

    def test_geometry_and_actual_input_anchors(self):
        self.assertEqual(list(self.trace), [step["id"] for step in self.spec["steps"]])
        previous = None
        for step, point in zip(self.spec["steps"], self.trace.values(), strict=True):
            self.assertEqual(point["input"], step["input"])
            self.assertEqual((point["locations"]["space"], point["locations"]["size"]),
                             (VIEWPORT_SPACE, [1024, 768]))
            elements = self.elements(step["id"])
            self.assertEqual(len(elements), len(point["locations"]["elements"]))
            for row in elements.values():
                left, top, right, bottom = row["bounds"]
                self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
                self.assertIn(row["parent"], {None, *elements})
            if "target" in step:
                left, top, right, bottom = previous[step["target"]]["bounds"]
                x, y = step["input"]
                self.assertTrue(left <= x < right and top <= y < bottom)
            previous = elements
        indexed = Counter((row[0], row[4]) for row in walk_geometry(self.record, ("rectangle", "point")))
        self.assertEqual(indexed, {("rectangle", VIEWPORT_SPACE): 767, ("point", MAP_TILE): 422})


if __name__ == "__main__":
    unittest.main()
