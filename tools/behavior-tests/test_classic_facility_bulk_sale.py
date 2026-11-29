"""Verify the original Classic two-city Recycling Tanks sale and locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-facility-bulk-sale.json"
OBSERVATION = UI / "observations/smac-gog-classic-facility-bulk-sale.json"
CITY_CASES = UI / "cases/classic-city-cycle-viewport.json"
CITY_RECORD = UI / "observations/smac-gog-classic-city-cycle-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
BASE_FLAGS = [2, 0, 0, 0, 0, 2]
DUAL_FLAGS = [2, 0, 8, 8, 0, 2]


class ClassicFacilityBulkSaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite["cases"]
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.prior, = validate_observations(read_json(CITY_RECORD), read_json(CITY_CASES)).values()
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.locations = {key: row["locations"] for key, row in cls.points.items()}

    def test_fresh_original_reference_world_and_exact_declared_trace(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["matched_city_checkpoints"], 3)
        self.assertEqual(self.output["world"], self.prior["world"])
        self.assertEqual([len(self.output["world"][key]) for key in ("players", "bases", "units")], [7, 6, 9])
        self.assertEqual(list(self.points), [step["id"] for step in self.case["input"]["steps"]])

    def test_original_editor_changes_only_the_two_declared_facility_bits(self):
        d = self.locations
        self.assertEqual(d["stock-map"]["native_facility_bytes"], BASE_FLAGS)
        self.assertEqual(d["bunker-installed"]["native_facility_bytes"], [2, 0, 0, 8, 0, 2])
        self.assertEqual(d["ironholm-installed"]["native_facility_bytes"], DUAL_FLAGS)
        self.assertTrue(d["bunker-installed"]["editor_visible"])
        self.assertTrue(d["ironholm-installed"]["editor_visible"])
        self.assertFalse(d["ordinary-bunker"]["editor_visible"])
        self.assertEqual(d["ordinary-bunker"]["native_facility_bytes"], DUAL_FLAGS)
        for name in ("bunker", "ironholm"):
            with self.subTest(city=name):
                before = d[f"{name}-tanks-focused"]["inventory"]["rows"]
                after = d[f"{name}-tanks-toggled"]["inventory"]["rows"]
                self.assertEqual(before[2]["label"], "RECYCLING TANKS")
                self.assertEqual(before[2]["status"]["label"], "AVAILABLE")
                self.assertEqual(after[2]["status"]["label"], "PRESENT")

    def test_original_offer_and_cancel_preserve_both_targets(self):
        d = self.locations
        first = d["first-offer"]["market"]
        self.assertEqual(first, d["second-offer"]["market"])
        self.assertEqual((first["facility_count"], first["offered_energy"]), (2, 40))
        self.assertEqual([row["selected"] for row in first["choices"]], [True, False])
        self.assertEqual(d["offer-canceled"]["native_facility_bytes"], DUAL_FLAGS)
        self.assertEqual(d["offer-canceled"]["recycling_tanks"], d["ordinary-bunker"]["recycling_tanks"])
        choice = d["first-all-focused"]["market"]["choices"][3]
        self.assertTrue(choice["selected"])
        self.assertEqual(choice["label"], "SCRAP AND RECYCLE RECYCLING TANKS AT ALL BASES.")

    def test_actual_confirm_clears_both_tanks_and_credits_40(self):
        d = self.locations
        self.assertEqual([row["selected"] for row in d["sale-focused"]["market"]["choices"]], [False, True])
        for name, tile in (("bunker-sold", [30, 20]), ("ironholm-sold", [23, 21])):
            with self.subTest(city=name):
                self.assertEqual(d[name]["native_facility_bytes"], BASE_FLAGS)
                self.assertEqual(d[name]["city"]["tile_xy"], tile)
                self.assertNotIn("recycling_tanks", d[name])
                self.assertFalse(d[name]["editor_visible"])
        self.assertEqual(d["map-credited"]["native_facility_bytes"], BASE_FLAGS)
        before, after = [d[phase]["campaign"]["elements"][0]["label"] for phase in ("stock-map", "map-credited")]
        self.assertEqual((before, after), ("ENERGY: 91", "ENERGY: 131"))
        self.assertEqual(d["map-credited"]["camera"]["target_tile_xy"], [30, 20])

    def test_original_buttons_and_target_locations_are_queryable(self):
        d = self.locations
        market = d["sale-focused"]["market"]
        self.assertEqual(market["ok"]["bounds"], [153, 393, 644, 413])
        self.assertEqual(self.points["bunker-sold"]["input_viewport_point"], [398, 403])
        result = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                  for row in walk_geometry(self.output, ("point", "rectangle"))}
        self.assertIn(("rectangle", "RECYCLING TANKS", "ordinary-bunker", VIEWPORT_SPACE, (608, 61, 685, 70)), result)
        self.assertIn(("rectangle", "Energy offer line", "first-offer", VIEWPORT_SPACE, (356, 235, 483, 249)), result)
        self.assertIn(("point", "Ironholm", "ironholm-sold", MAP_TILE, (23, 21)), result)


if __name__ == "__main__":
    unittest.main()
