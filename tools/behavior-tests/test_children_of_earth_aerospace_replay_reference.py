"""Asset-free verification for the original Aerospace and orbital picker replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_aerospace_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-aerospace-replay.json')


class AerospaceReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        for field in ('primary_seal', 'primary_followup_seal'):
            self.assertEqual(reference[field], self.fixture[field])
        selector = contract.elements(self.output['load']['selector'])
        self.assertEqual(selector['file-row']['bounds'], [359, 230, 664, 246])
        self.assertEqual(selector['file-row']['label'], 'TRACE860.SAV')
        contract.validate(self.output, self.fixture)

    def test_installed_facility_before_ack_and_stockpile_afterward(self):
        before, pending, settled = (self.points[key] for key in ('before-return', 'completion', 'MY2966'))
        self.assertEqual([(point['native_turn'], point['modal'], point['city']['project'], point['city']['minerals'],
                           29 in point['city']['facilities']) for point in (before, pending, settled)],
                         [(865, 0, -29, 63, False), (866, 1, -29, 0, True), (866, 0, -69, 0, True)])
        self.assertEqual(settled['city']['project_name'], 'stockpile-energy')
        self.assertEqual(settled['city']['facilities'], [1, 3, 4, 6, 7, 29])
        self.assertEqual([point['city']['tile_xy'] for point in (before, pending, settled)], [[0, 38]] * 3)
        self.assertEqual(self.points['returned']['city']['project'], -67)

    def test_notice_geometry_and_focused_proceed(self):
        pending, focused = (self.points[key] for key in ('completion', 'proceed-focus'))
        elements = contract.elements(pending)
        self.assertEqual(elements['notice']['bounds'], [390, 293, 700, 308])
        self.assertEqual(elements['zoom']['bounds'], [183, 420, 838, 440])
        self.assertEqual(elements['proceed']['bounds'], [183, 442, 838, 462])
        self.assertEqual(elements['popup-control']['bounds'], [184, 472, 508, 492])
        self.assertEqual(elements['ok']['bounds'], [514, 472, 838, 492])
        self.assertTrue(elements['zoom']['selected'])
        self.assertTrue(contract.elements(focused)['proceed']['selected'])
        self.assertEqual((pending['input']['click_viewport_point'], focused['input']['click_viewport_point']),
                         ([510, 452], [675, 482]))

    def test_full_catalogue_change_and_painted_option_details(self):
        before, after, focused = (self.points[key] for key in ('before-picker', 'postinstall-picker', 'postinstall-focus'))
        pre, post = before['catalogue']['options'], after['catalogue']['options']
        self.assertEqual(len(pre), 23)
        self.assertEqual(len(post), 24)
        self.assertEqual(pre[19]['label'], 'Aerospace Complex')
        self.assertEqual(post[20], {'native_id': 65, 'label': 'Sky Hydroponics Lab',
                                    'details': ['96 turns', '+1 Nutrient ALL BASES']})
        self.assertEqual(post[21], {'native_id': 67, 'label': 'Orbital Power Transmitter',
                                    'details': ['96 turns', '+1 Energy ALL BASES']})
        self.assertEqual([(row['native_id'], row['label']) for row in post if row['native_id'] == 67],
                         [(67, 'Fusion Speeder Probe Team'), (67, 'Orbital Power Transmitter')])
        for point, index, bounds in ((before, 19, [716, 393, 848, 498]), (focused, 21, [311, 393, 443, 498])):
            elements = contract.elements(point)
            option = elements[f'option-{index}']
            self.assertEqual(option['bounds'], bounds)
            self.assertTrue(option['selected'])
            for i, label in enumerate(point['catalogue']['options'][index]['details'], 1):
                detail = elements[f'option-{index}-detail-{i}']
                self.assertEqual(detail['label'], label)
                self.assertLess(detail['bounds'][1], detail['bounds'][3])
        self.assertEqual(contract.elements(after)['option-20']['bounds'], [176, 393, 308, 498])

    def test_confirmation_keeps_treasury_positions_and_facilities(self):
        phases = [self.points[key] for key in ('MY2966', 'postinstall-picker', 'postinstall-focus', 'confirmed', 'returned')]
        self.assertEqual([point['city']['project'] for point in phases], [-69, -69, -69, -67, -67])
        self.assertEqual([point['faction_credits']['player:1'] for point in phases], [1223] * 5)
        self.assertTrue(all(point['city']['minerals'] == 0 and point['city']['waiting'] == [] and
                            point['city']['facilities'] == phases[0]['city']['facilities'] and
                            point['cities'] == phases[0]['cities'] and point['native_counts'] == phases[0]['native_counts']
                            for point in phases))
        self.assertEqual(phases[0]['native_counts'], {'factions': 7, 'cities': 41, 'actors': 221, 'tiles': 1600})

    def test_wrong_facility_option_or_acknowledgment_is_rejected(self):
        mutations = (
            ('completion', lambda point: point['city']['facilities'].remove(29)),
            ('postinstall-picker', lambda point: point['catalogue']['options'][21].update(label='Fusion Speeder Probe Team')),
            ('proceed-focus', lambda point: point['input'].update(click_viewport_point=[510, 452])),
        )
        for key, mutate in mutations:
            with self.subTest(key=key):
                wrong = deepcopy(self.output)
                mutate(next(point for point in wrong['trace'] if point['id'] == key))
                with self.assertRaises(ProtocolError):
                    contract.validate(wrong, self.fixture)

    def test_location_index_includes_city_card_and_acted_controls(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            target = root / 'state_trace/observations' / OBSERVATION.name
            target.parent.mkdir(parents=True)
            copyfile(OBSERVATION, target)
            index = list(locations(root, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'postinstall-focus' and row.get('label') == 'Orbital Power Transmitter' and
                            row.get('bounds') == [311, 393, 443, 498] and row['viewport_size'] == [1024, 768]
                            for row in index))
        for phase, label, bounds in (('before-capital-located', 'CHILDREN OF EARTH', [339, 307, 429, 316]),
                                      ('completion', 'PROCEED', [183, 442, 838, 462]),
                                      ('postinstall-focus', 'OK', [512, 505, 612, 525])):
            self.assertTrue(any(row['checkpoint'] == phase and row.get('label') == label and
                                row.get('bounds') == bounds for row in index))
        self.assertTrue(any(row['checkpoint'] == 'returned' and row.get('point') == [0, 38] for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/input/click_viewport_point')]
        expected = {}
        for i, stage in enumerate(self.output['trace']):
            action = stage.get('input', {})
            if 'click_viewport_point' in action:
                expected[f'/observations/0/output/trace/{i}/input/click_viewport_point'] = (
                    stage['id'], action.get('control', 'Open Children of Earth'), action['click_viewport_point'])
        self.assertEqual(len(clicks), 16)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['label'], row['point']) for row in clicks}, expected)
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in clicks))


if __name__ == '__main__':
    unittest.main()
