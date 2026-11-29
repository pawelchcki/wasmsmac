"""Verify the observed compact Scout Upgrade chooser and reserve notices."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry
from ui.workshop_quote_locations_contract import contains


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-individual-upgrade-shortfall.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade-shortfall.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade.json'
CHOICES = (
    ('SYNTHMETAL GARRISON (1-2-1)', 30),
    ('LASER SQUAD (2-2-1)', 50),
    ('LASER INFANTRY (2-1-1)', 30),
)


class OriginalCompactIndividualUpgradeShortfallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        funded = read_json(FUNDED)
        cls.out, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        cls.funded_trace = {row['id']: row for row in funded['observations'][0]['output']['trace']}
        cls.funded_reference = funded['reference']
        cls.spec = cls.suite['cases'][0]['input']
        cls.steps = {step['id']: step for step in cls.spec['steps']}

    def elements(self, phase):
        return {row['id']: row for row in self.trace[phase]['paint']['elements']}

    def assert_hit(self, phase, control, step):
        x, y = self.steps[step]['action']
        left, top, right, bottom = self.elements(phase)[control]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_repeat_identity_physical_viewport_and_paired_opening(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        for key in ('executable_sha256', 'assets_sha256', 'engine_version', 'map_sha256'):
            self.assertEqual(reference[key], self.funded_reference[key])
        self.assertEqual(self.spec['omitted_opening_energy_bonus'], 100)
        self.assertNotEqual(reference['gaian_source']['upgrade_fixture_sha256'],
                            self.funded_reference['gaian_source']['upgrade_fixture_sha256'])
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(self.out['matched_prefix'], ['map', 'tour', 'workshop', 'weapon', 'laser', 'apply', 'done'])
        self.assertEqual(list(self.trace), ['apply', *self.steps])
        self.assertEqual(len(self.trace), 19)
        for name in ('apply', 'ready'):
            low = self.trace[name]['native']
            self.assertEqual(low['energy']['1'], 11)
            normalized = dict(low['energy'])
            normalized['1'] += self.spec['omitted_opening_energy_bonus']
            self.assertEqual(dict(low, energy=normalized), self.funded_trace[name]['native'])

    def test_original_menu_and_destination_picker_locations(self):
        self.assert_hit('ready', 'map-menu-button', 'open-menu')
        self.assert_hit('open-menu', 'menu-action', 'open-action')
        self.assert_hit('open-action', 'upgrade-command', 'request')
        self.assert_hit('request', 'chooser-cancel', 'cancel-chooser')
        command = self.elements('open-action')
        self.assertEqual(command['upgrade-command']['tone'], 'light')
        self.assertEqual(command['upgrade-command']['bounds'], [139, 476, 361, 490])
        self.assertEqual(command['upgrade-command-shortcut']['bounds'], [316, 479, 349, 488])
        self.assertIn('main-menu', self.elements('request'))
        self.assertIn('main-menu', self.elements('cancel-chooser'))
        self.assertNotIn('main-menu', self.elements('reopen-laser'))
        expected = [{'id': f'destination-{index}', 'label': label, 'cost_energy': price}
                    for index, (label, price) in enumerate(CHOICES)]
        for phase, step in self.steps.items():
            if step['view'] != 'chooser':
                continue
            selection = step['selection']
            with self.subTest(phase=phase):
                data = self.trace[phase]['paint']
                elements = self.elements(phase)
                self.assertEqual(data['offers'], expected)
                self.assertEqual(data['selection'], selection)
                self.assertEqual(elements['focus']['parent'], f'destination-{selection}')
                self.assertEqual(elements['dialog']['bounds'], [143, 87, 656, 358])
                self.assertEqual(elements['chooser-ok']['bounds'], [154, 322, 397, 342])
                self.assertEqual(elements['chooser-cancel']['bounds'], [401, 322, 644, 342])
                for index in range(len(CHOICES)):
                    identity = f'destination-{index}'
                    entry = elements[identity]
                    top = 250 + index * 22
                    focused = index == selection
                    self.assertEqual(entry['bounds'], [153, top, 644, top + 19])
                    self.assertEqual(entry['selected'], focused)
                    self.assertEqual(entry['fill_rgb'], [[104, 140, 196], [120, 164, 212]] if focused else
                                     [[28, 80, 99], [103, 91, 181]])
                    for suffix in ('name', 'cost'):
                        glyph = elements[f'{identity}-{suffix}']
                        self.assertEqual(glyph['ink_rgb'], [0, 0, 0])
                        self.assertTrue(contains(entry['bounds'], glyph['bounds']))

    def test_all_three_attempts_produce_a_single_original_shortfall_response(self):
        cases = {'laser-shortfall': 1, 'garrison-shortfall': 0, 'infantry-shortfall': 2}
        for phase, index in cases.items():
            with self.subTest(phase=phase):
                paint = self.trace[phase]['paint']
                destination, price = CHOICES[index]
                self.assertEqual((paint['destination'], paint['cost_energy'], paint['available_energy']),
                                 (destination, price, 11))
                self.assertEqual(paint['responses'], ['OK'])
                self.assertEqual(paint['space'], VIEWPORT_SPACE)
                items = self.elements(phase)
                self.assertEqual(items['notice']['bounds'], [142, 87, 658, 356])
                self.assertEqual(items['notice-body']['bounds'], [350, 119, 654, 196])
                self.assertEqual(items['notice-title']['bounds'], [316, 98, 480, 108])
                self.assertEqual(items['notice-portrait']['bounds'], [147, 119, 347, 239])
                self.assertEqual(items['notice-ok']['bounds'], [152, 252, 646, 272])
                self.assertEqual(items['notice-ok-label']['bounds'], [389, 256, 408, 268])
                self.assertFalse(items['notice-ok']['highlighted'])
                self.assertEqual([row['id'] for row in items.values() if row['parent'] == 'notice'
                                  and row['role'] in ('button', 'option')], ['notice-ok'])
                glyphs = [items[f'notice-line-{line}'] for line in range(4)]
                self.assertTrue(all(contains(items['notice-body']['bounds'], glyph['bounds']) for glyph in glyphs))
                self.assertIn(f'TO THE {destination} MODEL AT A COST OF {price} ENERGY CREDITS',
                              ' '.join(glyph['label'] for glyph in glyphs))
        funded_quote = self.funded_trace['request-quote']['paint']
        self.assertEqual((funded_quote['cost_energy'], funded_quote['available_energy']), (50, 111))
        self.assertIn('accept', [row['id'] for row in funded_quote['elements']])
        self.assertEqual(self.trace['notice-down']['paint'], self.trace['laser-shortfall']['paint'])
        self.assert_hit('notice-down', 'notice-ok', 'dismiss-laser')

    def test_entire_world_and_scout_position_persist_through_all_inputs(self):
        ready = self.trace['ready']['native']
        self.assertEqual(ready['map_selection'], {'mode': 1, 'unit_runtime_id': 0})
        self.assertEqual(ready['energy'], {'1': 11, '2': 10, '3': 10, '4': 110, '5': 10, '6': 10, '7': 10})
        self.assertEqual([row['id'] for row in ready['world']['players']], list(range(1, 8)))
        actor = next(row for row in ready['world']['units'] if row['runtime_id'] == 0)
        self.assertEqual((actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['movement_spent'],
                          actor['x'], actor['y']), (1, 2, -1, 0, 19, 67))
        self.assertEqual(ready['cities'][0]['current'], 0)
        self.assertEqual(ready['cities'][0]['waiting'], [])
        self.assertEqual(ready['world']['bases'][0]['raw_minerals'], 13)
        for phase, step in self.steps.items():
            modal = int(step['view'] != 'map' or step['menu'] == 'action')
            self.assertEqual(self.trace[phase]['native'], dict(ready, modal_state=modal), phase)
        for phase in ('cancel-chooser', 'dismiss-laser', 'dismiss-garrison', 'dismiss-infantry'):
            with self.subTest(phase=phase):
                items = self.elements(phase)
                self.assertEqual(items['year']['label'], 'MISSION YEAR 2101')
                self.assertEqual(items['credits']['label'], 'ENERGY: 11')
                self.assertEqual(items['unit-title']['label'], 'SCOUT PATROL')
                self.assertEqual(items['movement']['label'], 'MOVES: 1')
                self.assertEqual(items['tile-label']['bounds'], [194, 516, 232, 525])

    def test_geometry_inventory_includes_the_actual_shortfall_controls(self):
        viewport = {(phase, label) for _, _, label, phase, space, _ in walk_geometry(self.out, {'rectangle'})
                    if space == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertIn(('select-infantry', 'LASER INFANTRY (2-1-1)'), viewport)
        self.assertIn(('garrison-shortfall', 'ONLY 11 CREDITS IN RESERVE.'), viewport)
        self.assertIn(('laser-shortfall', 'ENERGY CREDITS, BUT WE PRESENTLY HAVE ONLY 11'), viewport)
        for phase in ('laser-shortfall', 'garrison-shortfall', 'infantry-shortfall'):
            self.assertIn((phase, 'OK'), viewport)


if __name__ == '__main__':
    unittest.main()
