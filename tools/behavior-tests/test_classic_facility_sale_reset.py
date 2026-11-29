"""Verify the original Classic local facility sale allowance after End Turn."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / "ui"
CASES = UI / "cases/classic-facility-sale-reset.json"
OBSERVATION = UI / "observations/smac-gog-classic-facility-sale-reset.json"
LIMIT_CASES = UI / "cases/classic-facility-sale-limit.json"
LIMIT_RECORD = UI / "observations/smac-gog-classic-facility-sale-limit.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
COMMONS = "RECREATION COMMONS"


class ClassicFacilitySaleResetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.prefix = validate_observations(read_json(LIMIT_RECORD),
                                            read_json(LIMIT_CASES))[cls.output["source"]["case"]]
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.locations = {phase: point["locations"] for phase, point in cls.points.items()}

    def test_two_fresh_originals_match_the_exact_denied_prior_year(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["engine_version"], "wine-11.20")
        self.assertEqual(self.output["size"], [800, 600])
        self.assertEqual(self.output["source"]["matched_limit_checkpoints"], 19)
        self.assertEqual(self.points["before-year"]["world"], self.prefix["world"])
        self.assertEqual(self.output["rng_readback"], {"crt": 1, "game": 1})

    def test_actual_end_turn_preserves_the_remaining_facility_into_new_year(self):
        before, focused, after = (self.locations[phase] for phase in ("before-year", "end-turn-focused", "year-advanced"))
        self.assertEqual(focused["selected"], "yes")
        for phase in (before, focused, after):
            self.assertEqual(phase["native_facility_bytes"], [2, 0, 0, 64, 0, 2])
        for phase, year, energy in ((before, 2169, 111), (after, 2170, 111)):
            labels = {row["id"]: row["label"] for row in phase["elements"]}
            self.assertEqual((labels["year"], labels["energy"]), (f"MISSION YEAR {year}", f"ENERGY: {energy}"))
        world = self.points["year-advanced"]["world"]
        self.assertEqual([row["slot"] for row in world["players"]], list(range(1, 8)))

    def test_original_commons_offer_and_same_city_sale_are_enabled_after_the_boundary(self):
        reopened = self.locations["renewed-bunker"]
        self.assertEqual(reopened["city"]["tile_xy"], [30, 20])
        self.assertEqual(set(reopened["facilities"]), {COMMONS})
        offer = self.locations["commons-offer"]["market"]
        self.assertEqual((offer["facility_count"], offer["offered_energy"]), (1, 20))
        self.assertEqual(offer["amount_glyph"]["bounds"], [375, 252, 388, 263])
        sold = self.locations["commons-sold"]
        self.assertEqual(sold["facilities"], {})
        self.assertEqual(sold["native_facility_bytes"], [2, 0, 0, 0, 0, 2])
        labels = {row["id"]: row["label"] for row in self.locations["map-credited"]["elements"]}
        self.assertEqual((labels["year"], labels["energy"]), ("MISSION YEAR 2170", "ENERGY: 131"))

    def test_sale_preserves_every_new_year_actor_and_waypoint(self):
        starting = self.points["year-advanced"]
        for view in ("renewed-bunker", "commons-offer", "commons-sold", "map-credited"):
            point = self.points[view]
            for key in ("world", "waypoints", "tiles"):
                self.assertEqual(point[key], starting[key])

    def test_original_year_confirmation_and_city_locations_are_queryable(self):
        geometry = {(row[0], row[2], row[3], row[4], tuple(row[5]))
                    for row in walk_geometry(self.output, ("point", "rectangle"))}
        marker = ("rectangle", "20", "commons-offer", VIEWPORT_SPACE, (375, 252, 388, 263))
        city = ("point", "Bunker 118", "renewed-bunker", MAP_TILE, (30, 20))
        self.assertTrue(marker in geometry, marker)
        self.assertTrue(city in geometry, city)
        self.assertEqual(self.points["commons-sold"]["input_viewport_point"], [398, 403])


if __name__ == "__main__":
    unittest.main()
