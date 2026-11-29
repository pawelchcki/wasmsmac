"""Validate original Classic compact password evidence without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-hotseat-protected-dogpile-hive-reload-800"
RECORD = UI / "observations/smac-gog-classic-hotseat-password-viewport.json"
CASES = UI / "cases/classic-hotseat-password-viewport.json"
PREFIX = UI / "observations/smac-gog-classic-hotseat-dogpile-viewport.json"
WIDE = UI / "observations/smac-gog-classic-hotseat-save-resume.json"
ADAPTER = UI / "classic_hotseat_password_viewport_original.py"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
ADAPTER_SHA256 = "e2062652cfabe93be039561aa3384b202127706d1efe94f46f7ac0a5a3ed679f"
FINGERPRINT = "1307900f92ae518e100f19570bf8fd8347b5da39b212a9b95109eae3e0ff7655"


class ClassicHotseatPasswordViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.prefix, = validate_observations(
            read_json(PREFIX), read_json(UI / "cases/classic-hotseat-dogpile-viewport.json")).values()

    def paint(self, phase):
        return self.points[phase]["locations"]

    def elements(self, phase):
        return {element["id"]: element for element in self.paint(phase)["elements"]}

    def test_repeat_and_frozen_actual_original_opening(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["kind"], "original-executable")
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["prefix"], {
            "checkpoints": [point["id"] for point in self.prefix["trace"][:18]],
            "observation_sha256": sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output["scenario_sha256"], self.prefix["scenario_sha256"])
        self.assertEqual(list(self.points), [
            "setup-draft", "verify-empty", "verify-wrong", "setup-reselected", "setup-retyped", "verify-reopened",
            "verify-matching", "hive-vendetta-and-guide", "hive-probe-guide", "hive-map-ready",
            "save-root", "save-folder", "save-named", "restart-title", "restart-transport", "restart-hotseat",
            "restart-session", "load-selected", "protected-empty", "protected-wrong", "protected-reselected",
            "protected-retyped", "authenticated-hive",
        ])

    def test_new_password_mismatch_reselects_the_covered_draft(self):
        for stage, start, top, filled, selected in (
            ("setup-draft", 377, 249, True, False),
            ("verify-empty", 250, 147, False, False),
            ("verify-wrong", 250, 147, True, False),
            ("setup-reselected", 377, 249, True, True),
            ("setup-retyped", 377, 249, True, False),
            ("verify-reopened", 250, 147, False, False),
            ("verify-matching", 250, 147, True, False),
        ):
            fields = self.elements(stage)
            self.assertEqual(fields["password"]["entered"], filled)
            self.assertEqual(fields["password"]["selected"], selected)
            self.assertTrue(fields["password"]["focused"])
            x = start + int(filled) * 40
            self.assertEqual(fields["password-caret"]["bounds"], [x, top, x + 1, top + 17])
            if filled:
                self.assertEqual(fields["mask"]["glyph_count"], 8)
            else:
                self.assertNotIn("mask", fields)
            self.assertTrue(self.paint(stage)["campaign_values_hidden"])
        self.assertEqual(self.elements("verify-empty")["heading"]["label"], "PLEASE VERIFY NEW PASSWORD")
        self.assertEqual(self.elements("setup-reselected")["selection"]["bounds"], [377, 249, 417, 266])
        self.assertEqual(self.paint("setup-draft"), self.paint("setup-retyped"))
        self.assertEqual(self.paint("verify-empty"), self.paint("verify-reopened"))

    def test_fresh_original_load_selects_original_generated_private_save(self):
        self.assertEqual(self.output["save_receipt"], {
            "filename": "TRACE.SAV", "fresh_process": True,
            "original_exit_status": 1, "file_preserved_on_load": True,
        })
        root = self.elements("save-root")
        self.assertTrue(root["save"]["clipped"])
        self.assertEqual(root["save"]["bounds"][1], 0)
        self.assertEqual([row["label"] for row in root.values() if row["role"] == "option"][-1], "SAVES")
        self.assertEqual(self.elements("save-named")["filename-value"]["label"], "TRACE.SAV")
        self.assertTrue(self.elements("load-selected")["selected-file"]["selected"])
        self.assertEqual(self.elements("load-selected")["selected-file"]["label"], "TRACE.SAV")

    def test_wrong_protected_password_reselects_without_unmasking(self):
        wide, = validate_observations(
            read_json(WIDE), read_json(UI / "cases/classic-hotseat-save-resume.json")).values()
        self.assertEqual(self.output["wide"], {
            "checkpoint": "wrong-password-reselected",
            "observation_sha256": sha256(WIDE.read_bytes()).hexdigest(),
        })
        comparison = next(point["paint"]["password"] for point in wide["trace"]
                          if point["id"] == self.output["wide"]["checkpoint"])
        self.assertTrue(comparison["selected"])
        for stage, filled, selected in (("protected-empty", False, False), ("protected-wrong", True, False),
                                        ("protected-reselected", True, True), ("protected-retyped", True, False)):
            fields = self.elements(stage)
            self.assertEqual(fields["prompt"]["label"], "ENTER PASSWORD:")
            self.assertEqual(fields["year"]["label"], "MISSION YEAR 0")
            self.assertEqual(fields["password"]["entered"], filled)
            self.assertEqual(fields["password"]["selected"], selected)
            self.assertTrue(fields["password"]["focused"])
            self.assertTrue(self.paint(stage)["campaign_values_hidden"])
            self.assertNotIn("energy", fields)
            if filled:
                self.assertEqual(fields["mask"]["bounds"], [286, 252, 325, 257])
                self.assertEqual(fields["mask"]["glyph_count"], comparison["masked_glyphs"]["count"])
        rejected = self.elements("protected-reselected")
        self.assertEqual(rejected["selection"]["bounds"], [286, 249, 326, 266])
        self.assertEqual(rejected["password-caret"]["bounds"], [326, 249, 327, 266])
        self.assertEqual(rejected["ok"]["bounds"], [401, 278, 619, 298])
        self.assertEqual(self.paint("protected-wrong"), self.paint("protected-retyped"))

    def test_valid_activation_restores_full_hive_actor_census_without_turn_advance(self):
        expected, = (point["world"] for point in self.prefix["trace"] if point["id"] == "hive-map-ready")
        observed = self.points["hive-map-ready"]["world"]
        self.assertEqual(observed, expected)
        self.assertEqual((len(observed["players"]), len(observed["bases"]), len(observed["units"]),
                          len(observed["map"]["tiles"])), (7, 21, 64, 2048))
        phases_with_world = [stage for stage, point in self.points.items() if "world_reference" in point or "world" in point]
        self.assertEqual(len(phases_with_world), 18)
        for stage in phases_with_world:
            if stage != "hive-map-ready":
                self.assertEqual(self.points[stage]["world_reference"], "hive-map-ready")
        self.assertEqual(self.paint("hive-map-ready"), self.paint("authenticated-hive"))
        ready = self.elements("authenticated-hive")
        self.assertEqual(ready["mission-year"]["label"], "MISSION YEAR 2251")
        self.assertEqual(ready["energy"]["label"], "ENERGY: 449")
        self.assertEqual(self.paint("authenticated-hive")["selected_actor"]["tile_xy"], [20, 42])

    def test_location_index_includes_mask_and_native_locations(self):
        rows = list(walk_geometry(self.output, ("rectangle", "point")))
        rectangles = [row for row in rows if row[0] == "rectangle"]
        self.assertEqual(len(rectangles), 611)
        for _, _, _, _, space, (left, top, right, bottom) in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in rows), 2135)
        self.assertTrue(any(kind == "rectangle" and label == "Selected mask" and checkpoint == "protected-reselected"
                            and bounds == [286, 249, 326, 266]
                            for kind, _, label, checkpoint, _, bounds in rows))


if __name__ == "__main__":
    unittest.main()
