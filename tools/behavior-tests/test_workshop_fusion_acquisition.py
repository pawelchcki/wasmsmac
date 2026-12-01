"""Check the exact original Fusion research and paired production replies."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / "state_trace"
SLUG = "design-workshop-fusion-acquisition"
EXE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
FISSION, FUSION, ACTOR = 64, 65, 7


class WorkshopFusionAcquisitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f"cases/{SLUG}.json")
        cls.archive = read_json(ROOT / f"observations/smacx-gog-2.0-{SLUG}.json")
        outputs = validate_observations(cls.archive, spec)
        cls.decline, cls.accept = (outputs[case["id"]] for case in spec["cases"])
        cls.fixtures = [case["input"] for case in spec["cases"]]

    @staticmethod
    def phases(output):
        return {row["phase"]: row for row in output["trace"]}

    @staticmethod
    def elements(row):
        return {piece["id"]: piece for piece in row["locations"]["elements"]}

    @staticmethod
    def design(row, slot):
        result, = (prototype for prototype in row["designs"] if prototype["slot"] == slot)
        return result

    def test_matched_natural_research_and_fission_setup(self):
        self.assertEqual(self.archive["repeat"], 2)
        self.assertEqual(self.archive["reference"]["executable_sha256"], EXE)
        self.assertEqual(self.fixtures[1], dict(self.fixtures[0], production_decision="yes"))
        self.assertEqual(self.fixtures[0]["starting_technologies"], ["Algor", "Super"])
        self.assertEqual(self.decline["opening"], self.accept["opening"])
        self.assertEqual(self.decline["placement"], self.accept["placement"])
        deny, allow = (self.phases(output) for output in (self.decline, self.accept))
        self.assertEqual(deny["production-chief"], allow["production-chief"])
        start = deny["initial-research-goals"]
        self.assertEqual(self.elements(start)["goal-4"]["label"], "FUSION POWER")
        self.assertEqual(self.elements(start)["goal-4"]["bounds"], [40, 399, 271, 740])
        self.assertEqual(deny["select-fusion-power"]["world"]["players"][0]["research_target"], 10)
        fielded = deny["fielded-fission"]["world"]["units"][ACTOR]
        self.assertEqual(fielded, self.decline["placement"]["unit"])
        for phase in ("store-fission-queue", "research-2102", "research-2103", "research-2104"):
            row = deny[phase]
            self.assertEqual(row, allow[phase])
            self.assertEqual(row["queues"]["0"], {"current": FISSION, "waiting": [FISSION]})
            self.assertEqual(row["world"]["players"][0]["owned_tech_ids"], [6, 7, 30])
            self.assertEqual(self.design(row, FISSION)["reactor_id"], 1)
            self.assertFalse(any(prototype["slot"] == FUSION for prototype in row["designs"]))

    def test_observed_offer_appears_after_native_allocation_before_queue_change(self):
        deny = self.phases(self.decline)
        offer = deny["production-chief"]
        self.assertEqual(offer["world"]["turn"], 5)
        self.assertEqual(offer["world"]["players"][0]["owned_tech_ids"], [6, 7, 10, 30])
        old, new = (self.design(offer, slot) for slot in (FISSION, FUSION))
        self.assertEqual((old["name"], new["name"]), ("Gatling Infantry", "Gatling Squad"))
        self.assertEqual((old["reactor_id"], new["reactor_id"]), (1, 2))
        self.assertEqual((old["stored_cost"], new["stored_cost"]), (2, 3))
        self.assertTrue(old["obsolete_for_player"])
        self.assertFalse(new["obsolete_for_player"])
        for field in ("chassis_id", "weapon_id", "armor_id", "ability_flags"):
            self.assertEqual(old[field], new[field])
        self.assertEqual(offer["queues"]["0"], {"current": FISSION, "waiting": [FISSION]})
        for phase, focus in (("production-chief", "yes"), ("focus-decline-production", "no")):
            painted = self.elements(deny[phase])
            self.assertEqual(painted["message-1"]["label"], "AT NO COST?")
            self.assertEqual([key for key, row in painted.items() if row.get("selected")], [focus])
            self.assertEqual(painted["yes"]["bounds"], [182, 340, 839, 360])
            self.assertEqual(painted["no"]["bounds"], [182, 362, 839, 382])
            self.assertEqual(painted["all"]["bounds"], [182, 384, 839, 404])

    def test_no_preserves_both_fission_references_and_yes_redirects_them_only(self):
        for output, accepted in ((self.decline, False), (self.accept, True)):
            rows = self.phases(output)
            before, after = rows["production-chief"], rows["chief-engineer"]
            expected_world = deepcopy(before["world"])
            expected_queues = deepcopy(before["queues"])
            expected_designs = deepcopy(before["designs"])
            if accepted:
                expected_world["bases"][0]["project_id"] = FUSION
                expected_queues["0"] = {"current": FUSION, "waiting": [FUSION]}
            else:
                old, = (row for row in expected_designs if row["slot"] == FISSION)
                old["obsolete_for_player"] = False
            self.assertEqual(after["world"], expected_world)
            self.assertEqual(after["queues"], expected_queues)
            self.assertEqual(after["designs"], expected_designs)
            self.assertEqual(after["energy"], before["energy"])
            self.assertEqual(after["native_minerals"], before["native_minerals"])
            self.assertEqual((after["energy"]["1"], after["native_minerals"]["minerals_stored"]), (14, 13))
            notice = self.elements(after)
            self.assertEqual(notice["title"]["label"], "CHIEF ENGINEER")
            self.assertEqual(notice["message-0"]["label"],
                             "ALL OF OUR PROTOTYPES HAVE BEEN MODIFIED TO USE THE NEW FUSION REACTOR.")
            self.assertEqual([key for key, row in notice.items() if row["role"] in ("option", "button")], ["ok"])
            self.assertEqual(notice["ok"]["bounds"], [181, 322, 841, 342])
            self.assertEqual(self.design(after, FISSION)["reactor_id"], 1)
            for field in ("world", "designs", "queues", "energy", "native_minerals"):
                self.assertEqual(rows["fusion-breakthrough"][field], after[field])
            final = rows["final-city-picker"]
            self.assertEqual(final["queues"], expected_queues)
            workshop = rows["inspect-fusion-design"]
            self.assertEqual(workshop["draft"]["reactor_id"], 2)
            self.assertEqual(self.elements(workshop)["reactor-name"]["label"], "FUSION REACTOR")
            self.assertEqual(self.elements(workshop)["design-stats"]["label"], "5-1-1*2")
            old = rows["inspect-prior-roster-position"]
            self.assertEqual(old["draft"]["slot"], 2 if accepted else FISSION)
            obsolete = [row for row in self.elements(old).values()
                        if row["role"] == "option" and row.get("label") == "OBSOLETE (1)"]
            self.assertEqual([row["bounds"] for row in obsolete], [[27, 706, 97, 756]] if accepted else [])
            options = final["picker"]["options"]
            self.assertEqual(options[final["picker"]["selected_index"]]["native_id"], FUSION if accepted else FISSION)
            ids = [row["native_id"] for row in options]
            self.assertIn(FUSION, ids)
            self.assertEqual(FISSION in ids, not accepted)
            self.assertEqual(final["world"]["units"][ACTOR], before["world"]["units"][ACTOR])

    def test_native_world_queues_and_physical_geometry_resolve_across_branches(self):
        for output in (self.decline, self.accept):
            for row in output["trace"]:
                world = row["world"]
                self.assertEqual([p["id"] for p in world["players"]], list(range(1, 8)))
                self.assertEqual(set(row["energy"]), {str(i) for i in range(1, 8)})
                self.assertEqual({str(base["runtime_id"]): base["project_id"] for base in world["bases"]},
                                 {base: q["current"] for base, q in row["queues"].items()})
                self.assertEqual(row["home_viewport_point"], [528, 312])
            projected = []
            for kind, path, _, _, space, location in walk_geometry(output, ("rectangle", "point")):
                self.assertNotEqual(space, UNSPECIFIED, path)
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)["viewport_size"], [1024, 768], path)
                    if kind == "point" and path[-1] == "home_viewport_point":
                        self.assertEqual(location, [528, 312])
                        projected.append(path)
            self.assertEqual(len(projected), len(output["trace"]))


if __name__ == "__main__":
    unittest.main()
