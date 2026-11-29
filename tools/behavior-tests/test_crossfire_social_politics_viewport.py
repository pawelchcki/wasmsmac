"""Verify original compact Police State actions, paint and native activation."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import LOCAL, NATIVE, VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASES = UI / 'cases/crossfire-social-politics-viewport.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-social-politics-viewport.json'
LARGE = ROOT / 'state_trace/observations/smacx-gog-2.0-social-politics-activation.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
POLICE_STATE = [1, 0, 0, 0]
FRONTIER = [0, 0, 0, 0]
DRAFT_PHASES = ('draft', 'draft-before-cancel', 'chosen')


class CrossfireSocialPoliticsViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.steps = suite['cases'][0]['input']['steps']
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_original_source_provenance_and_physical_viewport(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((metadata['executable_sha256'], metadata['engine_version']), (CROSSFIRE, 'wine-11.20'))
        self.assertEqual(metadata['contract'], 'ui.crossfire_social_politics_viewport.v1')
        self.assertEqual(metadata['activation_reference_sha256'], sha256(LARGE.read_bytes()).hexdigest())
        self.assertEqual(metadata['sources'], read_json(LARGE)['reference']['sources'])
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(tuple(self.trace), tuple(step['id'] for step in self.steps))
        self.assertEqual(len(self.trace), 13)
        self.assertEqual(self.trace['map']['world']['players'][0]['owned_tech_ids'], [43])

    def test_original_draft_cancellation_commit_and_next_turn_activation(self):
        for step in self.steps:
            point = self.trace[step['id']]
            human = point['factions']['1']
            with self.subTest(phase=step['id']):
                self.assertEqual(point['world']['turn'], step['turn'])
                self.assertEqual(human['models'], POLICE_STATE if step['current'] else FRONTIER)
                self.assertEqual(human['pending_models'], POLICE_STATE if step['pending'] else FRONTIER)
                self.assertEqual((human['energy'], human['upheaval_cost_paid']), (110 + step['turn'], 0))
                if 'draft' in step:
                    self.assertEqual(point['draft']['models'], POLICE_STATE if step['draft'] else FRONTIER)
                else:
                    self.assertIsNone(point['draft'])
        self.assertEqual(self.trace['committed']['factions']['1']['ratings'], [0, 2, 0, 0, -1, -1, 0, 1, 0, 0, 0])
        self.assertEqual(self.trace['next-year']['factions']['1']['ratings'], [0, 0, 2, 0, -1, 1, 0, 1, 0, 0, 0])
        self.assertEqual(self.trace['active']['draft']['ratings'], self.trace['next-year']['factions']['1']['ratings'])

    def test_all_native_factions_including_ordinary_allocation_changes(self):
        opening, next_year = self.trace['map'], self.trace['next-year']
        for name, point in self.trace.items():
            self.assertEqual(set(point['factions']), {str(slot) for slot in range(1, 8)})
            self.assertEqual(point['allocations']['1'], {'economy': 50, 'psych': 0, 'labs': 50})
            expected = opening if point['world']['turn'] == 1 else next_year
            self.assertEqual(point['world'], expected['world'], name)
            self.assertEqual(point['allocations'], expected['allocations'], name)
            self.assertEqual([len(point['world'][part]) for part in ('players', 'bases', 'units')], [7] * 3)
            self.assertEqual([point['factions'][str(slot)] for slot in range(2, 8)],
                             [expected['factions'][str(slot)] for slot in range(2, 8)])
        self.assertEqual(opening['allocations']['2'], {'economy': 50, 'psych': 0, 'labs': 50})
        self.assertEqual(next_year['allocations']['2'], {'economy': 60, 'psych': 0, 'labs': 40})
        self.assertEqual(next_year['allocations']['3'], {'economy': 40, 'psych': 0, 'labs': 60})
        self.assertEqual(next_year['world']['bases'][0]['raw_minerals'], 14)

    def test_original_draft_tooltip_occlusion_and_colored_rating_changes(self):
        open_panel = self.trace['social']['paint']
        self.assertEqual(open_panel['policies'][0]['heading']['label'], 'POLITICS')
        self.assertEqual(open_panel['tooltip'], [])
        for phase in DRAFT_PHASES:
            panel = self.trace[phase]['paint']
            grid = panel['policies'][0]
            self.assertTrue(grid['heading_occluded'])
            self.assertIsNone(grid['heading'])
            self.assertEqual([cell['enabled'] for cell in grid['cells']], [True, True, False, False])
            self.assertEqual([cell['selected'] for cell in grid['cells']], [False, True, False, False])
            police_state = grid['cells'][1]['option']
            self.assertEqual((police_state['label'], police_state['plate_bounds']),
                             ('POLICE STATE', [177, 62, 322, 82]))
            self.assertEqual([row['bounds'] for row in panel['tooltip']], [
                [126, 20, 373, 62], [133, 23, 367, 33], [130, 37, 370, 47], [147, 51, 352, 60],
            ])
            self.assertEqual([item['parent'] for item in panel['tooltip']], [None, 'tooltip', 'tooltip', 'tooltip'])
            for item in panel['tooltip']:
                self.assertRegex(item['text_sha256'], r'^[0-9a-f]{64}$')
            society = {row['label']['label']: row['value'] for row in panel['society']['ratings']}
            self.assertEqual((society['EFFIC']['label'], society['EFFIC']['color']), ('0', [255, 0, 0]))
            self.assertEqual((society['SUPPORT']['label'], society['SUPPORT']['color']), ('+2', [0, 255, 0]))
            self.assertEqual((society['POLICE']['label'], society['POLICE']['color']), ('+1', [0, 255, 0]))
        active = self.trace['active']['paint']
        self.assertEqual(active['tooltip'], [])
        self.assertFalse(active['policies'][0]['heading_occluded'])
        self.assertTrue(all(row['value']['color'] == [0, 0, 0] for row in active['society']['ratings']))

    def test_index_retains_visible_and_registered_geometry(self):
        rows = list(walk_geometry(self.output, ('rectangle',)))
        self.assertEqual({row[4] for row in rows}, {LOCAL, NATIVE, VIEWPORT_SPACE})
        for phase in DRAFT_PHASES:
            _, path, _, _, space, bounds = next(row for row in rows if row[3] == phase
                                                and row[1][-3:] == ('tooltip', 0, 'bounds'))
            self.assertEqual((space, bounds), (VIEWPORT_SPACE, [126, 20, 373, 62]))
            self.assertEqual(element_metadata(self.output, path, space), {'viewport_size': [800, 600]})
        self.assertEqual(len([row for row in rows if row[4] == VIEWPORT_SPACE]), 981)
