"""Verify the two original Classic Headquarters scrap restrictions."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-headquarters-scrap-viewport.json"
OBSERVATION = UI / "observations/smac-gog-classic-headquarters-scrap-viewport.json"
CITY_CASES = UI / "cases/classic-city-cycle-viewport.json"
CITY_RECORD = UI / "observations/smac-gog-classic-city-cycle-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicHeadquartersScrapViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.prior, = validate_observations(read_json(CITY_RECORD), read_json(CITY_CASES)).values()
        cls.points = {row["id"]: row for row in cls.output["trace"]}
        cls.locations = {key: row["locations"] for key, row in cls.points.items()}

    def test_fresh_original_repeats_and_frozen_all_player_world(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["matched_city_checkpoints"], 6)
        self.assertEqual(self.output["world"], self.prior["world"])
        self.assertEqual(len(self.output["world"]["players"]), 7)
        self.assertEqual(len(self.points), 10)

    def test_both_scrap_choices_are_real_distinct_measured_inputs(self):
        self.assertEqual(self.locations["all-menu"], self.locations["local-menu"])
        for phase, selected, label in (
            ("all", 3, "SCRAP AND RECYCLE HEADQUARTERS AT ALL BASES."),
            ("local", 2, "SCRAP AND RECYCLE."),
        ):
            with self.subTest(phase=phase):
                menu = self.locations[f"{phase}-menu"]["menu"]
                self.assertEqual([index for index, row in enumerate(menu["choices"]) if row["selected"]], [0])
                focused = self.locations[f"{phase}-focused"]["menu"]
                choices = focused["choices"]
                self.assertEqual([index for index, row in enumerate(choices) if row["selected"]], [selected])
                self.assertEqual(choices[selected]["label"], label)
                left, top, right, bottom = menu["choices"][selected]["bounds"]
                self.assertEqual(self.points[f"{phase}-focused"]["input_viewport_point"],
                                 [(left + right) // 2, (top + bottom) // 2])

    def test_both_notices_refuse_scrap_and_offer_relocation(self):
        notice = self.locations["all-notice"]["notice"]
        self.assertEqual(notice, self.locations["local-notice"]["notice"])
        self.assertEqual(notice["title"], {"label": "OPERATIONS DIRECTOR", "bounds": [316, 215, 480, 225]})
        self.assertFalse(notice["scrap_allowed"])
        self.assertEqual(notice["alternative"], "Build Headquarters at another base")
        self.assertEqual([item["bounds"] for item in notice["body_lines"]],
                         [[357, 242, 634, 256], [355, 259, 625, 273], [356, 276, 521, 290]])
        self.assertEqual(notice["ok"]["bounds"], [152, 369, 646, 389])

    def test_dismissing_notices_returns_same_headquarters_and_campaign(self):
        baseline = self.locations["city-start"]
        self.assertEqual(baseline, self.locations["all-returned"])
        self.assertEqual(baseline, self.locations["local-returned"])
        self.assertEqual(baseline["facility"]["headquarters"]["bounds"], [608, 61, 669, 70])
        self.assertEqual(baseline["city_view"]["selected_tab"], "SUPPORT")
        self.assertEqual(baseline["city_view"]["city"]["name"], "Sparta Command")
        restored = self.locations["map-restored"]
        self.assertEqual(restored["base_caption"]["tile_xy"], [30, 20])
        self.assertEqual(restored["camera"]["target_tile_xy"], [30, 20])
        self.assertEqual([row["label"] for row in restored["campaign"]["elements"]],
                         ["MISSION YEAR 2169", "ENERGY: 91"])

    def test_notice_lines_and_original_confirmation_button_are_indexed(self):
        locations = {(item[0], item[2], item[3], item[4], tuple(item[5]))
                     for item in walk_geometry(self.output, ("rectangle",))}
        for phase in ("all-notice", "local-notice"):
            self.assertIn(("rectangle", "Restriction line 1", phase, VIEWPORT_SPACE, (357, 242, 634, 256)),
                          locations)
            self.assertEqual(self.points[phase.replace("notice", "returned")]["input_viewport_point"], [399, 379])


if __name__ == "__main__":
    unittest.main()
