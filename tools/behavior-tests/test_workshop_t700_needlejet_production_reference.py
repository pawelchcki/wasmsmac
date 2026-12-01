"""Check the exact original post-refit production catalogue and aircraft birth."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t700-needlejet-production'
PHASES = ('engineer-before-ack', 'fusion-breakthrough', 'next-research', 'MY2805', 'locator-open',
          'locator-oak-selected', 'oak-city', 'catalogue-open', 'needlejet-focused', 'needlejet-queued',
          'ready-for-2806', 'MY2806', 'market-attempt', 'MY2807')


class WorkshopT700NeedlejetProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_exact_frozen_paid_source_and_real_city_route(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save_sha256'])
        prefix = RECORDS / 'smacx-gog-2.0-workshop-t700-paid-upgrade.json'
        self.assertEqual(self.output['verified_paid_prefix']['archive_sha256'], sha256(prefix.read_bytes()).hexdigest())
        self.assertEqual(self.output['verified_paid_prefix']['archive_sha256'], self.case['input']['paid_archive_sha256'])
        original = read_json(prefix)['observations'][0]['output']['trace']
        self.assertEqual(self.output['verified_paid_prefix']['phases'], [row['id'] for row in original])
        self.assertEqual(tuple(self.points), PHASES)
        for field in ('world', 'cities', 'native_design_registry', 'all_faction_energy'):
            self.assertEqual(self.points['engineer-before-ack'][field], original[-1][field])
        self.assertEqual(self.points['next-research']['input']['control'], 'advanced-subatomic-theory')
        settled = self.points['MY2805']
        self.assertEqual(settled['gaian_research'], {'fusion_owned': True, 'research_target': 12, 'research_accumulated': 3})
        self.assertEqual(settled['input'], {'control': 'base-locator', 'key': 'ctrl+b'})
        self.assertEqual(self.points['locator-open']['input']['control'], 'oak')
        self.assertEqual(self.points['locator-oak-selected']['input']['control'], 'zoom')
        self.assertEqual(self.points['oak-city']['input']['control'], 'change')

    def test_real_card_focus_and_original_ok_changes_only_oak_project(self):
        opened, focused, queued = (self.points[key] for key in ('catalogue-open', 'needlejet-focused', 'needlejet-queued'))
        menu = opened['production_picker']
        self.assertEqual((len(menu['options']), menu['first'], menu['visible'], menu['focus']), (27, 0, 20, 2))
        self.assertEqual(menu['options'][1], {'native_id': 65, 'label': 'Laser Needlejet'})
        self.assertEqual(focused['production_picker'], {**menu, 'focus': 1})
        for field in ('world', 'cities', 'native_design_registry', 'all_faction_energy'):
            self.assertEqual(opened[field], focused[field])
        for view, wanted in ((opened, 'option-2'), (focused, 'option-1')):
            self.assertEqual([row['id'] for row in view['locations']['elements'] if row.get('selected')], [wanted])
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [561, 515]})
        self.assertEqual(opened['cities']['oak'], {'base_slot': 46, 'owner': 1, 'tile': [4, 38], 'project': 64,
                                                   'minerals': 22, 'waiting': []})
        self.assertEqual(queued['cities'], {**opened['cities'], 'oak': {**opened['cities']['oak'], 'project': 65}})
        before, after = opened['world'], queued['world']
        self.assertEqual(after['native']['units'], before['native']['units'])
        self.assertEqual(after['native']['players'], before['native']['players'])
        self.assertEqual(after['native']['bases'], [{**base, 'project_id': 65} if base['runtime_id'] == 46 else base
                                                    for base in before['native']['bases']])
        self.assertEqual(after['entity_locations'], before['entity_locations'])
        self.assertEqual(after['queues'], [queued['cities']['oak'] if row['base_slot'] == 46 else row for row in before['queues']])
        self.assertEqual(queued['all_faction_energy'], opened['all_faction_energy'])

    def test_pending_market_and_native_birth_observed_after_ordinary_turns(self):
        queued, first, warning, born = (self.points[key] for key in ('needlejet-queued', 'MY2806', 'market-attempt', 'MY2807'))
        self.assertEqual([(point['native_turn'], point['modal'], point['cities']['oak']['minerals'])
                          for point in (queued, first, warning, born)], [(705, 0, 22), (706, 0, 23), (706, 1, 23), (707, 0, 0)])
        self.assertEqual([point['all_faction_energy']['player:1'] for point in (queued, first, warning, born)], [188, 193, 193, 198])
        self.assertEqual([point['all_faction_energy']['player:2'] for point in (first, warning, born)], [982, 129, 129])
        self.assertEqual(warning['market_notice'], {'faction_slot': 2, 'deadline_year': 2826, 'pending_year': 2807})
        self.assertEqual(warning['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertTrue(all(not point['aircraft'] for point in self.output['trace'][:-1]))
        self.assertEqual(born['aircraft'], [{'runtime_id': 106, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': 65,
                                             'prototype_name': 'Laser Needlejet', 'home_base_id': 46,
                                             'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0}])
        self.assertEqual(born['world']['selection'], {'mode': 1, 'selected_native_slot': 106})
        self.assertEqual(born['cities']['oak'], {**queued['cities']['oak'], 'minerals': 0})
        self.assertEqual(self.output['outcome']['normal_turns'], 2)
        self.assertTrue(self.output['outcome']['production_confirmed_without_debit'])
        design = self.output['outcome']['design']
        self.assertEqual((design['slot'], design['chassis'], design['reactor'], design['cost'], design['flags'],
                          design['prototyped'], design['obsolete']), (65, 5, 2, 3, 197, True, 0))

    def test_all_faction_positions_preserved_and_physical_geometry_is_indexed(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(point['all_faction_energy']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])
            self.assertEqual(len(point['standing_speeders']), 5)
            self.assertEqual({(row['owner'], row['x'], row['y'], row['home_base_id'], row['order_code'])
                              for row in point['standing_speeders']}, {(1, 0, 38, -1, 2)})
        actors = self.output['outcome']['standing_speeder_slots']
        self.assertEqual((actors['MY2805'], actors['MY2806'], actors['MY2807']),
                         (list(range(42, 47)), list(range(39, 44)), list(range(38, 43))))
        self.assertEqual(actors['market-attempt'], actors['MY2807'])
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        rects = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('catalogue-open', 'Laser Needlejet', (311, 69, 443, 174)), rects)
        self.assertIn(('needlejet-focused', 'Laser Needlejet', (312, 70, 442, 173)), rects)
        self.assertIn(('needlejet-focused', '2-1-12*2', (358, 163, 396, 170)), rects)
        self.assertIn(('market-attempt', 'OK', (182, 422, 840, 442)), rects)
        self.assertIn(('MY2807', '24/24', (45, 712, 75, 721)), rects)
        self.assertIn(('MY2807', 'RESPLENDENT OAK BUILDS LASER NEEDLEJET.', (294, 589, 519, 599)), rects)
        self.assertTrue(any(row['checkpoint'] == 'MY2807' and row['space'] == MAP_TILE and row['point'] == [4, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
