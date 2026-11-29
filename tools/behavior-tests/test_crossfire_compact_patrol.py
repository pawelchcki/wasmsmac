"""Check the original compact Patrol cursor states and measured route locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import LOCAL, MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/crossfire-compact-patrol.json"
OBSERVATION = UI / "observations/smacx-gog-2.0-crossfire-compact-patrol.json"


class CrossfireCompactPatrolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {phase["id"]: phase for phase in cls.output["trace"]}

    def test_two_original_runs_guard_native_actors_through_actual_patrol_commit(self):
        self.assertEqual(self.record["repeat"], 2)
        reference = self.record["reference"]
        self.assertEqual(reference["contract"], self.case["algorithm"])
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(list(self.trace), [
            "opening", "patrol-mode", "drag-preview", "route-accepted", "show-patrol-orders",
        ])
        opening = self.output["opening_world"]
        self.assertEqual(opening["turn"], 1)
        self.assertEqual([len(opening[key]) for key in ("players", "bases", "units")], [7, 7, 7])
        self.assertFalse(self.output["pause_at_end"])
        original = read_json(UI / "observations/smacx-gog-2.0-scout-patrol-locations.json")
        wide, = original["observations"]
        far, = [point for point in wide["output"]["trace"] if point["id"] == "far-endpoint"]
        self.assertEqual(self.output["accepted_world"], far["world"])
        self.assertEqual(self.output["diplomacy"]["accepted"], far["diplomacy"])
        self.assertEqual(far["world"]["turn"], 2)
        self.assertEqual([city["raw_minerals"] for city in far["world"]["bases"]], [10, 6, 6, 6, 6, 6, 6])
        self.assertTrue(all(unit["movement_spent"] > 0 for unit in far["world"]["units"]))
        camera = self.trace["opening"]["native_camera_fields"]
        for phase in self.trace.values():
            self.assertEqual(phase["native_camera_fields"], camera)
            scout = phase["scout"]
            if phase["id"] in ("opening", "patrol-mode", "drag-preview"):
                self.assertEqual(phase["selected"], [1, 0])
                self.assertEqual(phase["turn"], 1)
                self.assertEqual((scout["tile_xy"], scout["movement_spent"]), ([19, 67], 0))
            else:
                self.assertEqual(phase["selected"], [0, -1])
                self.assertEqual(phase["turn"], 2)
                self.assertEqual((scout["tile_xy"], scout["movement_spent"]), ([17, 65], 3))
            self.assertEqual(scout["order_code"], 0)

    def test_software_cursor_is_measured_during_transparent_x_server_phase(self):
        for stage, anchor, bounds, count, clipped in (
            ("patrol-mode", [10, 10], [0, 0, 23, 24], 202, True),
            ("drag-preview", [336, 168], [320, 153, 349, 182], 325, False),
        ):
            with self.subTest(stage=stage):
                point = self.trace[stage]
                cursor = point["x_cursor"]
                self.assertEqual(cursor["hotspot_viewport_point"], anchor)
                self.assertFalse(cursor["visible"])
                self.assertEqual(cursor["bitmap"]["size"], [1, 1])
                self.assertEqual(cursor["bitmap"]["nontransparent_pixels"], 0)
                self.assertEqual(cursor["bitmap"]["space"], LOCAL)
                software = point["targeting_cursor"]
                self.assertEqual(software["anchor_viewport_point"], anchor)
                self.assertEqual(software["bounds"], bounds)
                self.assertEqual(software["ink_pixel_count"], count)
                self.assertEqual(software["clipped"], clipped)
                self.assertEqual(sum(r[2] - r[0] for r in software["pixel_row_bounds"]), count)
        for stage in ("opening", "route-accepted", "show-patrol-orders"):
            with self.subTest(stage=stage):
                point = self.trace[stage]
                self.assertIsNone(point["targeting_cursor"])
                self.assertTrue(point["x_cursor"]["visible"])
                self.assertEqual(point["x_cursor"]["bitmap"]["size"], [24, 24])
                self.assertEqual(point["x_cursor"]["bitmap"]["hotspot_local_point"], [3, 1])

    def test_drag_and_committed_route_frames_have_independent_viewport_locations(self):
        preview = self.trace["drag-preview"]["route_preview"]
        self.assertEqual(preview["bounds"], [337, 168, 433, 217])
        self.assertEqual(preview["green_pixels"], 87)
        self.assertIsNone(self.trace["route-accepted"]["route_preview"])
        shown = self.trace["show-patrol-orders"]["route_frames"]
        self.assertEqual([(row["bounds"], row["ink_pixel_count"]) for row in shown],
                         [([336, 168, 433, 217], 61), ([338, 169, 431, 216], 60)])
        for line in (preview, *shown):
            self.assertEqual(line["start_viewport_point"], [432, 216])
            self.assertEqual(line["destination_viewport_point"], [336, 168])
        locations = list(walk_geometry(self.output, ("rectangle", "point")))
        route = [entry for entry in locations if "route_frames" in entry[1]]
        self.assertEqual(len(route), 6)
        self.assertEqual({(entry[3], entry[4]) for entry in route}, {("show-patrol-orders", VIEWPORT_SPACE)})
        tiles = [entry for entry in locations if entry[1][-2:] == ("scout", "tile_xy")]
        self.assertEqual({(entry[3], entry[4]) for entry in tiles},
                         {(stage, MAP_TILE) for stage in self.trace})


if __name__ == "__main__":
    unittest.main()
