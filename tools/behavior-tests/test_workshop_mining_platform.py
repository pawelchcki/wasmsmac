"""Validate the repeat-verified original Mining Platform replacement offline."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/design-workshop-mining-platform.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-mining-platform.json"
TIDAL_CASE = UI / "cases/design-workshop-tidal-harness.json"
TIDAL = UI / "observations/smacx-gog-2.0-design-workshop-tidal-harness.json"
SEA = UI / "observations/smacx-gog-2.0-design-workshop-sea-former.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"


def former(world):
    unit, = (row for row in world["units"] if row["runtime_id"] == 7)
    return unit


class WorkshopMiningPlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {point["id"]: point for point in cls.original["trace"]}
        cls.tidal = read_json(TIDAL)["observations"][0]["output"]
        cls.ready = cls.tidal["trace"][-1]

    def elements(self, checkpoint):
        return {row["id"]: row for row in self.trace[checkpoint]["locations"]["elements"]}

    def test_actual_original_and_both_exact_unchanged_prefixes(self):
        ref = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual((ref["contract"], ref["executable_sha256"]), ("ui.workshop_mining_platform.v1", ORIGINAL))
        self.assertEqual(ref["tidal_observation_sha256"], sha256(TIDAL.read_bytes()).hexdigest())
        self.assertEqual(ref["sea_former_observation_sha256"], sha256(SEA.read_bytes()).hexdigest())
        self.assertEqual(self.suite["cases"][0]["input"]["fixture"],
                         read_json(TIDAL_CASE)["cases"][0]["input"]["fixture"])
        self.assertEqual(self.original["verified_sea_former"], self.tidal["verified_prefix"])
        self.assertEqual(self.original["verified_tidal"], [point["id"] for point in self.tidal["trace"]])
        self.assertEqual(len(self.original["verified_sea_former"]) + len(self.original["verified_tidal"]), 31)
        for point in self.trace.values():
            self.assertEqual([r["id"] for r in point["world"]["players"]], list(range(1, 8)))
            self.assertEqual(sorted(point["energy"]), list("1234567"))
            self.assertEqual(len(point["world"]["bases"]), 7)
            self.assertEqual(point["design"], self.ready["design"])
            self.assertEqual((point["human_base"]["project_id"], point["queue_size"], point["garrison"]), (68, 0, [0]))
        before = {row["slot"]: row for row in self.trace["mine-year-2110-after-research"]["other_designs"]}
        later = {row["slot"]: row for row in self.trace["mine-year-2111"]["other_designs"]}
        self.assertNotIn(321, before)
        self.assertEqual(later, {**before, 321: {
            "slot": 321, "name": "Recon Rover", "chassis_id": 1, "weapon_id": 1, "armor_id": 0,
            "reactor_id": 1, "ability_flags": 0, "stored_cost": 2,
            "obsolete_for_player": False, "prototyped": True,
        }})

    def test_warning_cancel_and_reopen_preserve_city_and_old_worked_tile(self):
        items = self.elements("open-platform-terraform")
        self.assertTrue(items["terrain-row-1"]["enabled"])
        self.assertEqual(items["terrain-row-1"]["label"], "CONSTRUCT MINING PLATFORM (8 TURNS)")
        self.assertEqual(items["terrain-row-1"]["bounds"], [140, 472, 450, 492])
        for stage in ("open-platform-menu", "select-mining-platform", "cancel-mining-replacement",
                      "reopen-mining-replacement", "focus-mining-continue"):
            point = self.trace[stage]
            self.assertEqual(point["world"], self.ready["world"])
            self.assertEqual((point["energy"], point["tile_anchors"]), (self.ready["energy"], self.ready["tile_anchors"]))
        for name, selected in (("select-mining-platform", "cancel-replace"),
                               ("reopen-mining-replacement", "cancel-replace"),
                               ("focus-mining-continue", "continue-replace")):
            dialog = self.elements(name)
            self.assertEqual(dialog["replacement"]["bounds"], [262, 255, 761, 546])
            self.assertIn("(TIDAL HARNESS) WILL BE REPLACED", dialog["warning-first-line"]["label"])
            self.assertEqual([r["id"] for r in dialog.values() if r["role"] == "option" and r.get("selected")], [selected])
        self.assertEqual(self.trace["cancel-mining-replacement"]["modal_state"], 0)

    def test_genuine_mine_work_survives_intervening_research_and_keeps_tidal_until_completion(self):
        original = former(self.ready["world"])
        for name, work, spent, marker in (
            ("confirm-mining-work", 2, 12, 8), ("mine-year-2107", 4, 12, 7), ("mine-year-2108", 6, 12, 6),
            ("mine-year-2109", 6, 0, None), ("accept-biogenetics", 6, 0, 6),
            ("confirm-post-biogenetics-priority", 6, 0, None), ("back-from-biogenetics", 6, 0, None),
            ("close-mine-monument", 8, 12, 5), ("mine-year-2110-after-research", 10, 12, 4),
            ("mine-year-2111", 12, 12, 3), ("mine-year-2112", 14, 12, 2), ("mine-year-2113", 14, 0, None),
        ):
            point = self.trace[name]
            self.assertEqual(former(point["world"]), {**original, "work": work, "order_code": 6, "movement_spent": spent})
            self.assertEqual(point["tile_anchors"][1]["items"], 0x101042)
            self.assertEqual(point["human_base"]["worked_mask"], 5)
            if marker is not None:
                self.assertEqual(point["readouts"]["work_turns_remaining"], marker)
                self.assertEqual(self.elements(name)["work-turns"]["label"], str(marker))
        self.assertEqual(self.trace["mine-year-2109"]["readouts"]["technology"], "BIOGENETICS")
        self.assertEqual(self.trace["mine-year-2113"]["readouts"]["technology"], "SOCIAL PSYCH")
        pending = self.trace["mine-year-2113"]
        finished = self.trace["accept-social-psych"]
        self.assertEqual((pending["modal_state"], finished["modal_state"]), (1, 0))
        self.assertEqual(former(finished["world"]), {**original, "movement_spent": 12})
        self.assertEqual(finished["tile_anchors"][1], {**pending["tile_anchors"][1], "items": 0x101012})
        self.assertEqual(self.elements("accept-social-psych")["current-improvement"]["label"], "MINING PLATFORM")
        for before, after in zip(pending["adjacent_shelf"], finished["adjacent_shelf"], strict=True):
            self.assertEqual(after, {**before, "items": 0x101012 if before["xy"] == [21, 67] else before["items"]})

    def test_same_worked_tile_changes_yield_and_delivers_real_turn_minerals(self):
        previously = next(r for r in self.tidal["trace"] if r["id"] == "assign-tidal-shelf-worker")
        city = self.trace["open-city-after-platform"]
        delivered = self.trace["collect-platform-income"]
        self.assertEqual((previously["human_base"]["worked_mask"], city["human_base"]["worked_mask"]), (5, 5))
        self.assertEqual([previously["readouts"]["resources"][k]["intake"] for k in ("nutrients", "minerals", "energy")],
                         [3, 1, 4])
        self.assertEqual([city["readouts"]["resources"][k]["intake"] for k in ("nutrients", "minerals", "energy")],
                         [3, 2, 2])
        self.assertEqual(city["readouts"]["project_turns"], 14)
        self.assertEqual((city["human_base"]["raw_minerals"], delivered["human_base"]["raw_minerals"]), (12, 14))
        self.assertEqual((city["energy"]["1"], delivered["energy"]["1"]), (61, 62))
        self.assertEqual((city["world"]["players"][0]["research_accumulated"],
                          delivered["world"]["players"][0]["research_accumulated"]), (0, 1))
        self.assertEqual(delivered["world"]["turn"], 14)
        self.assertEqual(former(delivered["world"]), {**former(city["world"]), "movement_spent": 0})
        self.assertEqual(delivered["map_selection"], {"mode": 1, "unit_runtime_id": 7})

    def test_positive_viewport_bounds_and_native_tiles(self):
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        self.assertEqual(len(steps), 23)
        for index, step in enumerate(steps):
            self.assertEqual(self.trace[step["id"]]["input"], step["input"])
            if "target" in step:
                x, y = step["input"]
                left, top, right, bottom = self.elements(steps[index - 1]["id"])[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
        locations = list(walk_geometry(self.original, ("rectangle", "point")))
        viewport = [entry for entry in locations if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(viewport), 706)
        for _, _, _, stage, _, (left, top, right, bottom) in viewport:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        tiles = [entry for entry in locations if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(tiles), 468)
        self.assertTrue(any(entry[3] == "collect-platform-income" and entry[5] == [21, 67] for entry in tiles))


if __name__ == "__main__":
    unittest.main()
