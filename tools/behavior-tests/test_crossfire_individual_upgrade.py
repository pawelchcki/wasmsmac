"""Verify original compact Scout Upgrade destinations and native payment."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry
from ui.workshop_quote_locations_contract import contains


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-individual-upgrade.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-upgrade.json'
CHOOSERS = {'request': 0, 'reopen-chooser': 0, 'target-laser': 1, 'reopen-for-paid': 0, 'target-laser-again': 1}
QUOTES = {'request-quote': 0, 'quote-for-paid': 0, 'focus-confirm': 1}


class OriginalCompactIndividualUpgradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {point['id']: point for point in cls.out['trace']}
        cls.steps = {step['id']: step for step in suite['cases'][0]['input']['steps']}

    def native(self, name):
        return self.trace[name]['native']

    def paint(self, name):
        return self.trace[name]['paint']

    def elements(self, name):
        return {record['id']: record for record in self.paint(name)['elements']}

    def assert_hit(self, phase, identity, next_action):
        x, y = self.steps[next_action]['action']
        left, top, right, bottom = self.elements(phase)[identity]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_pinned_original_compact_source_and_actual_authored_offer(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((metadata['executable_sha256'], metadata['engine_version']), (EXECUTABLE_SHA256, 'wine-11.20'))
        self.assertEqual(metadata['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(list(self.trace), ['apply', *self.steps])
        self.assertEqual(len(self.trace), 16)
        funded = read_json(FUNDED)['observations'][0]['output']['trace']
        self.assertEqual(self.out['matched_prefix'], [row['id'] for row in funded[:7]])
        previous = {row['id']: row['native'] for row in funded[:7]}
        self.assertEqual(self.native('apply'), previous['apply'])
        self.assertEqual(self.native('ready'), previous['done'])
        stock = self.native('ready')
        self.assertEqual([row['id'] for row in stock['world']['players']], list(range(1, 8)))
        self.assertEqual(stock['map_selection'], {'mode': 1, 'unit_runtime_id': 0})
        source = next(row for row in stock['world']['units'] if row['runtime_id'] == 0)
        self.assertEqual((source['owner'], source['prototype_id'], source['home_base_id'], source['x'], source['y']),
                         (1, 2, -1, 19, 67))
        authored = next(row for row in stock['prototypes'] if row['slot'] == 66)
        self.assertEqual(authored['name'], 'Laser Infantry')

    def test_measured_action_and_all_chooser_prices_and_focus(self):
        self.assert_hit('ready', 'map-menu-button', 'open-menu')
        self.assert_hit('open-menu', 'menu-action', 'open-action')
        self.assert_hit('open-action', 'upgrade-command', 'request')
        self.assert_hit('request', 'chooser-cancel', 'cancel-chooser')
        command = self.elements('open-action')
        self.assertEqual(command['upgrade-command']['bounds'], [139, 476, 361, 490])
        self.assertEqual(command['upgrade-command']['tone'], 'light')
        self.assertEqual(command['upgrade-command-label']['bounds'], [151, 479, 223, 490])
        self.assertEqual(command['upgrade-command-shortcut']['bounds'], [316, 479, 349, 488])
        self.assertEqual(command['upgrade-command-shortcut']['label'], 'CTRL+U')
        for phase, selected in CHOOSERS.items():
            with self.subTest(phase=phase):
                data = self.paint(phase)
                self.assertEqual(data['selection'], selected)
                self.assertEqual(data['offers'], [
                    {'label': 'SYNTHMETAL GARRISON (1-2-1)', 'cost_energy': 30},
                    {'label': 'LASER SQUAD (2-2-1)', 'cost_energy': 50},
                    {'label': 'LASER INFANTRY (2-1-1)', 'cost_energy': 30},
                ])
                items = self.elements(phase)
                self.assertEqual(items['dialog']['bounds'], [143, 87, 656, 358])
                self.assertEqual(items['chooser-ok']['bounds'], [154, 322, 397, 342])
                self.assertEqual(items['chooser-cancel']['bounds'], [401, 322, 644, 342])
                self.assertEqual(items['focus']['parent'], f'destination-{selected}')
                for index, price in enumerate((30, 50, 30)):
                    identity = f'destination-{index}'
                    top = 250 + index * 22
                    self.assertEqual(items[identity]['bounds'], [153, top, 644, top + 19])
                    self.assertEqual(items[identity]['selected'], index == selected)
                    self.assertEqual(items[f'{identity}-cost']['label'], f'COST: {price}')
                    self.assertTrue(contains(items[identity]['bounds'], items[f'{identity}-cost']['bounds']))

    def test_separate_fifty_credit_quote_and_both_cancel_paths(self):
        original = self.native('ready')
        for phase, selection in QUOTES.items():
            with self.subTest(phase=phase):
                data = self.paint(phase)
                self.assertEqual((data['cost_energy'], data['available_energy'], data['selection']), (50, 111, selection))
                rows = self.elements(phase)
                self.assertEqual(rows['decline']['bounds'], [153, 250, 644, 269])
                self.assertEqual(rows['accept']['bounds'], [153, 272, 644, 291])
                self.assertEqual(rows['quote-ok']['bounds'], [153, 300, 644, 320])
                self.assertEqual(rows['quote-line-1']['label'], 'TO THE LASER SQUAD (2-2-1) MODEL AT A COST OF 50')
                self.assertEqual(rows['decline-label']['label'], 'NEVER MIND—TOO EXPENSIVE.')
                self.assertEqual(rows['accept-label']['label'], 'VERY WELL, MAKE THE UPGRADE.')
                self.assertEqual(rows['focus']['parent'], 'accept' if selection else 'decline')
        for phase in ('cancel-chooser', 'cancel-quote'):
            self.assertEqual(self.native(phase), original)
            self.assertEqual(self.elements(phase)['unit-title']['label'], 'SCOUT PATROL')
            self.assertEqual(self.elements(phase)['movement']['label'], 'MOVES: 1')
        self.assertIn('main-menu', self.elements('request'))
        self.assertIn('main-menu', self.elements('cancel-chooser'))
        self.assertNotIn('main-menu', self.elements('reopen-chooser'))
        for phase, data in self.trace.items():
            if phase in ('apply', 'confirm', 'close-unit-guide'):
                continue
            self.assertEqual(data['native'], dict(original, modal_state=data['native']['modal_state']))

    def test_actual_same_year_payment_precedes_the_automatic_advance(self):
        self.assertEqual(self.out['native_confirmation'], [
            {'turn': 1, 'credits': 111, 'prototype_id': 2, 'movement_spent': 0, 'mode': 1, 'selected_unit': 0},
            {'turn': 1, 'credits': 61, 'prototype_id': 65, 'movement_spent': 3, 'mode': 1, 'selected_unit': -1},
            {'turn': 2, 'credits': 62, 'prototype_id': 65, 'movement_spent': 0, 'mode': 1, 'selected_unit': 0},
        ])
        before, after = self.native('ready'), self.native('confirm')
        self.assertEqual(after['world']['turn'], 2)
        self.assertEqual(after['energy'], {'1': 62, '2': 10, '3': 11, '4': 111, '5': 11, '6': 11, '7': 11})
        self.assertEqual(after['prototypes'], before['prototypes'])
        self.assertEqual(after['cities'][0], before['cities'][0])
        self.assertEqual(after['world']['bases'][0],
                         dict(before['world']['bases'][0], raw_minerals=14))
        self.assertEqual(after['world']['units'][0],
                         dict(before['world']['units'][0], prototype_id=65, prototype_name='Laser Squad'))

    def test_real_guide_close_restores_unit_hud_and_map_anchor(self):
        guide = self.elements('confirm')
        self.assertEqual(guide['guide-close']['bounds'], [24, 557, 424, 577])
        self.assertEqual(guide['guide-close-label']['bounds'], [206, 561, 244, 573])
        self.assertEqual(guide['guide-detail']['label'], 'WEAPON')
        self.assertIn('LASER SQUAD UNIT (2-2-1)', guide['guide-line-0']['label'])
        self.assert_hit('confirm', 'guide-close', 'close-unit-guide')
        self.assertEqual(self.native('close-unit-guide'), self.native('confirm'))
        rows = self.elements('close-unit-guide')
        self.assertEqual(rows['year']['label'], 'MISSION YEAR 2102')
        self.assertEqual(rows['credits']['label'], 'ENERGY: 62')
        self.assertEqual(rows['unit-title']['label'], 'LASER SQUAD')
        self.assertEqual(rows['unit-stats']['label'], '(2-2-1)')
        self.assertEqual(rows['tile-label']['bounds'], [194, 516, 232, 525])
        self.assertEqual(rows['movement']['label'], 'MOVES: 1')
        self.assertEqual(rows['base-project']['label'], '(GOV: COLONY POD)')

    def test_location_inventory_carries_all_three_actual_surfaces(self):
        expected = {('request', 'LASER SQUAD (2-2-1)'), ('request-quote', 'OPERATIONS DIRECTOR'),
                    ('confirm', 'Laser Squad guide')}
        seen = {(phase, label) for _, _, label, phase, scope, _ in walk_geometry(self.out, {'rectangle'})
                if scope == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertLessEqual(expected, seen)


if __name__ == '__main__':
    unittest.main()
