"""Check original Supply authoring and contribution without original assets."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = UI / "cases/design-workshop-supply-project.json"
RECORD = UI / "observations/smacx-gog-2.0-design-workshop-supply-project.json"
ORIGINAL = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"


class WorkshopSupplyProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASE)
        cls.case, = suite["cases"]
        cls.document = read_json(RECORD)
        outputs = validate_observations(cls.document, suite)
        cls.output = outputs[cls.case["id"]]
        cls.trace = {row["id"]: row for row in cls.output["trace"]}

    def elements(self, stage):
        return {row["id"]: row for row in self.trace[stage]["locations"]["elements"]}

    def test_original_source_and_authored_recipe_price(self):
        ref = self.document["reference"]
        self.assertEqual(self.document["repeat"], 2)
        self.assertEqual((ref["contract"], ref["executable_sha256"]), ("ui.workshop_supply_project.v1", ORIGINAL))
        self.assertEqual(ref["map_sha256"], "b561f828c7bb1108cb02732d2e9ffcfcc9e920f93e48356dcca7ec85e37c7628")
        self.assertEqual(ref["gaian_source"]["overridden_sha256"],
                         "b819f3e671d0f31c9a73fa804d238c07034b97719a2e2b7468fa65b7d6048790")
        opening = self.trace["initial"]
        self.assertEqual(opening["world"]["players"][0]["owned_tech_ids"], [1, 6, 46])
        old = self.trace["select-stock-crawler"]
        painted = self.elements("open-armor")
        self.assertTrue(painted["cell-0-0"]["selected"])
        self.assertEqual((painted["cell-0-1"]["label"], painted["cell-0-1"]["bounds"]),
                         ("SYNTHMETAL ARMOR", [351, 172, 456, 263]))
        self.assertEqual((old["draft"]["slot"], old["draft"]["weapon_id"], old["draft"]["armor_id"]), (5, 20, 0))
        draft = self.trace["choose-synthmetal"]
        applied = self.trace["apply-crawler"]
        self.assertEqual(draft["draft"], dict(old["draft"], armor_id=1))
        self.assertEqual(applied["draft"], dict(draft["draft"], slot=127))
        self.assertEqual([row["readouts"]["cost_minerals"] for row in (old, draft, applied)], [24, 40, 40])
        prototype = next(row for row in old["prototypes"] if row["slot"] == 5)
        committed = dict(prototype, slot=127, name="Supply", armor_id=1, stored_cost=5, prototyped=True)
        self.assertNotIn(committed, draft["prototypes"])
        self.assertIn(committed, applied["prototypes"])
        self.assertEqual(applied["world"], opening["world"])

    def test_real_city_chooser_and_original_prompt_focus(self):
        focus = self.trace["focus-weather"]["picker"]
        self.assertEqual(focus["selected_index"], 8)
        self.assertEqual(focus["options"][8], {"native_id": 72, "label": "The Weather Paradigm",
                                               "details": ["151 turns", "Terraform Rate +50%"]})
        self.assertEqual(focus["options"][4], {"native_id": 127, "label": "Supply", "details": ["31 turns", "0-2-1"]})
        self.assertTrue(self.elements("focus-weather")["option-8"]["selected"])
        self.assertEqual(self.elements("focus-weather")["option-8"]["bounds"], [581, 177, 713, 282])
        for name, index in (("open-contribution", 0), ("reopen-contribution", 0), ("focus-contribution", 1)):
            point = self.trace[name]
            self.assertEqual(point["editor"], {"active": False, "used": True})
            self.assertEqual(point["readouts"], {"selected": index, "project_minerals": 9, "required_minerals": 160})
            items = self.elements(name)
            self.assertEqual(items["continue"]["selected"], index == 0)
            self.assertEqual(items["assign"]["selected"], index == 1)
            self.assertEqual(items["continue"]["bounds"], [183, 420, 838, 440])
            self.assertEqual(items["assign"]["bounds"], [183, 442, 838, 462])
            self.assertEqual(items["project-mineral-quote"]["bounds"], [528, 446, 645, 458])
            self.assertEqual(items["ok"]["bounds"], [183, 472, 838, 492])

    def test_continue_then_confirm_consumes_one_actor_and_adds_forty_minerals(self):
        opened = self.trace["open-contribution"]
        continued = self.trace["decline-contribution"]
        confirmed = self.trace["assign-supply"]
        city_after = self.trace["verify-delivered-city"]
        actor = opened["world"]["units"][-1]
        self.assertEqual((actor["runtime_id"], actor["prototype_id"], actor["owner"], actor["home_base_id"], actor["x"], actor["y"]),
                         (7, 127, 1, 0, 19, 67))
        self.assertEqual(continued["map_selection"], {"mode": 1, "unit_runtime_id": 7})
        for key in ("world", "production", "cities", "prototypes", "energy", "home_tile"):
            self.assertEqual(opened[key], continued[key])
        expected = deepcopy(continued["world"])
        self.assertEqual(expected["units"].pop(), actor)
        expected["bases"][0]["raw_minerals"] = 49
        self.assertEqual(confirmed["world"], expected)
        self.assertEqual(confirmed["map_selection"], {"mode": 1, "unit_runtime_id": 0})
        self.assertEqual(confirmed["modal_state"], 0)
        self.assertEqual(confirmed["production"][0], dict(continued["production"][0], minerals=49, mineral_mirror=49))
        self.assertEqual(confirmed["production"][1:], continued["production"][1:])
        self.assertEqual(confirmed["cities"], continued["cities"])
        self.assertEqual((confirmed["cities"][0]["current"], confirmed["cities"][0]["waiting"]), (-72, []))
        self.assertTrue(confirmed["home_tile"]["vehicle_present"])
        self.assertEqual(city_after["readouts"], {"project": "THE WEATHER PARADIGM", "estimated_turns": 111})
        self.assertEqual(self.trace["commit-weather"]["readouts"]["estimated_turns"], 151)
        self.assertEqual(self.elements("commit-weather")["stored-mineral-paint"]["bounds"], [16, 677, 127, 681])
        self.assertEqual(self.elements("verify-delivered-city")["stored-mineral-paint"]["bounds"], [16, 677, 127, 691])

    def test_all_players_and_original_location_index(self):
        output, trace = self.output, self.trace
        initial = trace["initial"]
        self.assertEqual([row["id"] for row in initial["world"]["players"]], list(range(1, 8)))
        self.assertEqual(output["viewport_size"], [1024, 768])
        steps = self.case["input"]["steps"]
        self.assertEqual(list(trace), [row["id"] for row in steps])
        previous = {}
        for step in steps:
            row = trace[step["id"]]
            self.assertEqual(row["input"], step["input"])
            self.assertEqual(row["world"]["players"], initial["world"]["players"])
            self.assertEqual(row["world"]["bases"][1:], initial["world"]["bases"][1:])
            self.assertEqual(row["world"]["units"][:7], initial["world"]["units"])
            self.assertEqual(row["diplomacy"]["relationships"], initial["diplomacy"]["relationships"])
            self.assertEqual(row["energy"], initial["energy"])
            self.assertEqual(row["production"][1:], initial["production"][1:])
            if "target" in step:
                x, y = step["input"]
                left, top, right, bottom = previous[step["target"]]["bounds"]
                self.assertTrue(left <= x < right and top <= y < bottom)
            previous = self.elements(step["id"])
            self.assertEqual(len(previous), len(row["locations"]["elements"]))
            for item in previous.values():
                left, top, right, bottom = item["bounds"]
                self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
                self.assertIn(item["parent"], {None, *previous})
        index = list(walk_geometry(output, ("point", "rectangle")))
        home = [entry for entry in index if entry[1][-1] == "home_viewport_point"]
        self.assertEqual(len(home), len(steps))
        for _, path, _, _, space, point in home:
            self.assertEqual((space, point), (VIEWPORT_SPACE, [528, 312]))
            self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768])
        rectangles = [entry for entry in index if entry[0] == "rectangle" and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 821)
        map_points = [entry for entry in index if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(map_points), 551)
        self.assertTrue(any(entry[5] == [19, 67] for entry in map_points))


if __name__ == "__main__":
    unittest.main()
