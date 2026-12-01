"""Verify exact catalogue pointers against the normalized organic election."""

from collections import Counter
import json
from pathlib import Path
import unittest

from state_trace.lal_organic_council_locations import SOURCE, lal_organic_council_locations


def resolve(document, pointer):
    for token in pointer[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        document = document[int(key)] if isinstance(document, list) else document[key]
    return document


class LalOrganicCouncilLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parent
        cls.document = json.loads((root / SOURCE).read_text())
        cls.rows = list(lal_organic_council_locations(root, ("point", "rectangle")))

    def test_exact_pointers_and_complete_native_positions(self):
        self.assertEqual(Counter(row["kind"] for row in self.rows), {"point": 333, "rectangle": 72})
        pairs = {(row["checkpoint_pointer"], row["pointer"]) for row in self.rows}
        self.assertEqual(len(pairs), 405)
        stages = {}
        for row in self.rows:
            stage = resolve(self.document, row["checkpoint_pointer"])
            self.assertEqual(row["checkpoint"], stage["id"])
            self.assertEqual(row["viewport_sha256"], stage["viewport_frame_sha256"])
            self.assertNotIn("repeat", row)
            source = resolve(self.document, row["pointer"])
            if row["kind"] == "point":
                self.assertEqual((row["point"], row["space"]), (source, "original-map-tile"))
                self.assertNotIn("viewport_size", row)
                actor = row["actor"]
                stages.setdefault(row["checkpoint_pointer"], set()).add((
                    actor["kind"], actor["owner_slot"], actor["native_slot"], *source,
                ))
            else:
                self.assertEqual((row["bounds"], row["space"]), (source, "viewport-pixels-top-left"))
                self.assertEqual(row["viewport_size"], [1024, 768])
                x1, y1, x2, y2 = source
                self.assertTrue(0 <= x1 < x2 <= 1024 and 0 <= y1 < y2 <= 768)
        self.assertEqual(len(stages), 7)
        for path, actual in stages.items():
            stage = resolve(self.document, path)
            native = self.document["worlds"][stage["world"]]["native"]
            expected = {(kind, a["owner"], a["runtime_id"], a["x"], a["y"])
                        for group, kind in (("units", "unit"), ("bases", "base")) for a in native[group]}
            self.assertEqual(actual, expected)

    def test_notice_option_highlight_and_result_are_distinct(self):
        rows = {row["pointer"]: row for row in self.rows if row["kind"] == "rectangle"}
        notice = rows["/primary/0/observed/ok/control_bounds"]
        unopened = rows["/primary/2/observed/rows/1/bounds"]
        selected = rows["/primary/3/observed/rows/1/bounds"]
        result = rows["/primary/4/observed/paint/result_lal/bounds"]
        self.assertEqual((notice["checkpoint"], notice["bounds"]), ("lal-convenes", [182, 422, 840, 442]))
        self.assertEqual(selected["bounds"], [183, 432, 838, 452])
        self.assertFalse(unopened["element_state"]["highlighted"])
        self.assertTrue(selected["element_state"]["highlighted"])
        self.assertEqual((result["label"], result["bounds"]), ("LAL ELECTED", [454, 519, 573, 534]))

    def test_later_readback_keeps_only_the_recorded_hidden_window(self):
        later = [row for row in self.rows if row["branch"] == "later-governor-readback"]
        window, = (row for row in later if row["kind"] == "rectangle")
        self.assertEqual(window["pointer"], "/later_governor_readback/observed/native_window/viewport_bounds")
        self.assertEqual(window["element_state"], {"local_visible": False, "subtree_visible": False})
        for row in later:
            self.assertEqual(row["governor_pointer"], "/later_governor_readback/observed/actual_session/governor")
            self.assertEqual(row["governor_slot"], resolve(self.document, row["governor_pointer"]))
            self.assertEqual(row["governor_slot"], 7)
        self.assertTrue(all("governor_slot" not in row for row in self.rows if row["checkpoint"] == "candidate-picker"))
