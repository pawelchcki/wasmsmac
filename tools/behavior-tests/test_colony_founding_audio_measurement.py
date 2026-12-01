"""Synthetic PCM checks for the Colony Pod observation plan."""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from protocol import ProtocolError
from protocol import probe_request
from ui import colony_founding_audio_contract as contract
from ui.colony_founding_audio_measurement import measure_pcm, verify_quiet
from ui.original_audio_monitor import CHANNELS, RATE


def window(start_ms=None, length_ms=25, left=128, right=-128):
    pcm = bytearray(3 * RATE * CHANNELS * 2)
    if start_ms is not None:
        start = start_ms * RATE // 1000 * CHANNELS * 2
        frame = left.to_bytes(2, "little", signed=True) + right.to_bytes(2, "little", signed=True)
        burst = frame * (length_ms * RATE // 1000)
        pcm[start:start + len(burst)] = burst
    return bytes(pcm)


class ColonyFoundingAudioMeasurementTests(unittest.TestCase):
    def test_silence_subthreshold_and_qualified_output_remain_distinct(self):
        silent = measure_pcm(window())
        verify_quiet(silent)
        self.assertEqual(silent["classification"], "silence")
        weak = measure_pcm(window(750, left=1, right=-1))
        self.assertEqual(weak["classification"], "subthreshold")
        with self.assertRaises(ProtocolError):
            verify_quiet(weak)
        signal = measure_pcm(window(750))
        self.assertEqual((signal["classification"], signal["peak"], signal["qualified_channel_samples"]),
                         ("subthreshold", 128, 2204))
        signal = measure_pcm(window(750, length_ms=26))
        self.assertEqual(signal["classification"], "qualified-signal")
        self.assertEqual(signal["first_qualified_frame"], 750 * RATE // 1000)
        self.assertEqual(signal["last_qualified_frame"] - signal["first_qualified_frame"] + 1, 26 * RATE // 1000)

    def test_rejects_truncated_partial_and_boundary_signal(self):
        for pcm in (window()[:-1], window()[:RATE * CHANNELS * 2],
                    window(599), window(2830, length_ms=25)):
            with self.subTest(length=len(pcm)), self.assertRaises(ProtocolError):
                measure_pcm(pcm)

    def test_one_channel_and_minimum_s16_are_read_correctly(self):
        measured = measure_pcm(window(750, length_ms=60, left=-32768, right=0))
        self.assertEqual((measured["classification"], measured["peak"], measured["qualified_channel_samples"]),
                         ("qualified-signal", 32768, 60 * RATE // 1000))

    def test_recorder_can_report_continuous_pcm_and_silence_without_expected_signal(self):
        pcm = b"\x00\x01\x00\xff" * (3 * RATE)
        measured = measure_pcm(pcm, require_quiet_edges=False)
        normalized = contract.normalize(measured)
        self.assertEqual(normalized["classification"], "qualified-signal")
        self.assertEqual(normalized["quiet_edges"], {"lead": False, "tail": False})
        self.assertEqual(normalized["nonzero_onset_ms_band"], [0, 250])
        self.assertEqual(normalized["nonzero_span_ms_band"], [3000, 3250])
        quiet = contract.normalize(measure_pcm(window(), require_quiet_edges=False))
        self.assertEqual(quiet["classification"], "silence")
        self.assertIsNone(quiet["nonzero_onset_ms_band"])

    def test_case_pins_both_settings_branches(self):
        request = probe_request(read_json(contract.CASES))
        self.assertEqual([item["input"]["sfx_enabled"] for item in contract.validate_request(request)],
                         [True, False])
        self.assertEqual([(item["input"]["fixture"], item["input"]["seed"], item["input"]["trigger"])
                          for item in request["cases"]], [("fresh-seeded-gaian-three-unit", 1, "action-menu")] * 2)
        request["cases"].pop()
        with self.assertRaises(ProtocolError):
            contract.validate_request(request)

    def test_native_founding_guard_requires_the_named_city_and_only_the_pod_consumed(self):
        pod = {"runtime_id": 1, "owner": 1, "prototype_name": "Colony Pod", "prototype_id": 0, "movement_spent": 0, "x": 17, "y": 69}
        rival = {"runtime_id": 2, "owner": 2, "prototype_name": "Scout Patrol", "movement_spent": 0, "x": 1, "y": 3}
        base = {"runtime_id": 0, "owner": 1, "x": 19, "y": 67, "population": 1}
        world = {"turn": 2, "players": [{"id": 1}, {"id": 2}], "map": {"width": 40, "height": 80},
                 "units": [pod, rival], "bases": [base]}
        before = {"world": world}
        after = {"world": dict(world, units=[dict(rival, runtime_id=1)],
                               bases=[base, dict(base, runtime_id=1, x=17, y=69)]),
                 "cities": [{"id": 1, "name": "Cedar Reach"}]}
        contract.validate_founding(before, after, 1, "Cedar Reach")
        bad = deepcopy(after)
        bad["world"]["units"][0]["x"] = 3
        with self.assertRaises(ProtocolError):
            contract.validate_founding(before, bad, 1, "Cedar Reach")
        with self.assertRaises(ProtocolError):
            contract.validate_founding(before, after, 1, "Invented City")

    def test_fresh_guard_uses_actual_slot_free_tile_and_exact_dialog(self):
        pod = {"runtime_id": 9, "owner": 1, "prototype_name": "Colony Pod", "prototype_id": 0,
               "x": 17, "y": 69, "damage": 0, "movement_spent": 0, "order_code": 0}
        state = {"world": {"units": [pod], "bases": [{"x": 19, "y": 67}]},
                 "modal_state": 0, "map_selection": {"mode": 1, "unit_runtime_id": 9}}
        self.assertEqual(contract.guard_ready(state, 9), pod)
        alternate = deepcopy(state)
        alternate["world"]["bases"].append({"x": 17, "y": 69})
        with self.assertRaises(ProtocolError):
            contract.guard_ready(alternate, 9)
        alternate = deepcopy(state)
        alternate["map_selection"]["unit_runtime_id"] = 0
        with self.assertRaises(ProtocolError):
            contract.guard_ready(alternate, 9)
        dialog = {"caption": "NAME YOUR SETTLEMENT.", "label": "NAME:",
                  "buttons": ["OK", "CANCEL"], "value": "CEDAR REACH"}
        contract.guard_dialog(dialog, "Cedar Reach")
        with self.assertRaises(ProtocolError):
            contract.guard_dialog(dict(dialog, caption="FIRST BASE"), "Cedar Reach")


class ColonyFoundingAudioOriginalObservationTest(unittest.TestCase):
    def test_matched_original_audio_windows_and_native_founding_state(self):
        fixture = Path(__file__).parent / 'ui/observations/smacx-gog-2.0-colony-founding-audio.json'
        record = read_json(fixture)
        observed = validate_observations(record, read_json(contract.CASES))
        self.assertEqual(record['repeat'], 2)
        signals = []
        branch_worlds = []
        for branch, enabled in (('sfx-only', True), ('sfx-off', False)):
            output = observed[f'colony-founding-audio-{branch}']
            contract.validate_output(output, enabled)
            self.assertEqual((output['prepared_pod']['x'], output['prepared_pod']['y']), (17, 69))
            self.assertEqual([r['id'] for r in output['startup']['world']['players']], list(range(1, 8)))
            self.assertEqual(output['naming_geometry'][0]['elements'][-1]['bounds'], [516, 334, 751, 354])
            branch_worlds.append([{key: row[key] for key in ('id', 'before', 'after', 'action')}
                                  for row in output['windows']])
            positive = [row for row in output['windows'] if row['pcm']['classification'] == 'qualified-signal']
            signals.append([row['id'] for row in positive])
            self.assertTrue(all(row['pcm']['qualified_onset_ms_band'] == [1000, 1250]
                                and row['pcm']['peak_band'] == [8192, 16383] for row in positive))
            self.assertTrue(all(row['pcm']['classification'] == 'silence' for row in output['windows']
                                if row['id'] not in signals[-1]))
        self.assertEqual(branch_worlds[0], branch_worlds[1])
        self.assertEqual(signals, [['naming-open', 'naming-reopen', 'founding-confirm'], []])


    def test_audio_settings_and_action_bounds_work_in_the_original_location_catalogue(self):
        fixture = Path(__file__).parent / 'ui/observations/smacx-gog-2.0-colony-founding-audio.json'
        with TemporaryDirectory() as folder:
            root = Path(folder)
            observation_directory = root / 'ui' / 'observations'
            observation_directory.mkdir(parents=True)
            (observation_directory / fixture.name).symlink_to(fixture.resolve())
            indexed = list(locations(root))
        self.assertEqual(len(indexed), 47)
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE and r['viewport_size'] == [1024, 768] for r in indexed))
        off = next(r for r in indexed if r['case'].endswith('sfx-off') and r['pointer'].endswith('/elements/1/bounds')
                   and r['checkpoint'] == 'audio-visual-settings')
        self.assertEqual((off['label'], off['bounds'], off['element_state']['selected']),
                         ('SFX', [421, 484, 541, 504], False))
        confirm = next(r for r in indexed if r['case'].endswith('sfx-only') and r['checkpoint'] == 'founding-confirm')
        self.assertEqual((confirm['label'], confirm['bounds']), ('OK', [271, 334, 508, 354]))
