"""Check original compact Secret Project assignment, focus and city readback."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-scenario-project-apply.json"
OBS = UI / "observations"
ASSIGNMENT = {"project_index": 2, "base_native_slot": 0}


class CrossfireScenarioProjectApplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.steps = case["input"]["steps"]
        cls.record = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-project-apply.json")
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.trace = {item["id"]: item for item in cls.output["trace"]}
        cls.frozen = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-editor-viewport.json")

    def elements(self, phase, group="elements"):
        items = self.trace[phase]["paint"][group]
        result = {item["id"]: item for item in items}
        self.assertEqual(len(result), len(items))
        return result

    def test_repeat_original_desktop_and_all_23_frozen_prefix_checkpoints(self):
        provenance = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(provenance["contract"], "ui.crossfire_scenario_project_apply.v1")
        self.assertEqual(provenance["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(provenance["engine_version"], "wine-11.20")
        self.assertEqual(provenance["map_sha256"], self.frozen["reference"]["map_sha256"])
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["space"], VIEWPORT_SPACE)
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(list(self.trace), [step["id"] for step in self.steps])
        self.assertEqual(len(self.trace), 37)
        cutoff = self.output["matched_prefix_checkpoints"]
        self.assertEqual(cutoff, 23)
        previous, = self.frozen["observations"]
        prior = previous["output"]
        for actual, expected in zip(self.output["trace"][:cutoff], prior["trace"][:cutoff], strict=True):
            projected = deepcopy(actual)
            projected.pop("assignment")
            projected["paint"].pop("facilities", None)
            self.assertEqual(projected, expected)
        self.assertEqual(self.output["world"], prior["world"])
        self.assertEqual(self.output["energy_reserves"], prior["energy_reserves"])
        self.assertEqual(self.output["native_tables_before"], prior["native_tables"])

    def test_all_nine_original_location_rows_and_focus_are_spatially_measured(self):
        names = ["RESET TO UNBUILT", "SET TO DESTROYED", "GAIA'S LANDING", "THE HIVE", "UNIVERSITY BASE",
                 "MORGAN INDUSTRIES", "SPARTA COMMAND", "NEW JERUSALEM", "U.N. HEADQUARTERS"]
        table = self.output["native_tables_before"]["cities"]
        bases = self.output["world"]["bases"]
        players = self.output["world"]["players"]
        for phase, focused in (("location-picker", 0), ("destroyed-focused", 1), ("gaia-focused", 2),
                               ("location-after-assignment", 0)):
            measured = self.elements(phase)
            rows = [row for row in measured.values() if row["role"] == "choice"]
            self.assertEqual([row["index"] for row in rows], list(range(9)))
            self.assertEqual([row["label"] for row in rows], names)
            self.assertEqual([row["index"] for row in rows if row["selected"]], [focused])
            self.assertEqual(measured["location-title"]["label"],
                             "SELECT LOC/STATUS OF PROJECT (THE WEATHER PARADIGM)")
            self.assertEqual(measured["ok"]["bounds"], [149, 395, 397, 415])
            self.assertEqual(measured["cancel"]["bounds"], [401, 395, 649, 415])
            for index, row in enumerate(rows):
                self.assertEqual(row["bounds"], [149, 216 + index * 19, 649, 232 + index * 19])
                if index < 2:
                    self.assertNotIn("base_id", row)
                    continue
                city, base, player = table[index - 2], bases[index - 2], players[index - 2]
                self.assertEqual(row["label"], city["name"].upper())
                self.assertEqual((row["base_id"], row["owner"], row["tile_xy"]),
                                 (base["runtime_id"], base["owner"], [base["x"], base["y"]]))
                self.assertEqual(measured[f"location-row-{index}-owner"]["label"], player["identity"]["noun"].upper())
        self.assertEqual(self.trace["location-picker"]["action"], {"control": "ok", "click_xy": [293, 434]})
        for phase in ("destroyed-focused", "gaia-focused"):
            self.assertEqual(self.trace[phase]["action"], {"key": "Down"})

    def test_only_the_chosen_native_assignment_changes_at_location_ok(self):
        tables = deepcopy(self.output["native_tables_before"])
        self.assertEqual(tables["project_slots"], {"slot_count": 64, "installed": []})
        tables["project_slots"]["installed"] = [ASSIGNMENT]
        self.assertEqual(self.output["native_tables_after"], tables)
        self.assertEqual(self.trace["project-assigned"]["action"], {"control": "ok", "click_xy": [273, 405]})
        self.assertEqual(self.output["world"]["turn"], 1)
        for group in ("bases", "units"):
            self.assertEqual([item["owner"] for item in self.output["world"][group]], list(range(1, 8)))
        self.assertEqual([player["id"] for player in self.output["world"]["players"]], list(range(1, 8)))
        self.assertEqual(self.output["energy_reserves"], dict(zip("1234567", (11, 10, 10, 110, 10, 10, 10))))
        camera = self.trace["map"]["camera"]
        for step in self.steps:
            point = self.trace[step["id"]]
            self.assertEqual(point["assignment"], ASSIGNMENT if step.get("assigned") else None)
            self.assertEqual(point["camera"], camera)
            self.assertEqual(point["native"]["flags"], step["flags"])
            self.assertEqual(point["native"]["selection"], {
                "active_mode": 1, "active_unit_runtime_id": 0, "modal_state": step["modal"], "owner_energy": 11,
            })

    def test_project_list_readback_and_cancelling_default_reset_preserve_assignment(self):
        available = self.elements("project-focused")["project-row-2"]
        self.assertEqual((available["label"], available["status"]), ("THE WEATHER PARADIGM", "AVAILABLE"))
        for phase, focus in (("project-after-reopen", 0), ("reopen-focus-1", 1), ("reopen-focus-2", 2)):
            rows = self.elements(phase)
            choices = [row for row in rows.values() if row["role"] == "choice"]
            self.assertEqual(len(choices), 12)
            self.assertEqual([row["index"] for row in choices if row["selected"]], [focus])
            self.assertEqual([row["index"] for row in choices if row["status"] != "NOT AVAILABLE"], [2])
            self.assertEqual(rows["project-row-2-status"]["label"], "GAIA'S LANDING")
            self.assertEqual(rows["project-row-2-status"]["bounds"], [499, 228, 583, 242])
        self.assertTrue(self.elements("location-after-assignment")["location-row-0"]["selected"])
        self.assertEqual(self.trace["location-after-assignment"]["assignment"], ASSIGNMENT)
        self.assertEqual(self.trace["location-cancelled"]["action"], {"control": "cancel", "click_xy": [525, 405]})
        self.assertEqual(self.trace["location-cancelled"]["assignment"], ASSIGNMENT)

    def test_facilities_paint_survives_native_editor_deactivation(self):
        before = self.elements("editor-city", "facilities")
        self.assertEqual(set(before), {"facilities", "facilities-heading", "headquarters"})
        for phase in ("project-assigned", "location-cancelled", "city-reopened"):
            facilities = self.elements(phase, "facilities")
            self.assertEqual(facilities["headquarters"], before["headquarters"])
            self.assertEqual(facilities["assigned-project"]["label"], "THE WEATHER PARADIGM")
            self.assertEqual(facilities["assigned-project"]["bounds"], [607, 72, 716, 81])
            self.assertEqual(self.trace[phase]["native"]["city_id"], 0)
            self.assertEqual(self.trace[phase]["paint"]["city"],
                             {"base_name": "GAIA'S LANDING", "credits": 11, "production": "FORMERS", "turns": 7})
        self.assertEqual(self.trace["deactivated"]["action"], {"key": "ctrl+k"})
        self.assertEqual(self.elements("deactivated")["editor-notice"]["label"], "SCENARIO EDITOR DEACTIVATED.")
        self.assertEqual(self.trace["deactivated"]["native"]["flags"], 0x20)
        self.assertNotIn("edit-base", self.elements("city-reopened"))
        self.assertEqual(self.trace["map-restored"]["assignment"], ASSIGNMENT)
        self.assertFalse(self.trace["map-restored"]["native"]["city_visible"])

    def test_location_index_exposes_original_rectangles_and_native_destination_tiles(self):
        locations = list(walk_geometry(self.output, ("rectangle",)))
        self.assertEqual(len(locations), 1188)
        contents = {(label, checkpoint) for _, _, label, checkpoint, _, _ in locations}
        self.assertIn(("THE WEATHER PARADIGM", "city-reopened"), contents)
        self.assertIn(("GAIA'S LANDING", "gaia-focused"), contents)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in locations:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertIn(checkpoint, self.trace)
            self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        points = walk_geometry(self.output, ("point",))
        self.assertIn(("GAIA'S LANDING", "gaia-focused", MAP_TILE, [19, 67]),
                      [(label, phase, space, point) for _, _, label, phase, space, point in points])
