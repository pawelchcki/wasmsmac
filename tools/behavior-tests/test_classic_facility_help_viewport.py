"""Verify original Classic compact facility context and Datalinks return."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-facility-help-viewport.json"
OBSERVATION = UI / "observations/smac-gog-classic-facility-help-viewport.json"
CITY_CASES = UI / "cases/classic-city-cycle-viewport.json"
CITY_RECORD = UI / "observations/smac-gog-classic-city-cycle-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicFacilityHelpViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.city, = validate_observations(read_json(CITY_RECORD), read_json(CITY_CASES)).values()
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.locations = {name: point["locations"] for name, point in cls.points.items()}

    def test_two_originals_follow_the_exact_six_checkpoint_city_prefix(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["source"]["matched_city_checkpoints"], 6)
        self.assertEqual(self.output["world"], self.city["world"])
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(tuple(len(self.output["world"][key]) for key in ("players", "bases", "units")), (7, 6, 9))

    def test_city_facility_and_context_labels_are_measured(self):
        detail = self.locations["facility-in-city"]["facilities"]
        self.assertEqual(detail["headquarters"], {"label": "HEADQUARTERS", "bounds": [608, 61, 669, 70]})
        open_menu = self.locations["facility-menu"]["menu"]
        selected = self.locations["consult-focused"]["menu"]
        self.assertEqual(open_menu["title"], {"label": "FACILITY HEADQUARTERS", "bounds": [308, 169, 486, 182]})
        self.assertEqual([row["label"] for row in open_menu["choices"]],
                         ["NEVER MIND.", "CONSULT DATALINKS.", "SCRAP AND RECYCLE.",
                          "SCRAP AND RECYCLE HEADQUARTERS AT ALL BASES."])
        self.assertEqual([row["selected"] for row in open_menu["choices"]], [True, False, False, False])
        self.assertEqual([row["selected"] for row in selected["choices"]], [False, True, False, False])

    def test_confirm_opens_headquarters_inside_base_facilities(self):
        data = self.locations["headquarters-datalinks"]["datalinks"]
        self.assertEqual(len(data["categories"]), 16)
        self.assertEqual([row["label"] for row in data["categories"] if row["selected"]], ["BASE FACILITIES"])
        rows = data["library"]["rows"]
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0]["label"], "AEROSPACE COMPLEX")
        self.assertEqual([(row["visible_index"], row["label"], row["bounds"]) for row in rows if row["selected"]],
                         [(11, "HEADQUARTERS", [33, 186, 207, 200])])
        self.assertEqual(data["article"]["title"], {"label": "HEADQUARTERS", "bounds": [429, 15, 579, 30]})
        self.assertEqual(len(data["article"]["text_lines"]), 5)

    def test_original_exit_restores_the_same_support_view_and_camera(self):
        self.assertEqual(self.locations["facility-in-city"], self.locations["city-returned"])
        city = self.locations["city-returned"]["city_view"]
        self.assertEqual((city["city"]["name"], city["city"]["tile_xy"], city["selected_tab"]),
                         ("Sparta Command", [22, 26], "SUPPORT"))
        for row in self.locations.values():
            self.assertEqual(row["camera"]["target_tile_xy"], [30, 20])

    def test_all_inputs_hit_controls_measured_at_the_preceding_phase(self):
        d = self.locations
        bounds = {
            "facility-menu": d["facility-in-city"]["facilities"]["headquarters"]["bounds"],
            "consult-focused": d["facility-menu"]["menu"]["choices"][1]["bounds"],
            "headquarters-datalinks": d["consult-focused"]["menu"]["ok"]["bounds"],
            "city-returned": d["headquarters-datalinks"]["datalinks"]["footer"]["exit"]["bounds"],
        }
        for phase, (left, top, right, bottom) in bounds.items():
            with self.subTest(phase=phase):
                self.assertEqual(self.points[phase]["input_viewport_point"],
                                 [(left + right) // 2, (top + bottom) // 2])

    def test_city_tile_context_choice_and_article_are_queryable_locations(self):
        geometry = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                    for row in walk_geometry(self.output, ("point", "rectangle"))}
        self.assertIn(("point", "Sparta Command", "city-returned", MAP_TILE, (22, 26)), geometry)
        self.assertIn(("rectangle", "CONSULT DATALINKS.", "consult-focused", VIEWPORT_SPACE,
                       (157, 343, 259, 354)), geometry)
        self.assertIn(("rectangle", "HEADQUARTERS", "headquarters-datalinks", VIEWPORT_SPACE,
                       (429, 15, 579, 30)), geometry)


if __name__ == "__main__":
    unittest.main()
