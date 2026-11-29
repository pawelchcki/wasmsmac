"""Verify compact original Scout discovery, incoming focus, and settled Commlink."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).parent
UI = ROOT / "ui"
CASES = UI / "cases/crossfire-first-contact-viewport.json"
OBS = UI / "observations/smacx-gog-2.0-crossfire-first-contact-viewport.json"
WIDE = ROOT / "state_trace/observations/smacx-gog-2.0-first-contact.json"
CLOSED = 0xC801000C


class CrossfireFirstContactViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.spec = case["input"]
        cls.record = read_json(OBS)
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        cls.points = list(cls.trace.values())
        wide, = read_json(WIDE)["observations"]
        cls.wide = {point["id"]: point["state"] for point in wide["output"]["checkpoints"]}

    def elements(self, phase, group="paint"):
        items = self.trace[phase][group]["elements"]
        result = {item["id"]: item for item in items}
        self.assertEqual(len(result), len(items))
        return result

    def project(self, state):
        result = deepcopy(state)
        result.pop("contact_ui", None)
        result.pop("first_contact_trace", None)
        window = result["contact_locations"]["commlink_window"]
        field = "viewport_bounds" if "viewport_bounds" in window else "bounds"
        window.pop(field)
        return result

    def test_seeded_compact_pair_and_explicit_wide_native_comparison(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_first_contact_viewport.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(reference["wide_reference_sha256"], sha256(WIDE.read_bytes()).hexdigest())
        self.assertEqual(reference["map_sha256"], read_json(WIDE)["reference"]["map_sha256"])
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual((self.output["space"], self.output["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(list(self.trace), [step["id"] for step in self.spec["steps"]])
        self.assertEqual(len(self.trace), 7)
        self.assertEqual(self.output["wide_excluded_fields"], [
            "contact_ui", "contact_locations.commlink_window.bounds", "first_contact_trace",
        ])
        self.assertEqual(self.output["matched_wide_native_checkpoints"], 4)
        for i, point in enumerate(self.points):
            actual, old = self.project(point["state"]), self.project(self.wide[point["id"]])
            changed = sorted(key for key in actual if actual[key] != old[key])
            self.assertEqual(point["wide_native_differences"], changed)
            self.assertEqual(changed, [] if i < 4 else
                             ["bases", "contact_locations", "diplomacy", "research", "turn", "units"])

    def test_original_legal_move_reveals_hidden_hive_scout_with_contact_words_still_zero(self):
        first, staged, incoming, focused = (point["state"] for point in self.points[:4])
        self.assertEqual(self.trace["hidden-hive-scout"]["action"], {"fixture": "hidden-hive-scout"})
        self.assertEqual(self.trace["incoming-contact"]["action"], {"key": "KP_Down"})
        for state in (first, staged, incoming, focused):
            self.assertEqual([state["diplomacy"]["relationships"][f"player:{a}"]["status"][b]
                              for a, b in ((1, 2), (2, 1))], [0, 0])
        self.assertEqual([(world["units"][1]["x"], world["units"][1]["y"])
                          for world in (first, staged, incoming, focused)], [(1, 3), (19, 71), (19, 71), (19, 71)])
        self.assertEqual(staged["units"][1]["visible_to_factions"] & 2, 0)
        for state in (incoming, focused):
            scout, rival = state["units"][:2]
            self.assertEqual((scout["x"], scout["y"], scout["movement_spent_thirds"]), (19, 69, 3))
            self.assertEqual(rival["visible_to_factions"] & 2, 2)
            self.assertEqual(state["contact_locations"]["native_encounter_xy"], [19, 69])
            self.assertEqual(state["contact_locations"]["tiles"][-1]["visible_to_factions"] & 2, 2)
            self.assertEqual(state["diplomacy"]["relationships"]["player:1"]["last_spoke"][2], 1)
        self.assertEqual(self.elements("incoming-contact")["hud-tile"]["tile_xy"], [19, 67])
        self.assertEqual(self.trace["incoming-contact"]["camera"]["target_tile_xy"], [19, 67])

    def test_incoming_notice_has_actual_channel_registered_controls_and_focus(self):
        for phase, selected in (("incoming-contact", 0), ("select-close-channel", 1)):
            point = self.trace[phase]
            self.assertEqual(point["notice"]["channel"], 4)
            registry = point["incoming_registry"]
            self.assertEqual(registry["native_list"], {"count": 3, "selected": selected})
            nodes = {node["id"]: node for node in registry["widgets"]}
            self.assertEqual(nodes["communications-officer"]["viewport_bounds"], [120, 68, 711, 387])
            self.assertEqual(nodes["incoming-choice-list"]["viewport_bounds"], [153, 267, 644, 333])
            items = self.elements(phase, "notice")
            self.assertEqual(items["notice-caption"]["label"], "COMMUNICATIONS OFFICER")
            self.assertEqual(items["portrait"]["bounds"], [148, 100, 279, 257])
            self.assertEqual(items["message-peer"]["bounds"], [289, 106, 629, 120])
            self.assertEqual(items["ok"]["bounds"], [153, 340, 644, 360])
            self.assertEqual(items["ok"]["bounds"], nodes["ok"]["viewport_bounds"])
            choices = [item for item in items.values() if item["role"] == "choice"]
            self.assertEqual([item["id"] for item in choices], ["switch-viewscreen", "close-channel", "leader-profile"])
            self.assertEqual([item["index"] for item in choices if item["selected"]], [selected])
            for i, item in enumerate(choices):
                self.assertEqual(item["bounds"], [153, 268 + i * 22, 644, 287 + i * 22])
        self.assertEqual(self.trace["select-close-channel"]["action"], {"key": "Down"})

    def test_keyboard_close_settles_in_next_year_and_records_all_seven_factions(self):
        self.assertEqual(self.trace["close-channel"]["action"], {"key": "Return"})
        for i, point in enumerate(self.points):
            world = point["state"]
            self.assertEqual(world["turn"], 1 if i < 4 else 2)
            players = [f"player:{owner}" for owner in range(1, 8)]
            self.assertEqual([row["id"] for row in world["players"]], players)
            for group in ("units", "bases"):
                self.assertEqual([row["owner"] for row in world[group]], players)
            relations = world["diplomacy"]["relationships"]
            self.assertEqual(sum(len(row["status"]) for row in relations.values()), 56)
        world = self.trace["close-channel"]["state"]
        self.assertEqual([(row["x"], row["y"]) for row in world["units"]],
                         [(19, 69), (17, 71), (14, 8), (39, 53), (35, 19), (11, 13), (16, 60)])
        self.assertEqual([row["project"]["id"] for row in world["bases"]], [1, 2, 0, 0, 0, 0, 0])
        self.assertEqual(world["research"]["player:3"]["owned_tech_ids"], [2, 3])
        self.assertEqual([row["energy"] for row in world["diplomacy"]["relationships"].values()],
                         [12, 9, 11, 111, 11, 11, 11])
        for phase in ("close-channel", "open-commlink", "close-commlink"):
            point = self.trace[phase]
            state = point["state"]
            relation = state["diplomacy"]
            self.assertEqual([relation["relationships"][f"player:{a}"]["status"][b]
                              for a, b in ((1, 2), (2, 1))], [CLOSED, CLOSED])
            self.assertEqual((relation["modal"], relation["session"]), (0, 0))
            self.assertEqual(state["contact_locations"]["native_encounter_xy"], [-1, -1])
            self.assertEqual(point["camera"]["target_tile_xy"], [19, 71])
            self.assertEqual(point["camera"]["top_left_tile_xy"], [10, 62])
            self.assertEqual(self.elements(phase)["hud-tile"]["tile_xy"], [19, 69])
            self.assertEqual(self.elements(phase)["base-label"]["bounds"], [392, 139, 473, 150])
            self.assertEqual(self.elements(phase)["mission-year"]["label"], "MISSION YEAR 2102")
            self.assertIsNone(point["notice"])

    def test_discovered_commlink_shows_yang_and_truce_then_closes(self):
        opened = self.trace["open-commlink"]
        contacts, council = opened["native"]["commlink_widgets"]
        self.assertEqual(contacts["viewport_bounds"], [662, 202, 800, 358])
        self.assertEqual(opened["state"]["contact_locations"]["commlink_window"]["viewport_bounds"],
                         contacts["viewport_bounds"])
        self.assertEqual(council["viewport_bounds"], [672, 319, 793, 337])
        items = self.elements("open-commlink")
        self.assertEqual(items["contact-yang"]["bounds"], [673, 214, 708, 223])
        self.assertEqual(items["relation-status"]["label"], "TRUCE")
        self.assertEqual(items["relation-status"]["bounds"], [756, 214, 791, 221])
        self.assertEqual(items["votes"]["label"], "VOTES: 1")
        for phase, visible in (("close-channel", False), ("open-commlink", True), ("close-commlink", False)):
            self.assertEqual(self.trace[phase]["state"]["contact_locations"]["commlink_window"]["visible"], visible)
        for phase in ("open-commlink", "close-commlink"):
            self.assertEqual(self.trace[phase]["action"], {"control": "commlink", "click_xy": [737, 372]})
        self.assertEqual(self.trace["close-commlink"]["native"]["commlink_widgets"], [])
        late = [deepcopy(point["state"]) for point in self.points[4:]]
        for row in late:
            row["contact_locations"]["commlink_window"].pop("visible")
        self.assertEqual(late, [late[0]] * 3)

    def test_existing_location_index_has_measured_geometry_and_moving_actor_points(self):
        rectangles = list(walk_geometry(self.output, ("rectangle",)))
        counts = Counter(space for _, _, _, _, space, _ in rectangles)
        self.assertEqual(counts, {VIEWPORT_SPACE: 128, "original-element-local": 15})
        self.assertEqual(sum("paint" in path or "notice" in path for _, path, _, _, _, _ in rectangles), 92)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in rectangles:
            self.assertIn(checkpoint, self.trace)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        locations = list(walk_geometry(self.output, ("point",)))
        self.assertIn(("unit-slot:1", "close-channel", MAP_TILE, [17, 71]),
                      [(label, phase, space, value) for _, _, label, phase, space, value in locations])
