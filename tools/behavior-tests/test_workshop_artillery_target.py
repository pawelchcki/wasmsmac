"""Guard the repeat-verified original Field Gun occupied-target route."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = UI / "cases/design-workshop-artillery-target.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-artillery-target.json"
PRIOR = UI / "observations/smacx-gog-2.0-design-workshop-heavy-artillery.json"
EXECUTABLE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
TRUCE = (0xC801000C, 0xC801000C)
VENDETTA = (0xC8008158, 0xC8008138)
SCOUT = {"runtime_id": 8, "owner": 2, "x": 21, "y": 67, "prototype_id": 2,
         "prototype_name": "Scout Patrol", "damage": 0, "order_code": 0,
         "movement_spent": 0, "work": 0, "home_base_id": -1}


def pair(point):
    rows = point["diplomacy"]["relationships"]
    return rows["player:1"]["status"][2], rows["player:2"]["status"][1]


class WorkshopArtilleryTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASE)
        cls.document = read_json(RECORD)
        cls.record, = validate_observations(cls.document, cls.suite).values()
        cls.spec = cls.suite["cases"][0]["input"]
        cls.trace = {row["id"]: row for row in cls.record["trace"]}
        cls.prior = read_json(PRIOR)["observations"][0]["output"]["trace"]

    def elements(self, identity):
        return {row["id"]: row for row in self.trace[identity]["locations"]["elements"]}

    def test_pinned_full_source_prefix_and_all_players(self):
        reference = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual(reference["executable_sha256"], EXECUTABLE)
        self.assertEqual(reference["artillery_birth_prefix_sha256"], sha256(PRIOR.read_bytes()).hexdigest())
        self.assertEqual(self.record["verified_birth_prefix"], [row["id"] for row in self.prior[:21]])
        self.assertEqual(self.record["verified_birth_prefix"][-1], "produce-field-gun")
        first = self.trace["editor-warning"]
        self.assertEqual(first["world"], self.prior[20]["world"])
        self.assertEqual(first["energy"], self.prior[20]["energy"])
        for point in self.trace.values():
            self.assertEqual([p["id"] for p in point["world"]["players"]], list(range(1, 8)))
            self.assertEqual(point["world"]["bases"], first["world"]["bases"])
            self.assertEqual(point["cities"], first["cities"])
            self.assertEqual(point["prototypes"], first["prototypes"])
            self.assertEqual(point["energy"], first["energy"])

    def test_actual_editor_target_and_contact(self):
        warning = self.trace["editor-warning"]
        self.assertEqual(warning["editor"], {"used": False, "active": False})
        self.assertTrue(self.elements("editor-warning")["option-0"]["selected"])
        self.assertTrue(self.elements("focus-editor-consent")["option-1"]["selected"])
        self.assertEqual(self.trace["editor-on"]["editor"], {"used": True, "active": True})
        local = self.trace["localize-target"]
        self.assertEqual(local["camera"]["target_tile_xy"], [21, 67])
        self.assertEqual(self.elements("localize-target")["view-coordinates"]["label"], "(21,67)")
        self.assertTrue(self.elements("focus-hive-owner")["option-2"]["selected"])
        self.assertEqual(self.elements("focus-hive-owner")["option-2"]["label"], "HIVE")
        self.assertTrue(self.elements("focus-scout")["create-option-2"]["selected"])
        placed = self.trace["place-hive-scout-and-incoming-call"]
        self.assertEqual(placed["world"]["units"], warning["world"]["units"] + [SCOUT])
        self.assertEqual(placed["tile_anchors"][1], {**local["tile_anchors"][1], "occupant_slot": 2,
                                                    "vehicle_present": True})
        self.assertEqual((placed["diplomacy"]["peer_slot"], placed["diplomacy"]["session"]), (2, 1))
        self.assertIn("ON CHANNEL 10", self.elements("place-hive-scout-and-incoming-call")["message"]["label"])
        self.assertTrue(self.elements("focus-close-channel")["row-1"]["selected"])
        self.assertEqual(pair(self.trace["close-hive-channel"]), TRUCE)
        self.assertEqual(self.trace["editor-off"]["editor"], {"used": True, "active": False})

    def test_cancel_preserves_move_and_confirmation_executes_original_fire(self):
        first = self.trace["first-vendetta-dialog"]
        cancelled = self.trace["cancel-vendetta"]
        second = self.trace["focus-pronounce-vendetta"]
        fire = self.trace["confirm-and-observe-combat-hud"]
        settled = self.trace["settled-bombardment"]
        self.assertTrue(self.elements("first-vendetta-dialog")["option-0"]["selected"])
        self.assertTrue(self.elements("reopen-vendetta-dialog")["option-0"]["selected"])
        self.assertTrue(self.elements("focus-pronounce-vendetta")["option-1"]["selected"])
        for point in (first, cancelled, second):
            self.assertEqual(pair(point), TRUCE)
            self.assertEqual(point["world"], first["world"])
            self.assertEqual(point["selection"], {"mode": 1, "unit_runtime_id": 7})
        expected = deepcopy(second["world"])
        next(actor for actor in expected["units"] if actor["runtime_id"] == 7)["movement_spent"] = 3
        for point in (fire, settled):
            self.assertEqual(pair(point), VENDETTA)
            self.assertEqual(point["world"], expected)
            self.assertEqual(point["world"]["units"][-1], SCOUT)
            self.assertEqual(point["selection"], {"mode": 0, "unit_runtime_id": -1})
            self.assertEqual(point["tile_anchors"], first["tile_anchors"])
        self.assertEqual(fire["paint_phase"], "sampled-during-confirmation")
        cards = self.elements("confirm-and-observe-combat-hud")
        self.assertEqual((cards["source-name"]["label"], cards["defender-name"]["label"]),
                         ("FIELD GUN", "HIVE SCOUT PATROL"))
        self.assertEqual((cards["source-strength"]["label"], cards["defender-strength"]["label"]), ("1.50", "1.50"))
        self.assertEqual(cards["defender-terrain"]["label"], "OPEN GROUND +50%")
        self.assertNotIn("defender", self.elements("settled-bombardment"))

    def test_actual_projected_targets_and_painted_options(self):
        self.assertEqual(list(self.trace), [step["id"] for step in self.spec["steps"]])
        previous = None
        for step, point in zip(self.spec["steps"], self.trace.values(), strict=True):
            elements = self.elements(step["id"])
            self.assertEqual((point["locations"]["space"], point["locations"]["size"]),
                             (VIEWPORT_SPACE, [1024, 768]))
            self.assertEqual(len(elements), len(point["locations"]["elements"]))
            for row in elements.values():
                left, top, right, bottom = row["bounds"]
                self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
                self.assertIn(row["parent"], {None, *elements})
            if step["input"] == "move-target":
                self.assertEqual(point["input"], ["move", *point["target_viewport_point"]])
                self.assertEqual(elements["reticle"]["tile_xy"], [21, 67])
            elif step["input"] == "click-target":
                self.assertEqual(point["input"], point["target_viewport_point"])
            else:
                self.assertEqual(point["input"], step["input"])
            if "target" in step:
                x, y = point["input"]
                left, top, right, bottom = previous[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
            previous = elements
        for stage in ("open-first-fire-action", "open-retry-fire-action"):
            self.assertEqual(self.elements(stage)["action-row-1"]["bounds"], [140, 21, 418, 41])
            self.assertTrue(self.elements(stage)["action-row-1"]["enabled"])
        indexed = list(walk_geometry(self.record, ("rectangle", "point")))
        counts = Counter((row[0], row[4]) for row in indexed)
        self.assertEqual(counts[("rectangle", VIEWPORT_SPACE)], 661)
        self.assertEqual(counts[("point", MAP_TILE)], 644)
        self.assertTrue(any(row[4] == MAP_TILE and row[5] == [21, 67] for row in indexed))
        self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[2] == "Artillery aim on Hive Scout" for row in indexed))

    def test_projected_point_dimensions_are_available_to_the_location_index(self):
        points = [row for row in walk_geometry(self.record, ("point",))
                  if row[1][-1] == "target_viewport_point"]
        self.assertEqual(len(points), len(self.trace))
        for _, path, _, checkpoint, space, position in points:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertEqual(position, self.trace[checkpoint]["target_viewport_point"])
            self.assertEqual(element_metadata(self.record, path, space).get("viewport_size"), [1024, 768])


if __name__ == "__main__":
    unittest.main()
