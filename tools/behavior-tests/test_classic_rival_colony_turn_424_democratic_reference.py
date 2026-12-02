"""Verify the genuine Classic Democratic policy and support-disband observation."""

from hashlib import sha256
import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyDemocraticTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-democratic-support-stop-turn-424'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_exact_load_and_policy_draft_cancel_commit(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        points = [p for p in self.points.values() if p['checkpoint'].startswith('social-')]
        self.assertEqual(len(points), 16)
        self.assertEqual({p['native_world_sha256'] for p in points}, {source['before_native_sha256']})
        self.assertEqual(len({p['native_camera_receipt_sha256'] for p in points}), 1)

        opening, draft, canceled, committed = [
            self.geometry('social-' + stage) for stage in (
                'social-active', 'democratic-pending', 'social-after-cancel', 'democratic-readback')]
        options = [opt['offered_option'] for opt in opening['policies'][0]['cells']]
        self.assertEqual([opt['label'] for opt in options],
                         ['FRONTIER', 'POLICE STATE', 'DEMOCRATIC', 'FUNDAMENTALIST'])
        for panel, expected in zip((opening, draft, canceled, committed),
                                   ('FRONTIER', 'DEMOCRATIC', 'FRONTIER', 'DEMOCRATIC'), strict=True):
            self.assertEqual([cell['offered_option']['label'] for cell in panel['policies'][0]['cells']
                              if cell['offered_option']['selected']], [expected])
            self.assertEqual({name: row['percent'] for name, row in panel['allocations'].items()},
                             {'economy': 50, 'psych': 0, 'labs': 50})
        names = ('EFFIC', 'SUPPORT', 'GROWTH')
        readings = []
        for panel in (opening, draft, canceled, committed):
            ratings = {row['label']['label']: row['value']['label'] for row in panel['society']['ratings']}
            readings.append(tuple(ratings[name] for name in names))
        self.assertEqual(readings, [('+2', '0', '0'), ('+4', '-2', '+2')] * 2)
        self.assertTrue(draft['policies'][0]['heading_covered_by_tooltip'])
        self.assertEqual(self.actions['social-social-active']['bounds'], [436, 230, 582, 250])
        self.assertEqual(self.actions['social-democratic-pending']['bounds'], [595, 515, 757, 535])
        self.assertEqual(self.actions['social-democratic-pending-repeat']['bounds'], [265, 515, 427, 535])

    def test_native_allocations_keep_only_observed_capital_change(self):
        guard = self.record['social_edit_guard']
        self.assertEqual(guard['native_capital_tile'], [67, 57])
        self.assertEqual(guard['same_year_painted_treasury'], 40)
        self.assertFalse(guard['native_treasury_readback'])
        self.assertFalse(guard['native_policy_offsets_observed'])
        paths = ('social-active', 'democratic-pending', 'canceled-map', 'democratic-ok', 'returned-map')
        expected = [0, 0xffffffff, 0, 0xffffffff, 0xffffffff]
        for stage, word in zip(paths, expected, strict=True):
            point = self.points['social-' + stage]
            self.assertEqual(point['native_capital_allocation']['minerals_surplus'], word)
            changes = point['native_city_field_deltas']
            if word == 0:
                self.assertEqual(changes, [])
            else:
                changed, = changes
                self.assertEqual(changed['native_tile'], [67, 57])
                self.assertEqual(changed['changed_fields'],
                                 [{'field': 'minerals_surplus', 'before': 0, 'after': 0xffffffff}])
        for stage in ('social-map', 'social-canceled-map', 'social-democratic-ok', 'social-returned-map'):
            self.assertEqual(self.geometry(stage)['painted_treasury']['label'], 'ENERGY: 40')

    def test_support_notice_and_settled_native_actor_footprints(self):
        default, confirmed = 'my2522-support-disband-default', 'my2522-advance'
        for stage, state in ((default, [True, False]), (confirmed, [False, True])):
            notice = self.geometry(stage)
            self.assertEqual([r['selected'] for r in notice['choices']], state)
            self.assertIn('ROVER FORMERS UNIT', notice['message'][1]['label'])
        self.assertEqual(self.points[default]['native_world_sha256'], self.points[confirmed]['native_world_sha256'])
        self.assertEqual(self.actions[default]['label'], 'PROCEED')
        self.assertEqual(self.actions[confirmed]['bounds'], [514, 472, 838, 492])
        samples = self.record['rover_formers_support_notice_native_samples']
        self.assertEqual([r['checkpoint'] for r in samples],
                         ['my2521-after-social', confirmed, 'my2522-advance-after-operations-gaia-support-disband'])
        self.assertEqual([r['capital']['minerals_surplus'] for r in samples], [0xffffffff, 0xffffffff, 0])
        expected = {(67, 57, 0, 0), (68, 58, 7, 0), (67, 59, 4, 2)}
        for point, states in zip(samples, [expected, expected, expected - {(67, 59, 4, 2)}], strict=True):
            self.assertEqual({(r['x'], r['y'], r['order'], r['damage']) for r in point['home_rover_formers']},
                             states)
            self.assertTrue(all((r['owner'], r['home'], r['prototype']) == (1, 0, 68)
                                for r in point['home_rover_formers']))

    def test_original_later_boundary_and_location_index(self):
        record = self.record
        self.assertEqual([row['year'] for row in record['settled_turns']], list(range(2521, 2526)))
        for row in record['settled_turns']:
            self.assertEqual([f['slot'] for f in row['all_factions']], list(range(1, 8)))
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit']), (424, 440))
        self.assertEqual(record['original_save_receipts'], [])
        self.assertEqual(len(record['source_save_receipts']), 42)
        pending = record['observed_pending_morgan_stop']
        self.assertEqual(pending['pending_advance_year'], 2526)
        self.assertEqual(pending['painted_mission_year']['label'], 'MISSION YEAR 2525')
        self.assertEqual(pending['native_neutral_actor_count'], 6)
        self.assertTrue(pending['same_panel_and_world_after_one_original_ok'])
        self.assertNotIn(pending['same_popup_after_original_ok'], self.actions)
        earlier = record['same_save_communications_comparison']
        self.assertEqual(earlier['communications_pending_advance_year'], 2528)
        self.assertTrue(earlier['exact_original_modal_crop_and_control_match'])
        self.assertNotEqual(earlier['communications_native_world_sha256'], earlier['social_native_world_sha256'])
        self.assertEqual(earlier['communications_normalized_observation_sha256'], sha256((RECORDS /
                         'classic-rival-colony-cadence-proactive-diplomacy-stop-turn-426.json').read_bytes()).hexdigest())

        index = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('social-social-active', [436, 230, 582, 250]),
                              ('social-democratic-pending', [595, 515, 757, 535]),
                              ('my2522-advance', [514, 472, 838, 492]),
                              ('my2526-advance', [182, 459, 840, 479])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in index), (stage, bounds))

    def test_support_notice_links_actual_controls_and_native_positions(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        rects = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        for checkpoint, bounds in (('social-democratic-pending', [595, 515, 757, 535]),
                                   ('social-democratic-pending-repeat', [265, 515, 427, 535]),
                                   ('my2522-advance', [514, 472, 838, 492])):
            click, = (r for r in rows if r['checkpoint'] == checkpoint and r['space'] == VIEWPORT_SPACE
                      and r['kind'] == 'point')
            self.assertEqual(rects[click['control_pointer']]['bounds'], bounds)
        support = [r for r in rows if r['pointer'].startswith('/rover_formers_support_notice_native_samples/')]
        self.assertEqual(len(support), 11)
        capital = [r for r in support if r['actor']['kind'] == 'base']
        self.assertEqual([r['point'] for r in capital], [[67, 57]] * 3)
        self.assertEqual([r['raw_minerals_surplus'] for r in capital], [0xffffffff, 0xffffffff, 0])
        damaged = [r for r in support if r['point'] == [67, 59]]
        self.assertEqual([(r['checkpoint'], r['order_code'], r['damage']) for r in damaged],
                         [('my2521-after-social', 4, 2), ('my2522-advance', 4, 2)])
        self.assertTrue(all(r['native_design_id'] == 68 and r['home_base_id'] == 0
                            for r in support if r['actor']['kind'] == 'unit'))
