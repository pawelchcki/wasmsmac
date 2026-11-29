"""Verify the original Classic same-city sale restriction in both orders."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-facility-sale-limit.json"
OBSERVATION = UI / "observations/smac-gog-classic-facility-sale-limit.json"
BULK_CASES = UI / "cases/classic-facility-bulk-sale.json"
BULK_RECORD = UI / "observations/smac-gog-classic-facility-bulk-sale.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
TANKS, COMMONS = "RECYCLING TANKS", "RECREATION COMMONS"


class ClassicFacilitySaleLimitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.results = validate_observations(cls.record, cls.suite)
        cls.bulk, = validate_observations(read_json(BULK_RECORD), read_json(BULK_CASES)).values()
        cls.by_first = {item["input"]["sale_order"][0]: cls.results[item["id"]] for item in cls.suite["cases"]}

    def locations(self, first):
        return {row["id"]: row["locations"] for row in self.by_first[first]["trace"]}

    def test_two_fresh_originals_match_in_each_order_and_guard_the_source(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(set(self.by_first), {TANKS, COMMONS})
        for case in self.suite["cases"]:
            result = self.results[case["id"]]
            self.assertEqual(result["world"], self.bulk["world"])
            self.assertEqual(result["size"], [800, 600])
            self.assertEqual(result["source"]["matched_bulk_checkpoints"], 11)
            self.assertEqual([row["id"] for row in result["trace"]],
                             [phase["id"] for phase in case["input"]["steps"]])
            self.assertEqual(len(result["trace"]), 19)

    def test_each_first_local_sale_removes_only_its_facility_for_twenty_energy(self):
        for first, remaining, mask, amount_bounds in (
            (TANKS, COMMONS, 64, [589, 235, 602, 246]),
            (COMMONS, TANKS, 8, [375, 252, 388, 263]),
        ):
            with self.subTest(first=first):
                trace = self.locations(first)
                self.assertEqual(set(trace["ordinary-bunker"]["facilities"]), {TANKS, COMMONS})
                self.assertFalse(trace["ordinary-bunker"]["editor_visible"])
                offer = trace["first-offer"]["market"]
                self.assertEqual((offer["facility_count"], offer["offered_energy"]), (1, 20))
                self.assertEqual(offer["amount_glyph"]["bounds"], amount_bounds)
                self.assertEqual(trace["first-sold"]["native_facility_bytes"], [2, 0, 0, mask, 0, 2])
                self.assertEqual(set(trace["first-sold"]["facilities"]), {remaining})

    def test_the_original_refuses_the_second_local_sale_in_both_orders(self):
        tanks_first, commons_first = self.locations(TANKS), self.locations(COMMONS)
        first_notice = tanks_first["second-refused"]["notice"]
        self.assertEqual(first_notice, commons_first["second-refused"]["notice"])
        self.assertEqual(first_notice["sales_per_base_turn"], 1)
        self.assertEqual(first_notice["body_lines"][0]["bounds"], [357, 242, 629, 256])
        for first, other in ((TANKS, COMMONS), (COMMONS, TANKS)):
            with self.subTest(first=first):
                trace = self.locations(first)
                self.assertEqual(trace["second-local-focused"]["market"]["title"]["label"], f"FACILITY {other}")
                self.assertEqual(trace["second-refused"]["native_facility_bytes"], trace["first-sold"]["native_facility_bytes"])
                self.assertEqual(trace["notice-dismissed"]["facilities"], trace["first-sold"]["facilities"])
                self.assertEqual(trace["map-credited"]["campaign"]["elements"][0]["label"], "ENERGY: 111")
                year, = [row["label"] for row in trace["map-credited"]["elements"] if row["id"] == "year"]
                self.assertEqual(year, "MISSION YEAR 2169")

    def test_both_original_denials_have_measured_viewport_controls(self):
        required = ("rectangle", "One-facility limit", "second-refused", VIEWPORT_SPACE, (357, 242, 629, 256))
        for first, result in self.by_first.items():
            with self.subTest(first=first):
                geometry = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                            for row in walk_geometry(result, ("rectangle",))}
                self.assertTrue(required in geometry, required)
                dismissed = next(row for row in result["trace"] if row["id"] == "notice-dismissed")
                self.assertEqual(dismissed["input_viewport_point"], [399, 379])


if __name__ == "__main__":
    unittest.main()
