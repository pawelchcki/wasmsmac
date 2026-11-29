"""Validate compact Classic Scenario Editor Rover evidence without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-conquer-vehicle-damage-editor-at-800-by-600"
CASES = UI / "cases/classic-scenario-vehicle-viewport.json"
RECORD = UI / "observations/smac-gog-classic-scenario-vehicle-viewport.json"
ADAPTER = UI / "classic_scenario_vehicle_viewport_original.py"
WIDE = UI / "observations/smac-gog-classic-scenario-edit-damage.json"
ADAPTER_SHA256 = "f843e22bfa7684cb0a5fbd6d3975c43e86597ff8022e624004c2eb4c8c55fe9d"
FINGERPRINT = "4d4b5040a804ec6ee5d42a471124c386192fa40b60599f20eaeca329730242d3"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicScenarioVehicleViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.phases = {point["id"]: point for point in cls.output["trace"]}

    def layout(self, phase):
        return self.phases[phase]["locations"]

    def elements(self, phase):
        return {entry["id"]: entry for entry in self.layout(phase)["elements"]}

    def test_exact_original_fixture_and_scenario_source(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["kind"], "original-executable")
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["wide_reference_sha256"], sha256(WIDE.read_bytes()).hexdigest())
        self.assertEqual(self.output["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "launch_checkpoints": 7, "save_checkpoints": 5,
            "bytes_preserved": True, "executable_sha256": CLASSIC,
        })
        self.assertEqual(list(self.phases), [
            "map-loaded", "main-menu", "scenario-disabled", "enable-warning", "enable-yes", "editor-activated",
            "scenario-enabled", "baseline-unit", "baseline-data", "damage-cancel-draft", "damage-canceled",
            "scenario-after-cancel", "undamaged-reread-unit", "undamaged-reread-data", "damage-apply-draft",
            "damage-applied-scout-selected", "rover-damage-guide", "rover-damaged", "menu-damaged", "scenario-damaged",
            "damaged-reread-unit", "damaged-reread-data", "damage-restore-draft", "damage-restored",
            "scenario-before-disable", "editor-deactivated",
        ])

    def test_real_activation_consent_and_compact_toolbox_lifecycle(self):
        disabled, enabled = (self.elements(phase) for phase in ("scenario-disabled", "scenario-enabled"))
        self.assertFalse(disabled["row-4"]["enabled"])
        self.assertTrue(enabled["row-4"]["enabled"])
        self.assertEqual(enabled["row-4"]["label"], "EDIT UNIT...")
        self.assertEqual(enabled["edit-unit-key"]["label"], "CTRL+SHIFT+F1")
        for phase, choice in (("enable-warning", "no"), ("enable-yes", "yes")):
            fields = self.elements(phase)
            self.assertEqual([name for name in ("no", "yes") if fields[name]["selected"]], [choice])
            self.assertEqual(fields["ok"]["bounds"], [200, 214, 597, 234])
        on, off = (self.elements(phase) for phase in ("editor-activated", "editor-deactivated"))
        self.assertEqual(on["editor-notice"]["bounds"], [318, 361, 474, 370])
        self.assertEqual(off["editor-notice"]["bounds"], [310, 361, 481, 370])
        self.assertEqual(len([key for key in on if key.startswith("tool-")]), 25)
        self.assertTrue(on["terrain"]["selected"])
        self.assertFalse(self.layout("editor-deactivated")["editor_active"])

    def test_vehicle_data_cancel_and_confirm_follow_measured_fields(self):
        unit = self.elements("baseline-unit")
        self.assertEqual(len([item for item in unit.values() if item["role"] == "checkbox"]), 7)
        self.assertFalse(any(item["checked"] for item in unit.values() if item["role"] == "checkbox"))
        self.assertEqual([item["label"] for item in unit.values() if item["role"] == "button"],
                         ["MORALE", "DATA", "PLAYER", "HOME", "OK", "CANCEL"])
        for phase, values in (
            ("baseline-data", ["0", "3", "0"]), ("damage-cancel-draft", ["05", "3", "0"]),
            ("undamaged-reread-data", ["0", "3", "0"]), ("damage-apply-draft", ["05", "3", "0"]),
            ("damaged-reread-data", ["5", "3", "0"]), ("damage-restore-draft", ["0", "3", "0"]),
        ):
            self.assertEqual([field["rendered_value"] for field in self.layout(phase)["fields"]], values)
        baseline = self.elements("baseline-data")
        draft = self.elements("damage-cancel-draft")
        self.assertEqual(baseline["dialog"]["bounds"], [193, 86, 607, 191])
        self.assertEqual(baseline["field-0"]["bounds"], [394, 129, 400, 140])
        self.assertEqual(draft["field-0"]["bounds"], [394, 129, 407, 140])
        self.assertEqual(draft["ok"]["bounds"], [199, 199, 397, 219])
        self.assertEqual(self.layout("baseline-data"), self.layout("undamaged-reread-data"))

    def test_damage_changes_only_the_target_native_unit_and_is_restored(self):
        initial = self.phases["map-loaded"]["world"]
        self.assertEqual((len(initial["players"]), len(initial["bases"]), len(initial["units"]),
                          len(initial["focus_tiles"])), (7, 6, 9, 3))
        damaged = deepcopy(initial)
        target = next(unit for unit in damaged["units"] if unit["slot"] == 2)
        self.assertEqual((target["prototype_name"], target["owner"], target["x"], target["y"],
                          target["damage"], target["moves_spent"], target["home_slot"]),
                         ("Unity Rover", 5, 28, 22, 0, 3, 3))
        target["damage"] = 5
        order = list(self.phases)
        affected = order[order.index("damage-applied-scout-selected"):order.index("damage-restored")]
        for stage, point in self.phases.items():
            self.assertEqual(point["world"], damaged if stage in affected else initial, stage)

    def test_picker_opens_original_guide_and_hud_damage_readback(self):
        self.assertEqual(self.elements("damage-applied-scout-selected")["unit"]["label"], "SCOUT PATROL")
        self.assertEqual(self.phases["rover-damage-guide"]["input_viewport_point"], [434, 193])
        guide = self.elements("rover-damage-guide")
        self.assertEqual(guide["close"]["bounds"], [24, 557, 424, 577])
        self.assertEqual(guide["tutorial-pointer"]["bounds"], [224, 196, 433, 252])
        self.assertEqual(len([key for key in guide if key.startswith("Damage tutorial-line-")]), 13)
        damaged = self.elements("rover-damaged")
        restored = self.elements("damage-restored")
        self.assertEqual(damaged["unit"]["label"], "UNITY ROVER")
        self.assertEqual(damaged["tile"]["label"], "(28,22)")
        self.assertEqual(damaged["movement"]["label"], "ALREADY MOVED")
        self.assertEqual(damaged["damage"]["bounds"], [66, 529, 86, 536])
        self.assertEqual(damaged["unit-bar"]["bounds"], [20, 415, 22, 425])
        self.assertEqual(damaged["stack-bar"]["bounds"], [151, 546, 153, 556])
        self.assertEqual(restored["unit-bar"]["bounds"], [20, 415, 22, 436])
        self.assertEqual(restored["stack-bar"]["bounds"], [151, 546, 153, 567])
        self.assertEqual(restored["movement"]["label"], "MOVES: 1")
        self.assertEqual(restored["year"]["label"], "MISSION YEAR 2169")
        self.assertEqual(restored["energy"]["label"], "ENERGY: 91")

    def test_location_index_keeps_map_and_viewport_coordinates_separate(self):
        geometry = list(walk_geometry(self.output, ("rectangle", "point")))
        rectangles = [row for row in geometry if row[0] == "rectangle"]
        self.assertEqual(len(rectangles), 1398)
        for _, _, _, _, space, bounds in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            left, top, right, bottom = bounds
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in geometry), 468)
        self.assertEqual(sum(row[0] == "point" and row[4] == VIEWPORT_SPACE for row in geometry), 1)
        self.assertTrue(any(kind == "rectangle" and label == "Tutorial pointer to selected Rover"
                            and stage == "rover-damage-guide" and bounds == [224, 196, 433, 252]
                            for kind, _, label, stage, _, bounds in geometry))


if __name__ == "__main__":
    unittest.main()
