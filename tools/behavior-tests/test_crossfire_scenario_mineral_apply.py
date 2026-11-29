"""Check original compact Edit Minerals commit and subsequent normal year evidence."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-scenario-mineral-apply.json"
OBS = UI / "observations"


class CrossfireScenarioMineralApplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.steps = case["input"]["steps"]
        cls.record = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-mineral-apply.json")
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.trace = {checkpoint["id"]: checkpoint for checkpoint in cls.output["trace"]}
        cls.prior = read_json(OBS / "smacx-gog-2.0-crossfire-scenario-editor-viewport.json")

    def elements(self, phase):
        return {entry["id"]: entry for entry in self.trace[phase]["paint"]["elements"]}

    def test_repeat_pinned_desktop_and_all_15_frozen_prefix_checkpoints(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_scenario_mineral_apply.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(reference["map_sha256"], self.prior["reference"]["map_sha256"])
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["space"], VIEWPORT_SPACE)
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(list(self.trace), [step["id"] for step in self.steps])
        self.assertEqual(len(self.trace), 27)
        prior, = self.prior["observations"]
        cutoff = self.output["matched_prefix_checkpoints"]
        self.assertEqual(cutoff, 15)
        for original, measured in zip(prior["output"]["trace"][:cutoff],
                                      self.output["trace"][:cutoff], strict=True):
            projected = {key: value for key, value in measured.items() if key not in {"year", "stock", "production"}}
            self.assertEqual(projected, original)
        self.assertEqual(self.output["opening"], {"world": prior["output"]["world"],
                         "treasuries": prior["output"]["energy_reserves"], "native_tables": prior["output"]["native_tables"]})

    def test_draft_and_native_commit_stock_only_change_in_first_year(self):
        before = self.output["opening"]
        expected = deepcopy(before)
        own, = [base for base in expected["world"]["bases"] if base["owner"] == 1]
        self.assertEqual((own["runtime_id"], own["raw_minerals"], own["project_id"]), (0, 9, 1))
        own["raw_minerals"] = 12
        self.assertEqual(self.output["after_apply"], expected)
        self.assertEqual(self.output["after_apply"]["world"]["turn"], 1)

        for phase, value, focused in (("minerals", "9", True), ("minerals-draft", "12", False),
                                      ("applied-reread", "12", True)):
            field = self.elements(phase)["mineral-value"]
            self.assertEqual((field["label"], field["focused"]), (value, focused))
            self.assertEqual(field["selection_bounds"] is not None, focused)
        self.assertEqual(self.trace["minerals-draft"]["stock"], 9)
        button = self.elements("minerals-draft")["ok"]
        self.assertEqual(button["bounds"], [179, 323, 397, 343])
        self.assertEqual(self.trace["minerals-applied"]["action"], {"control": "ok", "click_xy": [288, 333]})
        self.assertEqual(self.trace["minerals-applied"]["stock"], 12)
        self.assertEqual(self.trace["reread-cancel"]["action"]["control"], "cancel")

    def test_production_grid_and_forecast_persist_after_deactivation(self):
        for phase, stock, forecast, credits in (
            ("editor-city", 9, 7, 11), ("minerals-applied", 12, 4, 11), ("applied-reread", 12, 4, 11),
            ("reread-cancel", 12, 4, 11), ("city-reopened", 12, 4, 11), ("city-next-year", 13, 3, 12),
        ):
            production = self.trace[phase]["production"]
            self.assertEqual(production["model"], {"project": "FORMERS", "stock": stock,
                                                   "credits": credits, "turns": forecast})
            cells = [item for item in production["elements"] if item["id"].startswith("mineral-cell-")]
            self.assertEqual([cell["index"] for cell in cells], list(range(1, 17)))
            self.assertEqual([cell["index"] for cell in cells if cell["status"] == "stocked"], list(range(1, stock + 1)))
            self.assertEqual([cell["index"] for cell in cells if cell["status"] == "outlined"], [stock + 1])
            self.assertEqual(cells[0]["bounds"], [17, 491, 29, 524])
        self.assertEqual(self.trace["minerals-applied"]["native"]["flags"], 0xE0)
        self.assertEqual(self.trace["deactivated"]["action"], {"key": "ctrl+k"})
        self.assertEqual(self.trace["deactivated"]["native"]["flags"], 0x20)
        self.assertEqual(self.elements("deactivated")["editor-notice"]["label"], "SCENARIO EDITOR DEACTIVATED.")
        for phase in ("city-reopened", "city-next-year"):
            self.assertEqual(self.trace[phase]["native"]["city_id"], 0)
            self.assertNotIn("edit-base", self.elements(phase))
        self.assertEqual(self.elements("minerals-applied")["edit-base"]["bounds"], [606, 231, 730, 251])

    def test_normal_turn_and_complete_seven_player_same_seed_accounting(self):
        before, after = (self.output[key] for key in ("after_apply", "after_normal_year"))
        w0, w1 = before["world"], after["world"]
        self.assertEqual((w0["turn"], w1["turn"]), (1, 2))
        self.assertEqual(w0["map"], w1["map"])
        for world in (w0, w1):
            self.assertEqual([player["id"] for player in world["players"]], list(range(1, 8)))
            for group in ("bases", "units"):
                self.assertEqual([actor["owner"] for actor in world[group]], list(range(1, 8)))
        self.assertEqual([base["raw_minerals"] for base in w0["bases"]], [12, 5, 5, 5, 5, 5, 5])
        self.assertEqual([base["raw_minerals"] for base in w1["bases"]], [13, 6, 6, 6, 6, 6, 6])
        self.assertEqual([base["project_id"] for base in w0["bases"]], [1, 2, 2, 2, 2, 2, 2])
        self.assertEqual([base["project_id"] for base in w1["bases"]], [1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(w0["units"][0], w1["units"][0])
        positions = [(unit["x"], unit["y"]) for unit in w1["units"]]
        self.assertEqual(positions, [(19, 67), (3, 3), (14, 8), (39, 53), (35, 19), (11, 13), (16, 60)])
        self.assertEqual(w1["players"][2]["owned_tech_ids"], [2, 3])
        self.assertEqual(after["treasuries"], dict(zip("1234567", (12, 10, 11, 111, 11, 11, 11))))
        self.assertEqual(before["native_tables"]["cities"], after["native_tables"]["cities"])
        self.assertEqual(before["native_tables"]["project_slots"], after["native_tables"]["project_slots"])
        self.assertEqual(set(after["native_tables"]["queues"]), set("1234567"))
        for name, expected_focus in (("turn-warning", "end-turn-cancel"), ("turn-consent", "end-turn-confirm")):
            records = self.elements(name)
            self.assertEqual([record["id"] for record in records.values() if record.get("selected")], [expected_focus])
            self.assertEqual(records["ok"]["bounds"][1::2], [214, 234])
            self.assertEqual((self.trace[name]["year"], self.trace[name]["stock"]), (2101, 12))
        self.assertEqual(self.trace["turn-warning"]["action"]["control"], "turn-complete")
        self.assertEqual(self.trace["turn-consent"]["action"], {"key": "Down"})
        self.assertEqual(self.trace["normal-year"]["action"], {"control": "ok", "click_xy": [398, 224]})
        self.assertEqual(self.elements("normal-year")["mission-year"]["label"], "MISSION YEAR 2102")
        self.assertEqual(self.elements("normal-year")["map-energy"]["label"], "ENERGY: 12")
        camera = self.trace["map"]["camera"]
        for step in self.steps:
            point = self.trace[step["id"]]
            self.assertEqual(point["camera"], camera)
            self.assertEqual(point["native"]["flags"], step["flags"])
            self.assertEqual(point["native"]["selection"]["modal_state"], step["modal"])

    def test_rectangles_index_compact_original_controls_and_active_stock(self):
        locations = list(walk_geometry(self.output, ("rectangle",)))
        self.assertEqual(len(locations), 811)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in locations:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertIn(checkpoint, self.trace)
            self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        indexed = {(label, checkpoint) for _, _, label, checkpoint, _, _ in locations}
        self.assertIn(("Mineral cell 13", "city-next-year"), indexed)
        self.assertIn(("OPERATIONS DIRECTOR", "turn-warning"), indexed)
