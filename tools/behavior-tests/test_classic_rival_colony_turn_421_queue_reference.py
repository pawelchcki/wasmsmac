"""Verify the original Classic occupied-head queue insertion and next-year readback."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyQueueReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-capital-queue-insert-turn-421'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {r['checkpoint']: r for r in cls.record['human_measured_geometry']}
        cls.actions = {r['from']: r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_exact_load_and_queue_insert_cancel_commit(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        guard = record['queue_edit_guard']
        self.assertEqual((guard['target']['native_tile'], guard['waiting_count_offset_bytes'],
                          guard['signed_waiting_first_offset_bytes']), ([67, 57], 76, 84))
        self.assertEqual((guard['other_base_records_unchanged'], guard['all_city_allocations_unchanged']),
                         (38, 39))
        self.assertTrue(guard['actors_and_terrain_preserved_during_edit'])
        self.assertEqual(guard['uninterpreted_changed_byte_offset'], 51)
        changed, = self.points['queue-head-inserted']['changes_to_base_record_bytes']
        self.assertEqual(changed['bytes'][0], {'offset_bytes': 51, 'before': 3, 'after': 131})
        self.assertEqual(self.points['queue-head-canceled']['full_base_record_receipt_sha256'],
                         self.points['queue-two-committed']['full_base_record_receipt_sha256'])
        self.assertEqual(self.points['queue-head-inserted']['native_world_sha256'],
                         self.points['queue-head-inserted-repeat']['native_world_sha256'])
        scopes = ('city-empty', 'defense-inserted', 'two-committed', 'head-inserted',
                  'head-canceled', 'head-committed', 'city-reopened')
        observed = [self.points['queue-' + stage]['native_capital'] for stage in scopes]
        self.assertTrue(all((row['project'], row['minerals'], row['native_tile']) == (68, 0, [67, 57])
                            for row in observed))
        self.assertEqual([row['waiting'] for row in observed],
                         [[], [-4], [-4, 0], [-8, -4, 0], [-4, 0], [-8, -4, 0], [-8, -4, 0]])

    def test_card_and_waiting_row_focus_and_no_move_item(self):
        menu = self.geometry('queue-occupied-context')['waiting_queue']['menu']
        self.assertEqual([r['label']['label'] for r in menu['rows']],
                         ['SELECT', 'DELETE', 'DELETE ALL ITEMS', 'SAVE CURRENT LIST TO TEMPLATE.',
                          'LOAD TEMPLATE INTO LIST.'])
        self.assertFalse(self.record['queue_edit_guard']['context_move_option_observed'])
        node = self.geometry('queue-node-focused')
        inserted = self.geometry('queue-head-inserted')
        self.assertEqual(node['waiting_queue']['focused_row'], 1)
        self.assertEqual(inserted['waiting_queue']['focused_row'], 4)
        self.assertEqual(node['picker']['focus'], 12)
        self.assertEqual(inserted['picker']['focus'], 12)
        self.assertEqual(len(node['picker']['cards']), 20)
        self.assertEqual(sum(r['occupied'] for r in node['picker']['cards']), 19)
        card, = [r for r in node['picker']['cards'] if r['selected']]
        self.assertEqual((card['bounds'], card['label']), ([446, 285, 578, 390], 'NETWORK NODE'))
        self.assertEqual(self.actions['queue-node-focused']['bounds'], [512, 505, 612, 525])
        self.assertEqual(self.actions['queue-head-inserted']['bounds'], [718, 505, 818, 525])
        self.assertEqual(self.actions['queue-head-inserted-repeat']['bounds'], [306, 505, 406, 525])
        self.assertTrue(inserted['waiting_queue']['rows'][1]['caption']['clipped'])
        seam = self.record['queue_edit_guard']['inputless_resample']
        self.assertTrue(seam['native_world_preserved'])
        self.assertNotIn(seam['after'], self.actions)
        self.assertEqual(self.actions[seam['before']]['input_guard_bounds'], [520, 305, 535, 319])

    def test_actual_settled_waiting_list_after_ordinary_year(self):
        record = self.record
        self.assertEqual(len(record['human_measured_geometry']), 34)
        self.assertEqual(len(record['actual_inputs']), 29)
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit'], record['outcome']),
                         (421, 421, 'turn-limit'))
        self.assertEqual(record['original_save_receipts'], [])
        self.assertEqual([turn['year'] for turn in record['settled_turns']], [2521, 2522])
        for turn in record['settled_turns']:
            self.assertEqual([r['slot'] for r in turn['all_factions']], list(range(1, 8)))
        default = self.geometry('my2522-incoming-default-yes')
        focused = self.geometry('my2522-advance')
        self.assertIn('MIRIAM OF THE BELIEVERS ON CHANNEL 6', default['prompt']['label'])
        self.assertEqual([row['selected'] for row in default['choices']], [True, False, False])
        self.assertEqual([row['selected'] for row in focused['choices']], [False, True, False])
        samples = record['queue_through_turn_samples']
        self.assertEqual([r['year'] for r in samples], [2521, 2522, 2522])
        for r in samples:
            city = r['capital']
            self.assertEqual((city['waiting'], city['project'], city['minerals']), ([-8, -4, 0], 68, 0))
        final = self.geometry('final-city-reopened')['waiting_queue']['rows']
        self.assertEqual([row['label'] for row in final[:3]],
                         ['1. NETWORK NODE', '2. PERIMETER DEFENSE', '3. COLONY POD'])
        self.assertEqual(self.points['final-map-returned']['native_world_sha256'],
                         record['settled_turns'][-1]['provenance']['native_world_sha256'])

    def test_original_location_index(self):
        records = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('queue-node-focused', [446, 285, 578, 390]),
                              ('queue-head-inserted', [718, 505, 818, 525]),
                              ('queue-head-inserted-repeat', [306, 505, 406, 525]),
                              ('my2522-incoming-default-yes', [183, 436, 838, 456])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in records), (stage, bounds))

    def test_public_original_queue_inputs_and_native_base_positions(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = [r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE and 'control_pointer' in r]
        self.assertEqual(len(clicks), 29)
        self.assertEqual(len([r for r in clicks if r.get('target_tile_pointer', '').endswith('/capital_hit/native_tile')]), 3)
        for click in clicks:
            if not click.get('target_tile_pointer', '').endswith('/capital_hit/native_tile'):
                continue
            tile, = (r for r in rows if r['pointer'] == click['target_tile_pointer'])
            canvas, = (r for r in rows if r['pointer'] == click['target_canvas_pointer'])
            self.assertEqual((click['point'], canvas['point'], tile['point']), ([528, 312], [528, 312], [67, 57]))

        slot = [r for r in clicks if r['label'] in ('OPEN WAITING SLOT 1 CONTEXT', 'WAITING SLOT 1')]
        self.assertEqual([r['point'] for r in slot], [[182, 605]] * 2)
        self.assertEqual([rectangles[r['control_pointer']]['bounds'] for r in slot], [[149, 602, 232, 609]] * 2)
        stages = {r['checkpoint']: r for r in rows if 'waiting_production_projects' in r}
        self.assertEqual(len(stages), 24)
        for checkpoint, queue in (('queue-head-inserted', [-8, -4, 0]), ('queue-head-canceled', [-4, 0]),
                                  ('queue-head-committed', [-8, -4, 0]), ('my2522-advance', [-8, -4, 0])):
            record = stages[checkpoint]
            self.assertEqual((record['point'], record['production_project'], record['production_minerals'],
                              record['waiting_production_projects']), ([67, 57], 68, 0, queue))
