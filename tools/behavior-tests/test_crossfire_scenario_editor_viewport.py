"""Verify original compact Scenario Editor consent, city navigation and locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-scenario-editor-viewport.json"
OBSERVATIONS = UI / "observations"


class CrossfireScenarioEditorViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATIONS / "smacx-gog-2.0-crossfire-scenario-editor-viewport.json")
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        menu_record = read_json(OBSERVATIONS / "smacx-gog-2.0-crossfire-ingame-menu-viewport.json")
        cls.frozen_map_sha256 = menu_record["reference"]["map_sha256"]
        frozen, = menu_record["observations"]
        cls.frozen = frozen["output"]

    def elements(self, phase):
        records = self.trace[phase]["paint"]["elements"]
        result = {element["id"]: element for element in records}
        self.assertEqual(len(result), len(records))
        return result

    def test_two_pinned_originals_keep_the_whole_starting_world_and_city_tables(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_scenario_editor_viewport.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(reference["map_sha256"], self.frozen_map_sha256)
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["space"], VIEWPORT_SPACE)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        steps = self.case["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        self.assertEqual(len(self.trace), 28)
        self.assertEqual(self.output["world"], self.frozen["world"])
        self.assertEqual(self.output["energy_reserves"], dict(zip("1234567", (11, 10, 10, 110, 10, 10, 10))))
        tables = self.output["native_tables"]
        self.assertEqual(tables["project_slots"], {"slot_count": 64, "installed": []})
        self.assertEqual([base["owner"] for base in tables["cities"]], list(range(1, 8)))
        self.assertEqual([base["facility_bits"] for base in tables["cities"]],
                         [[1], [1, 4], [1, 8], [1], [1], [1], [1]])
        self.assertEqual(tables["cities"][0]["name"], "Gaia's Landing")
        self.assertEqual(tables["queues"]["1"], {"base_id": 0, "current_project": 1, "size": 0, "waiting": []})
        self.assertEqual(set(tables["queues"]), set("1234567"))
        self.assertTrue(all(not queue["waiting"] for queue in tables["queues"].values()))
        camera = self.frozen["trace"][0]["camera"]
        for step in steps:
            point = self.trace[step["id"]]
            self.assertEqual(point["camera"], camera)
            self.assertEqual(point["native"]["flags"], step["flags"])
            self.assertEqual(point["native"]["selection"], {
                "active_mode": 1, "active_unit_runtime_id": 0, "modal_state": step["modal"], "owner_energy": 11,
            })
            if point["native"]["city_visible"]:
                self.assertEqual(point["native"]["city_id"], 0)
            else:
                self.assertIsNone(point["native"]["city_id"])

    def test_warning_focus_decline_and_consent_run_through_actual_controls(self):
        cascade = next(point["menu"]["cascade"] for point in self.frozen["trace"] if point["id"] == "scenario")
        for phase in ("scenario", "scenario-again"):
            self.assertEqual(self.trace[phase]["paint"]["menu"]["cascade"], cascade)
        for phase, focused in (("warning-default", "no"), ("warning-again", "no"), ("consent-focused", "yes")):
            records = self.elements(phase)
            self.assertEqual([name for name in ("no", "yes") if records[name]["selected"]], [focused])
            self.assertEqual(records["warning-title"]["label"], "SCENARIO EDITOR")
            self.assertIn("CHEATING", records["warning-line-one"]["label"])
            self.assertIn("YOUR GAME SCORE", records["warning-line-two"]["label"])
            self.assertEqual(records["ok"]["bounds"][1::2], [214, 234])
            self.assertEqual(self.trace[phase]["native"]["flags"], 0)
        self.assertEqual(self.trace["decline"]["action"], {"key": "Return"})
        self.assertEqual(self.trace["decline"]["native"]["flags"], 0)
        self.assertIsNone(self.trace["decline"]["paint"]["menu"]["cascade"])
        self.assertEqual(self.trace["editor-enabled"]["native"]["flags"], 0xE0)
        self.assertEqual(self.trace["editor-enabled"]["action"], {"control": "ok", "click_xy": [398, 224]})

    def test_editor_reveals_named_base_and_controls_then_releases_original_map(self):
        initial = self.elements("map")
        enabled = self.elements("editor-map")
        after = self.elements("map-restored")
        self.assertEqual(initial, after)
        self.assertEqual(enabled["gaia-map-label"], initial["gaia-map-label"])
        self.assertEqual(enabled["gaia-map-label"]["bounds"], [392, 235, 473, 246])
        revealed = enabled["un-map-label"]
        self.assertEqual(revealed["label"], "U.N. HEADQUARTERS")
        self.assertEqual(revealed["bounds"], [142, 67, 243, 78])
        base = next(base for base in self.output["world"]["bases"] if base["runtime_id"] == revealed["base_id"])
        self.assertEqual((revealed["owner"], revealed["tile_xy"]), (base["owner"], [base["x"], base["y"]]))
        self.assertEqual((revealed["base_id"], revealed["tile_xy"]), (6, [14, 60]))
        self.assertNotIn("un-map-label", initial)
        self.assertNotIn("un-map-label", self.elements("deactivated"))
        self.assertEqual(len([item for item in enabled.values() if item["role"] == "tool"]), 25)
        self.assertEqual([key for key in ("editor-map", "editor-terrain", "editor-information")
                          if enabled[key]["selected"]], ["editor-terrain"])
        self.assertEqual(self.elements("editor-enabled")["editor-notice"]["label"], "SCENARIO EDITOR ACTIVATED.")
        self.assertEqual(self.elements("deactivated")["editor-notice"]["label"], "SCENARIO EDITOR DEACTIVATED.")
        for phase, expected in (("editor-map", (True, True)), ("deactivated", (False, True)),
                                ("city-disabled", (False, True)), ("map-restored", (False, True))):
            native = self.trace[phase]["native"]
            self.assertEqual((native["active"], native["used"]), expected)
        self.assertEqual(self.trace["deactivated"]["native"]["flags"], 0x20)

    def test_city_edit_menu_mineral_draft_cancel_and_native_reread(self):
        tutorial = self.elements("city-tutorial")
        self.assertIn("tutorial-close", tutorial)
        self.assertIn("tutorial-tour", tutorial)
        self.assertEqual(self.elements("editor-city")["edit-base"]["bounds"], [606, 231, 730, 251])
        self.assertNotIn("edit-base", self.elements("city-disabled"))
        city = self.trace["editor-city"]["paint"]["city"]
        self.assertEqual(self.trace["city-disabled"]["paint"]["city"], city)
        self.assertEqual(city, {"base_name": "GAIA'S LANDING", "production": "FORMERS", "turns": 7, "credits": 11})
        own, = [base for base in self.output["world"]["bases"] if base["owner"] == 1]
        self.assertEqual((own["raw_minerals"], own["project_id"]), (9, 1))
        menu = self.elements("edit-base-menu")
        self.assertEqual(menu, self.elements("edit-base-reopen"))
        self.assertEqual(menu, self.elements("edit-base-project"))
        self.assertEqual(len(menu), 19)
        self.assertEqual(sum(item["role"] == "separator" for item in menu.values()), 5)
        self.assertEqual(menu["edit-minerals"]["index"], 13)
        self.assertEqual(menu["edit-secret-projects"]["index"], 11)
        for phase, value, focused in (("minerals", "9", True), ("minerals-draft", "12", False),
                                      ("minerals-reread", "9", True)):
            field = self.elements(phase)["mineral-value"]
            self.assertEqual((field["label"], field["focused"]), (value, focused))
            self.assertEqual(field["selection_bounds"] is not None, focused)
        for phase in ("minerals-cancelled", "minerals-reread-cancelled"):
            self.assertEqual(self.trace[phase]["action"]["control"], "cancel")
            self.assertEqual(self.trace[phase]["paint"]["city"], city)

    def test_project_picker_has_original_selection_changes_and_cancelled_preview(self):
        for phase, index, name in (
            ("project-picker", 0, "THE HUMAN GENOME PROJECT"), ("project-one-down", 1, "THE COMMAND NEXUS"),
            ("project-focused", 2, "THE WEATHER PARADIGM"),
        ):
            controls = self.elements(phase)
            rows = [item for item in controls.values() if item["role"] == "choice"]
            self.assertEqual([row["index"] for row in rows], list(range(12)))
            focused, = [row for row in rows if row["selected"]]
            self.assertEqual((focused["index"], focused["label"]), (index, name))
            self.assertEqual([row["index"] for row in rows if row["status"] == "AVAILABLE"], [2])
            self.assertEqual({item["label"] for item in controls.values() if item["role"] == "scrollbar"},
                             {"Scroll Up", "Scroll Thumb", "Scroll Down"})
            self.assertLess(controls["projects-scroll-up"]["bounds"][3], controls["projects-scroll-thumb"]["bounds"][1])
            self.assertLess(controls["projects-scroll-thumb"]["bounds"][3], controls["projects-scroll-down"]["bounds"][1])
            self.assertEqual((controls["ok"]["label"], controls["cancel"]["label"]), ("OK", "CANCEL"))
        self.assertEqual(self.trace["project-cancelled"]["action"]["control"], "cancel")
        self.assertEqual(self.trace["project-cancelled"]["native"]["city_id"], 0)
        self.assertEqual(self.trace["project-cancelled"]["paint"]["city"], self.trace["editor-city"]["paint"]["city"])

    def test_visible_rectangles_stay_within_the_physical_viewport_and_index_native_tiles(self):
        rectangles = list(walk_geometry(self.output, ("rectangle",)))
        self.assertEqual(len(rectangles), 857)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertIn(checkpoint, self.trace)
            self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        points = walk_geometry(self.output, ("point",))
        self.assertIn(("U.N. HEADQUARTERS", "editor-map", MAP_TILE),
                      {(name, checkpoint, space) for _, _, name, checkpoint, space, _ in points})
