"""Verify original compact Upgrade on a real tile outside a base."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-individual-upgrade-field.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade-field.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade.json'


def scout(native):
    unit, = [row for row in native['world']['units'] if row['runtime_id'] == 0]
    return unit


class OriginalCompactIndividualUpgradeFieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        funded = read_json(FUNDED)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        cls.funded = {row['id']: row for row in funded['observations'][0]['output']['trace']}
        cls.funded_reference = funded['reference']
        cls.spec = suite['cases'][0]['input']
        cls.steps = {step['id']: step for step in cls.spec['steps']}

    def native(self, phase):
        return self.trace[phase]['native']

    def paint(self, phase):
        return self.trace[phase]['paint']

    def elements(self, phase):
        return {row['id']: row for row in self.paint(phase)['elements']}

    def assert_hit(self, phase, control, step):
        x, y = self.steps[step]['action']
        left, top, right, bottom = self.elements(phase)[control]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_original_runtime_source_and_opening_match(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        for key in ('assets_sha256', 'map_sha256', 'gaian_source'):
            self.assertEqual(metadata[key], self.funded_reference[key])
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(self.out['matched_prefix'], ['map', 'tour', 'workshop', 'weapon', 'laser', 'apply', 'done'])
        self.assertEqual(list(self.trace), list(self.steps))
        self.assertEqual(len(self.trace), 14)
        self.assertEqual(self.native('base-ready'), self.funded['ready']['native'])
        self.assertEqual(self.native('base-cancel'), self.native('base-ready'))

    def test_real_east_move_brings_same_ready_scout_to_tile_without_a_base(self):
        base = self.native('base-ready')
        east = self.native('field-east')
        self.assertEqual(self.steps['field-east']['action'], 'KP_Right')
        self.assertEqual((base['world']['turn'], east['world']['turn']), (1, 2))
        self.assertEqual((base['energy']['1'], east['energy']['1']), (111, 112))
        self.assertEqual(east['map_selection'], {'mode': 1, 'unit_runtime_id': 0})
        self.assertEqual(scout(east), dict(scout(base), x=21))
        self.assertEqual(self.spec['field_tile'], [scout(east)['x'], scout(east)['y']])
        self.assertEqual([row['id'] for row in east['world']['players']], list(range(1, 8)))
        for row in east['world']['bases']:
            self.assertNotEqual([row['x'], row['y']], self.spec['field_tile'])
        expected = deepcopy(self.funded['confirm']['native'])
        expected['energy']['1'] += 50
        scout(expected).update(scout(base), x=21)
        self.assertEqual(east, expected)
        items = self.elements('field-east')
        self.assertEqual(items['tile-label']['label'], '(21, 67)')
        self.assertEqual(items['tile-label']['bounds'], [194, 516, 232, 525])
        self.assertEqual(items['terrain']['label'], 'FLAT & ARID')
        self.assertEqual(items['terrain-height']['label'], 'ELEV: 212M')
        self.assertEqual(items['scout-map-highlight']['bounds'], [519, 177, 532, 195])
        self.assertEqual(items['scout-map-highlight']['tile_xy'], [21, 67])
        self.assertEqual(items['base-label']['label'], "GAIA'S LANDING")
        self.assertEqual(items['base-label']['bounds'], [392, 235, 473, 246])

    def test_both_real_field_access_paths_offer_the_same_destinations_as_at_base(self):
        self.assert_hit('base-ctrl-u', 'chooser-cancel', 'base-cancel')
        self.assert_hit('field-ctrl-u', 'chooser-cancel', 'field-ctrl-cancel')
        self.assert_hit('field-east', 'map-menu-button', 'field-menu')
        self.assert_hit('field-menu', 'menu-action', 'field-action')
        self.assert_hit('field-action', 'upgrade-command', 'field-menu-chooser')
        old = {row['id']: row for row in self.funded['open-action']['paint']['elements']}
        field = self.elements('field-action')
        self.assertEqual(old['upgrade-command']['bounds'], [139, 476, 361, 490])
        self.assertEqual(field['action-menu']['bounds'], [139, 265, 361, 575])
        self.assertEqual(field['upgrade-command']['bounds'], [139, 462, 361, 476])
        self.assertEqual(field['upgrade-command']['tone'], 'light')
        self.assertEqual(field['upgrade-command-shortcut']['bounds'], [316, 465, 349, 474])
        self.assertEqual(field['upgrade-command-shortcut']['label'], 'CTRL+U')
        labels = [row['label'] for row in field.values() if row['parent'] == 'action-menu' and row['role'] == 'option']
        self.assertIn('GO TO HOME BASE', labels)
        self.assertNotIn('OBLITERATE BASE', labels)
        control = self.paint('base-ctrl-u')['offers']
        self.assertEqual(control, [
            {'label': 'SYNTHMETAL GARRISON (1-2-1)', 'cost_energy': 30},
            {'label': 'LASER SQUAD (2-2-1)', 'cost_energy': 50},
            {'label': 'LASER INFANTRY (2-1-1)', 'cost_energy': 30},
        ])
        for phase, selection in {'field-ctrl-u': 0, 'field-menu-chooser': 0, 'field-laser-focus': 1}.items():
            self.assertEqual(self.paint(phase)['offers'], control)
            self.assertEqual(self.paint(phase)['selection'], selection)
            self.assertEqual(self.elements(phase)['focus']['parent'], f'destination-{selection}')
        east = self.native('field-east')
        for phase, step in self.steps.items():
            if step['phase'] == 'field':
                modal = int(step['view'] in ('chooser', 'quote') or step['menu'] == 'action')
                self.assertEqual(self.native(phase), dict(east, modal_state=modal), phase)

    def test_fifty_credit_quote_and_original_charge_on_same_tile(self):
        for phase, focus in [('field-laser-quote', 'decline'), ('field-laser-accept', 'accept')]:
            observed = self.paint(phase)
            self.assertEqual((observed['cost_energy'], observed['available_energy']), (50, 112))
            items = self.elements(phase)
            self.assertEqual(items['focus']['parent'], focus)
            self.assertEqual(items['decline']['bounds'], [153, 250, 644, 269])
            self.assertEqual(items['accept']['bounds'], [153, 272, 644, 291])
            self.assertEqual(items['quote-ok']['bounds'], [153, 300, 644, 320])
        self.assertEqual(self.out['native_confirmation'], [
            {'turn': 2, 'credits': 112, 'prototype_id': 2, 'movement_spent': 0},
            {'turn': 2, 'credits': 62, 'prototype_id': 65, 'movement_spent': 3},
            {'turn': 3, 'credits': 63, 'prototype_id': 65, 'movement_spent': 0},
        ])
        before, paid = self.native('field-east'), self.native('field-laser-paid')
        self.assertEqual(scout(paid), dict(scout(before), prototype_id=65, prototype_name='Laser Squad'))
        self.assertEqual(paid['map_selection'], before['map_selection'])
        self.assertEqual(paid['energy'], {'1': 63, '2': 11, '3': 12, '4': 106, '5': 11, '6': 12, '7': 12})
        self.assertEqual(paid['cities'][0], before['cities'][0])
        self.assertEqual(paid['world']['bases'][0], dict(before['world']['bases'][0], raw_minerals=15))
        self.assertEqual(paid['prototypes'], before['prototypes'])

    def test_right_side_field_guide_leader_and_close(self):
        before = {row['id']: row for row in self.funded['confirm']['paint']['elements']}
        items = self.elements('field-laser-paid')
        self.assertEqual(before['guide-close']['bounds'], [24, 557, 424, 577])
        self.assertEqual(items['unit-guide']['bounds'], [357, 445, 793, 593])
        self.assertEqual(items['guide-close']['bounds'], [374, 557, 774, 577])
        self.assertEqual(items['guide-leader']['bounds'], [527, 215, 576, 439])
        self.assertEqual(items['guide-close-label']['bounds'], [556, 561, 594, 573])
        self.assert_hit('field-laser-paid', 'guide-close', 'field-guide-close')
        self.assertEqual(self.native('field-guide-close'), self.native('field-laser-paid'))
        returned = self.elements('field-guide-close')
        self.assertIn('main-menu', returned)
        self.assertNotIn('unit-guide', returned)
        for key, label in {'year': 'MISSION YEAR 2103', 'credits': 'ENERGY: 63', 'tile-label': '(21, 67)',
                           'unit-title': 'LASER SQUAD', 'movement': 'MOVES: 1'}.items():
            self.assertEqual(returned[key]['label'], label)
        inventory = {(phase, label) for _, _, label, phase, space, _ in walk_geometry(self.out, {'rectangle'})
                     if space == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertIn(('field-laser-paid', 'Scout to Laser Squad guide'), inventory)


if __name__ == '__main__':
    unittest.main()
