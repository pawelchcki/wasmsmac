"""Check the original authored Foil's refusal and offshore founding offline."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = UI / "cases/design-workshop-sea-colony.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-sea-colony.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
NAME = "Garden of the Deep"


class WorkshopSeaColonyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.document = read_json(CASE), read_json(RECORD)
        cls.case, = suite["cases"]
        cls.output = validate_observations(cls.document, suite)[cls.case["id"]]
        cls.trace = {row["id"]: row for row in cls.output["trace"]}

    def elements(self, stage):
        return {row["id"]: row for row in self.trace[stage]["locations"]["elements"]}

    def test_pinned_source_and_original_same_named_armored_design(self):
        ref = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual((ref["contract"], ref["executable_sha256"]), ("ui.workshop_sea_colony_founding.v1", ORIGINAL))
        self.assertEqual(ref["map_sha256"], "5d65f2340473c37369dcb9dbaad7c6ffe51fe8e48b450f594a7dd6c7fd61341c")
        self.assertEqual(ref["gaian_source"]["overridden_sha256"],
                         "c8e380ce58e9fe353100e2ccf475137f9fc60ac62a54336872b07ef58c669f49")
        trace = self.trace
        opening = trace["initial"]
        self.assertEqual(opening["world"]["players"][0]["owned_tech_ids"], [1, 6, 36])
        self.assertEqual(self.output["coast"]["shallow_tile_count"], 31)
        self.assertEqual([trace[k]["readouts"]["cost_minerals"] for k in
                          ("open-workshop", "choose-synthmetal", "apply-sea-colony")], [56, 64, 64])
        armor = self.elements("open-armor")["cell-0-1"]
        self.assertEqual((armor["label"], armor["bounds"]), ("SYNTHMETAL ARMOR", [351, 172, 456, 263]))
        stock = next(row for row in opening["prototypes"] if row["slot"] == 67)
        self.assertEqual((stock["name"], stock["weapon_id"], stock["chassis_id"], stock["armor_id"], stock["stored_cost"]),
                         ("Sea Colony Pod", 17, 3, 0, 7))
        prepared = {row["slot"]: row for row in trace["apply-sea-colony"]["prototypes"]}
        self.assertEqual(prepared[67], stock)
        self.assertEqual(prepared[68], dict(stock, slot=68, armor_id=1, stored_cost=8, prototyped=True))
        rows = self.elements("focus-authored-pod")
        self.assertEqual([(rows[f"create-option-{i}"]["label"], rows[f"create-option-{i}"]["selected"])
                          for i in (4, 5)], [("SEA COLONY POD", False), ("SEA COLONY POD", True)])
        actor = trace["place-authored-pod"]["world"]["units"][-1]
        self.assertEqual((actor["runtime_id"], actor["owner"], actor["prototype_id"], actor["home_base_id"],
                          actor["x"], actor["y"]), (7, 1, 68, 0, 19, 67))

    def test_shelf_movement_and_real_adjacent_refusal(self):
        trace = self.trace
        near, refusal, far = [trace[k] for k in ("launch-near", "attempt-adjacent-base", "launch-offshore")]
        for row, x, spent in ((near, 21, 3), (refusal, 21, 3), (far, 23, 6)):
            unit = row["world"]["units"][-1]
            self.assertEqual((unit["runtime_id"], unit["x"], unit["y"], unit["movement_spent"]), (7, x, 67, spent))
            tile = next(tile for tile in row["route_tiles"] if tile["xy"] == [x, 67])
            self.assertEqual((tile["contour"], tile["region"], tile["base_present"], tile["vehicle_present"]),
                             (50, 65, False, True))
            self.assertEqual(row["editor"], {"active": False, "used": True})
        for key in ("world", "route_tiles", "cities", "production", "energy", "map_selection", "diplomacy"):
            self.assertEqual(refusal[key], near[key])
        self.assertEqual((refusal["modal_state"], len(refusal["world"]["bases"])), (0, 7))
        notice = self.elements("attempt-adjacent-base")["adjacent-warning"]
        self.assertEqual((notice["label"], notice["bounds"]),
                         ("BASES CANNOT BE BUILT ADJACENT TO EACH OTHER.", [385, 528, 638, 539]))
        self.assertEqual(self.elements("launch-near")["depth"]["label"], "DEPTH: 488M")
        self.assertEqual(self.elements("launch-offshore")["depth"]["label"], "DEPTH: 462M")

    def test_cancel_then_found_consumes_pod_and_installs_offshore_city(self):
        trace = self.trace
        named, canceled, reopened, founded = [trace[k] for k in
                                             ("open-found-name", "cancel-found-name", "reopen-found-name", "confirm-sea-base")]
        for key in ("world", "route_tiles", "cities", "production", "energy", "map_selection"):
            self.assertEqual(named[key], canceled[key])
            self.assertEqual(named[key], reopened[key])
        self.assertEqual(named["locations"], reopened["locations"])
        self.assertEqual(named["readouts"]["value"], NAME.upper())
        self.assertEqual(self.elements("open-found-name")["name-selection"]["bounds"], [323, 294, 454, 314])
        self.assertEqual(self.elements("open-found-name")["cancel"]["bounds"], [514, 334, 751, 354])
        self.assertEqual(self.elements("reopen-found-name")["ok"]["bounds"], [271, 334, 508, 354])
        self.assertEqual(founded["world"]["units"], reopened["world"]["units"][:-1])
        self.assertEqual(founded["map_selection"], {"mode": 1, "unit_runtime_id": -1})
        base = founded["world"]["bases"][-1]
        self.assertEqual((base["runtime_id"], base["owner"], base["x"], base["y"], base["population"], base["workers"],
                          base["raw_minerals"], base["project_id"]), (7, 1, 23, 67, 1, 1, 10, 64))
        self.assertEqual(founded["cities"][-1], {"id": 7, "name": NAME, "owner": 1, "current": 64, "waiting": []})
        self.assertEqual(founded["production"][-1]["facility_ids"], [26])
        self.assertEqual((founded["route_tiles"][2]["base_present"], founded["route_tiles"][2]["vehicle_present"]),
                         (True, False))
        self.assertEqual(self.elements("confirm-sea-base")["founding-headline"]["bounds"], [257, 132, 744, 143])
        self.assertEqual(trace["dismiss-founding"]["readouts"]["control"], "CLOSE")
        self.assertEqual(trace["close-monument-gallery"]["readouts"]["notice"], "GARDEN OF THE DEEP FOUNDED IN 2101.")
        self.assertEqual(self.elements("acknowledge-founding")["pressure-dome"]["bounds"], [720, 126, 806, 135])
        self.assertEqual(self.elements("close-founded-city")["offshore-city-label"]["bounds"], [668, 331, 773, 342])
        for key in ("world", "route_tiles", "cities", "production", "prototypes"):
            self.assertEqual(trace["close-founded-city"][key], founded[key])

    def test_all_seven_factions_map_and_viewport_anchors(self):
        trace, output = self.trace, self.output
        opening = trace["initial"]
        self.assertEqual([row["id"] for row in opening["world"]["players"]], list(range(1, 8)))
        self.assertEqual(output["viewport_size"], [1024, 768])
        steps = self.case["input"]["steps"]
        self.assertEqual(list(trace), [step["id"] for step in steps])
        last = {}
        for step in steps:
            row = trace[step["id"]]
            self.assertEqual(row["input"], step["input"])
            self.assertEqual(row["world"]["players"], opening["world"]["players"])
            self.assertEqual(row["world"]["units"][:7], opening["world"]["units"])
            self.assertEqual(row["world"]["bases"][:7], opening["world"]["bases"])
            self.assertEqual(row["production"][:7], opening["production"])
            self.assertEqual(row["diplomacy"]["relationships"], opening["diplomacy"]["relationships"])
            self.assertEqual(row["energy"], opening["energy"])
            if "target" in step:
                x, y = step["input"]
                left, top, right, bottom = last[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
            last = self.elements(step["id"])
            self.assertEqual(len(last), len(row["locations"]["elements"]))
            for item in last.values():
                x1, y1, x2, y2 = item["bounds"]
                self.assertTrue(0 <= x1 < x2 <= 1024 and 0 <= y1 < y2 <= 768)
                self.assertIn(item["parent"], {None, *last})
        index = list(walk_geometry(output, ("point", "rectangle")))
        for key, x in (("capital", 528), ("refusal", 624), ("founding", 720)):
            points = [entry for entry in index if entry[1][-1] == f"{key}_viewport_point"]
            self.assertEqual(len(points), len(steps))
            for _, path, _, _, space, position in points:
                self.assertEqual((space, position), (VIEWPORT_SPACE, [x, 312]))
                self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768])
        rectangles = [row for row in index if row[0] == "rectangle" and row[4] == VIEWPORT_SPACE]
        native_points = [row for row in index if row[0] == "point" and row[4] == MAP_TILE]
        self.assertEqual(len(rectangles), 621)
        self.assertEqual(len(native_points), 618)
        for tile in ([19, 67], [21, 67], [23, 67]):
            self.assertTrue(any(row[5] == tile for row in native_points))


if __name__ == "__main__":
    unittest.main()
