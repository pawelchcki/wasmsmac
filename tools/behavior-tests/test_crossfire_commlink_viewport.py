"""Verify the original compact Hive Commlink, diplomacy focus and treaty refusal."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry
from protocol import canonical
from ui import hive_diplomacy_locations_contract as wide


ROOT = Path(__file__).parent
UI = ROOT / "ui"
CASES = UI / "cases/crossfire-commlink-viewport.json"
REFERENCE = ROOT / "state_trace/observations/smacx-gog-2.0-hive-commlink-negotiation.json"
LOCAL = "original-element-local"
POPUP = [66, 0, 766, 387]
COMMLINK = [684, 365, 790, 379]


class CrossfireCommlinkViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        case, = suite["cases"]
        cls.spec = case["input"]
        cls.record = read_json(UI / "observations/smacx-gog-2.0-crossfire-commlink-viewport.json")
        cls.output = validate_observations(cls.record, suite)[case["id"]]
        cls.trace = {point["id"]: point for point in cls.output["trace"]}
        previous, = read_json(REFERENCE)["observations"]
        cls.previous = {point["id"]: {key: value for key, value in point["state"].items() if key != "diplomacy_ui"}
                        for point in previous["output"]["checkpoints"]}

    def paint(self, phase):
        elements = self.trace[phase]["paint"]["elements"]
        result = {entry["id"]: entry for entry in elements}
        self.assertEqual(len(result), len(elements))
        return result

    def test_two_fresh_pinned_originals_and_matching_wide_native_checkpoints(self):
        reference = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(reference["contract"], "ui.crossfire_commlink_viewport.v1")
        self.assertEqual(reference["executable_sha256"], EXECUTABLE_SHA256)
        self.assertEqual(reference["engine_version"], "wine-11.20")
        self.assertEqual(reference["state_baseline_sha256"], sha256(REFERENCE.read_bytes()).hexdigest())
        self.assertEqual(reference["map_sha256"], read_json(REFERENCE)["reference"]["map_sha256"])
        self.assertEqual((self.output["space"], self.output["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output["desktop"], {"current": [800, 600], "maximum": [800, 600]})
        self.assertEqual(self.output["audio_route"], "private-null-sink")
        self.assertEqual(self.output["matched_wide_checkpoints"], 9)
        self.assertEqual(list(self.trace), ["before-contact-setup", *wide.STEPS])
        self.assertEqual(list(self.trace), [step["id"] for step in self.spec["steps"]])
        for phase, expected in self.previous.items():
            self.assertEqual(self.trace[phase]["native"], expected["diplomacy"])
            self.assertEqual(self.trace[phase]["state_sha256"], sha256(canonical(expected).encode()).hexdigest())

    def test_setup_uses_only_two_declared_contact_words_and_preserves_all_factions(self):
        first = self.trace["initial-known-contact"]
        opening = deepcopy(self.previous["initial-known-contact"])
        for change in self.spec["contact"]:
            opening["diplomacy"]["relationships"][f"player:{change['from']}"]["status"][change["to"]] = change["prior_status"]
        self.assertEqual(self.trace["before-contact-setup"]["native"], opening["diplomacy"])
        self.assertEqual(self.trace["before-contact-setup"]["state_sha256"], sha256(canonical(opening).encode()).hexdigest())
        self.assertEqual(first["action"], {"fixture": "known-contact"})
        state = self.output["world"]
        self.assertEqual(state["turn"], 1)
        self.assertEqual(state["map"], {"width": 40, "height": 80})
        self.assertEqual([row["id"] for row in state["players"]], list(range(1, 8)))
        for name in ("bases", "units"):
            self.assertEqual([row["owner"] for row in state[name]], list(range(1, 8)))
        for point in self.trace.values():
            self.assertEqual(point["camera"], self.trace["before-contact-setup"]["camera"])
            self.assertEqual(point["camera"]["target_tile_xy"], [19, 67])
            self.assertEqual(sum(len(player["status"]) for player in point["native"]["relationships"].values()), 56)
            self.assertEqual([row["energy"] for row in point["native"]["relationships"].values()],
                             [11, 10, 10, 110, 10, 10, 10])

    def test_compact_contact_panel_right_edge_and_measured_hail(self):
        opening = self.trace["commlink-open"]
        contacts, council = opening["commlink_widgets"]
        self.assertEqual(contacts["viewport_bounds"], [662, 202, 800, 358])
        self.assertEqual(council["local_bounds"], [10, 117, 131, 135])
        self.assertEqual(council["viewport_bounds"], [672, 319, 793, 337])
        self.assertEqual(opening["focused_widget"]["id"], "world-map")
        items = self.paint("commlink-open")
        self.assertEqual(items["commlink"]["bounds"], COMMLINK)
        self.assertEqual(opening["native_commlink_button"], COMMLINK)
        self.assertEqual(items["contact-list"]["bounds"], [667, 208, 796, 358])
        self.assertEqual(items["yang"]["label"], "1. YANG")
        self.assertEqual(items["yang"]["bounds"], [673, 214, 708, 223])
        self.assertEqual(items["council"]["bounds"], council["viewport_bounds"])
        self.assertEqual(items["votes"]["label"], "VOTES: 1")
        self.assertEqual(self.trace["hive-greeting"]["action"], {"control": "yang", "click_xy": [690, 218]})
        self.assertEqual(opening["action"], {"control": "commlink", "click_xy": [737, 372]})
        self.assertEqual(self.trace["initial-known-contact"]["commlink_widgets"], [])

    def test_portrait_header_message_bands_and_footer_at_top_edge(self):
        for phase, count in zip(wide.CHOICES, (4, 4, 2, 3, 3, 1), strict=True):
            point = self.trace[phase]
            self.assertEqual(point["popup_widgets"][0]["viewport_bounds"], POPUP)
            self.assertTrue(point["popup_widgets"][0]["subtree_visible"])
            items = self.paint(phase)
            self.assertEqual(items["popup-edge"]["bounds"], [90, 0, 710, 1])
            self.assertEqual(items["popup-edge"]["viewport_edges"], ["top"])
            self.assertEqual(items["dialog-caption"]["label"], "HIVE - NONCOMMITTAL")
            self.assertEqual(items["portrait"]["bounds"], [94, 32, 225, 189])
            self.assertEqual(items["ok"]["bounds"], [99, 337, 699, 357])
            self.assertEqual(sum(item.startswith("message-line-") for item in items), count)
            self.assertEqual(items["bioscan-pane"]["bounds"], [8, 403, 131, 591])
            self.assertEqual(items["video-pane"]["bounds"], [134, 403, 241, 591])
            self.assertEqual(items["hq-pane"]["bounds"], [554, 404, 792, 550])
            for identity in wide.HUD:
                self.assertIn(identity, items)
        self.assertEqual(self.trace["tech-barter"]["action"], {"control": "ok", "click_xy": [399, 347]})

    def test_treaty_refusal_focus_native_retained_dialog_and_return(self):
        for phase, roles in wide.CHOICES.items():
            point = self.trace[phase]
            rows = [row for row in self.paint(phase).values() if row["role"] == "choice"]
            self.assertEqual(tuple(row["id"] for row in rows), roles)
            expected = 1 if phase == "treaty-refusal-highlight" else 0
            self.assertEqual(point["native_list"], {"count": len(roles), "selected": expected} if roles else None)
            self.assertEqual([row["index"] for row in rows if row["selected"]], [expected] if roles else [])
            self.assertEqual(point["focused_widget"], {"id": "profile", "parent": "lower-hud",
                                                       "viewport_bounds": [402, 550, 533, 570]})
            for index, row in enumerate(rows):
                self.assertEqual(row["bounds"], [99, 200 + index * 22, 696, 219 + index * 22])
        self.assertEqual(self.trace["treaty-refusal-highlight"]["action"], {"key": "Down"})
        retained = {node["id"]: node for node in self.trace["treaty-refusal-highlight"]["popup_widgets"]}
        self.assertFalse(retained["dialog-1"]["subtree_visible"])
        self.assertTrue(retained["dialog-1/choice-list"]["local_visible"])
        self.assertFalse(retained["dialog-1/choice-list"]["subtree_visible"])
        self.assertEqual(self.paint("treaty-refusal-highlight")["diplomacy-status"]["label"], "NONE")
        self.assertEqual(self.paint("truce-further-business")["diplomacy-status"]["label"], "TRUCE")
        last = self.trace["returned-to-map"]
        self.assertEqual(last["native"]["session"], 0)
        self.assertEqual(last["native"]["modal"], 0)
        pair = [last["native"]["relationships"][f"player:{a}"]["status"][b] for a, b in ((1, 2), (2, 1))]
        self.assertEqual(pair, [0x8801000C, 0x8801000C])
        self.assertTrue(all(value & 0x4 and not value & 0x2 for value in pair))
        self.assertEqual(last["focused_widget"]["id"], "commlink")
        self.assertFalse(last["popup_widgets"][0]["subtree_visible"])
        self.assertEqual(last["commlink_widgets"], [])
        self.assertEqual(self.paint("returned-to-map"), self.paint("initial-known-contact"))

    def test_location_index_preserves_physical_and_native_local_rectangles(self):
        locations = list(walk_geometry(self.output, ("rectangle",)))
        counts = Counter(space for _, _, _, _, space, _ in locations)
        self.assertEqual(counts, {VIEWPORT_SPACE: 386, LOCAL: 38})
        for _, path, _, phase, space, (left, top, right, bottom) in locations:
            self.assertIn(phase, self.trace)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)["viewport_size"], [800, 600])
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
