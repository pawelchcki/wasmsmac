"""Verify original-only evidence for the compact Classic Dogpile handoff."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


CASE = "classic-hotseat-dogpile-first-local-handoff-800"
UI = Path(__file__).with_name("ui")
CASES = UI / "cases/classic-hotseat-dogpile-viewport.json"
RECORD = UI / "observations/smac-gog-classic-hotseat-dogpile-viewport.json"
ADAPTER = UI / "classic_hotseat_dogpile_viewport_original.py"
ADAPTER_SHA256 = "6364deeae16b74ff156d8da2fa796b52bdfade48ea3955010594e9d3f9f7e9e6"
FINGERPRINT = "b269ba0a2ea525591a3db7f73b7a19c56fef30b99ecf7ffef38c5ac1584efd56"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicHotseatDogpileViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.case, = cls.cases["cases"]
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.points = {point["id"]: point for point in cls.output["trace"]}

    def paint(self, phase):
        return self.points[phase]["locations"]

    def elements(self, phase):
        return {element["id"]: element for element in self.paint(phase)["elements"]}

    def world(self, phase):
        return self.points[phase]["world"]

    def test_two_fresh_originals_bind_exact_source_and_bounded_input(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["contract"], self.case["algorithm"])
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual(self.output["scenario_sha256"], self.case["input"]["scenario_sha256"])
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(list(self.points), [
            "title-menu", "transport-default", "transport-hotseat", "hotseat-menu",
            "scenario-root", "scenario-folders", "dogpile-selected", "difficulty",
            "spartan-roster", "spartan-name", "one-human", "add-human", "second-roster",
            "hive-roster", "hive-name", "two-humans", "briefing", "covered-hive",
            "hive-vendetta-and-guide", "hive-probe-guide", "hive-map-ready", "hive-objectives",
            "hive-objectives-closed", "warning-default", "warning-canceled", "warning-reopened",
            "warning-yes", "covered-spartan", "spartan-speeder-guide", "spartan-objectives",
            "spartan-map-ready",
        ])
        self.assertEqual(self.output["reference_checks"], {
            "wide_active_worlds": ["hive-map-ready", "spartan-objectives-closed"],
            "wide_pbem_actors": ["sender-spartan-covered", "recipient-spartan-map"],
            "native_home_byte_offset": 46,
        })

    def test_actual_scenario_chooser_and_original_participant_order(self):
        for phase, key in (("transport-default", "transport-0"), ("transport-hotseat", "transport-4"),
                           ("spartan-roster", "faction-1"), ("hive-roster", "faction-0"),
                           ("dogpile-selected", "row-1"), ("add-human", "add-yes")):
            self.assertEqual([name for name, element in self.elements(phase).items()
                              if element["role"] == "option" and element["selected"]], [key])
        selector = self.elements("dogpile-selected")
        self.assertEqual(selector["row-1"]["label"], "DOGPILE.SC")
        self.assertEqual(selector["row-1"]["bounds"], [256, 256, 561, 272])
        self.assertEqual(selector["selector"]["bounds"], [249, 199, 569, 580])
        for phase, filename in (("scenario-folders", "1EXPLORE"), ("dogpile-selected", "DOGPILE.SC")):
            field = self.paint(phase)["filename_paint"]
            self.assertEqual(field["label"], filename)
            self.assertTrue(field["selected"])
            self.assertEqual(len({tuple(paint["selection_bounds"]) for paint in field["phases"]}), 2)
        self.assertEqual([self.elements("two-humans")[f"leader-{seat}"]["label"] for seat in (0, 1)],
                         ["CHAIRMAN YANG OF THE HIVE", "COLONEL SANTIAGO OF THE SPARTANS"])

    def test_warning_cancel_and_confirm_use_original_focus_and_restore(self):
        self.assertEqual(self.paint("hive-map-ready"), self.paint("hive-objectives-closed"))
        self.assertEqual(self.paint("hive-map-ready"), self.paint("warning-canceled"))
        self.assertEqual(self.paint("warning-default"), self.paint("warning-reopened"))
        for phase, selected in (("warning-default", "cancel"), ("warning-yes", "yes")):
            elements = self.elements(phase)
            self.assertEqual([name for name in ("cancel", "yes") if elements[name]["selected"]], [selected])
            self.assertEqual(elements["ok"]["bounds"], [240, 214, 557, 234])

    def test_both_handoffs_cover_live_values_and_focus_the_empty_password(self):
        for phase, leader in (("covered-hive", "CHAIRMAN YANG OF THE HIVE"),
                              ("covered-spartan", "COLONEL SANTIAGO OF THE SPARTANS")):
            location, elements = self.paint(phase), self.elements(phase)
            self.assertEqual(elements["leader"]["label"], leader)
            self.assertEqual(elements["masked-year"]["label"], "MISSION YEAR 0")
            self.assertTrue(location["campaign_values_hidden"])
            self.assertEqual(len(location["black_mask_sample_regions"]), 3)
            self.assertNotIn("energy", elements)
            self.assertNotIn("minimap-land", elements)
            self.assertTrue(elements["password"]["focused"])
            self.assertFalse(elements["password"]["entered"])
            self.assertEqual(elements["password-caret"]["parent"], "password")
            self.assertEqual(elements["handoff"]["bounds"], [173, 91, 627, 274])
            self.assertEqual(elements["save-exit"]["bounds"], [179, 278, 397, 298])
            self.assertEqual(elements["ok"]["bounds"], [401, 278, 619, 298])

    def test_active_maps_show_selected_actor_and_resolved_home(self):
        for seat, owner, unit, home, tile, credits, score in (
            ("hive", 2, "Probe Team", "Discipline Tubes", [20, 42], 449, 11),
            ("spartan", 5, "Trained Chaos Speeder", "Assassin's Redoubt", [8, 48], 486, 0),
        ):
            phase = seat + "-map-ready"
            ui, world = self.paint(phase), self.world(phase)
            actor, = (entry for entry in world["units"]
                      if (entry["owner"], entry["name"], [entry["x"], entry["y"]]) == (owner, unit, tile))
            self.assertEqual(world["bases"][actor["home_slot"]]["name"], home)
            self.assertEqual(ui["selected_actor"]["tile_xy"], tile)
            self.assertEqual(ui["selected_actor"]["home"], home.upper())
            self.assertEqual(self.elements(phase)["mission-year"]["label"], "MISSION YEAR 2251")
            self.assertEqual(self.elements(phase)["energy"]["label"], f"ENERGY: {credits}")
            self.assertEqual(self.paint(seat + "-objectives")["controlled_objective_bases"], score)
        self.assertEqual(self.elements("hive-map-ready")["base-label-4"]["label"], "DISCIPLINE TUBES")
        self.assertEqual(self.elements("spartan-map-ready")["base-label-3"]["label"], "ASSASSIN'S REDOUBT")

    def test_all_factions_and_tiles_match_independent_wide_originals(self):
        world_cases = read_json(UI / "cases/classic-hotseat-dogpile-world.json")
        world_record = read_json(UI / "observations/smac-gog-classic-hotseat-dogpile-world.json")
        world_case, = validate_observations(world_record, world_cases).values()
        pbem_cases = read_json(UI / "cases/classic-pbem-transfer.json")
        pbem_record = read_json(UI / "observations/smac-gog-classic-pbem-transfer.json")
        pbem_case, = validate_observations(pbem_record, pbem_cases).values()
        wider = {point["id"]: point["state"] for point in world_case["checkpoints"]}
        transfer = {point["id"]: point["world"] for point in pbem_case["trace"] if "world" in point}
        changes = pbem_case["activation_changes"]
        hive, spartan = (self.world(phase) for phase in ("hive-map-ready", "spartan-map-ready"))
        for world, boundary in ((hive, "hive-map-ready"), (spartan, "spartan-objectives-closed")):
            reference = wider[boundary]
            self.assertEqual(world["map"], reference["map"])
            self.assertEqual(world["players"], reference["players"])
            self.assertEqual(world["bases"], reference["bases"])
            self.assertEqual(len(world["map"]["tiles"]), 2048)
            self.assertEqual((len(world["players"]), len(world["bases"]), len(world["units"])), (7, 21, 64))
            self.assertEqual([len(player["unit_ids"]) for player in world["players"]], [0, 24, 0, 0, 20, 20, 0])
        for world, boundary in ((hive, "sender-spartan-covered"), (spartan, "recipient-spartan-map")):
            for field in ("players", "bases", "units", "neutral_unit_ids", "checks"):
                self.assertEqual(world[field], transfer[boundary][field])
        self.assertEqual(set(self.points) - {
            phase for phase, point in self.points.items() if "world" in point or "world_reference" in point
        }, set(list(self.points)[:17]))
        for phase, point in self.points.items():
            if "world_reference" in point:
                ready = "spartan-map-ready" if phase.startswith("spartan-") else "hive-map-ready"
                self.assertEqual(point["world_reference"], ready)
        self.assertEqual(self.output["activation_changes"], changes)
        self.assertEqual([row["native_slot"] for row in changes], [11, 33, 37])

    def test_location_index_keeps_measured_rectangles_and_native_map_points(self):
        geometry = list(walk_geometry(self.output, ("rectangle", "point")))
        rectangles = [row for row in geometry if row[0] == "rectangle"]
        self.assertEqual(len(rectangles), 575)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in geometry), 4270)
        for _, _, _, _, space, (left, top, right, bottom) in rectangles:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        for phase, coordinate in (("hive-map-ready", [20, 42]), ("spartan-map-ready", [8, 48])):
            self.assertTrue(any(kind == "point" and path[-2] == "units" and stage == phase
                                and space == MAP_TILE and value == coordinate
                                for kind, path, _, stage, space, value in geometry))


if __name__ == "__main__":
    unittest.main()
