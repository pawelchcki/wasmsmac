"""Verify all nine original Alien Crossfire in-game cascades at physical 800×600."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-ingame-menu-viewport.json"
OBSERVATIONS = UI / "observations"
HEADINGS = ("game", "hq", "network", "map", "action", "terraform", "scenario", "edit-map", "help")
COUNTS = (15, 18, 10, 24, 23, 24, 34, 36, 27)
CASCADE_BOUNDS = {
    "game": [139, 193, 363, 405],
    "hq": [139, 211, 367, 465],
    "network": [139, 229, 344, 371],
    "map": [139, 247, 390, 585],
    "action": [139, 265, 361, 589],
    "terraform": [139, 0, 387, 338],
    "scenario": [139, 0, 372, 478],
    "edit-map": [139, 0, 406, 506],
    "help": [139, 0, 361, 380],
}


class CrossfireIngameMenuViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATIONS / "smacx-gog-2.0-crossfire-ingame-menu-viewport.json")
        cls.output = validate_observations(cls.record, suite)[cls.case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        wide, = read_json(OBSERVATIONS / "smacx-gog-2.0-ingame-menu-locations.json")["observations"]
        cls.wide = wide["output"]

    def cascade(self, name):
        return self.trace["map-menu" if name == "map" else name]["menu"]["cascade"]

    def test_two_pinned_originals_keep_all_native_world_actors_and_camera(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_ingame_menu_viewport.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual((self.output["space"], self.output["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(list(self.trace), [point["id"] for point in self.case["input"]["steps"]])
        self.assertEqual(len(self.trace), 16)
        world = self.output["world"]
        self.assertEqual(world, self.wide["world"])
        self.assertEqual([player["id"] for player in world["players"]], list(range(1, 8)))
        for group in ("bases", "units"):
            self.assertEqual(sorted(record["owner"] for record in world[group]), list(range(1, 8)))
        self.assertEqual(self.output["energy_reserves"], dict(zip("1234567", (11, 10, 10, 110, 10, 10, 10))))
        camera = {"zoom_factor": 0, "target_tile_xy": [19, 67], "top_left_tile_xy": [10, 58],
                  "pixels_per_tile_xy": [96, 48], "pixels_per_half_tile_xy": [48, 24], "pixel_origin_xy": [0, 0]}
        for step in self.case["input"]["steps"]:
            point = self.trace[step["id"]]
            self.assertEqual(point["camera"], camera)
            self.assertEqual(point["native_selection"], {"mode": 1, "unit_runtime_id": 0,
                                                        "modal_state": int("cascade" in step)})

    def test_all_nine_headers_switch_cascades_and_keep_root_geometry(self):
        for name in HEADINGS:
            phase = "map-menu" if name == "map" else name
            checkpoint = self.trace[phase]
            root = checkpoint["menu"]
            headers = root["headers"]
            self.assertEqual(tuple(row["id"] for row in headers), HEADINGS)
            self.assertEqual(root["bounds"], [0, 181, 137, 351])
            selected, = [row for row in headers if row["selected"]]
            self.assertEqual(selected["id"], name)
            action = checkpoint["action"]
            self.assertEqual((action["target"], action["kind"]), (name, "click"))
            x, y = action["input_viewport_point"]
            l, t, r, b = selected["bounds"]
            self.assertTrue(l <= x < r and t <= y < b)
            cascade = root["cascade"]
            self.assertEqual(cascade["heading"], name)
            self.assertEqual(cascade["frame_bounds"], CASCADE_BOUNDS[name])
            left, top, right, bottom = cascade["frame_bounds"]
            self.assertEqual(cascade["bounds"], [left, top + 1, right, bottom - 1])
        self.assertIsNone(self.trace["map"]["menu"])
        opening, dismissal = self.trace["menu-open"]["menu"], self.trace["child-dismissed"]["menu"]
        self.assertIsNone(opening["cascade"])
        self.assertIsNone(dismissal["cascade"])
        self.assertEqual([item["id"] for item in dismissal["headers"] if item["selected"]], ["help"])
        self.assertEqual(self.trace["child-dismissed"]["action"], {"key": "Escape"})
        self.assertEqual(self.trace["menu-closed"]["action"], {
            "input_viewport_point": [63, 370], "target": "menu", "kind": "click",
        })
        self.assertIsNone(self.trace["menu-closed"]["menu"])
        self.assertEqual(self.trace["menu-closed"]["hud"], self.trace["map"]["hud"])

    def test_visible_row_inventories_match_larger_original_order_and_compact_shortcuts(self):
        fixes = {("map", 10): "TOGGLE MAP GRID", ("action", 19): 'PLACE UNIT "ON ALERT"',
                 ("terraform", 12): "FARM+SOLAR+ROAD"}
        old = {item["id"]: item["child"] for item in self.wide["trace"] if item["child"]}
        command_count = shortcut_count = 0
        for name, count in zip(HEADINGS, COUNTS, strict=True):
            cascade = self.cascade(name)
            self.assertEqual(cascade["row_pitch_pixels"], 14)
            self.assertEqual(len(cascade["rows"]), count)
            self.assertEqual(self.output["larger_viewport_reference"]["cascade_paints"][name],
                             {"bounds": old[name]["bounds"], "row_pitch_pixels": 20, "row_count": count})
            self.assertEqual([row["index"] for row in cascade["rows"]], list(range(count)))
            for row, wide, text in zip(cascade["rows"], old[name]["rows"],
                                       self.case["input"]["transcript"][name], strict=True):
                if text is None:
                    self.assertTrue(row["separator"])
                    self.assertTrue(wide["separator"])
                else:
                    command_count += 1
                    self.assertEqual(row["label"], fixes.get((name, row["index"]), wide["label"]))
                    self.assertEqual(row["tone"], wide["tone"])
                    self.assertEqual(row["caption_sha256"], text["caption_sha256"])
                    self.assertEqual(row["shortcut"], text["shortcut"])
                    self.assertEqual(row["shortcut_sha256"], text["shortcut_sha256"])
                    self.assertEqual(row["shortcut_bounds"] is not None, text["shortcut"] is not None)
                    shortcut_count += int(row["shortcut"] is not None)
        self.assertEqual((sum(COUNTS), command_count, shortcut_count), (211, 170, 136))

    def test_top_edge_contact_and_genuinely_overflowing_shortcut(self):
        for name in HEADINGS:
            cascade = self.cascade(name)
            self.assertEqual(cascade["viewport_edges"],
                             ["top"] if name in ("terraform", "scenario", "edit-map", "help") else [])
            for row in cascade["rows"]:
                y1, y2 = row["bounds"][1], row["bounds"][3]
                if row.get("separator"):
                    continue
                top, bottom = row["glyph_bounds"][1], row["glyph_bounds"][3]
                self.assertTrue(y1 <= top < bottom <= y2)
                if row["shortcut_bounds"] is not None:
                    top, bottom = row["shortcut_bounds"][1], row["shortcut_bounds"][3]
                    expected = ("terraform", 10) == (name, row["index"])
                    self.assertEqual(row["shortcut_overflows_row"], expected)
                    self.assertTrue(y1 <= top < bottom <= y2 + expected)
        terraform = self.cascade("terraform")["rows"][10]
        self.assertEqual(terraform["label"], "TERRAFORM LEVEL")
        self.assertEqual(terraform["shortcut"], "_")
        self.assertEqual(terraform["shortcut_bounds"], [369, 155, 376, 156])
        self.assertEqual(terraform["bounds"][3], 155)

    def test_help_hovers_change_paint_without_activating_commands(self):
        help_menu = self.cascade("help")
        for phase, index, label, bounds in (
            ("help-index-hover", 0, "INDEX", [139, 1, 361, 15]),
            ("help-concepts-hover", 1, "GENERAL CONCEPTS", [139, 15, 361, 29]),
        ):
            point = self.trace[phase]
            self.assertEqual(point["action"]["kind"], "move")
            self.assertEqual(point["action"]["target"], label)
            row, = [row for row in point["menu"]["cascade"]["rows"] if row.get("selected")]
            self.assertEqual((row["index"], row["label"], row["bounds"], row["tone"]),
                             (index, label, bounds, "highlight"))
            self.assertEqual(row["caption_sha256"], help_menu["rows"][index]["caption_sha256"])
        self.assertEqual(self.trace["hover-cleared"]["menu"]["cascade"], help_menu)
        self.assertEqual(self.trace["hover-cleared"]["action"]["input_viewport_point"], [400, 30])

    def test_location_index_keeps_compact_rectangles_and_larger_reference_separate(self):
        rectangles = list(walk_geometry(self.output, ("rectangle",)))
        counts = {dimension: 0 for dimension in ((800, 600), (1024, 768))}
        for _, path, _, checkpoint, space, bounds in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            width, height = element_metadata(self.output, path, space)["viewport_size"]
            counts[width, height] += 1
            if width == 800:
                self.assertIn(checkpoint, self.trace)
            x1, y1, x2, y2 = bounds
            self.assertTrue(0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height)
        self.assertEqual(counts, {(800, 600): 992, (1024, 768): 9})
