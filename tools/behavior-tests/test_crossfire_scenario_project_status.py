"""Verify compact original Secret Project status, location focus and reassignment."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
OBS = UI / "observations"
CASES = UI / "cases/crossfire-scenario-project-status.json"


class CrossfireScenarioProjectStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.spec = case["input"]
        cls.record = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-project-status.json")
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.points = cls.output["trace"]
        cls.trace = {item["id"]: item for item in cls.points}
        cls.previous = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-project-apply.json")

    def elements(self, phase, group="elements"):
        items = self.trace[phase]["paint"][group]
        result = {item["id"]: item for item in items}
        self.assertEqual(len(result), len(items))
        return result

    def test_fresh_pair_matches_original_hardware_and_frozen_assignment_prefix(self):
        provenance = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(provenance["contract"], "ui.crossfire_scenario_project_status.v1")
        self.assertEqual(provenance["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(provenance["engine_version"], "wine-11.20")
        self.assertEqual(provenance["map_sha256"], self.previous["reference"]["map_sha256"])
        self.assertEqual(self.output["space"], VIEWPORT_SPACE)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(len(self.points), 56)
        cutoff = self.output["matched_prefix_checkpoints"]
        self.assertEqual(cutoff, 27)
        self.assertEqual(list(self.trace), self.spec["prefix"] + [step["id"] for step in self.spec["steps"]])
        original, = self.previous["observations"]
        old_by_id = {point["id"]: point for point in original["output"]["trace"]}
        for point in self.points[:cutoff]:
            original_point = deepcopy(old_by_id[point["id"]])
            assignment = original_point.pop("assignment")
            self.assertEqual(point, {**original_point, "project_slot": 0 if assignment else -1})

    def test_original_status_ok_writes_only_the_target_signed_slot(self):
        self.assertEqual(self.output["project_table"], {"slot_count": 64, "observed_index": 2,
                         "unmodified_slot_count": 63, "unmodified_slot_value": -1})
        transitions = [(after["id"], before["project_slot"], after["project_slot"])
                       for before, after in zip(self.points, self.points[1:])
                       if before["project_slot"] != after["project_slot"]]
        self.assertEqual(transitions, [("project-assigned", -1, 0), ("reset-confirmed", 0, -1),
                                      ("reset-reversed", -1, 0), ("destroy-confirmed", 0, -2),
                                      ("destroy-reversed", -2, 0)])
        for phase, selection in (("reset-location", 0), ("destroy-focused", 1)):
            rows = self.elements(phase)
            active = [row for row in rows.values() if row.get("selected")]
            self.assertEqual([row["index"] for row in active], [selection])
            self.assertEqual(active[0]["label"], ("RESET TO UNBUILT", "SET TO DESTROYED")[selection])
            self.assertEqual(active[0]["bounds"], [149, 216 + 19 * selection, 649, 232 + 19 * selection])
            self.assertEqual(rows["ok"]["bounds"], [149, 395, 397, 415])
            self.assertEqual(self.trace[phase]["project_slot"], 0)
        for phase in ("reset-confirmed", "reset-reversed", "destroy-confirmed", "destroy-reversed"):
            self.assertEqual(self.trace[phase]["action"], {"control": "ok", "click_xy": [273, 405]})

    def test_restart_from_each_original_status_reassigns_to_the_same_gaian_base(self):
        for name, value, label, bounds in (
            ("reassign-reset", -1, "AVAILABLE", [530, 228, 582, 239]),
            ("reassign-destroyed", -2, "DESTROYED", [527, 228, 584, 242]),
        ):
            status_phase = f"{name}-weather-focus"
            items = self.elements(status_phase)
            self.assertEqual(items["project-row-2"]["label"], "THE WEATHER PARADIGM")
            self.assertTrue(items["project-row-2"]["selected"])
            self.assertEqual(items["project-row-2-status"]["label"], label)
            self.assertEqual(items["project-row-2-status"]["bounds"], bounds)
            self.assertEqual(self.trace[status_phase]["project_slot"], value)
            restored = self.elements(f"{name}-gaia-focus")["location-row-2"]
            self.assertTrue(restored["selected"])
            self.assertEqual((restored["label"], restored["base_id"], restored["owner"], restored["tile_xy"]),
                             ("GAIA'S LANDING", 0, 1, [19, 67]))
            self.assertEqual(self.trace[f"{name}-gaia-focus"]["project_slot"], value)
        for phase in ("reset-weather-focus", "destroy-weather-focus"):
            self.assertEqual(self.elements(phase)["project-row-2-status"]["label"], "GAIA'S LANDING")

    def test_original_city_label_is_removed_and_restored_with_each_status(self):
        without_project = self.elements("editor-city", "facilities")
        self.assertEqual(set(without_project), {"facilities", "facilities-heading", "headquarters"})
        for phase in ("reset-confirmed", "destroy-confirmed"):
            self.assertEqual(self.elements(phase, "facilities"), without_project)
        for phase in ("project-assigned", "reset-reversed", "destroy-reversed"):
            measured = self.elements(phase, "facilities")
            self.assertEqual(measured["headquarters"], without_project["headquarters"])
            self.assertEqual(measured["assigned-project"]["label"], "THE WEATHER PARADIGM")
            self.assertEqual(measured["assigned-project"]["bounds"], [607, 72, 716, 81])
            self.assertEqual(self.trace[phase]["paint"]["city"],
                             {"base_name": "GAIA'S LANDING", "credits": 11, "production": "FORMERS", "turns": 7})

    def test_all_seven_original_world_actors_city_tables_and_camera_stay_held(self):
        saved, = self.previous["observations"]
        baseline = saved["output"]
        self.assertEqual(self.output["world"], baseline["world"])
        self.assertEqual(self.output["world"]["turn"], 1)
        self.assertEqual(self.output["energy_reserves"], dict(zip("1234567", (11, 10, 10, 110, 10, 10, 10))))
        self.assertEqual(self.output["native_city_tables"],
                         {key: value for key, value in baseline["native_tables_before"].items() if key != "project_slots"})
        for group in ("bases", "units"):
            self.assertEqual([other["owner"] for other in self.output["world"][group]], list(range(1, 8)))
        self.assertEqual([player["id"] for player in self.output["world"]["players"]], list(range(1, 8)))
        for point in self.points:
            self.assertEqual(point["camera"], self.trace["map"]["camera"])
        for step in self.spec["steps"]:
            point = self.trace[step["id"]]
            self.assertEqual(point["project_slot"], step["project_slot"])
            self.assertEqual(point["native"]["flags"], 0xE0)
            self.assertEqual(point["native"]["city_id"], 0)
            self.assertEqual(point["native"]["selection"], {
                "active_mode": 1, "active_unit_runtime_id": 0, "owner_energy": 11,
                "modal_state": int(step["view"] != "editor-city"),
            })

    def test_native_location_and_status_labels_are_indexable(self):
        locations = list(walk_geometry(self.output, ("rectangle",)))
        self.assertEqual(len(locations), 1958)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in locations:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertIn(checkpoint, self.trace)
            self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        contents = {(name, phase) for _, _, name, phase, _, _ in locations}
        self.assertIn(("DESTROYED", "reassign-destroyed-weather-focus"), contents)
        self.assertIn(("THE WEATHER PARADIGM", "destroy-reversed"), contents)
        points = [(label, phase, space, coords)
                  for _, _, label, phase, space, coords in walk_geometry(self.output, ("point",))]
        self.assertIn(("GAIA'S LANDING", "reassign-destroyed-gaia-focus", MAP_TILE, [19, 67]), points)
