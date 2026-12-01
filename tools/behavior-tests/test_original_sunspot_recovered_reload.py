"""Asset-free checks for the distinct T400 Lal first-response pilot."""

from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from state_trace import original_sunspot_recovered_reload as pilot


def state(session=0, modal=0, peer=0, visible=False, heading=None):
    row = {"native": {"commlink": 0, "modal": modal, "session": session, "peer_slot": peer},
           "commlink_window": {"visible": visible, "bounds": [889, 361, 1022, 513]}}
    if heading:
        row.update(paint={"heading": {"text": heading}}, dialog_visible=True)
    return row


class RecoveredSunspotReloadTests(unittest.TestCase):
    def test_outcome_does_not_require_belligerence_or_assume_a_session(self):
        for heading in ("PEACEKEEPERS - BELLIGERENT", "PEACEKEEPERS - NONCOMMITTAL"):
            response = state(1, 1, 7, heading=heading)
            self.assertEqual(pilot.outcome([response]), "lal-session-and-dialog-heading-observed")
        self.assertEqual(pilot.outcome([state(1, 1, 7)]), "lal-session-observed-dialog-paint-incomplete")
        self.assertEqual(pilot.outcome([state(visible=True)]), "list-open-and-no-session-at-sampled-boundaries")
        self.assertEqual(pilot.outcome([state(1, 1, 2)]), "other-observed-native-state")

    def test_capture_sends_only_the_measured_commlink_and_lal_inputs(self):
        instance = pilot.RecoveredPilot.__new__(pilot.RecoveredPilot)
        baseline = {"turn": 401, "players": []}
        clicks = []
        instance.driver = SimpleNamespace(click=lambda *point: clicks.append(point), metadata=pilot.CAMPAIGN_PROVENANCE)
        instance.live = SimpleNamespace(original=SimpleNamespace(native=lambda driver: baseline))
        instance.native_ui = lambda: state()["native"]
        instance.window = lambda: state()["commlink_window"]
        instance.frame = lambda name: None
        instance.button = lambda image: {"label": "COMMLINK", "bounds": [908, 531, 1014, 547]}
        target = {"leader": "LAL", "owner_slot": 7, "point": [910, 425], "glyph_bounds": [900, 420, 921, 431]}
        instance.open_list = lambda world: dict(state(visible=True), target=target)
        instance.post_click = lambda world: ([state(1, 1, 7, heading="PEACEKEEPERS - BELLIGERENT")], 0)
        report = {"native_turn": 401, "year": 2501, "save_sha256": pilot.SAVE_SHA256,
                  "fresh_process": True, "fresh_native_turn": 1,
                  "exact_native_fields": dict.fromkeys(("turn", "map", "players", "bases", "units"), True),
                  "exact_extended_fields": dict.fromkeys(("queues", "prototype_registry", "world_tiles",
                                                           "entity_locations"), True)}
        record = instance.capture(report, {"state": {"native": baseline}})
        self.assertEqual(clicks, [(961, 539), (910, 425)])
        self.assertEqual(record["click"]["count"], 1)
        self.assertEqual(record["first_visible_dialog_sample"], 0)

        clicks.clear()
        target["point"] = [923, 444]
        blocked = instance.capture(report, {"state": {"native": baseline}})
        self.assertEqual(clicks, [(961, 539)])
        self.assertEqual(blocked["outcome"], "input-guard-unresolved")

    def test_scope_demands_exact_t400_save_name_clock_and_bytes(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            campaign, saves = root / "campaign", root / "saves"
            campaign.mkdir(mode=0o700)
            saves.mkdir(mode=0o700)
            save = saves / "TRACE400.SAV"
            save.write_bytes(b"synthetic T400 fixture only")
            save.chmod(0o600)
            digest = sha256(save.read_bytes()).hexdigest()
            world, receipt = campaign / "my2501.private.json", campaign / "save-400.private.json"
            data = {"year": 2501, "native_turn": 401, "completed_turns": 400, "sha256": digest, "path": str(save)}
            receipt.write_text(json.dumps(data))
            with patch.object(pilot, "verify_scope", return_value=[(2501, world, None)]) as verify, \
                    patch.object(pilot, "SAVE_SHA256", digest):
                self.assertEqual(pilot.scope(root), (receipt, world))
                verify.assert_called_once_with(root, 2501)
                receipt.write_text(json.dumps(dict(data, native_turn=381)))
                with self.assertRaisesRegex(ValueError, "TRACE400"):
                    pilot.scope(root)
                receipt.write_text(json.dumps(data))
                save.write_bytes(b"synthetic changed bytes")
                with self.assertRaisesRegex(ValueError, "Pinned T400"):
                    pilot.scope(root)

    def test_exact_protocol_binds_the_original_executable_and_source_adapters(self):
        from protocol import probe_request

        request = probe_request(pilot.read(pilot.CASES))
        case = pilot.authorized_case(request)
        self.assertEqual(case["input"]["commlink_source_sha256"],
                         sha256(pilot.COMMLINK_SOURCE.read_bytes()).hexdigest())
        loader = pilot.COMMLINK_SOURCE.with_name("original_campaign_reload.py")
        self.assertEqual(case["input"]["reload_adapter_sha256"], sha256(loader.read_bytes()).hexdigest())
        self.assertEqual(case["input"]["executable_sha256"], pilot.CAMPAIGN_PROVENANCE["executable_sha256"])
        request["cases"][0]["input"]["lal_clicks"] = True
        with self.assertRaisesRegex(ValueError, "exact authorized"):
            pilot.authorized_case(request)

    def test_protocol_preserves_first_paint_native_geometry_and_all_samples(self):
        from copy import deepcopy

        # Synthetic structure test, independent of both owner captures.
        closed = state()
        row = {"leader": "LAL", "label": "5. LAL", "owner_slot": 7, "glyph_bounds": [897, 441, 922, 448]}
        opened = dict(state(visible=True), target=dict(row, point=[909, 444]), paint={
            "rows": [row], "council": {"label": "COUNCIL", "bounds": [892, 470, 1019, 494]},
            "votes": {"text": "VOTES: 14", "bounds": [918, 495, 1005, 510]},
        })
        tree = [
            {"id": "portrait", "kind": "portrait-popup", "subtree_visible": True,
             "local_bounds": [198, 100, 823, 550], "viewport_bounds": [198, 100, 823, 550]},
            {"id": "portrait/dialog", "kind": "modal-dialog", "subtree_visible": True,
             "local_bounds": [1, 7, 623, 428], "viewport_bounds": [199, 107, 821, 528]},
        ]
        paint = {"space": pilot.SPACE, "size": pilot.VIEWPORT,
                 "heading": {"text": pilot.HEADING, "glyph_bounds": [400, 116, 621, 126]},
                 "body": [{"text": "SYNTHETIC TRANSCRIPT", "glyph_bounds": [350, 139, 490, 153]}],
                 "controls": [{"id": "portrait/dialog/ok", "label": "OK", "bounds": pilot.FIRST_OK}]}
        after = [dict(state(1, 1, 7), index=n, native_turn=401, exact_native_world=True,
                      portrait_visible=True, dialog_visible=True, portrait_widgets=tree, paint=paint,
                      frame="private-synthetic-frame.png") for n in range(5)]
        output = {"year": 2501, "native_turn": 401, "viewport_size": [1024, 768], "outcome": pilot.DIALOG_OUTCOME,
                  "first_visible_dialog_sample": 0, "before": closed, "open": opened, "after": after,
                  "open_input": {"label": "COMMLINK", "bounds": [908, 531, 1014, 547], "point": [961, 539]},
                  "click": {"point": [909, 444], "owner_slot": 7, "count": 1},
                  "reload": {"year": 2501, "native_turn": 401, "save_sha256": pilot.SAVE_SHA256,
                             "executable_sha256": pilot.CAMPAIGN_PROVENANCE["executable_sha256"],
                             "fresh_process": True, "fresh_native_turn": 1, "original_summary_year": "MISSION YEAR 2501",
                             "exact_native_fields": dict.fromkeys(("turn", "map", "players", "bases", "units"), True),
                             "exact_extended_fields": dict.fromkeys(("queues", "prototype_registry", "world_tiles",
                                                                     "entity_locations"), True),
                             "exact_diplomacy_fields": {"peer_slot": False}, "dialog_peer_slot_before_after": [7, 0],
                             "load_controls": [], "summary_controls": [], "save_path": "/synthetic-private/TRACE400.SAV"}}
        recorded = pilot.normalized(output)
        self.assertEqual(recorded["first_dialog_paint"], paint)
        self.assertEqual(recorded["after"][4]["portrait_widgets"], tree)
        self.assertNotIn("frame", recorded["after"][0])
        self.assertNotIn("save_path", recorded["reload"])
        for defect, message in (("hit", "one actual click"), ("clock", "native world differs"),
                                ("sample0", "first T400 response"), ("samples", "five actual"),
                                ("paint", "OK paint"), ("heading", "heading"),
                                ("registry", "registry is incomplete")):
            with self.subTest(defect=defect), self.assertRaisesRegex(ValueError, message):
                wrong = deepcopy(output)
                if defect == "hit":
                    wrong["click"]["point"] = [923, 444]
                elif defect == "clock":
                    wrong["after"][-1]["native_turn"] = 402
                elif defect == "sample0":
                    wrong["first_visible_dialog_sample"] = 1
                elif defect == "samples":
                    wrong["after"].pop()
                elif defect == "paint":
                    wrong["after"][0]["paint"]["controls"][0]["bounds"] = [212, 505, 811, 525]
                elif defect == "heading":
                    wrong["after"][0]["paint"]["heading"]["text"] = "PEACEKEEPERS - NONCOMMITTAL"
                else:
                    wrong["after"][0]["portrait_widgets"][1]["subtree_visible"] = False
                pilot.normalized(wrong)


class RecoveredSunspotRecordedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from compare import validate_observations

        cls.archive = pilot.CASES.parent.parent / "observations/smacx-gog-2.0-original-sunspot-reload-t400.json"
        cls.record = pilot.read(cls.archive)
        indexed = validate_observations(cls.record, pilot.read(pilot.CASES))
        cls.output, = indexed.values()

    def test_exact_repeat_archive_and_original_adapter_provenance(self):
        self.assertEqual(sha256(self.archive.read_bytes()).hexdigest(),
                         "48f853d9154253ebac860207d26da716b2777ee37c6177111352661e9c7587b9")
        self.assertEqual(self.record["repeat"], 2)
        ref = self.record["reference"]
        self.assertEqual(ref["kind"], "original-executable")
        self.assertEqual(ref["contract"], pilot.ALGORITHM)
        self.assertEqual(ref["adapter_sha256"], "19402796d8da3b8fab245d18f20542d0b624cf984f32021c82dbc74cd06195db")
        for field in ("executable_sha256", "assets_sha256", "engine_version"):
            self.assertEqual(ref[field], pilot.CAMPAIGN_PROVENANCE[field])
        loader = SimpleNamespace(__file__=pilot.COMMLINK_SOURCE.with_name("original_campaign_reload.py"))
        vision = SimpleNamespace(vision=SimpleNamespace(version=ref["ocr_version"],
                                                        model_sha256=ref["ocr_model_sha256"]))
        measured = pilot.protocol_metadata(SimpleNamespace(metadata=ref), vision, loader)
        self.assertEqual(measured, ref)

    def test_measured_closed_open_click_and_native_samples(self):
        output = self.output
        self.assertEqual((output["year"], output["native_turn"], output["outcome"]),
                         (2501, 401, pilot.DIALOG_OUTCOME))
        reload = output["reload"]
        self.assertEqual(reload["save_sha256"], pilot.SAVE_SHA256)
        self.assertEqual(reload["dialog_peer_slot_before_after"], [7, 0])
        self.assertTrue(all(reload["exact_native_fields"].values()))
        self.assertEqual(reload["exact_extended_fields"], {
            "all_faction_diplomacy": False, "entity_locations": True, "prototype_registry": True,
            "queues": True, "world_tiles": True,
        })
        self.assertEqual(reload["exact_diplomacy_fields"], {
            "commlink": True, "modal": True, "peer_slot": False, "relationships": True, "session": True,
        })
        self.assertEqual(output["before"]["commlink_window"], {"bounds": [886, 357, 1024, 513], "visible": False})
        self.assertEqual(output["before"]["native"], {"commlink": 0, "modal": 0, "session": 0, "peer_slot": 0})
        self.assertEqual(output["open_input"], {"label": "COMMLINK", "bounds": [908, 533, 1014, 547],
                                                "point": [961, 540]})
        pilot.validate_open(output["open"])
        self.assertEqual([row["label"] for row in output["open"]["paint"]["rows"]],
                         ["1. YANG", "2. MORGAN", "3. SANTIAGO", "4. MIRIAM", "5. LAL"])
        self.assertEqual(output["open"]["paint"]["votes"], {"text": "VOTES: 14", "bounds": [927, 500, 984, 507]})
        self.assertEqual(output["click"], {"owner_slot": 7, "point": [909, 444], "count": 1})
        self.assertEqual(output["first_visible_dialog_sample"], 0)
        self.assertEqual([row["index"] for row in output["after"]], [0, 1, 2, 3, 4])
        for row in output["after"]:
            self.assertEqual((row["native_turn"], row["native"], row["exact_native_world"]),
                             (401, {"commlink": 0, "modal": 1, "peer_slot": 7, "session": 1}, True))
            self.assertFalse(row["commlink_window"]["visible"])
            self.assertTrue(row["portrait_visible"] and row["dialog_visible"])
            self.assertEqual([(node["kind"], node["local_bounds"], node["viewport_bounds"])
                              for node in row["portrait_widgets"]], [
                ("portrait-popup", [178, 105, 878, 555], [178, 105, 878, 555]),
                ("modal-dialog", [0, 0, 700, 450], [178, 105, 878, 555]),
                ("flat-button", [33, 400, 633, 420], [211, 505, 811, 525]),
            ])
            self.assertTrue(all(node["local_visible"] and node["subtree_visible"] for node in row["portrait_widgets"]))

    def test_first_dialog_paint_stays_in_client_viewport_coordinates(self):
        paint = self.output["first_dialog_paint"]
        self.assertEqual((paint["space"], paint["size"]), ("viewport-pixels-top-left", [1024, 768]))
        self.assertEqual(paint["heading"], {"text": "PEACEKEEPERS - BELLIGERENT", "glyph_bounds": [401, 116, 620, 126]})
        self.assertEqual([line["glyph_bounds"] for line in paint["body"]],
                         [[347, 143, 793, 158], [347, 163, 797, 178], [346, 183, 483, 198]])
        self.assertTrue(all(line["text"] for line in paint["body"]))
        self.assertEqual(paint["controls"], [
            {"id": "portrait-popup/dialog-0/button-0", "label": "OK", "bounds": [211, 505, 811, 525]},
        ])
        self.assertNotEqual(paint["controls"][0]["bounds"], self.output["after"][0]["portrait_widgets"][2]["local_bounds"])
