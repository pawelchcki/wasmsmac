"""Verify the original Classic Base Operations report against native city sites."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyBaseOperationsTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-gaian-base-operations-turn-420'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.scope = cls.record['base_operations_report_scope']
        cls.points = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[f'baseops-{stage}']['observed_elements']

    def test_exact_load_and_original_report_preserve_world(self):
        previous = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source, = previous['original_save_receipts']
        self.assertEqual(len(self.record['source_save_receipts']), 42)
        self.assertEqual(self.record['source_save_receipts'], previous['source_save_receipts'] + [source])
        handoff = self.record['source_load_handoff']
        self.assertTrue(handoff['different_source_destination_inode'])
        self.assertTrue(handoff['all_42_cadence_copies_verified_in_new_game'])
        self.assertEqual(handoff['source_save_sha256'], source['sha256'])
        self.assertEqual(self.scope['native_world_sha256'], source['before_native_sha256'])
        self.assertEqual(self.scope['native_camera']['target_tile_xy'], [67, 57])
        self.assertEqual(self.scope['native_camera']['pixels_per_tile_xy'], [96, 48])
        self.assertTrue(self.scope['native_world_preserved'])
        self.assertTrue(self.scope['native_camera_preserved'])
        self.assertEqual(self.scope['full_base_record_count_preserved'], 39)
        self.assertEqual(self.scope['sampled_city_allocations_preserved'], 39)
        samples = [row for name, row in self.points.items() if name.startswith('baseops-')]
        self.assertEqual(len(samples), 14)
        for field in ('native_camera_receipt_sha256', 'city_allocation_receipt_sha256',
                      'full_base_record_receipt_sha256'):
            self.assertEqual(len({row[field] for row in samples}), 1, field)
        for stage in ('my2521-reloaded-map', 'my2521-after-baseops'):
            self.assertEqual(self.points[stage]['native_world_sha256'], source['before_native_sha256'])
        self.assertEqual({row['native_world_sha256'] for row in samples}, {source['before_native_sha256']})
        self.assertEqual(self.scope['ordinary_advances'], 0)
        self.assertEqual(self.record['original_save_receipts'], [])

    def test_native_city_site_and_stationed_roster(self):
        world, = self.record['settled_turns']
        factions = world['all_factions']
        self.assertEqual([row['slot'] for row in factions], list(range(1, 8)))
        self.assertEqual(sum(len(row['cities']) for row in factions), 39)
        self.assertEqual(sum(len(row['units']) for row in factions) + len(world['neutral_units']), 178)
        gaia, = factions[0]['cities']
        city = self.scope['reported_native_city']
        self.assertEqual(city, {'native_owner_slot': gaia['owner'], 'native_base_slot': gaia['runtime_id'],
                                'name': gaia['name'], 'tile_xy': gaia['tile'], 'population': gaia['population'],
                                'native_project': gaia['project'], 'native_minerals': gaia['minerals']})
        self.assertEqual((city['native_owner_slot'], city['native_base_slot'], city['tile_xy']), (1, 0, [67, 57]))
        self.assertEqual(self.scope['report_city_rows_observed'], 1)
        self.assertFalse(self.scope['rival_base_rows_observed'])
        production = self.geometry('production')['row']['production']
        self.assertEqual((production['name']['label'], production['stock_cost']['label'], production['forecast']['label']),
                         ('ROVER FORMERS', '(0/50)', 'NO MINERALS'))
        citizens = self.geometry('citizens')['row']['portraits']
        self.assertEqual(len(citizens), city['population'])
        self.assertEqual(citizens[0]['bounds'], [629, 60, 659, 98])

        original_units = {row['runtime_id']: row for row in factions[0]['units']}
        stationed = self.scope['native_same_owner_actors_stationed_on_reported_city_tile']
        active_elsewhere = self.scope['native_home_slot_units_outside_city_tile']
        self.assertEqual([row['slot'] for row in stationed], [0, 1, 2, 4, 5, 7, 144])
        self.assertEqual({tuple(row['tile_xy']) for row in stationed}, {(67, 57)})
        self.assertEqual([(row['design'], row['tile_xy'], row['native_order']) for row in active_elsewhere],
                         [(68, [67, 59], 4), (68, [68, 58], 7)])
        self.assertEqual([row['home_slot'] for row in active_elsewhere], [0, 0])
        for row in stationed + active_elsewhere:
            unit = original_units[row['slot']]
            self.assertEqual((row['native_owner_slot'], row['design'], row['name'], row['home_slot'],
                              row['tile_xy'], row['native_order']),
                             (unit['owner'], unit['prototype'], unit['prototype_name'], unit['home'],
                              unit['tile'], unit['order']))
        groups = self.geometry('garrison')['row']['garrison_painted_groups']
        self.assertEqual([row['position'] for row in groups], list(range(1, 8)))
        self.assertEqual(len(groups), len(stationed))
        self.assertFalse(self.scope['individual_garrison_icon_actor_ids_verified'])

    def test_focus_best_bases_and_real_city_round_trip(self):
        unfocused = self.geometry('production')
        focused = self.geometry('production-focused')
        self.assertFalse(unfocused['row']['selected'])
        self.assertIsNone(unfocused['base_locator']['selection_outline'])
        self.assertTrue(focused['row']['selected'])
        self.assertEqual(focused['base_locator']['selection_outline'], [947, 664, 1016, 703])
        self.assertEqual(focused['base_locator']['focused_native_city'], self.scope['reported_native_city'])
        self.assertEqual(focused, self.geometry('production-return'))
        self.assertEqual(self.geometry('garrison'), self.geometry('garrison-rover-hover'))
        self.assertEqual(self.points['baseops-garrison']['frame_sha256'],
                         self.points['baseops-garrison-rover-hover']['frame_sha256'])
        best = self.geometry('best-bases')
        self.assertEqual(best, self.geometry('best-row-clicked'))
        self.assertEqual((best['selected_tab'], best['lower_tab']), ('garrison', 'best-bases'))
        ranks = best['lower_panel']['best_bases']
        self.assertEqual([row['category']['label'] for row in ranks],
                         ['MINERALS:', 'NUTRIENT:', 'ENERGY RESERVES:', 'LAB OUTPUT:', 'PSYCH OUTPUT:',
                          'POPULATION:', 'GARRISON:', 'INFRASTRUCTURE:'])
        self.assertEqual([row['native_city'] for row in ranks], [self.scope['reported_native_city']] * 8)
        self.assertEqual(self.actions['baseops-best-row-clicked']['input_kind'], 'double_click')
        self.assertEqual(self.geometry('city-readback')['native_city'], self.scope['reported_native_city'])
        after = self.geometry('city-ok-return')
        self.assertEqual((after['selected_tab'], after['lower_tab'], after['row']['selected']),
                         ('garrison', 'governor', True))
        self.assertEqual(after, self.geometry('garrison'))

    def test_original_location_index(self):
        self.assertEqual((len(self.points), len(self.actions)), (19, 16))
        points = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('production', [193, 59, 831, 99]), ('citizens', [629, 60, 659, 98]),
                              ('garrison', [713, 60, 750, 91]), ('best-bases', [154, 608, 235, 618]),
                              ('city-readback', [530, 514, 768, 534]), ('city-ok-return', [947, 664, 1016, 703])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == f'baseops-{stage}' and
                                row['bounds'] == bounds for row in points), (stage, bounds))

    def test_original_actions_and_reported_city_sites_resolve(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        locations = {(r['checkpoint'], r['pointer']): r for r in rows}
        clicks = [r for r in rows if 'control_pointer' in r]
        self.assertEqual(len(clicks), 16)
        for click in clicks:
            left, top, right, bottom = locations[click['checkpoint'], click['control_pointer']]['bounds']
            x, y = click['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        activation, = [r for r in clicks if r.get('input_kind') == 'double_click']
        city = locations[activation['checkpoint'], activation['target_tile_pointer']]
        self.assertEqual((activation['point'], city['point']), ([298, 70], [67, 57]))
        best_bases = [r for r in rows if r['checkpoint'] == 'baseops-best-bases' and '/best_bases/' in
                      r.get('related_native_city', {}).get('pointer', '')]
        self.assertEqual(len({r['related_native_city']['pointer'] for r in best_bases}), 8)
        for row in best_bases:
            linked = locations[row['checkpoint'], row['related_native_city']['pointer']]
            self.assertEqual(linked['point'], [67, 57])
            self.assertEqual(linked['actor'], {'kind': 'base', 'owner_slot': 1, 'native_slot': 0})
        garrison = [r for r in rows if r.get('role') in ('stationed', 'home-away')]
        self.assertEqual([r['point'] for r in garrison if r['role'] == 'stationed'], [[67, 57]] * 7)
        self.assertEqual([r['point'] for r in garrison if r['role'] == 'home-away'], [[67, 59], [68, 58]])
