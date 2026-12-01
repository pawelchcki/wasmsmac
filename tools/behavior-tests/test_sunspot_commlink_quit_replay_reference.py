"""Check the recorded original TRACE930 default-No path without installed assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import sunspot_commlink_quit_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-sunspot-commlink-quit-replay.json')


class SunspotCommlinkQuitReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_source_and_distinct_historical_boundary(self):
        ref = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['uninterrupted_audit'], self.fixture['uninterrupted_audit'])
        self.assertEqual([row['turn'] for row in self.output['uninterrupted_earlier_route']], [922, 922, 923])
        self.assertEqual({point['native_turn'] for point in self.points.values()}, {931})
        contract.validate(self.output, self.fixture)

    def test_real_escape_opens_quit_and_only_ok_on_default_no_is_entered(self):
        opened, prompt, afterward = (self.points[key] for key in ('commlink-open', 'quit-default-no', 'quit-canceled'))
        widgets = contract.elements(prompt)
        self.assertEqual(opened['key_input'], {'key': 'Escape'})
        self.assertEqual([x['modal'] for x in (opened, prompt, afterward)], [0, 1, 0])
        self.assertEqual(widgets['quit-question']['bounds'], [390, 293, 571, 308])
        self.assertTrue(widgets['quit-no']['selected'])
        self.assertFalse(widgets['quit-yes']['selected'])
        self.assertEqual(prompt['pointer_input'], {'control': 'ok', 'click_viewport_point': [510, 482]})
        self.assertTrue(prompt['contacts_visible'] and afterward['contacts_visible'])

    def test_council_and_contact_positions_until_pointer_close(self):
        wanted = [('yang', [897, 369, 932, 378]), ('relation', [974, 369, 1015, 376]),
                  ('votes', [927, 500, 983, 507]), ('council', [896, 474, 1017, 492])]
        for key in ('commlink-open', 'quit-default-no', 'quit-canceled'):
            items = contract.elements(self.points[key])
            self.assertEqual([items[k]['bounds'] for k, _ in wanted], [rect for _, rect in wanted])
            self.assertEqual(self.points[key]['council_votes'], 17)
        last = self.points['returned-map']
        self.assertFalse(last['contacts_visible'])
        self.assertNotIn('quit-no', contract.elements(last))
        self.assertEqual(self.points['quit-canceled']['pointer_input'],
                         {'control': 'commlink', 'click_viewport_point': [961, 539]})

    def test_full_ground_census_and_reloaded_peer_or_tile_boundary(self):
        ground = self.output['ground']
        self.assertEqual(ground['native_counts'], {'factions': 7, 'cities': 41, 'actors': 313, 'tiles': 1600})
        self.assertEqual(ground['camera']['target_tile_xy'], [35, 1])
        self.assertEqual({point['ground_sha256'] for point in self.points.values()}, {ground['native_payload_sha256']})
        self.assertEqual(self.output['uninterrupted_ground_comparison'], {
            'changed_tiles': [{'tile_xy': [3, 1], 'fields': {'occupant_slot': [2, 0]}}],
            'diplomacy_peer_slots': [2, 0], 'other_ground_matches': True})

    def test_mutated_choice_or_changed_world_rejected(self):
        for phase, mutate in (
            ('quit-default-no', lambda point: contract.elements(point)['quit-yes'].update(selected=True)),
            ('quit-canceled', lambda point: point.update(contacts_visible=False)),
            ('returned-map', lambda point: point.update(ground_sha256='0' * 64)),
        ):
            with self.subTest(phase=phase):
                output = deepcopy(self.output)
                mutate(next(point for point in output['trace'] if point['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(output, self.fixture)

    def test_location_index_includes_measured_controls_and_native_actors(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'quit-default-no' and row.get('label') == 'OOPS, NO, WAIT!' and
                            row.get('bounds') == [183, 420, 838, 440] and row['viewport_size'] == [1024, 768] and
                            row['element_state']['selected'] for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicks], [
            ('loaded-map', [961, 539]), ('quit-default-no', [510, 482]), ('quit-canceled', [961, 539]),
        ])
        unit = next(row for row in self.output['ground']['units'] if row['owner'] == 1)
        self.assertTrue(any(row.get('actor') == {'kind': 'unit', 'owner_slot': 1, 'native_slot': unit['runtime_id']} and
                            row.get('point') == [unit['x'], unit['y']] for row in index))


if __name__ == '__main__':
    unittest.main()
