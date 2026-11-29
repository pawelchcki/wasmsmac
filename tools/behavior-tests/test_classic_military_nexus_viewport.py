"""Check original compact Classic Hive Nexus measurements without game assets."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-dogpile-hive-military-nexus-at-800-by-600"
CASES = UI / "cases/classic-military-nexus-viewport.json"
RECORD = UI / "observations/smac-gog-classic-military-nexus-viewport.json"
BASE = UI / "observations/smac-gog-classic-hotseat-dogpile-viewport.json"
WIDE = UI / "observations/smac-gog-classic-military-nexus.json"
ADAPTER = UI / "classic_military_nexus_viewport_original.py"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
ADAPTER_SHA256 = "1d0c21b363e82012604b41a326490d61ba4bec27f592618ced7c28b54ffc2adb"
FINGERPRINT = "8267ccdeb8d37d3bae5e8e172ca2551855b40abfad94b33d17874a4e272acb9e"


class ClassicMilitaryNexusViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.baseline, = validate_observations(
            read_json(BASE), read_json(UI / "cases/classic-hotseat-dogpile-viewport.json")).values()

    def layout(self, phase):
        return self.points[phase]["locations"]

    def elements(self, phase):
        return {element["id"]: element for element in self.layout(phase)["elements"]}

    def rows(self, phase):
        return self.layout(phase)["rows"]

    def selections(self, phase):
        return [row["design"] for row in self.rows(phase) if row["selected"]]

    def test_two_exact_originals_and_frozen_headquarters_inputs(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["kind"], "original-executable")
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["scenario_sha256"], self.baseline["scenario_sha256"])
        self.assertEqual(self.output["prefix"], {
            "observation_sha256": sha256(BASE.read_bytes()).hexdigest(),
            "checkpoints": [point["id"] for point in self.baseline["trace"][:21]],
        })
        self.assertEqual(self.output["wide_nexus"], {
            "observation_sha256": sha256(WIDE.read_bytes()).hexdigest(), "headquarters_row": 12,
        })
        row = self.layout("headquarters")["child"]["rows"][12]
        self.assertEqual(row["label"], "Military Command Nexus")
        self.assertEqual(row["bounds"], [140, 378, 367, 392])
        self.assertEqual(row["glyph_bounds"], [151, 383, 295, 392])
        self.assertEqual(list(self.points), [
            "hive-map-ready", "main-menu", "headquarters", "nexus-open", "probe-selected", "scroll-one", "scroll-late",
            "land", "naval", "air", "non-combat", "all-restored", "select-all", "select-all-late", "select-all-last",
            "select-all-clamped", "selected-tail-up", "map-return",
        ])

    def test_observed_report_rows_and_active_counts_match_native_hive_units(self):
        opening = self.elements("nexus-open")
        self.assertEqual(opening["title"]["label"], "HIVE SECURITY NEXUS")
        self.assertEqual(opening["units"]["bounds"], [78, 41, 722, 335])
        self.assertEqual(opening["select-all"]["bounds"], [564, 432, 787, 452])
        self.assertEqual(opening["close"]["bounds"], [401, 342, 647, 362])
        self.assertEqual([entry["label"] for entry in self.layout("nexus-open")["report_icons"] if entry["selected"]],
                         ["Military Command Nexus"])
        census = {row["design"]: row["counts"] for phase in ("nexus-open", "scroll-late") for row in self.rows(phase)}
        self.assertEqual(len(census), 11)
        actual_units = self.points["hive-map-ready"]["world"]["units"]
        native = Counter(row["name"].upper() for row in actual_units if row["owner"] == 2)
        shown = Counter({name: row["active"]["count"] for name, row in census.items() if row["active"]["count"]})
        self.assertEqual(shown, native)
        self.assertEqual(sum(shown.values()), 24)
        self.assertEqual(census["SCOUT PATROL"]["production"]["count"], 245)
        self.assertEqual(sum(row["production"]["count"] for row in census.values()), 254)
        self.assertEqual(opening["all"]["tally"], [24, 254, 0])
        self.assertTrue(all(row["lost"]["count"] == 0 for row in census.values()))

    def test_scroll_hides_probe_and_filter_roundtrip_restores_focus(self):
        first = self.rows("nexus-open")
        self.assertEqual(self.selections("nexus-open"), [])
        self.assertEqual(self.selections("probe-selected"), ["PROBE TEAM"])
        self.assertEqual(self.rows("probe-selected")[2]["bounds"], [81, 129, 719, 170])
        self.assertEqual([row["design"] for row in self.rows("scroll-one")[:-1]], [row["design"] for row in first[1:]])
        self.assertEqual(self.selections("scroll-one"), ["PROBE TEAM"])
        self.assertEqual(self.selections("scroll-late"), [])
        for stage, names, focus in (
            ("land", ["SCOUT PATROL", "ECM PLASMA GARRISON", "MISSILE INFANTRY", "MISSILE ARTILLERY",
                      "TRAINED MISSILE SPEEDER", "AAA PLASMA GARRISON"], []),
            ("naval", ["AAA MISSILE CRUISER"], []),
            ("air", ["TRAINED MISSILE NEEDLEJET", "MISSILE INTERCEPTOR"], []),
            ("non-combat", ["FORMERS", "PROBE TEAM"], ["PROBE TEAM"]),
        ):
            self.assertEqual([row["design"] for row in self.rows(stage)], names)
            self.assertEqual(self.selections(stage), focus)
            self.assertTrue(self.elements(stage)[stage]["selected"])
            self.assertNotIn("scroll-thumb", self.elements(stage))
        self.assertEqual(self.layout("all-restored"), self.layout("probe-selected"))

    def test_select_all_includes_offscreen_designs_and_down_clamps(self):
        for phase in ("select-all", "select-all-late", "select-all-last", "select-all-clamped", "selected-tail-up"):
            self.assertEqual(self.selections(phase), [row["design"] for row in self.rows(phase)])
        self.assertEqual(len({name for phase in ("select-all", "select-all-late") for name in self.selections(phase)}), 11)
        self.assertEqual(self.selections("select-all-last"), ["AAA PLASMA GARRISON"])
        self.assertEqual(self.layout("select-all-last"), self.layout("select-all-clamped"))
        self.assertEqual(self.selections("selected-tail-up"), ["AAA MISSILE CRUISER", "AAA PLASMA GARRISON"])
        for stage, top in (("nexus-open", 64), ("scroll-one", 84), ("scroll-late", 167),
                           ("select-all-last", 270), ("selected-tail-up", 249)):
            self.assertEqual(self.elements(stage)["scroll-thumb"]["bounds"], [740, top, 758, top + 18])
        self.assertEqual(self.elements("select-all-last")["scroll-down"]["bounds"], [741, 295, 757, 308])

    def test_all_native_players_and_actors_guarded_through_close(self):
        start, = (point for point in self.baseline["trace"] if point["id"] == "hive-map-ready")
        self.assertEqual(self.points["hive-map-ready"], start)
        self.assertEqual((len(start["world"]["players"]), len(start["world"]["bases"]),
                          len(start["world"]["units"]), len(start["world"]["map"]["tiles"])), (7, 21, 64, 2048))
        for stage, point in self.points.items():
            if stage != "hive-map-ready":
                self.assertEqual(point["world_reference"], "hive-map-ready")
        self.assertEqual(self.layout("map-return"), start["locations"])
        self.assertEqual(self.elements("map-return")["mission-year"]["label"], "MISSION YEAR 2251")
        self.assertEqual(self.elements("map-return")["energy"]["label"], "ENERGY: 449")

    def test_location_index_retains_painted_control_and_actor_spaces(self):
        geometry = list(walk_geometry(self.output, ("rectangle", "point")))
        rects = [item for item in geometry if item[0] == "rectangle"]
        self.assertEqual(len(rects), 1277)
        for _, _, _, _, space, (left, top, right, bottom) in rects:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in geometry), 2135)
        self.assertTrue(any(kind == "rectangle" and label == "Roster scroll thumb" and phase == "select-all-last"
                            and bounds == [740, 270, 758, 288] for kind, _, label, phase, _, bounds in geometry))


if __name__ == "__main__":
    unittest.main()
