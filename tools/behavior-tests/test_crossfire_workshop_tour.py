"""Verify compact Workshop tour geometry and both original exits."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASES = UI / 'cases/crossfire-workshop-tour.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-tour.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
FULL = 'crossfire-workshop-guided-tour-through-seventeen-pages-800'
EARLY = 'crossfire-workshop-guided-tour-end-first-page-800'
LESSONS = tuple(f'lesson-{index:02}' for index in range(1, 18))
ROOT_PHASES = ('tour-complete', 'reopened')


class CrossfireWorkshopTourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.outputs = validate_observations(cls.record, suite)
        cls.spec = {case['id']: case['input']['steps'] for case in suite['cases']}
        cls.trace = {case: {point['id']: point for point in out['trace']}
                     for case, out in cls.outputs.items()}

    def test_original_case_provenance_and_viewport(self):
        review = self.record['reference']
        self.assertEqual((self.record['repeat'], review['executable_sha256']), (2, CROSSFIRE))
        self.assertEqual((review['engine_version'], review['contract']), ('wine-11.20', 'ui.crossfire_workshop_tour.v1'))
        self.assertEqual([len(self.trace[case]) for case in (FULL, EARLY)], [23, 7])
        for case, out in self.outputs.items():
            self.assertEqual((out['space'], out['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
            self.assertEqual(tuple(self.trace[case]), tuple(step['id'] for step in self.spec[case]))

    def test_seventeen_actual_pages_and_each_visible_message(self):
        trace = self.trace[FULL]
        self.assertEqual(tuple(phase for phase in trace if phase.startswith('lesson-')), LESSONS)
        self.assertEqual([row['label'] for row in trace['offer']['paint']['controls']], ['TOUR', 'CONTINUE'])
        fingerprints = set()
        for step in self.spec[FULL]:
            if step['view'] != 'lesson':
                continue
            with self.subTest(page=step['id']):
                note = trace[step['id']]['paint']
                self.assertEqual([row['label'] for row in note['controls']], ['CONTINUE', 'END TOUR'])
                self.assertEqual([row['paint_sha256'] for row in note['text_lines']], step['ink'])
                fingerprints.add(tuple(step['ink']))
                for line in note['text_lines']:
                    self.assertGreaterEqual(line['bounds'][1], note['frame'][1])
                    self.assertLessEqual(line['bounds'][3], note['controls'][0]['plate_bounds'][1])
        self.assertEqual(len(fingerprints), 17)

    def test_page_moves_and_visible_top_edge_clipping(self):
        trace = self.trace[FULL]
        shapes = {
            'lesson-01': ([6, 391, 442, 587], [24, 557, 222, 577]),
            'lesson-04': ([356, 391, 792, 587], [374, 557, 572, 577]),
            'lesson-08': ([12, 0, 442, 168], [24, 138, 222, 158]),
            'lesson-09': ([12, 0, 442, 151], [24, 121, 222, 141]),
            'lesson-10': ([356, 0, 788, 167], [374, 137, 572, 157]),
        }
        for phase, (frame, face) in shapes.items():
            note = trace[phase]['paint']
            self.assertEqual((note['frame'], note['controls'][0]['plate_bounds']), (frame, face))
        self.assertEqual([phase for phase in LESSONS if trace[phase]['paint']['clipped']],
                         ['lesson-08', 'lesson-09', 'lesson-10'])
        out = self.outputs[FULL]
        rows = list(walk_geometry(out, ('rectangle',)))
        _, path, _, _, space, _ = next(row for row in rows if row[3] == 'lesson-09' and row[1][-1] == 'frame')
        self.assertEqual(space, VIEWPORT_SPACE)
        self.assertEqual(element_metadata(out, path, space), {
            'element_state': {'clipped': True}, 'viewport_size': [800, 600],
        })

    def test_original_complete_and_early_exit_preserve_opening(self):
        guided, early = self.trace[FULL], self.trace[EARLY]
        self.assertEqual(guided['lesson-01']['paint'], early['lesson-01']['paint'])
        for trace in (guided, early):
            start = trace['map']
            self.assertEqual(len(start['world']['players']), 7)
            self.assertEqual(set(start['energy']), {str(slot) for slot in range(1, 8)})
            for point in trace.values():
                self.assertEqual((point['world'], point['energy']), (start['world'], start['energy']))
                if point['draft'] is not None:
                    self.assertEqual(point['draft'], trace['offer']['draft'])
            for phase in ('done', 'done-again'):
                self.assertEqual(trace[phase]['paint'], start['paint'])
                self.assertIsNone(trace[phase]['draft'])
        editors = [guided[phase] for phase in ROOT_PHASES] + [early['tour-ended'], early['reopened']]
        for point in editors:
            self.assertEqual(point['paint']['preview'], {'preview_name': 'SCOUT INFANTRY', 'cost_minerals': 8})
            self.assertIn('done', {row['id'] for row in point['paint']['elements']})
            self.assertNotIn('controls', point['paint'])
