"""Validate original compact Classic Hotseat negotiation with no game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-dogpile-human-commlink-energy-offer-at-800-by-600"
CASES = UI / "cases/classic-commlink-viewport.json"
RECORD = UI / "observations/smac-gog-classic-commlink-viewport.json"
ADAPTER = UI / "classic_commlink_viewport_original.py"
BASE = UI / "observations/smac-gog-classic-hotseat-dogpile-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
ADAPTER_SHA256 = "41f1fb412533d58d7a45fcf944e549e3b80ec5fbb9433bc4d4f4bb4c48066b49"
FINGERPRINT = "8063cb9d85ab7044cc2b589f527f8675a47272e7059cd0fe2297b41bcd3b642b"


class ClassicCommlinkViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.points = {point["id"]: point for point in cls.output["trace"]}
        cls.baseline, = validate_observations(
            read_json(BASE), read_json(UI / "cases/classic-hotseat-dogpile-viewport.json")).values()

    def layout(self, phase):
        return self.points[phase]["locations"]

    def elements(self, phase):
        return {entry["id"]: entry for entry in self.layout(phase)["elements"]}

    def test_exact_original_binding_and_frozen_opening(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["kind"], "original-executable")
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["scenario_sha256"], self.baseline["scenario_sha256"])
        self.assertEqual(self.output["prefix"], {
            "observation_sha256": sha256(BASE.read_bytes()).hexdigest(),
            "checkpoints": [point["id"] for point in self.baseline["trace"][:21]],
        })
        self.assertEqual(list(self.points), [
            "hive-map-ready", "commlink-open", "negotiation-open", "energy-empty", "energy-cancel-draft",
            "energy-canceled", "energy-reopened", "energy-confirm-draft", "energy-pending", "hive-declined",
            "first-map-return", "commlink-reopened", "negotiation-reopened", "final-map-return",
        ])

    def test_commlink_renders_two_original_contacts_and_council(self):
        contacts = self.elements("commlink-open")
        self.assertEqual(contacts["commlink"]["bounds"], [667, 208, 796, 357])
        self.assertEqual(contacts["santiago-name"]["bounds"], [673, 214, 727, 223])
        self.assertEqual(contacts["miriam-name"]["bounds"], [673, 232, 716, 239])
        self.assertEqual([row["label"] for row in contacts.values() if row["role"] == "option"],
                         ["1. SANTIAGO", "2. MIRIAM"])
        self.assertEqual([row["relation"] for row in contacts.values() if row["role"] == "option"],
                         ["Vendetta", "Vendetta"])
        self.assertEqual(contacts["council-label"]["label"], "COUNCIL")
        self.assertEqual(contacts["votes"]["label"], "VOTES: 42")
        self.assertEqual(self.layout("commlink-open"), self.layout("commlink-reopened"))

    def test_human_negotiation_has_two_painted_sides_and_eleven_controls(self):
        board = self.elements("negotiation-open")
        self.assertEqual(board["hive-name"]["label"], "CHAIRMAN YANG")
        self.assertEqual(board["spartans-name"]["label"], "COLONEL SANTIAGO")
        self.assertEqual(board["hive-portrait"]["bounds"], [31, 58, 195, 255])
        self.assertEqual(board["spartans-portrait"]["bounds"], [606, 58, 769, 255])
        self.assertEqual(board["status"]["bounds"], [456, 15, 524, 26])
        self.assertEqual(board["give-energy"]["bounds"], [214, 289, 396, 309])
        self.assertEqual([row["label"] for row in board.values() if row["role"] == "button"], [
            "SHARE TECH", "GIVE ENERGY", "OFFER ALL TECH", "ATTACK MY ENEMY",
            "PLEDGE TRUCE", "MAKE TREATY", "SPEAK PACT", "END PACT",
            "ACCEPT OFFER", "DECLINE OFFER", "END TRANSMISSION",
        ])
        for side in ("hive", "spartans"):
            self.assertEqual(board[f"{side}-decision"]["label"], "NEGOTIATING")
            self.assertEqual(board[f"{side}-offer-caption"]["label"], "- NO OFFERS -")

    def test_genuine_draft_cancel_and_pending_offer(self):
        empty, draft = (self.layout(phase) for phase in ("energy-empty", "energy-cancel-draft"))
        self.assertTrue(empty["amount_selected"])
        self.assertEqual(empty["rendered_amount"], "0")
        self.assertFalse(draft["amount_selected"])
        self.assertEqual(draft["rendered_amount"], "10")
        self.assertEqual(self.elements("energy-empty")["amount-selection"]["bounds"], [268, 290, 275, 307])
        self.assertEqual(self.elements("energy-cancel-draft")["amount"]["bounds"], [269, 293, 281, 304])
        self.assertEqual(self.elements("energy-cancel-draft")["cancel"]["bounds"], [401, 323, 619, 343])
        self.assertEqual(self.layout("energy-canceled"), self.layout("negotiation-open"))
        self.assertEqual(self.layout("energy-reopened"), empty)
        self.assertEqual(self.layout("energy-confirm-draft"), draft)
        pending = self.elements("energy-pending")
        self.assertEqual(pending["energy-offer"]["bounds"], [268, 77, 326, 91])
        self.assertEqual(self.layout("energy-pending")["pending_hive_energy"], 10)
        self.assertEqual(pending["spartans-offer-caption"]["label"], "- NO OFFERS -")

    def test_local_decline_and_pending_offer_survive_end_transmission(self):
        declined = self.elements("hive-declined")
        self.assertEqual(declined["decline"]["bounds"], [310, 341, 488, 361])
        self.assertEqual(declined["end"]["bounds"], [490, 341, 665, 361])
        self.assertEqual(declined["hive-decision"]["label"], "DECLINE")
        self.assertEqual(declined["hive-decision"]["bounds"], [86, 236, 140, 247])
        self.assertEqual(declined["spartans-decision"]["label"], "NEGOTIATING")
        self.assertEqual(self.layout("hive-declined")["pending_hive_energy"], 10)
        self.assertEqual(self.layout("hive-declined"), self.layout("negotiation-reopened"))
        for phase in ("hive-map-ready", "first-map-return", "final-map-return"):
            self.assertEqual(self.layout(phase), self.layout("hive-map-ready"))
            self.assertEqual(self.elements(phase)["mission-year"]["label"], "MISSION YEAR 2251")
            self.assertEqual(self.elements(phase)["energy"]["label"], "ENERGY: 449")

    def test_native_guard_checks_all_players_tiles_and_corrected_homes(self):
        start, = (row for row in self.baseline["trace"] if row["id"] == "hive-map-ready")
        first = self.points["hive-map-ready"]
        self.assertEqual(first, start)
        self.assertEqual((len(first["world"]["players"]), len(first["world"]["bases"]),
                          len(first["world"]["units"]), len(first["world"]["map"]["tiles"])),
                         (7, 21, 64, 2048))
        for phase, point in self.points.items():
            if phase != "hive-map-ready":
                self.assertEqual(point["world_reference"], "hive-map-ready")

    def test_coordinates_preserve_viewport_and_original_map_spaces(self):
        rows = list(walk_geometry(self.output, ("rectangle", "point")))
        rects = [item for item in rows if item[0] == "rectangle"]
        self.assertEqual(len(rects), 428)
        for _, _, _, _, space, (left, top, right, bottom) in rects:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertEqual(sum(row[0] == "point" and row[4] == MAP_TILE for row in rows), 2136)
        self.assertTrue(any(kind == "rectangle" and label == "10 ENERGY" and phase == "negotiation-reopened"
                            and bounds == [268, 77, 326, 91] for kind, _, label, phase, _, bounds in rows))


if __name__ == "__main__":
    unittest.main()
