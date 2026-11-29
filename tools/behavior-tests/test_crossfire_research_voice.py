"""Check original breakthrough audio comparisons and the measured input locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-research-voice.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-research-voice.json"
VOICE = "crossfire-applied-physics-voice-only"
MUTED = "crossfire-applied-physics-all-audio-off"
EARLY = "crossfire-applied-physics-voice-accept-into-chooser"


class CrossfireResearchVoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, cls.suite)
        cls.phases = {case: {point["id"]: point for point in output["trace"]}
                      for case, output in cls.outputs.items()}

    def point(self, case, phase):
        return self.phases[case][phase]

    def test_repeat_pins_the_original_and_each_physical_viewport(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual({case: len(phases) for case, phases in self.phases.items()}, {VOICE: 14, MUTED: 14, EARLY: 12})
        for output in self.outputs.values():
            self.assertEqual(output["size"], [1024, 768])
            self.assertEqual(output["audio_source"], "isolated-virtual-sink-monitor")
            self.assertEqual(output["source_case"], "workshop-applied-physics-and-mobility-auto-design")

    def test_committed_voice_switch_changes_the_original_output(self):
        for case, settings, onset in ((VOICE, {"main", "voice"}, "signal"), (MUTED, set(), "silence")):
            with self.subTest(case=case):
                enabled = {row["id"] for row in self.point(case, "audio-settings-committed")["locations"]["elements"]
                           if row.get("selected")}
                self.assertEqual(enabled, settings)
                self.assertEqual(self.point(case, "end-turn-to-4")["audio"]["pcm"], "silence")
                audio = self.point(case, "physics-breakthrough")["audio"]
                self.assertEqual(audio["pcm"], onset)
                self.assertEqual(audio["original_streams"], 1)
                self.assertEqual(audio["seconds_requested"], 7.0)
        voice = self.point(VOICE, "physics-breakthrough")
        muted = self.point(MUTED, "physics-breakthrough")
        self.assertEqual(voice["world"], muted["world"])
        self.assertEqual(voice["locations"], muted["locations"])
        human, = [row for row in voice["world"]["players"] if row["is_human"]]
        self.assertEqual(human["owned_tech_ids"], [3, 6])
        self.assertEqual(voice["world"]["turn"], 5)

    def test_painted_quote_area_control_and_after_quiet_input_are_indexed(self):
        for case in (VOICE, MUTED):
            before = self.point(case, "quiet-breakthrough")
            afterward = self.point(case, "quote-area-click")
            self.assertEqual(before["audio"]["pcm"], "silence")
            self.assertEqual(afterward["audio"]["pcm"], "silence")
            self.assertEqual(before["world"], afterward["world"])
            self.assertEqual(before["locations"], afterward["locations"])
            self.assertEqual(afterward["input_viewport_point"], [724, 618])
        entries = walk_geometry(self.outputs[VOICE], ("rectangle",))
        button = [row for row in entries if row[2:4] == ("Left quote-area control", "quote-area-click")]
        self.assertEqual([(row[4], row[5]) for row in button], [(VIEWPORT_SPACE, [712, 603, 736, 634])])

    def test_original_early_confirmation_samples_after_the_next_painted_chooser(self):
        discovery = self.point(EARLY, "physics-breakthrough")
        chooser = self.point(EARLY, "next-goals")
        self.assertEqual(discovery["world"], chooser["world"])
        self.assertEqual(chooser["input_viewport_point"], [512, 659])
        self.assertEqual(chooser["audio"]["pcm"], "signal")
        self.assertEqual(chooser["audio"]["seconds_requested"], 2.7)
        self.assertNotIn("quote-audio", [row["id"] for row in chooser["locations"]["elements"]])


if __name__ == "__main__":
    unittest.main()
