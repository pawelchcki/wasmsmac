"""Validate repeat-backed original Workshop control audio without game assets."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/workshop-control-audio.json"
RECORD = UI / "observations/smacx-gog-2.0-workshop-control-audio.json"
HOVER_CASES = UI / "cases/design-workshop-tooltips.json"
HOVER_RECORD = UI / "observations/smacx-gog-2.0-design-workshop-tooltips.json"
CROSSFIRE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
BANDS = {"opening-burst": [400, 550], "hover-burst": [80, 160]}


class WorkshopControlAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row["id"]: row for row in cls.original["trace"]}
        cls.hover_source, = validate_observations(read_json(HOVER_RECORD), read_json(HOVER_CASES)).values()
        cls.audio = {branch["id"]: {row["id"]: row for row in branch["trace"]}
                     for branch in cls.original["audio"]["branches"]}

    def test_original_executable_monitor_and_powered_stream(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CROSSFIRE)
        self.assertEqual(self.record["reference"]["contract"], "ui.workshop_control_audio.v1")
        self.assertEqual(self.record["reference"]["map_sha256"], read_json(HOVER_RECORD)["reference"]["map_sha256"])
        self.assertEqual((self.original["space"], self.original["size"]), (VIEWPORT_SPACE, [1024, 768]))
        output = self.original["audio"]
        self.assertEqual({key: output[key] for key in ("source", "sample_rate", "channels", "format")}, {
            "source": "isolated-virtual-sink-monitor", "sample_rate": 44100, "channels": 2, "format": "s16le",
        })
        for branch in self.audio.values():
            self.assertEqual(list(branch), list(self.trace))
            self.assertEqual({row["original_playback_streams"] for row in branch.values()}, {1})

    def test_committed_settings_use_measured_original_controls(self):
        settings = {step["id"]: {item["id"]: item for item in step["locations"]["elements"]}
                    for step in self.original["settings"]}
        self.assertEqual(set(settings), {"sfx-on", "sfx-off"})
        for identity, controls in settings.items():
            enabled = {"main", "sfx"} if identity == "sfx-on" else set()
            for key, bounds in (("main", [421, 440, 541, 460]), ("sfx", [421, 484, 541, 504]),
                                ("voice", [421, 462, 541, 482]), ("music", [421, 506, 541, 526])):
                selected = key in enabled
                self.assertEqual(controls[key]["selected"], selected)
                self.assertEqual(controls[key]["label"], f"{key.upper()} {'ON' if selected else 'OFF'}")
                self.assertEqual(controls[key]["bounds"], bounds)

    def test_opening_and_entry_produce_separate_sfx_dependent_bursts(self):
        active = self.audio["sfx-on"]
        control = self.audio["sfx-off"]
        audio_on = {
            "open-workshop": "opening-burst", "reopen-workshop": "opening-burst",
            "enter-apply": "hover-burst", "enter-done": "hover-burst", "enter-cancel": "hover-burst",
        }
        self.assertEqual({step: row["pcm"] for step, row in active.items() if row["pcm"] != "silence"}, audio_on)
        self.assertEqual({row["pcm"] for row in control.values()}, {"silence"})
        for step, pcm in audio_on.items():
            sample = active[step]
            self.assertEqual(sample["qualified_span_band_ms"], BANDS[pcm])
            self.assertEqual((sample["quiet_lead_ms"], sample["quiet_tail_ms"]), (650, 120))
        params = self.suite["cases"][0]["input"]["sample"]
        self.assertEqual((params["window_ms"], params["input_delay_ms"], params["map_washout_ms"]),
                         (2200, 700, 1500))

    def test_held_pointer_idle_and_click_stay_quiet_at_measured_controls(self):
        for key, point, bounds in (("apply", [295, 499], [243, 489, 348, 509]),
                                   ("done", [295, 525], [243, 515, 348, 535]),
                                   ("cancel", [727, 525], [675, 515, 780, 535])):
            steps = [self.trace[f"{phase}-{key}"] for phase in ("enter", "hold", "click")]
            self.assertEqual([row["input"] for row in steps], ["hover", "idle", "click"])
            for row in steps:
                self.assertEqual(row["pointer_viewport_point"], point)
                self.assertEqual((row["control"]["id"], row["control"]["bounds"]), (key, bounds))
            for branch in self.audio.values():
                for step in (f"hold-{key}", f"click-{key}"):
                    self.assertEqual(branch[step]["pcm"], "silence")
        self.assertEqual({branch["quiet-map"]["pcm"] for branch in self.audio.values()}, {"silence"})

    def test_actual_original_actions_change_draft_and_modal_with_stable_world(self):
        original = self.original
        self.assertEqual(original["world"], self.hover_source["world"])
        self.assertEqual(original["prototype_table"], self.hover_source["prototype_table"])
        self.assertEqual([row["id"] for row in original["world"]["players"] if row["alive"]], list(range(1, 8)))
        self.assertEqual((len(original["world"]["bases"]), len(original["world"]["units"])), (7, 7))

        for step in self.trace.values():
            self.assertEqual(step["native"]["queue"], {"current": 1, "waiting": []})
        for stage in ("open-workshop", "reopen-workshop"):
            self.assertEqual(self.trace[stage]["screen_after"], "workshop")
            self.assertEqual(self.trace[stage]["native"]["draft"], self.hover_source["draft"])
            self.assertEqual(self.trace[stage]["locations"], self.hover_source["initial_locations"])
        applied = self.trace["click-apply"]
        self.assertEqual(applied["screen_after"], "workshop")
        self.assertEqual(applied["native"]["draft"], {**self.hover_source["draft"], "slot": 2})
        self.assertEqual(applied["workshop_quote"], {
            "status": "EXAMINING BASIC UNIT", "preview_name": "SCOUT PATROL", "cost_minerals": 8,
        })
        for stage in ("click-done", "click-cancel"):
            self.assertEqual((self.trace[stage]["screen_after"], self.trace[stage]["native"]["draft"]), ("map", None))

    def test_measured_buttons_pointer_positions_and_world_are_indexable(self):
        entries = list(walk_geometry(self.original, ("rectangle", "point")))
        self.assertEqual(sum(row[0] == "rectangle" and row[4] == VIEWPORT_SPACE for row in entries), 260)
        pointers = [entry for entry in entries if entry[0] == "point" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(pointers), 9)
        for stage, point, bounds in (("click-apply", [295, 499], [243, 489, 348, 509]),
                                     ("click-done", [295, 525], [243, 515, 348, 535]),
                                     ("click-cancel", [727, 525], [675, 515, 780, 535])):
            self.assertTrue(any(row[3] == stage and row[5] == point for row in pointers))
            self.assertTrue(any(row[0] == "rectangle" and row[3] == stage and row[4] == VIEWPORT_SPACE
                                and row[5] == bounds for row in entries))
        tiles = [entry for entry in entries if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(tiles), 14)


if __name__ == "__main__":
    unittest.main()
