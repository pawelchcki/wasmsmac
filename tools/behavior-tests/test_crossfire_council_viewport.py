"""Check original compact Council agenda, candidate focus, election and geometry."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry
from ui import planetary_council_locations_contract as council
from ui import planetary_governor_vote_contract as election


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/crossfire-council-viewport.json"
OBS = UI / "observations"
WIDE_COUNCIL = OBS / "smacx-gog-2.0-planetary-council-locations.json"
WIDE_VOTE = OBS / "smacx-gog-2.0-planetary-governor-vote.json"
COMMLINK = OBS / "smacx-gog-2.0-crossfire-commlink-viewport.json"
WIDE_CASE = "original-council-all-gaian-contacts-agenda"
BOARD = [10, 0, 822, 387]


class CrossfireCouncilViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.spec = case["input"]
        cls.record = read_json(OBS / "smacx-gog-2.0-crossfire-council-viewport.json")
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        cls.agenda = next(item["output"] for item in read_json(WIDE_COUNCIL)["observations"] if item["id"] == WIDE_CASE)
        result, = read_json(WIDE_VOTE)["observations"]
        cls.wide_vote = result["output"]

    def elements(self, phase):
        entries = self.trace[phase]["paint"]["elements"]
        result = {entry["id"]: entry for entry in entries}
        self.assertEqual(len(result), len(entries))
        return result

    def test_pinned_repeat_backed_compact_world_matches_both_wide_sources(self):
        ref = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(ref["contract"], "ui.crossfire_council_viewport.v1")
        self.assertEqual(ref["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(ref["engine_version"], "wine-11.20")
        self.assertEqual(ref["map_sha256"], read_json(WIDE_COUNCIL)["reference"]["map_sha256"])
        for key, source in (("wide_council_sha256", WIDE_COUNCIL), ("wide_vote_sha256", WIDE_VOTE),
                            ("compact_commlink_sha256", COMMLINK)):
            self.assertEqual(ref[key], sha256(source.read_bytes()).hexdigest())
        self.assertEqual((self.output["space"], self.output["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(list(self.trace), [step["id"] for step in self.spec["steps"]])
        self.assertEqual(self.output["matched_wide_checkpoints"], 8)
        self.assertEqual(len(self.trace), 9)
        for point in (*self.agenda["trace"], *self.wide_vote["trace"]):
            self.assertEqual(self.trace[point["id"]]["state_sha256"], point["state_sha256"])
        compact = read_json(COMMLINK)["observations"][0]["output"]
        self.assertEqual(self.trace["before-contact-setup"]["state_sha256"], compact["trace"][0]["state_sha256"])
        self.assertEqual(self.trace["before-contact-setup"]["diplomacy"], compact["trace"][0]["native"])
        self.assertEqual(self.output["world"], compact["world"])
        for point in self.trace.values():
            self.assertEqual(point["camera"], compact["trace"][0]["camera"])
            self.assertEqual(point["diplomacy"]["session"], 0)

    def test_actual_contact_and_ballot_relationship_changes_are_distinct(self):
        before = self.trace["before-contact-setup"]["diplomacy"]["relationships"]
        setup = self.trace["initial"]["diplomacy"]["relationships"]
        ballot = self.trace["open-ballot"]["diplomacy"]["relationships"]
        self.assertEqual(self.trace["initial"]["action"], {"fixture": "full-gaian-contacts"})
        self.assertEqual(self.output["contact_fixture"], [
            {"from": a, "to": b, "prior_status": 0, "initial_status": 8}
            for other in range(2, 8) for a, b in ((1, other), (other, 1))
        ])

        def changes(old, new):
            rows = []
            for owner in range(1, 8):
                source, dest = (state[f"player:{owner}"] for state in (old, new))
                self.assertEqual({key: value for key, value in source.items() if key != "status"},
                                 {key: value for key, value in dest.items() if key != "status"})
                for target, (a, b) in enumerate(zip(source["status"], dest["status"], strict=True)):
                    if a != b:
                        rows.append((owner, target, a, b))
            return rows

        self.assertEqual(set(changes(before, setup)), {(a, b, 0, 8) for other in range(2, 8)
                                                       for a, b in ((1, other), (other, 1))})
        self.assertEqual(set(changes(setup, ballot)), {(a, b, 0, 8) for a in range(2, 8)
                                                       for b in range(2, 8) if a != b})
        self.assertEqual(self.trace["open-council"]["diplomacy"]["relationships"], setup)
        for phase in ("open-vote", "select-deirdre", "cast-vote", "close-result"):
            self.assertEqual(self.trace[phase]["diplomacy"]["relationships"], ballot)
        self.assertEqual(sum(len(row["status"]) for row in ballot.values()), 56)
        self.assertEqual([row["energy"] for row in ballot.values()], [11, 10, 10, 110, 10, 10, 10])

    def test_compact_contacts_and_real_agenda_motion(self):
        for phase in ("open-commlink", "open-council", "close-result"):
            items = self.elements(phase)
            self.assertEqual([items[f"contact-{name}"]["label"] for name in council.CONTACTS],
                             [f"{i}. {name.upper()}" for i, name in enumerate(council.CONTACTS, 1)])
            contact, button = self.trace[phase]["native"]["commlink_widgets"]
            self.assertEqual(contact["viewport_bounds"], [662, 202, 800, 358])
            self.assertEqual(button["viewport_bounds"], [672, 319, 793, 337])
            self.assertEqual(items["council"]["bounds"], button["viewport_bounds"])
            self.assertEqual(items["votes"]["label"], "VOTES: 1")
            self.assertEqual(items["council"]["selected"], phase == "open-council")
        point = self.trace["open-council"]
        self.assertEqual(point["action"], {"control": "council", "click_xy": [732, 328]})
        self.assertEqual(point["native"]["native_list"], {"count": 1, "selected": 0})
        nodes = {item["id"]: item for item in point["native"]["popup_widgets"]}
        self.assertEqual(nodes["protocol-director"]["viewport_bounds"], [120, 87, 711, 387])
        self.assertEqual(nodes["agenda-list"]["viewport_bounds"], [153, 249, 644, 271])
        items = self.elements("open-council")
        self.assertTrue(items["governor-motion"]["selected"])
        self.assertEqual(items["motion-effect"]["label"], "NEW GOVERNOR APPOINTED")
        self.assertEqual(items["ok"]["bounds"], nodes["ok"]["viewport_bounds"])
        self.assertEqual(items["cancel"]["bounds"], nodes["cancel"]["viewport_bounds"])

    def test_board_preserves_all_seven_seats_and_actual_native_overflow(self):
        for phase in ("open-ballot", "open-vote", "select-deirdre", "cast-vote"):
            native = self.trace[phase]["native"]
            self.assertEqual(native["council_window"]["viewport_bounds"], BOARD)
            self.assertTrue(native["council_window"]["subtree_visible"])
            self.assertEqual(native["council_viewport_intersection"],
                             {"viewport_bounds": [10, 0, 800, 387], "overflow_edges": ["right"]})
        for phase, order in (("open-ballot", council.LEADERS), ("cast-vote", election.RESULT_SEATS)):
            items = self.elements(phase)
            self.assertEqual([item["id"] for item in items.values() if item["id"].endswith("-portrait")],
                             [f"seat-{name}-portrait" for name in order])
            for name in order:
                self.assertEqual(items[f"seat-{name}-weight"]["label"], "2 VOTES" if name == "lal" else "1 VOTE")
                self.assertIn(f"seat-{name}-emblem", items)
            self.assertEqual(items["board-top-stroke"]["bounds"], [34, 0, 766, 1])
        self.assertNotIn("seat-deirdre-vote", self.elements("open-ballot"))
        self.assertEqual(self.elements("cast-vote")["seat-deirdre-vote"]["label"], "DEIRDRE")
        self.assertEqual(self.elements("cast-vote")["seat-lal-portrait"]["bounds"], [341, 30, 459, 174])
        self.assertEqual(self.elements("cast-vote")["result"]["label"], "LAL ELECTED")

    def test_candidate_focus_and_completed_original_election(self):
        for phase, focused in (("open-vote", 0), ("select-deirdre", 1)):
            items = self.elements(phase)
            self.assertEqual(items["candidates-title"]["label"], "ELIGIBLE CANDIDATES")
            rows = [item for item in items.values() if item["role"] == "choice"]
            self.assertEqual([row["label"] for row in rows], [name.upper() for name in election.CANDIDATES])
            self.assertEqual([row["index"] for row in rows if row["selected"]], [focused])
            for index, row in enumerate(rows):
                self.assertEqual(row["bounds"], [153, 273 + 22 * index, 644, 292 + 22 * index])
        self.assertEqual(self.trace["select-deirdre"]["action"], {"key": "Down"})
        for point in self.wide_vote["trace"]:
            self.assertEqual(self.trace[point["id"]]["native"]["election"], point["election"])
        result = self.trace["cast-vote"]["native"]
        self.assertEqual(result["election"]["governor"], 7)
        self.assertEqual(result["election"]["faction_votes"], list(range(1, 8)))
        self.assertEqual(result["election"]["vote_weights"], [1, 1, 1, 1, 1, 1, 2])
        for phase, button in (("open-ballot", "vote"), ("cast-vote", "ok")):
            native = self.trace[phase]["native"]["council_button"]
            self.assertEqual(native["viewport_bounds"], self.elements(phase)[button]["bounds"])
        last = self.trace["close-result"]
        self.assertFalse(last["native"]["council_window"]["subtree_visible"])
        self.assertEqual(last["native"]["focused_widget"]["id"], "detail-map-control")
        self.assertEqual(last["diplomacy"]["modal"], 0)

    def test_index_keeps_measured_paint_inside_screen_and_native_root_geometry(self):
        rectangles = list(walk_geometry(self.output, ("rectangle",)))
        counts = Counter(space for _, _, _, _, space, _ in rectangles)
        self.assertEqual(counts, {VIEWPORT_SPACE: 254, "original-element-local": 17})
        self.assertEqual(sum("paint" in path for _, path, _, _, _, _ in rectangles), 232)
        self.assertEqual(sum("council_viewport_intersection" in path for _, path, _, _, _, _ in rectangles), 4)
        for _, path, _, checkpoint, space, (left, top, right, bottom) in rectangles:
            self.assertIn(checkpoint, self.trace)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
                if "paint" in path:
                    self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertIn(("open-ballot", BOARD), [(phase, bounds) for _, path, _, phase, _, bounds in rectangles
                                               if "council_window" in path])
