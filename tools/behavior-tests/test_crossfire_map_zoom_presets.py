"""Verify actual compact Standard and Full Zoom commands in original Alien Crossfire."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import NATIVE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-map-zoom-presets.json"
OBSERVATIONS = UI / "observations"
SURFACE = [556, 432, 795, 551]
HOME_FRAME = [615, 518, 723, 545]
PRESETS = (
    ("standard-in", "standard-zoom-in", [198, 311]),
    ("standard-out", "standard-zoom-out", [202, 325]),
    ("full-in", "full-zoom-in", [183, 339]),
    ("full-out", "full-zoom-out", [187, 353]),
    ("standard-in-restore", "standard-zoom-in", [198, 311]),
)


class CrossfireMapZoomPresetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATIONS / "smacx-gog-2.0-crossfire-map-zoom-presets.json")
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        relative, = read_json(OBSERVATIONS / "smacx-gog-2.0-crossfire-map-zoom.json")["observations"]
        cls.relative = relative["output"]

    def test_two_fresh_originals_keep_all_native_actor_and_treasury_state(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_map_zoom_presets.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual((self.output["space"], self.output["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(len(self.trace), 13)
        self.assertEqual(list(self.trace), [step["id"] for step in self.case["input"]["steps"]])
        world = self.output["world"]
        self.assertEqual(world, self.relative["world"])
        self.assertEqual(self.output["energy_reserves"], self.relative["energy_reserves"])
        self.assertEqual([player["id"] for player in world["players"]], list(range(1, 8)))
        for field in ("bases", "units"):
            self.assertEqual(sorted(actor["owner"] for actor in world[field]), list(range(1, 8)))

    def test_all_actual_preset_clicks_close_only_the_child_menu(self):
        original_cascade = next(point["menu"] for point in self.relative["trace"] if point["id"] == "map-menu")
        identities = list(self.trace)
        for phase, target, click in PRESETS:
            with self.subTest(phase=phase):
                chosen = self.trace[phase]
                previous = self.trace[identities[identities.index(phase) - 1]]
                self.assertEqual(previous["menu"], original_cascade)
                self.assertEqual(previous["native_selection"], {"mode": 1, "unit_runtime_id": 0, "modal_state": 1})
                row, = [row for row in previous["menu"]["cascade"]["rows"] if row.get("id") == target]
                self.assertEqual(chosen["action"], {"input_viewport_point": click, "target": target})
                left, top, right, bottom = row["glyph_bounds"]
                self.assertTrue(left <= click[0] < right and top <= click[1] < bottom)
                self.assertEqual(chosen["native_selection"], {"mode": 1, "unit_runtime_id": 0, "modal_state": 0})
                self.assertIsNone(chosen["menu"]["cascade"])
                self.assertEqual(len(chosen["menu"]["headers"]), 9)
                self.assertFalse(any(header["selected"] for header in chosen["menu"]["headers"]))
        self.assertEqual(self.trace["menu-closed"]["action"], {"input_viewport_point": [63, 370], "target": "menu"})
        self.assertIsNone(self.trace["menu-closed"]["menu"])

    def test_native_camera_pitch_and_origin_for_all_preset_levels(self):
        expected = {
            0: ([96, 48], [10, 58], [0, 0]),
            -6: ([64, 32], [6, 54], [0, 0]),
            16: ([200, 100], [14, 62], [0, 0]),
            -14: ([8, 4], [38, 4], [320, 113]),
        }
        for step in self.case["input"]["steps"]:
            with self.subTest(phase=step["id"]):
                camera = self.trace[step["id"]]["camera"]
                level = step["zoom"]
                self.assertEqual(camera["zoom_factor"], level)
                self.assertEqual(camera["target_tile_xy"], [19, 67])
                self.assertEqual((camera["pixels_per_tile_xy"], camera["top_left_tile_xy"],
                                  camera["pixel_origin_xy"]), expected[level])
                self.assertEqual(camera["pixels_per_half_tile_xy"], [n // 2 for n in camera["pixels_per_tile_xy"]])
        start = self.trace["map"]["camera"]
        for phase in ("standard-in", "standard-in-restore", "menu-closed"):
            self.assertEqual(self.trace[phase]["camera"], start)

    def test_far_zoom_uses_finite_grid_and_marker_and_normal_zoom_restores_paint(self):
        home = self.trace["map"]["scene"]
        for point in self.trace.values():
            scene = point["scene"]
            if scene is None:
                continue
            for key in ("base_label", "scout_highlight"):
                self.assertEqual(scene[key]["id"], home[key]["id"])
                self.assertEqual(scene[key]["tile_xy"], [19, 67])
                self.assertEqual(scene[key]["tile_offset_bytes"], 59356)
            self.assertEqual(scene["hud"]["hud_anchor"]["label"], "(19, 67)")
        for phase, name, scout, terrain, clipped in (
            ("map", [392, 235, 473, 246], [423, 177, 436, 204], [242, 121, 624, 312], False),
            ("standard-out", [381, 221, 451, 230], [408, 181, 417, 195], [290, 145, 544, 272], False),
            ("full-in", [460, 288, 541, 299], [478, 167, 505, 223], [142, 51, 800, 342], True),
            ("full-out", None, None, [390, 232, 420, 247], False),
        ):
            scene = self.trace[phase]["scene"]
            self.assertEqual(scene["base_label"]["bounds"], name)
            self.assertEqual(scene["scout_highlight"]["bounds"], scout)
            self.assertEqual((scene["terrain"]["bounds"], scene["terrain"]["clipped"]), (terrain, clipped))
        far = self.trace["full-out"]["scene"]
        self.assertFalse(far["base_label"]["visible"])
        self.assertFalse(far["scout_highlight"]["visible"])
        self.assertIsNone(far["production_label"])
        self.assertEqual(far["zoomed_out_grid"]["bounds"], [316, 111, 481, 266])
        self.assertEqual(far["zoomed_out_marker"]["bounds"], [404, 236, 408, 240])
        for phase in ("standard-in", "standard-in-restore", "menu-closed"):
            self.assertEqual(self.trace[phase]["scene"], home)

    def test_world_map_overlay_refreshes_even_when_standard_in_keeps_zoom(self):
        self.assertEqual(self.trace["map"]["camera"], self.trace["standard-in"]["camera"])
        self.assertIsNone(self.trace["map"]["world_map"]["frame_bounds"])
        for phase, bounds in (
            ("standard-in", HOME_FRAME), ("standard-out", [591, 512, 747, 549]),
            ("full-in", [639, 524, 693, 539]), ("full-out", None), ("standard-in-restore", HOME_FRAME),
        ):
            self.assertEqual(self.trace[phase]["world_map"]["frame_bounds"], bounds)
        for step in self.case["input"]["steps"]:
            observed = self.trace[step["id"]]["world_map"]
            self.assertEqual(observed["native_bounds"], SURFACE)
            self.assertEqual(observed["terrain_bounds"], [640, 530, 687, 541])
            self.assertEqual(observed["frame_bounds"] is not None, step["overview"])

    def test_all_measured_viewport_and_native_rectangles_have_declared_spaces(self):
        all_rectangles = list(walk_geometry(self.output, ("rectangle",)))
        viewport = [item for item in all_rectangles if item[4] == VIEWPORT_SPACE]
        native = [item for item in all_rectangles if item[4] == NATIVE]
        self.assertEqual((len(viewport), len(native), len(all_rectangles)), (642, 13, 655))
        for _, _, _, phase, _, (x1, y1, x2, y2) in viewport:
            self.assertIn(phase, self.trace)
            self.assertTrue(0 <= x1 < x2 <= 800 and 0 <= y1 < y2 <= 600)
