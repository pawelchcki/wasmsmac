"""Verify original Classic compact Workshop preview observations offline."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/classic-workshop-preview-locations.json"
RECORD = UI / "observations/smac-gog-classic-workshop-preview-locations.json"
SOURCE_CASES = UI / "cases/classic-conquer-save-resume.json"
SOURCE_RECORD = UI / "observations/smac-gog-classic-conquer-save-resume.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicWorkshopPreviewLocationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {point["id"]: point for point in cls.original["trace"]}
        cls.source, = validate_observations(read_json(SOURCE_RECORD), read_json(SOURCE_CASES)).values()

    def test_fresh_original_and_unchanged_native_world(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["contract"], "ui.classic_workshop_preview_locations.v1")
        self.assertEqual((self.original["space"], self.original["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.original["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "executable_sha256": CLASSIC,
            "launch_checkpoints": 7, "save_checkpoints": 5, "bytes_preserved": True,
        })
        expected = self.source["trace"][4]["world"]
        self.assertEqual((len(expected["players"]), len(expected["bases"]), len(expected["units"])), (7, 6, 9))
        bunker = expected["bases"][3]
        self.assertEqual((bunker["name"], bunker["project"], bunker["minerals"], bunker["waiting_count"]),
                         ("Bunker 118", 2, 0, 0))
        self.assertEqual(list(self.trace), [step["id"] for step in self.suite["cases"][0]["input"]["steps"]])
        for point in self.trace.values():
            self.assertEqual(point["world"], expected)

    def test_scout_moves_through_three_ordered_whole_pose_rectangles(self):
        scout = self.trace["scout-preview"]
        motion = scout["motion"]
        self.assertEqual((motion["window_ms"], motion["quiet_before_ms"]), (1900, 0))
        self.assertTrue(motion["all_sampled_bounds_cover_orbit_center"])
        self.assertEqual([row["id"] for row in motion["elements"]],
                         [f"observed-preview-pose-{index}" for index in range(1, 4)])
        self.assertEqual([row["bounds"] for row in motion["elements"]], [
            [386, 144, 431, 202], [390, 150, 422, 212], [391, 151, 413, 217],
        ])
        self.assertEqual({row["parent"] for row in motion["elements"]}, {"preview"})
        self.assertEqual({row["measurement"] for row in motion["elements"]}, {"sampled-painted-foreground"})

    def test_colony_edit_is_stationary_in_the_later_idle_window(self):
        colony = self.trace["colony-preview"]
        self.assertEqual(colony["motion"], {
            "window_ms": 6000, "quiet_before_ms": 2300, "stationary_tail_ms": 5000,
            "all_sampled_bounds_cover_orbit_center": True,
            "orbit_center_viewport_point": [399, 164],
        })
        self.assertEqual(colony["locations"]["status"], "NEW DESIGN BASED ON OLD")
        self.assertEqual(colony["locations"]["selected_roster"], "* SCOUT")
        self.assertEqual(self.trace["workshop-cancel"]["locations"]["selected_index"], 0)
        self.assertEqual(self.trace["city-picker-cancel"]["locations"]["project"], "SCOUT PATROL")

    def test_common_orbit_and_independently_painted_title_and_cost(self):
        picker = self.trace["weapon-open"]["locations"]
        self.assertIsNone(picker["draft"])
        self.assertNotIn("preview-orbit", {item["id"] for item in picker["elements"]})
        for stage, name, cost, title_box, cost_box in (
            ("scout-preview", "SCOUT PATROL", 9, [336, 41, 462, 53], [374, 61, 424, 70]),
            ("colony-preview", "COLONY POD", 27, [346, 41, 451, 53], [371, 61, 427, 70]),
        ):
            point = self.trace[stage]
            location = point["locations"]
            elements = {item["id"]: item for item in location["elements"]}
            self.assertEqual((location["draft"]["name"], location["draft"]["cost_minerals"]), (name, cost))
            self.assertEqual(elements["preview-orbit"]["bounds"], [244, 9, 555, 320])
            self.assertEqual(elements["preview"]["bounds"], [239, 4, 560, 320])
            self.assertEqual(elements["draft-name"]["bounds"], title_box)
            self.assertEqual(elements["draft-quote"]["bounds"], cost_box)
            self.assertEqual(point["motion"]["orbit_center_viewport_point"], [399, 164])

    def test_motion_rectangles_and_points_are_indexable(self):
        entries = list(walk_geometry(self.original, ("rectangle", "point")))
        self.assertEqual(sum(row[0] == "rectangle" and row[4] == VIEWPORT_SPACE for row in entries), 613)
        motion_entries = [row for row in entries if "motion" in row[1]]
        self.assertEqual([row[4] for row in motion_entries], [VIEWPORT_SPACE] * 5)
        self.assertEqual(sorted((row[0], row[3]) for row in motion_entries), [
            ("point", "colony-preview"), ("point", "scout-preview"),
            ("rectangle", "scout-preview"), ("rectangle", "scout-preview"),
            ("rectangle", "scout-preview"),
        ])
        native = [row for row in entries if row[0] == "point" and row[4] == MAP_TILE]
        self.assertEqual(len(native), 144)
        self.assertTrue(any(row[3] == "colony-preview" and row[5] == [30, 20] for row in native))


if __name__ == "__main__":
    unittest.main()
