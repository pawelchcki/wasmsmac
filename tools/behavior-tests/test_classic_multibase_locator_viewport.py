"""Check original Classic compact Base Locator sorting and navigation."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-multibase-locator-viewport.json"
OBSERVATION = UI / "observations/smac-gog-classic-multibase-locator-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicMultibaseLocatorViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}

    def panel(self, phase):
        return self.trace[phase]["locations"]["locator"]

    def test_original_record_pins_the_shipped_scenario_and_every_actor(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["save_checkpoints"], 5)
        self.assertEqual(self.output["source"]["executable_sha256"], CLASSIC)
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        world = self.output["world"]
        self.assertEqual([len(world[key]) for key in ("players", "bases", "units")], [7, 6, 9])
        self.assertEqual([base["slot"] for base in world["bases"] if base["owner"] == 5], [0, 2, 3])

    def test_all_rows_frames_and_original_controls_are_measured(self):
        panel = self.panel("locator-default")
        self.assertEqual(panel["title"]["bounds"], [321, 98, 474, 108])
        self.assertEqual(panel["title_frame_bounds"], [153, 91, 647, 115])
        self.assertEqual(panel["list_frame_bounds"], [156, 122, 642, 182])
        self.assertEqual([row["bounds"] for row in panel["rows"]],
                         [[159, 125, 639, 141], [159, 144, 639, 160], [159, 163, 639, 179]])
        for index, control in enumerate(("sort-name", "sort-size", "sort-distance", "zoom", "ok", "cancel")):
            self.assertEqual(panel["buttons"][control]["bounds"], [163 + index * 80, 190, 239 + index * 80, 210])
        self.assertEqual(panel["buttons"]["sort-name"]["painted_caption"], "SORT: NA...")
        self.assertEqual(self.trace["sort-size"]["input_viewport_point"], [281, 200])
        self.assertEqual(self.trace["map-canceled"]["input_viewport_point"], [601, 200])

    def test_original_sorts_reorder_rows_and_keep_the_selected_city(self):
        cases = {
            "locator-default": ([3, 2, 0], [2, 3, 5], 3),
            "locator-ironholm": ([3, 2, 0], [2, 3, 5], 2),
            "sort-size": ([0, 2, 3], [5, 3, 2], 2),
            "sort-distance": ([3, 2, 0], [2, 3, 5], 2),
            "sort-name": ([3, 2, 0], [2, 3, 5], 2),
            "locator-reopened": ([3, 2, 0], [2, 3, 5], 2),
            "locator-from-sparta": ([3, 2, 0], [7, 3, 0], 0),
            "locator-distance-from-sparta": ([0, 2, 3], [0, 3, 7], 0),
        }
        for phase, (slots, distances, selected) in cases.items():
            with self.subTest(phase=phase):
                rows = self.panel(phase)["rows"]
                self.assertEqual([row["slot"] for row in rows], slots)
                self.assertEqual([row["distance"] for row in rows], distances)
                self.assertEqual([row["slot"] for row in rows if row["selected"]], [selected])
        self.assertEqual([row["size"] for row in self.panel("sort-size")["rows"]], [2, 1, 1])
        self.assertNotIn("size", self.panel("sort-name")["rows"][0])

    def test_original_cancel_ok_and_zoom_have_distinct_camera_results(self):
        def location(phase):
            return self.trace[phase]["locations"]

        self.assertEqual(location("map-loaded"), location("map-canceled"))
        self.assertEqual(location("map-sparta-confirmed")["camera"]["target_tile_xy"], [22, 26])
        self.assertEqual(location("map-sparta-confirmed")["base_caption"]["bounds"], [385, 235, 481, 246])
        self.assertEqual(location("city-bunker-zoom")["camera"]["target_tile_xy"], [30, 20])
        self.assertEqual(location("city-bunker-zoom")["selected_tab"], "RESOURCE")
        self.assertEqual(location("map-bunker-closed")["camera"]["target_tile_xy"], [30, 20])
        self.assertEqual(location("map-bunker-closed")["base_caption"]["bounds"], [402, 231, 463, 240])
        geometry = walk_geometry(self.output, ("point", "rectangle"))
        row = {(entry[0], entry[4], tuple(entry[5])) for entry in geometry
               if entry[2:4] == ("SPARTA COMMAND", "map-sparta-confirmed")}
        self.assertEqual(row, {("point", MAP_TILE, (22, 26)), ("rectangle", VIEWPORT_SPACE, (385, 235, 481, 246))})


if __name__ == "__main__":
    unittest.main()
