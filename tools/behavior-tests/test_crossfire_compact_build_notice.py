"""Check original compact Message Window visibility, navigation and erasure."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-build-notice.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-build-notice.json"
KEPT = "crossfire-compact-formers-notice-zoom-and-keep"
ERASED = "crossfire-compact-formers-notice-zoom-and-erase"
HOME = [19, 67]
AWAY = [21, 67]


class CrossfireCompactBuildNoticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, suite)
        cls.trace = {case: {stage["id"]: stage for stage in output["trace"]}
                     for case, output in cls.outputs.items()}

    def test_both_original_routes_begin_with_the_same_natural_build(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        first, second = self.outputs[KEPT], self.outputs[ERASED]
        for state in (first, second):
            self.assertEqual(state["size"], [800, 600])
            self.assertEqual(state["source_checkpoints"], 14)
            self.assertEqual(len(state["trace"]), 8)
            self.assertEqual(state["world"]["turn"], 8)
            self.assertEqual(len(state["world"]["players"]), 7)
        for field in ("world", "cities", "treasuries"):
            self.assertEqual(first[field], second[field])
        former, = [unit for unit in first["world"]["units"] if unit["runtime_id"] == 7]
        self.assertEqual((former["owner"], former["prototype_id"], [former["x"], former["y"]]), (1, 1, HOME))

    def test_original_message_and_information_controls_and_the_popup_are_indexed(self):
        for trace in self.trace.values():
            heading = trace["formers-built"]
            messages = heading["native_controls"]["message-control"]
            information = heading["native_controls"]["information-control"]
            self.assertEqual(messages["viewport_bounds"], [511, 418, 531, 438])
            self.assertEqual(information["viewport_bounds"], [511, 486, 531, 506])
            self.assertTrue(messages["subtree_visible"])
            self.assertIsNone(trace["view-information"]["notice"])
            restored = trace["view-messages"]["notice"]
            self.assertEqual(restored["bounds"], [445, 420, 477, 429])
            self.assertEqual(restored["tile_xy"], HOME)
            menu = trace["notice-choices"]
            self.assertEqual(menu["input_viewport_point"], [461, 424])
            self.assertEqual(menu["modal"], 1)
            self.assertTrue(menu["notice_fragment"]["clipped"])
            self.assertEqual(menu["choices"]["ZOOM TO MESSAGE"]["glyph_bounds"], [473, 429, 573, 440])
            self.assertEqual(menu["choices"]["ZOOM AND ERASE"]["glyph_bounds"], [473, 457, 564, 466])

    def test_both_actual_choices_center_the_same_city_but_only_erase_removes_the_notice(self):
        for case, trace in self.trace.items():
            self.assertEqual(trace["pan-away"]["camera"]["target_tile_xy"], AWAY)
            self.assertIsNone(trace["pan-away"]["notice"])
            opened = trace["city-zoomed"]
            self.assertEqual(opened["camera"]["target_tile_xy"], HOME)
            self.assertTrue(opened["native_city_visible"])
            self.assertTrue(opened["native_city"][0]["subtree_visible"])
            self.assertFalse(opened["native_controls"]["message-control"]["subtree_visible"])
            elements = {entry["id"]: entry for entry in opened["city"]["elements"]}
            self.assertEqual(elements["city-name"]["label"], "GAIA'S LANDING")
            self.assertEqual(elements["city-name"]["bounds"], [317, 424, 481, 442])
            self.assertEqual(elements["project-name"]["label"], "COLONY POD")
            closed = trace["city-closed"]
            self.assertFalse(closed["native_city_visible"])
            self.assertEqual(closed["camera"]["target_tile_xy"], HOME)
            self.assertTrue(closed["native_controls"]["message-control"]["subtree_visible"])
            active = trace["return-to-messages"]["notice"]
            self.assertEqual(active, closed["notice"])
            self.assertEqual(active is not None, case == KEPT)

    def test_index_retains_map_anchor_and_measured_notice_location(self):
        entries = walk_geometry(self.outputs[KEPT], ("point", "rectangle"))
        notice = {(entry[0], entry[4], tuple(entry[5])) for entry in entries
                  if entry[2:4] == ("BUILDS", "return-to-messages")}
        self.assertEqual(notice, {("point", MAP_TILE, (19, 67)),
                                  ("rectangle", VIEWPORT_SPACE, (445, 420, 477, 429))})


if __name__ == "__main__":
    unittest.main()
