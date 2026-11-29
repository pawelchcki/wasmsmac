"""Verify original Classic local Recycling Tanks sales across two cities."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-facility-local-sales.json"
OBSERVATION = UI / "observations/smac-gog-classic-facility-local-sales.json"
BULK_CASES = UI / "cases/classic-facility-bulk-sale.json"
BULK_RECORD = UI / "observations/smac-gog-classic-facility-bulk-sale.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
INITIAL = [2, 0, 8, 8, 0, 2]
ONE_LEFT = [2, 0, 8, 0, 0, 2]
BOTH_SOLD = [2, 0, 0, 0, 0, 2]


class ClassicFacilityLocalSalesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.bulk, = validate_observations(read_json(BULK_RECORD), read_json(BULK_CASES)).values()
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.trace = {name: point["locations"] for name, point in cls.points.items()}

    def test_two_fresh_originals_match_the_proven_bulk_cancellation_fixture(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["matched_bulk_checkpoints"], 25)
        self.assertEqual(self.output["world"], self.bulk["world"])
        self.assertEqual(self.bulk["trace"][24]["id"], "offer-canceled")
        self.assertEqual(len(self.points), 12)

    def test_each_original_local_offer_names_one_facility_and_twenty_energy(self):
        first = self.trace["bunker-local-offer"]["market"]
        self.assertEqual(first, self.trace["ironholm-local-offer"]["market"])
        self.assertEqual((first["facility_count"], first["offered_energy"]), (1, 20))
        self.assertEqual(first["amount_glyph"], {"label": "20", "bounds": [589, 235, 602, 246]})
        for city in ("bunker", "ironholm"):
            with self.subTest(city=city):
                context = self.trace[f"{city}-local-focused"]["market"]
                selected = [row["label"] for row in context["choices"] if row["selected"]]
                self.assertEqual(selected, ["SCRAP AND RECYCLE."])
                confirmation = self.trace[f"{city}-sale-focused"]["market"]
                self.assertEqual([row["selected"] for row in confirmation["choices"]], [False, True])

    def test_bunker_sale_keeps_ironholm_tanks_and_second_local_sale_removes_them(self):
        phases = {
            "bunker-local-offer": INITIAL, "bunker-sale-focused": INITIAL,
            "bunker-sold": ONE_LEFT, "ironholm-still-installed": ONE_LEFT,
            "ironholm-local-offer": ONE_LEFT, "ironholm-sale-focused": ONE_LEFT,
            "ironholm-sold": BOTH_SOLD, "map-credited": BOTH_SOLD,
        }
        for phase, flags in phases.items():
            with self.subTest(phase=phase):
                self.assertEqual(self.trace[phase]["native_facility_bytes"], flags)
        self.assertNotIn("recycling_tanks", self.trace["bunker-sold"])
        self.assertEqual(self.trace["ironholm-still-installed"]["recycling_tanks"]["label"], "RECYCLING TANKS")
        self.assertNotIn("recycling_tanks", self.trace["ironholm-sold"])

    def test_final_map_credits_both_sales_during_the_same_turn(self):
        start = self.bulk["trace"][0]["locations"]
        after = self.trace["map-credited"]
        self.assertEqual(start["campaign"]["elements"][0]["label"], "ENERGY: 91")
        self.assertEqual(after["campaign"]["elements"][0]["label"], "ENERGY: 131")
        self.assertEqual([item["label"] for item in after["elements"] if item["id"] == "year"],
                         ["MISSION YEAR 2169"])
        self.assertEqual(after["camera"]["target_tile_xy"], [30, 20])

    def test_all_original_controls_are_indexed_with_amount_and_city_positions(self):
        geometry = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                    for row in walk_geometry(self.output, ("point", "rectangle"))}
        for city, name, tile in (("bunker", "Bunker 118", (30, 20)), ("ironholm", "Ironholm", (23, 21))):
            with self.subTest(city=city):
                amount = ("rectangle", "20", f"{city}-local-offer", VIEWPORT_SPACE, (589, 235, 602, 246))
                point = ("point", name, f"{city}-sold", MAP_TILE, tile)
                self.assertTrue(amount in geometry, amount)
                self.assertTrue(point in geometry, point)
                self.assertEqual(self.points[f"{city}-sold"]["input_viewport_point"], [398, 403])


if __name__ == "__main__":
    unittest.main()
