"""Verify original Classic owned-city browsing and compact control geometry."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-city-cycle-viewport.json"
OBSERVATION = UI / "observations/smac-gog-classic-city-cycle-viewport.json"
LOCATOR_CASES = UI / "cases/classic-multibase-locator-viewport.json"
LOCATOR = UI / "observations/smac-gog-classic-multibase-locator-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicCityCycleViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.prior, = validate_observations(read_json(LOCATOR), read_json(LOCATOR_CASES)).values()
        cls.steps = suite["cases"][0]["input"]["steps"]
        cls.points = {row["id"]: row for row in cls.output["trace"]}
        cls.locations = {phase: row["locations"] for phase, row in cls.points.items()}

    def element(self, phase, identity):
        return next(item for item in self.locations[phase]["elements"] if item["id"] == identity)

    def test_repeat_matches_frozen_original_world_and_locator(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["source"]["matched_locator_checkpoints"], 2)
        self.assertEqual(self.output["source"]["save_checkpoints"], 5)
        self.assertEqual(self.output["world"], self.prior["world"])
        self.assertEqual(tuple(len(self.output["world"][key]) for key in ("players", "bases", "units")), (7, 6, 9))
        self.assertEqual(self.output["trace"][:2], self.prior["trace"][:2])

    def test_next_and_previous_wrap_through_only_three_owned_bases(self):
        phases = ("bunker-resource", "next-ironholm", "next-sparta", "next-bunker",
                  "previous-sparta", "previous-ironholm", "previous-bunker", "last-sparta")
        owned = {base["slot"]: base for base in self.output["world"]["bases"] if base["owner"] == 5}
        self.assertEqual([self.locations[phase]["city"]["slot"] for phase in phases], [3, 2, 0, 3, 0, 2, 3, 0])
        for phase in phases:
            with self.subTest(phase=phase):
                city = self.locations[phase]["city"]
                native = owned[city["slot"]]
                self.assertEqual(city["tile_xy"], [native["x"], native["y"]])
                self.assertEqual(city["minerals"], native["minerals"])
                self.assertEqual(city["supported_unit_slots"], native["supported_unit_slots"])
                self.assertEqual(self.element(phase, "city-name")["label"], native["name"].upper())

    def test_tabs_keep_their_painted_focus_during_city_browsing(self):
        expected = ["RESOURCE", "SUPPORT", "SUPPORT", "SUPPORT", "PSYCH", "PSYCH",
                    "PSYCH", "PSYCH", "PSYCH", "PSYCH"]
        city_steps = self.steps[2:-1]
        self.assertEqual([self.locations[row["id"]]["selected_tab"] for row in city_steps], expected)
        for step, selected in zip(city_steps, expected, strict=True):
            phase = step["id"]
            with self.subTest(phase=phase):
                elements = [self.element(phase, f"{tab}-tab") for tab in ("resource", "support", "psych")]
                self.assertEqual([item["label"] for item in elements if item["selected"]], [selected])
                content = "psych-content" if selected == "PSYCH" else "central-view"
                self.assertIn("bounds", self.element(phase, content))

    def test_every_arrow_and_control_click_is_inside_the_preceding_paint(self):
        for previous, step in zip(self.steps[2:], self.steps[3:]):
            with self.subTest(phase=step["id"]):
                control = self.element(previous["id"], step["action"])
                left, top, right, bottom = control["bounds"]
                self.assertEqual(self.points[step["id"]]["input_viewport_point"],
                                 [(left + right) // 2, (top + bottom) // 2])
                if step["action"] == "next-base":
                    self.assertEqual(control["bounds"], [514, 417, 532, 450])
                if step["action"] == "previous-base":
                    self.assertEqual(control["bounds"], [269, 417, 287, 450])

    def test_closing_from_sparta_preserves_bunker_map_camera(self):
        self.assertEqual(self.locations["map-loaded"]["camera"]["target_tile_xy"], [28, 22])
        self.assertEqual(self.locations["last-sparta"]["city"]["tile_xy"], [22, 26])
        for step in self.steps[2:]:
            self.assertEqual(self.locations[step["id"]]["camera"]["target_tile_xy"], [30, 20])
        returned = self.locations["map-bunker"]["base_caption"]
        self.assertEqual((returned["label"], returned["tile_xy"], returned["bounds"]),
                         ("BUNKER 118", [30, 20], [402, 231, 463, 240]))

    def test_location_index_keeps_native_points_and_visible_controls(self):
        geometry = list(walk_geometry(self.output, ("point", "rectangle")))
        locations = {(item[0], item[2], item[3], item[4], tuple(item[5])) for item in geometry}
        self.assertIn(("point", "Sparta Command", "next-sparta", MAP_TILE, (22, 26)), locations)
        self.assertIn(("rectangle", "Next Base", "next-sparta", VIEWPORT_SPACE, (514, 417, 532, 450)), locations)
        self.assertIn(("rectangle", "SPARTA COMMAND", "next-sparta", VIEWPORT_SPACE, (302, 424, 501, 442)), locations)


if __name__ == "__main__":
    unittest.main()
