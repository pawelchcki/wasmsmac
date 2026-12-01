"""Check original TRACE950 Workshop production and city mineral support."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-super-former-stock'
VIEWPORT = [1024, 768]
EXECUTABLE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
PHASES = (
    'load-settled', 'workshop', 'existing-former', 'former-abilities', 'super-focused', 'super-speeder',
    'chassis-picker', 'super-fusion', 'reactor-picker', 'super-fission', 'super-applied', 'workshop-done',
    'base-locator', 'locator-oak-selected', 'oak-city', 'oak-production-picker', 'super-production-focused',
    'super-queued', 'initial-hurry-shortfall', 'initial-hurry-declined', 'map-super-queued', '951-society-nessus',
    'my3052', '952-uhq-power', 'my3053', '953-uhq-power', '953-society-power', 'my3054', 'funded-oak-city',
    'full-hurry-quoted', 'full-hurry-focused', 'full-hurry-paid', 'prebirth-support', 'map-super-paid',
    '954-energy-grid', '954-society-power', 'super-birth', 'postbirth-oak-city', 'postbirth-support',
)


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950SuperFormerStockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / f'cases/{SLUG}.json')
        cls.case, = suite['cases']
        cls.path = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        cls.archive = read_json(cls.path)
        cls.output = validate_observations(cls.archive, suite)[SLUG]
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_load_and_original_turns(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], EXECUTABLE)
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertTrue(all(self.output['primary_comparison']['matched_scopes'].values()))
        self.assertTrue(self.output['primary_comparison']['tiles_exact'])
        self.assertEqual(self.output['primary_comparison']['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
        self.assertEqual(tuple(self.phases), PHASES)
        for point in self.phases.values():
            self.assertEqual([row['id'] for row in point['world']['native']['players']], list(range(1, 8)))
        self.assertEqual([self.phases[f'my305{year}']['native_turn'] for year in (2, 3, 4)], [952, 953, 954])

    def test_stock_catalogue_and_original_draft_apply(self):
        before, opened, focused, speeder, _, fusion, _, fission, applied = (
            self.phases[name] for name in PHASES[2:11])
        labels = opened['ability_picker']['offered']
        self.assertEqual([label.split(':', 1)[0] for label in labels], [
            'NO SPECIAL ABILITY', 'SUPER FORMER', 'DEEP RADAR', 'COMM JAMMER', 'POLYMORPHIC ENCRYPTION', 'FUNGICIDE TANKS'])
        self.assertFalse(self.output['outcome']['clean_reactor_available_in_former_picker'])
        self.assertEqual(opened['draft'], focused['draft'])
        self.assertEqual(focused['ability_picker'], {'offered': labels, 'selected': 1})
        self.assertTrue(elements(focused)['ability-1']['selected'])
        self.assertEqual([point['preview']['cost_minerals'] for point in (before, speeder, fusion, fission, applied)],
                         [32, 32, 32, 24, 24])
        self.assertEqual([(point['draft']['chassis_id'], point['draft']['reactor_id'])
                          for point in (speeder, fusion, fission)], [(1, 2), (0, 2), (0, 1)])
        design = self.output['outcome']['applied_design']
        self.assertEqual(design, {'slot': 72, 'name': 'Super Formers', 'chassis': 0, 'weapon': 18, 'armor': 0,
                                 'reactor': 1, 'capacity': 0, 'cost': 3, 'abilities': 1, 'obsolete': 0,
                                 'flags': 269, 'prototyped': True})
        roster = [row for row in applied['native_design_registry'] if row['slot'] != 72]
        self.assertEqual(roster, before['native_design_registry'])

    def test_original_city_queue_and_full_hurry_after_natural_stock(self):
        initial, focus, queued, shortfall, declined = (self.phases[name] for name in PHASES[15:20])
        picker = focus['production_picker']
        self.assertEqual(initial['production_picker'], {**picker, 'selected': 23})
        self.assertEqual((picker['selected'], picker['first'], len(picker['options'])), (6, 5, 26))
        self.assertEqual(picker['options'][6], {'native_id': 72, 'label': 'Super Formers', 'details': ['12 turns', '0-1-1']})
        self.assertEqual(queued['oak'], {**initial['oak'], 'project': 72})
        self.assertEqual(shortfall['quote'], {'cost': 144, 'reserve': 119, 'full_bought_option': False, 'selected': 'never-mind'})
        self.assertNotIn('spend', elements(shortfall))
        self.assertEqual(queued['world'], declined['world'])
        phases = ('super-queued', 'my3052', 'my3053', 'my3054', 'full-hurry-quoted', 'full-hurry-focused',
                  'full-hurry-paid', 'super-birth')
        self.assertEqual([(self.phases[name]['oak']['minerals'], self.phases[name]['all_faction_energy']['player:1'])
                          for name in phases], [(1, 119), (3, 113), (5, 107), (7, 101), (7, 101), (7, 101), (24, 5), (2, 0)])
        quote, focused, paid = (self.phases[name] for name in phases[4:7])
        self.assertEqual(focused['quote'], {'cost': 96, 'reserve': 101, 'full_bought_option': True, 'selected': 'spend'})
        self.assertEqual(quote['world'], focused['world'])
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [511, 460]})
        self.assertEqual(paid['painted_project_turns'], 0)
        self.assertEqual(paid['world']['native']['units'], focused['world']['native']['units'])

    def test_original_live_birth_and_support_after_ordinary_turn(self):
        before, birth, reopened, after = (self.phases[name] for name in ('prebirth-support', *PHASES[-3:]))
        for checkpoint in PHASES[21:37]:
            if self.phases[checkpoint].get('notice'):
                self.assertEqual(self.phases[checkpoint]['input']['control'], 'ok')
        self.assertEqual(birth['world']['selection'], {'mode': 1, 'selected_native_slot': 395})
        self.assertEqual(birth['oak_viewport_point'], [528, 312])
        actor = self.output['outcome']['first_actor']
        self.assertEqual(actor, {'runtime_id': 395, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': 72,
                                 'prototype_name': 'Super Formers', 'damage': 0, 'order_code': 0,
                                 'movement_spent': 0, 'work': 0, 'home_base_id': 39})
        self.assertEqual([row for row in birth['world']['native']['units'] if row['owner'] == 1 and row['prototype_id'] == 72],
                         [actor])
        self.assertEqual(after['world'], birth['world'])
        self.assertTrue(reopened['support_tab'])
        self.assertEqual([point['oak_homed_actor_slots'] for point in (before, after)], [[31, 44, 171], [31, 44, 170, 395]])
        for point, consumption, stock in ((before, 1, 24), (after, 2, 2)):
            surplus = 3 - consumption
            support = elements(point)
            self.assertEqual(point['painted_minerals'], {'intake': 3, 'consumption': consumption, 'surplus': surplus})
            self.assertEqual(point['oak_native_minerals'], {'mineral_intake': 2, 'mineral_intake_2': 3,
                                                           'mineral_surplus': surplus, 'minerals_stored': stock})
            self.assertEqual(sum(row['id'].startswith('supported-') for row in support.values()), consumption + 2)
            self.assertEqual(sum(row['id'].startswith('paid-support-') for row in support.values()), consumption)
        self.assertEqual(elements(after)['supported-3']['label'], 'Super Formers')

    def test_original_locations_and_guarded_clicks(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'super-birth' and space == MAP_TILE and value == [4, 38]
                            for kind, _, _, phase, space, value in entries))
        self.assertEqual(elements(self.phases['postbirth-support'])['support']['bounds'], [448, 299, 576, 319])
        self.assertEqual(elements(self.phases['full-hurry-focused'])['hurry']['bounds'], [200, 289, 823, 480])
        self.assertEqual(elements(self.phases['chassis-picker'])['cell-0-0']['bounds'], [243, 172, 348, 263])
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / self.path.name
            path.parent.mkdir(parents=True)
            path.symlink_to(self.path.resolve())
            rows = list(locations(directory, ('point',)))
        indexed = [row for row in rows if row['pointer'].endswith('/input/click_viewport_point')]
        birth = self.phases['super-birth']['world']
        for domain, actor_kind in (('units', 'unit'), ('bases', 'base')):
            indexed_actors = [row for row in rows if row['checkpoint'] == 'super-birth' and
                              f'/world/entity_locations/{domain}/' in row['pointer']]
            self.assertEqual([(row['actor'], row['point']) for row in indexed_actors], [(
                {'kind': actor_kind, 'native_slot': actor['native_slot'], 'owner_slot': actor['owner']},
                actor['tile']) for actor in birth['entity_locations'][domain]])
        (new_unit,) = [row for row in rows if row['checkpoint'] == 'super-birth' and
                       row['pointer'].endswith('/world/native/units/395')]
        self.assertEqual((new_unit['point'], new_unit['actor']), ([4, 38], {
            'kind': 'unit', 'native_slot': 395, 'owner_slot': 1, 'prototype_name': 'Super Formers',
        }))
        clicks = [(name, point['input']['control'], point['input']['click_viewport_point'])
                  for name, point in self.phases.items() if 'click_viewport_point' in point.get('input', {})]
        self.assertEqual(len(clicks), 36)
        self.assertEqual([(row['checkpoint'], row['label'], row['point']) for row in indexed], clicks)
        for name, control, (x, y) in clicks:
            point = self.phases[name]
            if control == 'oak-map-site':
                self.assertEqual([x, y], point['oak_viewport_point'])
            else:
                left, top, right, bottom = elements(point)[control]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom, name)


if __name__ == '__main__':
    unittest.main()
