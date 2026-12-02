"""Verify the protected original Oak production allocation and single disband comparison."""

from pathlib import Path
from hashlib import sha256
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry

ROOT = Path(__file__).parent / 'state_trace'
SLUG = 'workshop-t1160-trance-allocation'
VIEWPORT = [1024, 768]
OAK = [4, 38]
CAPITAL = [0, 38]
SOURCE = 'f12a6f0600299129c4dec24f28e4d581507384b17e48c8108d98180bbcb63ff3'
RECEIPT = '87a49559bddd626fc6ada9b9f5a81dc5c180e3dba29e155d1b4c50ce25bd4f41'


def elements(row):
    return {element['id']: element for element in row['locations']['elements']}


class WorkshopT1160TranceAllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{SLUG}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{SLUG}.json')
        cls.by_name = validate_observations(cls.archive, suite)
        cls.cases = suite['cases']
        cls.ordinary = cls.by_name['workshop-t1160-trance-ordinary']
        cls.comparison = cls.by_name['workshop-t1160-trance-one-disband']
        cls.stock = {row['id']: row for row in cls.ordinary['trace']}
        cls.single = {row['id']: row for row in cls.comparison['trace']}

    def test_exact_source_and_shared_checkpoint_before_comparison(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['source_save_sha256'], SOURCE)
        for case in self.cases:
            self.assertEqual(case['input']['save'], {'name': 'TRACE1160.SAV', 'sha256': SOURCE,
                                                    'byte_count': 333600, 'native_turn': 1161})
            self.assertEqual(case['input']['save_receipt_sha256'], RECEIPT)
            self.assertEqual(case['input']['ordinary_turn_advances'], 2)
        for output in self.by_name.values():
            self.assertEqual(output['isolation'], {'native_wine_source_sha256': SOURCE, 'source_read_only': True,
                                                   'older_original_trees_hidden': True})
            self.assertEqual(output['load']['filename'], 'TRACE1160.SAV')
            for row in output['trace']:
                self.assertEqual([f['native_slot'] for f in row['factions']], list(range(1, 8)))
                self.assertEqual(sum(f['vehicle_count'] for f in row['factions']), row['native_unit_count'])
                self.assertEqual(sorted(row['all_faction_energy']), [f'player:{i}' for i in range(1, 8)])
                self.assertRegex(row['native_world_sha256'], r'^[0-9a-f]{64}$')
                self.assertEqual(row['cities']['oak']['queue']['tile'], OAK)
                self.assertEqual(row['cities']['capital']['queue']['tile'], CAPITAL)
        self.assertEqual(self.ordinary['load'], self.comparison['load'])
        for name in ('my3261-ordinary', 'my3262-market', 'my3262-riot', 'my3262-riot-selected', 'my3262-ordinary'):
            self.assertEqual(self.stock[name]['native_world_sha256'], self.single[name]['native_world_sha256'])

    def test_both_debit_stock_before_failed_original_allocation(self):
        for output in self.by_name.values():
            by_id = {row['id']: row for row in output['trace']}
            for year, stock in zip((3261, 3262, 3263), (5, 7, 1), strict=True):
                point = by_id[f'my{year}-ordinary']
                self.assertEqual((point['native_turn'], point['modal'], point['d72']), (year - 2100, 0, []))
                city = point['cities']['oak']
                self.assertEqual(city['queue'], {'base_slot': 36, 'owner': 1, 'tile': OAK, 'project': 72,
                                                 'minerals': stock, 'waiting': []})
                self.assertEqual(city['resources']['minerals_stored'], stock)
                design = point['prototype']
                self.assertEqual((design['slot'], design['name'], design['chassis'], design['weapon'], design['armor'],
                                  design['reactor'], design['abilities'], design['prototyped']),
                                 (72, 'Trance Scout Infantry', 0, 0, 0, 1, 262144, True))
            guarded = [event for event in output['hardware_observations'] if event['kind'].startswith('oak-')]
            self.assertEqual([(event['kind'], event['turn'], event['minerals'], event['unit_count']) for event in guarded], [
                ('oak-production-entry', 1162, 5, 2048), ('oak-mineral-compare', 1162, 7, 2048),
                ('oak-production-return', 1162, 7, 2048), ('oak-production-entry', 1163, 7, 2048),
                ('oak-mineral-compare', 1163, 9, 2048), ('oak-mineral-debit-entry', 1163, 9, 2048),
                ('oak-allocation-entry', 1163, 1, 2048), ('oak-allocation-return', 1163, 1, 2048),
                ('oak-production-return', 1163, 1, 2048),
            ])
            self.assertEqual([event['required'] for event in guarded if 'required' in event], [8, 8, 8])
            self.assertEqual((guarded[-3]['requested_design'], guarded[-3]['requested_tile']), (72, OAK))
            self.assertEqual((guarded[-2]['result'], guarded[-2]['actor']), (-1, None))
            self.assertEqual(output['outcome']['settled_design72_actors'], 0)

    def test_one_original_disband_then_different_owner_success_before_oak(self):
        before, selected, focused, after, market = (self.single[f'my{year}-{phase}'] for year, phase in (
            (3262, 'ordinary'), (3262, 'disband-rover-selected'), (3262, 'disband-focused'),
            (3262, 'disband-confirmed'), (3263, 'market')))
        self.assertEqual(selected['selection'], {'mode': 1, 'selected_native_slot': 14})
        actor = selected['disband_actor']
        self.assertEqual((actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['x'], actor['y'],
                          actor['home_base_id'], actor['order_code'], actor['movement_spent']), (14, 1, 65, 0, 38, -1, 0, 0))
        self.assertEqual(focused['native_world_sha256'], self.single['my3262-disband-dialog']['native_world_sha256'])
        self.assertEqual(before['all_faction_energy'], after['all_faction_energy'])
        self.assertEqual(before['cities']['oak'], after['cities']['oak'])
        old = before['cities']['capital']
        self.assertEqual(old['queue']['minerals'], 0)
        self.assertEqual(after['cities']['capital'], {'queue': {**old['queue'], 'minerals': 16},
                                                       'resources': {**old['resources'], 'minerals_stored': 16}})
        self.assertEqual(self.comparison['outcome']['capital_minerals_after_disband'], 16)
        self.assertEqual((before['native_unit_count'], after['native_unit_count'], market['native_unit_count']), (2048, 2047, 2048))
        self.assertEqual(after['d65_independent_capital_count'], 4)
        entered = market['highest_slot_actor']
        landed = self.single['my3263-ordinary']['highest_slot_actor']
        self.assertEqual((entered['runtime_id'], entered['owner'], entered['prototype_id'], entered['home_base_id'],
                          entered['x'], entered['y'], entered['movement_spent']), (2047, 2, 162, 0, 1, 3, 0))
        self.assertEqual((landed['runtime_id'], landed['owner'], landed['prototype_id'], landed['home_base_id'],
                          landed['x'], landed['y'], landed['movement_spent']), (2047, 2, 162, 0, 34, 8, 6))
        events = self.comparison['hardware_observations']
        hive, = [event for event in events if event['kind'] == 'hive-allocation-return' and event['result'] >= 0]
        oak, = [event for event in events if event['kind'] == 'oak-allocation-entry']
        self.assertLess(events.index(hive), events.index(oak))
        self.assertEqual((hive['result'], hive['actor']['design'], hive['actor']['tile']), (2047, 162, [1, 3]))
        entry, = [event for event in events if event['kind'] == 'hive-allocation-entry']
        self.assertEqual((entry['unit_count'], hive['unit_count']), (2047, 2048))
        ordinary, = [event for event in self.ordinary['hardware_observations'] if event['kind'] == 'hive-allocation-return']
        self.assertEqual((ordinary['city_slot'], ordinary['project_id'], ordinary['result'], ordinary['actor']),
                         (0, 162, -1, None))
        self.assertEqual(self.ordinary['outcome']['disband_count'], 0)
        self.assertEqual(self.comparison['outcome']['disband_count'], 1)

    def test_disband_confirmation_focus_and_measured_viewport_inputs(self):
        default, focused = (elements(self.single[f'my3262-disband-{phase}']) for phase in ('dialog', 'focused'))
        for identity, box in (('never-mind', [183, 420, 838, 440]), ('confirmed', [183, 442, 838, 462]),
                              ('ok', [183, 472, 838, 492])):
            self.assertEqual(default[identity]['bounds'], box)
            self.assertEqual(focused[identity]['bounds'], box)
        self.assertTrue(default['never-mind']['selected'])
        self.assertFalse(default['confirmed']['selected'])
        self.assertFalse(focused['never-mind']['selected'])
        self.assertTrue(focused['confirmed']['selected'])
        self.assertEqual(elements(self.single['my3262-disband-action'])['disband-unit']['bounds'], [140, 41, 418, 61])
        for output in self.by_name.values():
            for row in output['trace']:
                if 'input' not in row:
                    continue
                action = row['input']
                l, t, r, b = elements(row)[action['control']]['bounds']
                x, y = action['click_viewport_point']
                self.assertTrue(l <= x < r and t <= y < b)
                self.assertEqual(action['messages'], [512, 513, 514])
            for _, path, _, _, space, _ in trace_input_clicks(output):
                self.assertEqual(space, VIEWPORT_SPACE)
                self.assertEqual(element_metadata(output, path, space)['viewport_size'], VIEWPORT, path)
            view = output['trace'][-1]['city_projection']
            self.assertEqual(view, {'capital': {'tile_xy': CAPITAL, 'tile_viewport_point': [528, 312]},
                                    'oak': {'tile_xy': OAK, 'tile_viewport_point': [720, 312]}})
            indexed = list(walk_geometry(output, ('rectangle', 'point')))
            self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == OAK
                                for kind, _, _, _, space, value in indexed))
            for _, path, _, _, space, _ in indexed:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], VIEWPORT, path)


    def test_exact_published_original_locations_and_hardware_returns(self):
        name = f'smacx-gog-2.0-{SLUG}.json'
        source = ROOT / 'observations' / name
        self.assertEqual(sha256(source.read_bytes()).hexdigest(),
                         'a5c88dddbb77baea140ecfd6c209506784f14d3949f84b9691295ca5c8ed8f30')
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            observation = directory / 'state_trace' / 'observations' / name
            observation.parent.mkdir(parents=True)
            copyfile(source, observation)
            rows = {row['pointer']: row for row in locations(directory, ('rectangle', 'point'))}
        clicks = [row for pointer, row in rows.items() if pointer.endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 28)
        for row in clicks:
            control = rows[row['control_pointer']]
            self.assertEqual((row['space'], row['viewport_size'], control['checkpoint']),
                             (VIEWPORT_SPACE, VIEWPORT, row['checkpoint']))
            left, top, right, bottom = control['bounds']
            x, y = row['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        for case in range(2):
            prefix = f'/observations/{case}/output/hardware_observations/'
            original = rows[prefix + '9']
            self.assertEqual((original['point'], original['native_result'], original['production_minerals']),
                             (OAK, -1, 1))
        born = rows['/observations/1/output/hardware_observations/4/actor/tile']
        self.assertEqual((born['point'], born['native_unit_count'], born['home_base_id'], born['native_design_id']),
                         ([1, 3], 2048, 0, 162))
        self.assertEqual(born['actor'], {'kind': 'unit', 'owner_slot': 2, 'native_slot': 2047})
        sampled = [row for row in rows.values() if row.get('identity_scope') == 'sampled-native-slot']
        self.assertEqual(len(sampled), 25)
        departed = rows['/observations/1/output/trace/5/disband_actor']
        self.assertEqual((departed['point'], departed['home_base_id'], departed['actor']['native_slot']), ([0, 38], -1, 14))
        later = rows['/observations/1/output/trace/14/highest_slot_actor']
        self.assertEqual((later['point'], later['native_design_id'], later['actor']['native_slot']), ([34, 8], 162, 2047))
        self.assertEqual(later['identity_scope'], 'sampled-native-slot')


if __name__ == '__main__':
    unittest.main()
