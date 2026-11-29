"""Validate the repeat-verified original Tidal Harness route offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import CAMERA_PIXEL, MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-tidal-harness.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-tidal-harness.json"
PRIOR_CASE = UI / "cases/design-workshop-sea-former.json"
PRIOR = UI / "observations/smacx-gog-2.0-design-workshop-sea-former.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
SHELF = [21, 67]


def actor(world):
    former, = (row for row in world["units"] if row["runtime_id"] == 7)
    return former


class WorkshopTidalHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {point["id"]: point for point in cls.original["trace"]}
        cls.prefix = read_json(PRIOR)["observations"][0]["output"]["trace"]
        cls.terraform = next(point for point in cls.prefix if point["id"] == "open-sea-terraform")

    def elements(self, checkpoint):
        return {row["id"]: row for row in self.trace[checkpoint]["locations"]["elements"]}

    def test_original_fixture_and_inherited_route_are_verified(self):
        meta = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual((meta["executable_sha256"], meta["contract"]), (ORIGINAL, "ui.workshop_tidal_harness.v1"))
        self.assertEqual(meta["prefix_observation_sha256"], sha256(PRIOR.read_bytes()).hexdigest())
        previous = read_json(PRIOR)["reference"]
        self.assertEqual((meta["map_sha256"], meta["gaian_source"]), (previous["map_sha256"], previous["gaian_source"]))
        self.assertEqual(self.suite["cases"][0]["input"]["fixture"],
                         read_json(PRIOR_CASE)["cases"][0]["input"]["fixture"])
        verified = self.original["verified_prefix"]
        self.assertEqual(verified, [point["id"] for point in self.prefix[:21]])
        self.assertEqual(verified[-1], "open-sea-terraform")
        option, = (row for row in self.terraform["locations"]["elements"] if row["id"] == "terrain-row-2")
        self.assertTrue(option["enabled"])
        self.assertEqual(option["label"], "CONSTRUCT TIDAL HARNESS (4 TURNS)")
        for stage in self.trace.values():
            self.assertEqual([p["id"] for p in stage["world"]["players"]], list(range(1, 8)))
            self.assertEqual((len(stage["world"]["units"]), len(stage["world"]["bases"])), (8, 7))
            self.assertEqual(sorted(stage["energy"]), list("1234567"))
            self.assertEqual(stage["design"], self.terraform["design"])
            self.assertEqual((stage["human_base"]["project_id"], stage["queue_size"], stage["garrison"]), (68, 0, [0]))

    def test_real_tidal_order_and_native_completion_preserve_site_and_actor(self):
        previous = actor(self.terraform["world"])
        for name, work, spent, shown in (("start-tidal-harness", 2, 12, 4), ("tidal-year-2103", 4, 12, 3),
                                          ("tidal-year-2104", 6, 12, 2), ("tidal-research-2105", 6, 0, 2)):
            stage = self.trace[name]
            self.assertEqual(actor(stage["world"]), {**previous, "work": work, "order_code": 7, "movement_spent": spent})
            self.assertEqual(stage["readouts"]["work_turns_remaining"], shown)
            self.assertEqual(stage["tile_anchors"][1]["items"], 0x101002)
            self.assertEqual((self.elements(name)["order-first-line"]["label"],
                              self.elements(name)["order-second-line"]["label"]), ("CONSTRUCT TIDAL", "HARNESS"))
        pending = self.trace["tidal-research-2105"]
        finished = self.trace["finish-tidal-harness"]
        self.assertEqual((pending["modal_state"], finished["modal_state"]), (1, 0))
        self.assertEqual(actor(finished["world"]), {**previous, "work": 0, "order_code": 0, "movement_spent": 12})
        self.assertEqual(finished["tile_anchors"][1], {**pending["tile_anchors"][1], "items": 0x101042})
        self.assertEqual(self.elements("finish-tidal-harness")["tidal-label"]["label"], "TIDAL HARNESS")
        for before, after in zip(pending["adjacent_shelf"], finished["adjacent_shelf"], strict=True):
            self.assertEqual(after, {**before, "items": before["items"] | (0x40 if before["xy"] == SHELF else 0)})

    def test_original_city_worker_choices_show_difference_at_same_year(self):
        for name, mask, workers, food, energy, split in (
            ("open-city-after-tidal", 3, 1, 3, 2, 1),
            ("release-plain-shelf-worker", 1, 0, 2, 2, 1),
            ("assign-tidal-shelf-worker", 5, 1, 3, 4, 2),
        ):
            point = self.trace[name]
            self.assertEqual(point["world"]["turn"], 5)
            self.assertEqual((point["human_base"]["worked_mask"], point["human_base"]["workers"]), (mask, workers))
            self.assertEqual(point["energy"], self.trace["finish-tidal-harness"]["energy"])
            expected = deepcopy(self.trace["finish-tidal-harness"]["world"])
            next(row for row in expected["bases"] if row["owner"] == 1).update(
                worked_mask=mask, workers=workers, specialists=1 - workers, doctor_codes=[] if workers else [1],
            )
            self.assertEqual(point["world"], expected)
            self.assertEqual(point["readouts"], {
                "resources": {
                    "nutrients": {"intake": food, "consumption": 2, "net": food - 2},
                    "minerals": {"intake": 1, "consumption": 0, "net": 1},
                    "energy": {"intake": energy, "consumption": 0, "net": energy},
                },
                "allocation": {"economy": split, "labs": split},
            })
        self.assertEqual(self.elements("open-city-after-tidal")["plain-worker"]["bounds"], [565, 164, 579, 177])
        self.assertEqual(self.elements("release-plain-shelf-worker")["tidal-harness-control"]["bounds"],
                         [589, 183, 632, 216])
        self.assertEqual(self.elements("assign-tidal-shelf-worker")["tidal-energy-token"]["map_xy"], SHELF)
        self.assertEqual(self.elements("assign-tidal-shelf-worker")["energy-net"]["label"], "=+004")

    def test_next_real_year_delivers_energy_and_research_and_restores_movement(self):
        chosen = self.trace["assign-tidal-shelf-worker"]
        closed = self.trace["close-producing-city"]
        latest = self.trace["harvest-tidal-income"]
        self.assertEqual((closed["world"], closed["energy"]), (chosen["world"], chosen["energy"]))
        self.assertEqual(latest["world"]["turn"], 6)
        self.assertEqual(latest["human_base"]["worked_mask"], 5)
        self.assertEqual((closed["energy"]["1"], latest["energy"]["1"]), (45, 47))
        self.assertEqual((closed["world"]["players"][0]["research_accumulated"],
                          latest["world"]["players"][0]["research_accumulated"]), (1, 3))
        self.assertEqual(latest["energy"], {"1": 47, "2": 11, "3": 15, "4": 97, "5": 11, "6": 15, "7": 15})
        self.assertEqual(actor(latest["world"]), {**actor(closed["world"]), "movement_spent": 0})
        self.assertEqual(latest["map_selection"], {"mode": 1, "unit_runtime_id": 7})
        self.assertEqual(latest["readouts"]["movement_display"], 4)

    def test_geometry_indexes_the_actual_actions_and_tiles(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        for index, step in enumerate(steps):
            self.assertEqual(self.trace[step["id"]]["input"], step["input"])
            if "target" in step:
                preceding = self.trace[steps[index - 1]["id"]] if index else self.terraform
                target, = (row for row in preceding["locations"]["elements"] if row["id"] == step["target"])
                x, y = step["input"]
                left, top, right, bottom = target["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
        geometry = list(walk_geometry(self.original, ("rectangle", "point")))
        viewport = [entry for entry in geometry if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(viewport), 286)
        for _, _, _, stage, _, (left, top, right, bottom) in viewport:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        tile_points = [entry for entry in geometry if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(tile_points), 201)
        self.assertTrue(any(entry[3] == "harvest-tidal-income" and entry[5] == SHELF for entry in tile_points))
        self.assertEqual(sum(entry[0] == "point" and entry[4] == CAMERA_PIXEL for entry in geometry), 1)


if __name__ == "__main__":
    unittest.main()
