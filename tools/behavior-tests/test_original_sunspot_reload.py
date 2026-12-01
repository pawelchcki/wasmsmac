"""Asset-free tests for the pinned T380 continuation and outcome boundaries."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from state_trace import original_sunspot_reload as pilot


def loader_fixture():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets")
    args = parser.parse_args()
    with ExitStack() as lifetime:
        driver = {"closed": False}
        lifetime.callback(driver.update, closed=True)
        Campaign(driver, "synthetic-vision", Path("private-test-output"), Path("synthetic-saves"))
        if args.assets == "ok":
            print(json.dumps({"guard_checked": True}))
        else:
            raise ValueError("Synthetic failed native comparison")


class OriginalSunspotReloadTests(unittest.TestCase):
    def test_selects_lal_from_measured_glyph_not_fixed_old_row(self):
        world = {"players": [{"id": 7, "alive": True, "identity": {"leader_name": "Lal"}}]}
        row = {"leader": "LAL", "label": "4. LAL", "owner_slot": 7, "glyph_bounds": [900, 418, 936, 432]}
        target = pilot.choose_lal([row], world)
        self.assertEqual(target["point"], [918, 425])
        self.assertEqual(target["owner_slot"], 7)
        with self.assertRaisesRegex(ValueError, "uniquely"):
            pilot.choose_lal([row, row], world)
        with self.assertRaisesRegex(ValueError, "uniquely"):
            pilot.choose_lal([dict(row, owner_slot=6)], world)
        world["players"][0]["alive"] = False
        with self.assertRaisesRegex(ValueError, "not alive"):
            pilot.choose_lal([row], world)

    def test_open_list_reads_name_column_without_rereading_the_map_button(self):
        names = ("YANG", "MORGAN", "SANTIAGO", "MIRIAM", "LAL")
        slots = (2, 4, 5, 6, 7)
        boxes = ([897, 369, 932, 378], [897, 387, 943, 396], [896, 405, 951, 414],
                 [896, 423, 940, 430], [897, 441, 922, 448])
        world = {"players": [{"id": slot, "alive": True, "is_human": False,
                             "identity": {"leader_name": name}} for slot, name in zip(slots, names, strict=True)]}
        instance = pilot.Pilot.__new__(pilot.Pilot)
        instance.ocr = object()
        contact_ink = (0, 97, 235)
        crops = []

        def crop(region):
            crops.append(region)
            return SimpleNamespace(getdata=lambda: [contact_ink] if region[1] < 454 else [])

        def text(image, region, color, ocr):
            if region == (918, 495, 1005, 510):
                return "VOTES: 14"
            index = (region[1] - 364) // 18
            return f"{index + 1}. {names[index]}" if region[2] == 970 else "1. YANG T"

        def locate(image, region, palette):
            if region in ((892, 470, 1019, 494), (918, 495, 1005, 510)):
                return list(region)
            return boxes[(region[1] - 364) // 18]

        instance.wide = SimpleNamespace(lower=SimpleNamespace(hud=SimpleNamespace(text=text)))
        instance.live = SimpleNamespace(text=lambda *args, **kwargs: "COUNCIL")
        instance.council = SimpleNamespace(CONTACT_INK=(contact_ink,), ORANGE_FACES=set(), locate=locate)
        with patch.object(instance, "button", side_effect=AssertionError("obscured map button was reread")):
            paint = instance.contact_paint(SimpleNamespace(crop=crop), world)
        self.assertEqual(crops, [(893, y, 970, y + 17) for y in range(364, 472, 18)])
        self.assertEqual([row["label"] for row in paint["rows"]], [f"{i + 1}. {name}" for i, name in enumerate(names)])
        self.assertEqual(paint["votes"]["text"], "VOTES: 14")
        self.assertEqual(paint["council"]["label"], "COUNCIL")
        self.assertNotIn("button", paint)
        self.assertEqual(pilot.choose_lal(paint["rows"], world)["point"], [909, 444])

    def test_post_click_outcomes_are_observation_only(self):
        def sample(session, modal, peer, visible):
            return {"native": {"session": session, "modal": modal, "peer_slot": peer},
                    "commlink_window": {"visible": visible}}

        idle = sample(0, 0, 7, True)
        self.assertEqual(pilot.describe([idle, idle]), "list-open-and-no-session-at-sampled-boundaries")
        self.assertEqual(pilot.describe([idle, sample(1, 1, 7, False)]), "lal-session-observed")
        self.assertEqual(pilot.describe([sample(0, 1, 0, False)]), "other-observed-native-state")

    def test_continuation_runs_only_after_accepted_guard_while_driver_is_alive(self):
        import argparse

        # Give the synthetic loader the same collaborator names as the
        # real accepted loader. No runtime driver is instantiated.
        with patch.dict(loader_fixture.__globals__, {"argparse": argparse}):
            loader = SimpleNamespace(main=loader_fixture, Campaign=lambda *_: None)
            observations = []

            def continuation(driver, vision, path, report):
                self.assertFalse(driver["closed"])
                self.assertTrue(report["guard_checked"])
                observations.append((driver, vision, path))

            pilot.run_loaded(loader, ["--assets", "ok"], continuation)
            self.assertEqual(len(observations), 1)
            self.assertTrue(observations[0][0]["closed"])
            with self.assertRaisesRegex(ValueError, "failed native comparison"):
                pilot.run_loaded(loader, ["--assets", "fail"], continuation)
            self.assertEqual(len(observations), 1)

    def test_scope_demands_exact_save_and_turn_after_campaign_check(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            campaign, saves = root / "campaign", root / "saves"
            campaign.mkdir(mode=0o700)
            saves.mkdir(mode=0o700)
            save = saves / "TRACE380.SAV"
            save.write_bytes(b"synthetic fixture only")
            save.chmod(0o600)
            digest = sha256(save.read_bytes()).hexdigest()
            world = campaign / "my2481.private.json"
            receipt = campaign / "save-380.private.json"
            details = {"path": str(save), "year": 2481, "native_turn": 381, "completed_turns": 380, "sha256": digest}
            receipt.write_text(json.dumps(details))
            with patch.object(pilot, "verify_scope", return_value=[(2481, world, None)]) as verify, \
                    patch.object(pilot, "SAVE_SHA256", digest):
                self.assertEqual(pilot.scope(root), (receipt, world))
                verify.assert_called_once_with(root, 2481)
                receipt.write_text(json.dumps(dict(details, native_turn=380)))
                with self.assertRaisesRegex(ValueError, "TRACE380"):
                    pilot.scope(root)
                receipt.write_text(json.dumps(details))
                save.write_bytes(b"different synthetic bytes")
                with self.assertRaisesRegex(ValueError, "pinned|Pinned"):
                    pilot.scope(root)

    def test_protocol_requires_the_exact_pinned_case(self):
        from protocol import probe_request

        request = probe_request(pilot.read(pilot.CASES))
        case = pilot.authorized_case(request)
        self.assertEqual(case["input"]["save_sha256"], pilot.SAVE_SHA256)
        self.assertEqual(case["input"]["post_click_samples"], 5)
        request["cases"][0]["input"]["lal_clicks"] = 2
        with self.assertRaisesRegex(ValueError, "exact authorized"):
            pilot.authorized_case(request)
        request["cases"][0]["input"]["lal_clicks"] = True
        with self.assertRaisesRegex(ValueError, "exact authorized"):
            pilot.authorized_case(request)

    def test_normalization_requires_actual_hit_and_five_complete_samples(self):
        from copy import deepcopy

        # Synthetic structure test, independent of the private repeat files.
        native = dict(commlink=0, modal=0, session=0, peer_slot=0)
        open_window = {"visible": True, "bounds": [889, 361, 1022, 513]}
        rows = [dict(label=label, leader=leader, owner_slot=slot, glyph_bounds=bounds)
                for label, leader, slot, bounds in pilot.ROWS]
        report = {"year": 2481, "native_turn": 381, "save_sha256": pilot.SAVE_SHA256,
                  "executable_sha256": pilot.CAMPAIGN_PROVENANCE["executable_sha256"], "fresh_process": True,
                  "exact_native_fields": dict.fromkeys(("turn", "map", "players", "bases", "units"), True),
                  "exact_extended_fields": dict.fromkeys(("queues", "prototype_registry", "world_tiles", "entity_locations"), True),
                  "exact_diplomacy_fields": {"peer_slot": False}, "dialog_peer_slot_before_after": [2, 0],
                  "load_controls": [], "summary_controls": [], "original_summary_year": "MISSION YEAR 2481",
                  "fresh_native_turn": 1, "save_path": "/synthetic-private/TRACE380.SAV"}
        output = {"year": 2481, "native_turn": 381, "viewport_size": [1024, 768], "reload": report,
                  "before": {"native": native, "commlink_window": dict(open_window, visible=False)},
                  "open_input": {"label": "COMMLINK", "bounds": [908, 531, 1014, 547], "point": [961, 539]},
                  "open": {"native": native, "commlink_window": open_window, "target": dict(rows[-1], point=[909, 444]),
                           "paint": {"rows": rows, "council": {"label": "COUNCIL", "bounds": [892, 470, 1019, 494]},
                                     "votes": {"text": "VOTES: 14", "bounds": [918, 495, 1005, 510]}}},
                  "click": {"point": [909, 444], "owner_slot": 7, "count": 1}, "outcome": pilot.NO_SESSION,
                  "after": [{"index": n, "native": native, "commlink_window": open_window,
                             "exact_native_world": True, "paint_guard": "synthetic-only-private-diagnostic"}
                            for n in range(5)]}
        accepted = pilot.normalized(output)
        self.assertEqual(accepted["click"]["point"], [909, 444])
        self.assertNotIn("save_path", accepted["reload"])
        self.assertNotIn("paint_guard", accepted["after"][0])
        for defect, message in (("hit", "one actual click"), ("target", "authorized hit"),
                                ("samples", "five actual"), ("world", "native world differs"),
                                ("reset", "peer-slot reset"), ("baseline", "visibility")):
            with self.subTest(defect=defect), self.assertRaisesRegex(ValueError, message):
                wrong = deepcopy(output)
                if defect == "hit":
                    wrong["click"]["point"] = [923, 444]
                elif defect == "target":
                    wrong["open"]["target"]["point"] = [923, 444]
                elif defect == "samples":
                    wrong["after"].pop()
                elif defect == "world":
                    wrong["after"][-1]["exact_native_world"] = False
                elif defect == "reset":
                    wrong["reload"]["dialog_peer_slot_before_after"] = [0, 0]
                else:
                    wrong["before"]["commlink_window"]["visible"] = True
                pilot.normalized(wrong)


class OriginalSunspotReloadObservationTest(unittest.TestCase):
    def test_exact_fresh_original_keeps_the_affected_contact_list_open(self):
        root = Path(__file__).parent / 'state_trace'
        fixture = root / 'observations/smacx-gog-2.0-original-sunspot-reload-t380.json'
        suite = read_json(root / 'cases/original-sunspot-reload-t380.json')
        record = read_json(fixture)
        case, = suite['cases']
        observed = validate_observations(record, suite)[case['id']]
        self.assertEqual((record['repeat'], observed['native_turn'], observed['year']), (2, 381, 2481))
        self.assertEqual(observed['click'], {'point': [909, 444], 'owner_slot': 7, 'count': 1})
        self.assertEqual(observed['open']['target']['glyph_bounds'], [897, 441, 922, 448])
        self.assertEqual(observed['reload']['dialog_peer_slot_before_after'], [7, 0])
        self.assertEqual(observed['outcome'], 'list-open-and-no-session-at-sampled-boundaries')
        self.assertTrue(all(r['commlink_window']['visible'] and r['exact_native_world'] and not r['native']['session']
                            for r in observed['after']))
        self.assertEqual(len(observed['after']), 5)
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            archives = directory / 'state_trace' / 'observations'
            archives.mkdir(parents=True)
            (archives / fixture.name).symlink_to(fixture.resolve())
            indexed = list(locations(directory))
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE and r['viewport_size'] == [1024, 768] for r in indexed))
        inactive, = [r for r in indexed if r['checkpoint'] == 'reloaded-map']
        self.assertEqual((inactive['bounds'], inactive['element_state']), ([886, 357, 1024, 513], {'visible': False}))
        active = [r for r in indexed if r['checkpoint'].startswith('after-lal-')]
        self.assertEqual(len(active), 5)
        self.assertTrue(all(r['element_state'] == {'visible': True} for r in active))
