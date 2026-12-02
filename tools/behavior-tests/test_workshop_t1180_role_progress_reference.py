"""Check real original Rover mineral rollover, census and cadence saves."""

from collections import Counter
from pathlib import Path
import unittest

from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from state_trace.original_route_locations import MAP_TILE, workshop_role_progress_locations
from test_workshop_t1180_quantum_draft_cancel_reference import SIZE, SOURCE, bundle, elements


STEM = 'workshop-t1180-role-progress'
BASE = 'workshop-t1180-role-apply'


class WorkshopT1180RoleProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}
        cls.turns = {row['native_turn']: row for row in cls.output['settled']}

    def test_exact_fresh_protected_world_and_verified_order_prefix(self):
        _, baseline, original, digest = bundle(BASE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], baseline['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['base_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['ordinary_turn_advances'], spec['cadence_save_turns']), (20, [1191, 1201]))
        self.assertEqual(self.output['load'], original['load'])
        self.assertEqual(self.output['isolation'], original['isolation'])
        self.assertEqual(self.output['replayed_checkpoints'], [row['id'] for row in original['trace']])
        self.assertEqual(self.output['applied_and_queued'], {key: original[key] for key in ('registered_design', 'offer', 'offer_index')})
        self.assertEqual(self.turns[1181]['native_world_sha256'], original['trace'][-1]['native_world_sha256'])

    def test_eighteenth_turn_rolls_stock_with_no_matching_sampled_actor(self):
        self.assertEqual(list(self.turns), list(range(1181, 1202)))
        self.assertEqual([row['oak']['minerals'] for row in self.turns.values()], [*range(5, 40, 2), 1, 3, 5])
        self.assertEqual([self.turns[turn]['oak']['minerals'] for turn in (1191, 1198, 1199, 1200, 1201)], [25, 39, 1, 3, 5])
        expected = {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 74, 'waiting': []}
        for row in self.turns.values():
            self.assertEqual({key: value for key, value in row['oak'].items() if key != 'minerals'}, expected)
            self.assertEqual(row['oak_resources']['mineral_surplus'], 2)
            self.assertEqual(row['oak_resources']['minerals_stored'], row['oak']['minerals'])
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual((row['d74'], row['all_faction_energy']['player:1']), ([], 0))

    def test_actual_market_riot_focus_and_four_independent_notices(self):
        names = {element['label'] for row in self.rows.values() for element in row['locations']['elements']
                 if element['id'] == 'completion-text'}
        self.assertEqual(names, {'MORGAN COLLECTIONS (HIVE) BUILDS SKY HYDROPONICS LAB.',
                                 'MORGAN COLLECTIONS (HIVE) BUILDS NESSUS MINING STATION.',
                                 'MORGAN COLLECTIONS (HIVE) BUILDS ORBITAL POWER TRANSMITTER.',
                                 'SUNSPOT ACTIVITY HAS ENDED; OUR COMMUNICATIONS HAVE BEEN'})
        markets = [row for row in self.rows.values() if 'market-deadline' in elements(row)]
        self.assertEqual(len(markets), 20)
        self.assertEqual([row['native_turn'] for row in markets], list(range(1181, 1201)))
        self.assertTrue(all(row['input']['control'] == 'ok' for row in markets))
        rioting = [row for row in self.rows.values() if row['input']['control'] == 'proceed']
        self.assertEqual(len(rioting), 20)
        for row in rioting:
            focused = self.rows[row['id'] + '-proceed']
            self.assertEqual(row['native_world_sha256'], focused['native_world_sha256'])
            self.assertTrue(elements(row)['zoom']['selected'])
            self.assertTrue(elements(focused)['proceed']['selected'])
            self.assertEqual(focused['input']['control'], 'ok')

    def test_two_real_cadence_saves_have_distinct_names_and_unchanged_typed_worlds(self):
        expected = (('ROLE1190.SAV', 1191, 25), ('ROLE1200.SAV', 1201, 5))
        self.assertEqual(len(self.output['milestones']), 2)
        for save, (filename, native_turn, minerals) in zip(self.output['milestones'], expected, strict=True):
            self.assertEqual((save['filename'], save['bytes'], save['native_turn']), (filename, 333600, native_turn))
            self.assertEqual(save['oak']['minerals'], minerals)
            self.assertEqual(save['native_world_sha256'], self.turns[native_turn]['native_world_sha256'])
            dialog = self.rows[f'my{native_turn + 2100}-save-dialog']
            self.assertEqual(elements(dialog)['save-dialog']['bounds'], [354, 154, 670, 544])
            self.assertEqual(elements(dialog)['save-title']['label'], 'SAVE')
            self.assertEqual(elements(dialog)['filename-label']['label'], r'Z:\tmp\q' + '\\' + filename)
            self.assertTrue(elements(dialog)['filename']['focused'])
            self.assertEqual(dialog['input']['control'], 'ok')

    def test_physical_location_metadata_for_turn_inputs_and_prompts(self):
        clicks = list(trace_input_clicks(self.output))
        self.assertEqual([(label, point) for _, _, label, _, _, point in clicks if label == 'turn-complete'],
                         [('turn-complete', [890, 584])] * 20)
        for _, path, _, _, space, _ in [*clicks, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)

    def test_paired_native_locations_cover_every_settled_original_roster(self):
        rows = list(workshop_role_progress_locations(Path(__file__).parent, ('point',)))
        self.assertEqual(len(rows), 21 * (2048 + 37 + 1600))
        for turn, expected in self.turns.items():
            cohort = [r for r in rows if r['native_turn'] == turn]
            counts = Counter(r.get('actor', {}).get('kind', 'tile') for r in cohort)
            self.assertEqual(counts, {'unit': 2048, 'base': 37, 'tile': 1600})
            self.assertEqual({r['space'] for r in cohort}, {MAP_TILE})
            self.assertEqual(len({(r['source'], r['pointer']) for r in cohort}), len(cohort))
            self.assertTrue(all('paired_original_source_receipt_sha256' in r for r in cohort))
            oak, = (r for r in cohort if r.get('actor') == {'kind': 'base', 'owner_slot': 1, 'native_slot': 36})
            self.assertEqual((oak['point'], oak['production_project'], oak['production_minerals']),
                             ([4, 38], 74, expected['oak']['minerals']))
            self.assertFalse(any(r.get('native_design_id') == 74 and r['actor']['owner_slot'] == 1 for r in cohort))

    def test_public_original_input_points_resolve_each_measured_control(self):
        rows = [r for r in locations(Path(__file__).parent, ('point', 'rectangle')) if r['case'] == STEM]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = [r for r in rows if r['kind'] == 'point' and 'control_pointer' in r]
        self.assertEqual(len(clicks), 89)
        loads = [r['point'] for r in clicks if r['checkpoint'].startswith('load-')]
        self.assertEqual(sorted(loads), [[357, 469], [425, 216], [438, 512]])
        self.assertEqual([r['point'] for r in clicks if r['checkpoint'].endswith('-save-dialog')], [[437, 512]] * 2)
        for click in clicks:
            control = rectangles[click['control_pointer']]
            self.assertEqual(click['checkpoint'], control['checkpoint'])
            left, top, right, bottom = control['bounds']
            x, y = click['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
