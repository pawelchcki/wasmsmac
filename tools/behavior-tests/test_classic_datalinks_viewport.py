"""Check original Classic 800×600 Datalinks evidence without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-conquer-planetary-datalinks-at-800-by-600"
CASES = UI / "cases/classic-datalinks-viewport.json"
RECORD = UI / "observations/smac-gog-classic-datalinks-viewport.json"
PREFIX = UI / "observations/smac-gog-classic-reports-viewport.json"
ADAPTER = UI / "classic_datalinks_viewport_original.py"
ADAPTER_SHA256 = "32980d4a2d32239d13a645213b852124c4a5ccb9c17d90ffe4be5a7d78736b4d"
FINGERPRINT = "510e145d16508b6959d0ca6735b9e4b3177994005d3613a0bc8a99fff0b96e44"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicDatalinksViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.prefix, = validate_observations(read_json(PREFIX), read_json(UI / "cases/classic-reports-viewport.json")).values()

    def paint(self, phase):
        return self.points[phase]["locations"]

    def test_repeat_binding_and_frozen_original_headquarters_prefix(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["headquarters_prefix"], {
            "observation_sha256": sha256(PREFIX.read_bytes()).hexdigest(),
            "checkpoints": ["map-loaded", "menu", "hq-menu"],
        })
        self.assertEqual(self.output["trace"][:3], self.prefix["trace"][:3])
        self.assertEqual(list(self.points), [
            "map-loaded", "menu", "hq-menu", "all-categories", "tech-advances", "fusion-power", "tech-back",
            "tech-scrolled", "tech-scroll-restored", "zone-back", "probe-team", "probe-back", "exit-map",
        ])

    def test_every_painted_category_and_current_library_selection(self):
        pages = (
            ("all-categories", "ALL CATEGORIES", None, "'COPTER"),
            ("tech-advances", "TECH ADVANCES", 0, "ADV. ECOLOGICAL ENGINEERING"),
            ("fusion-power", "TECH ADVANCES", 19, "BIOMACHINERY"),
            ("tech-back", "TECH ADVANCES", 0, "ADV. ECOLOGICAL ENGINEERING"),
            ("tech-scrolled", "TECH ADVANCES", None, "ADVANCED MILITARY ALGORITHMS"),
            ("tech-scroll-restored", "TECH ADVANCES", 0, "ADV. ECOLOGICAL ENGINEERING"),
            ("zone-back", "BASIC CONCEPTS", 19, "MONOLITHS"),
            ("probe-team", "BASIC UNIT TYPES", 6, "ALIEN ARTIFACT"),
            ("probe-back", "BASIC CONCEPTS", 19, "MONOLITHS"),
        )
        expected_labels = [
            "BASIC CONCEPTS", "ADVANCED CONCEPTS", "ALL CATEGORIES", "BASIC UNIT TYPES",
            "CHASSIS TYPES", "REACTOR TYPES", "WEAPONS AND MODULES", "ARMOR TYPES",
            "FACTION PROFILES", "TECH ADVANCES", "SOCIETY EFFECTS", "SOCIETY MODELS",
            "SECRET PROJECTS", "BASE FACILITIES", "TERRAFORMING", "SPECIAL ABILITIES",
        ]
        for phase, category, selected, first in pages:
            locations = self.paint(phase)
            buttons = locations["category_controls"]
            self.assertEqual([button["label"] for button in buttons], expected_labels)
            self.assertEqual([button["label"] for button in buttons if button["selected"]], [category])
            library = locations["library"]
            self.assertEqual(library["title"]["label"], category)
            self.assertEqual(library["rows"][0]["label"], first)
            self.assertEqual([row["visible_index"] for row in library["rows"] if row["selected"]],
                             [] if selected is None else [selected])
            self.assertEqual(len(library["rows"]), 13 if category == "BASIC UNIT TYPES" else 20)
            self.assertEqual(locations["quotation"]["bounds"], [261, 409, 540, 578])

    def test_actual_technology_link_and_back_restore_list_and_diagram(self):
        technology = self.paint("tech-advances")
        diagram = technology["article"]["diagram"]
        self.assertEqual(diagram["card_bounds"], [416, 115, 592, 259])
        self.assertEqual(diagram["links"][0]["label"], "FUSION POWER")
        self.assertEqual(diagram["links"][0]["bounds"], [247, 141, 397, 181])
        self.assertEqual(len(diagram["links"]), 3)
        destination = self.paint("fusion-power")
        self.assertEqual(destination["article"]["title"]["label"], "FUSION POWER")
        self.assertEqual(destination["library"]["rows"][-1]["label"], "FUSION POWER")
        selected = destination["article"]["diagram"]
        self.assertEqual(selected["card_highlight_bounds"], [416, 111, 592, 263])
        self.assertEqual(len(selected["links"]), 4)
        self.assertTrue(selected["links"][0]["highlighted"])
        self.assertEqual(selected["links"][0]["highlight_bounds"], [244, 138, 400, 184])
        self.assertEqual(destination["footer"]["back"]["bounds"], [152, 334, 398, 354])
        self.assertEqual(self.paint("tech-back"), technology)

    def test_library_scroll_advances_one_visible_row_without_changing_article(self):
        initial = self.paint("tech-advances")
        scrolled = self.paint("tech-scrolled")
        self.assertEqual(scrolled["article"], initial["article"])
        self.assertEqual(scrolled["quotation"], initial["quotation"])
        self.assertEqual([row["label"] for row in scrolled["library"]["rows"][:-1]],
                         [row["label"] for row in initial["library"]["rows"][1:]])
        self.assertEqual(scrolled["library"]["rows"][-1]["label"], "DOCTRINE: INITIATIVE")
        self.assertEqual([row["bounds"] for row in scrolled["library"]["scrollbar"]],
                         [[209, 36, 225, 50], [208, 56, 226, 74], [209, 302, 225, 315]])
        self.assertEqual(self.paint("tech-scroll-restored"), initial)

    def test_inline_probe_team_and_history_category_selection(self):
        initial = self.paint("all-categories")
        returned = self.paint("zone-back")
        self.assertEqual(initial["article"], returned["article"])
        self.assertEqual(returned["library"]["title"]["label"], "BASIC CONCEPTS")
        self.assertEqual(returned["library"]["rows"][-1]["label"], "ZONE OF CONTROL")
        self.assertEqual(returned["article"]["inline_links"][0]["label"], "PROBE TEAMS")
        self.assertEqual(returned["article"]["inline_links"][0]["bounds"], [251, 168, 338, 179])
        probe = self.paint("probe-team")
        self.assertEqual(probe["article"]["title"]["label"], "PROBE TEAM")
        self.assertEqual(probe["article"]["illustration_bounds"], [285, 70, 337, 121])
        self.assertEqual(probe["library"]["scrollbar"], [])
        self.assertEqual([row["bounds"] for row in probe["article"]["scrollbar"]],
                         [[746, 192, 762, 206], [745, 210, 763, 228], [746, 299, 762, 312]])
        self.assertEqual(probe["article"]["inline_links"][0]["label"], "PLANETARY NETWORKS")
        self.assertEqual(self.paint("probe-back"), returned)
        self.assertEqual(returned["footer"]["exit"]["bounds"], [402, 334, 648, 354])

    def test_every_native_actor_and_map_readout_survive_the_route(self):
        first = self.points["map-loaded"]["world"]
        self.assertEqual((len(first["players"]), len(first["bases"]), len(first["units"]),
                          len(first["focus_tiles"])), (7, 6, 9, 3))
        for phase in self.points.values():
            self.assertEqual(phase["world"], first)
        self.assertEqual(self.output["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "executable_sha256": CLASSIC,
            "launch_checkpoints": 7, "save_checkpoints": 5, "bytes_preserved": True,
        })
        initial, returned = ({item["id"]: item for item in self.paint(phase)["elements"]}
                             for phase in ("map-loaded", "exit-map"))
        self.assertEqual(initial.pop("minimap-water")["bounds"], [655, 472, 715, 503])
        self.assertEqual(returned.pop("minimap-water")["bounds"], [656, 472, 715, 502])
        self.assertEqual(returned, initial)

    def test_index_preserves_graph_list_and_native_locations(self):
        geometry = list(walk_geometry(self.output, ("rectangle", "point")))
        rectangles = [row for row in geometry if row[0] == "rectangle"]
        self.assertEqual(len(rectangles), 1075)
        for _, _, _, _, space, (left, top, right, bottom) in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in geometry), 234)
        self.assertTrue(any(kind == "rectangle" and label == "PROBE TEAMS" and checkpoint == "zone-back"
                            and bounds == [251, 168, 338, 179]
                            for kind, _, label, checkpoint, _, bounds in geometry))


if __name__ == "__main__":
    unittest.main()
