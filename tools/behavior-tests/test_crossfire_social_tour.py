"""Validate the original compact Social Engineering guide and exits."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASES = UI / 'cases/crossfire-social-tour.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-social-tour.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
FULL = 'crossfire-social-guide-through-twenty-one-lessons-800'
EARLY = 'crossfire-social-guide-end-first-page-800'
LESSONS = tuple(f'lesson-{index:02}' for index in range(1, 22))


class CrossfireSocialTourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(CASES)
        cls.spec = {case['id']: case['input']['steps'] for case in cases['cases']}
        cls.record = read_json(RECORD)
        cls.outputs = validate_observations(cls.record, cases)
        cls.trace = {case: {point['id']: point for point in out['trace']}
                     for case, out in cls.outputs.items()}

    def test_two_fresh_originals_for_each_guide_route(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], metadata['executable_sha256']), (2, CROSSFIRE))
        self.assertEqual((metadata['contract'], metadata['engine_version']), ('ui.crossfire_social_tour.v1', 'wine-11.20'))
        self.assertEqual((len(self.trace[FULL]), len(self.trace[EARLY])), (27, 7))
        for case, out in self.outputs.items():
            self.assertEqual((out['space'], out['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
            self.assertEqual(tuple(self.trace[case]), tuple(step['id'] for step in self.spec[case]))

    def test_original_guided_pages_have_distinct_ink_and_controls(self):
        trace = self.trace[FULL]
        self.assertEqual(tuple(name for name in trace if name.startswith('lesson-')), LESSONS)
        self.assertEqual([row['label'] for row in trace['offer']['paint']['controls']], ['TOUR', 'CONTINUE'])
        fingerprints = set()
        for step in self.spec[FULL]:
            if step['view'] != 'lesson':
                continue
            with self.subTest(phase=step['id']):
                paint = trace[step['id']]['paint']
                self.assertEqual([row['label'] for row in paint['controls']], ['CONTINUE', 'END TOUR'])
                self.assertEqual([line['paint_sha256'] for line in paint['text_lines']], step['ink'])
                fingerprints.add(tuple(step['ink']))
                self.assertTrue(all(paint['frame'][0] <= line['bounds'][0] < line['bounds'][2] <= paint['frame'][2]
                                    for line in paint['text_lines']))
        self.assertEqual(len(fingerprints), len(LESSONS))

    def test_original_sampled_pointer_bounds_follow_the_lesson(self):
        trace = self.trace[FULL]
        self.assertEqual(trace['lesson-01']['paint']['guide_pointer'],
                         {'bounds': [224, 144, 325, 405], 'pixel_count': 622})
        self.assertEqual(trace['lesson-03']['paint']['guide_pointer'],
                         {'bounds': [624, 164, 676, 499], 'pixel_count': 720})
        self.assertEqual(trace['lesson-17']['paint']['guide_pointer'],
                         {'bounds': [224, 240, 451, 564], 'pixel_count': 1098})
        self.assertEqual(trace['lesson-21']['paint']['guide_pointer'],
                         {'bounds': [224, 356, 236, 439], 'pixel_count': 177})
        for phase in LESSONS:
            self.assertGreater(trace[phase]['paint']['guide_pointer']['pixel_count'], 0)
        self.assertNotIn('guide_pointer', trace['tour-complete']['paint'])

    def test_original_guide_changes_width_height_and_viewport_anchor(self):
        out = self.outputs[FULL]
        rows = list(walk_geometry(out, ('rectangle',)))
        shapes = {
            'lesson-01': ([12, 411, 438, 587], [24, 557, 222, 577]),
            'lesson-02': ([462, 462, 788, 587], [474, 557, 622, 577]),
            'lesson-03': ([462, 69, 788, 160], [474, 130, 622, 150]),
            'lesson-17': ([12, 77, 438, 236], [24, 206, 222, 226]),
            'lesson-19': ([362, 496, 788, 587], [374, 557, 572, 577]),
        }
        for phase, (frame, control) in shapes.items():
            data = self.trace[FULL][phase]['paint']
            self.assertEqual((data['frame'], data['controls'][0]['bounds']), (frame, control))
            _, path, _, _, space, recorded = next(
                row for row in rows if row[3] == phase and row[1][-2:] == ('paint', 'frame')
            )
            self.assertEqual((space, recorded), (VIEWPORT_SPACE, frame))
            self.assertEqual(element_metadata(out, path, space), {'viewport_size': [800, 600]})

    def test_both_exits_leave_original_allocations_and_world(self):
        full, early = self.trace[FULL], self.trace[EARLY]
        self.assertEqual(full['lesson-01']['paint'], early['lesson-01']['paint'])
        self.assertEqual(full['tour-complete']['paint'], early['tour-ended']['paint'])
        for case, out in self.outputs.items():
            trace = self.trace[case]
            self.assertEqual([len(out['world'][name]) for name in ('players', 'bases', 'units')], [7] * 3)
            self.assertEqual(set(out['factions']), {str(slot) for slot in range(1, 8)})
            for point in trace.values():
                self.assertEqual(point['allocations'], trace['map']['allocations'])
                if 'registration' in point:
                    self.assertEqual(point['registration']['allocation_locks'],
                                     {'economy': False, 'psych': False, 'labs': False})
            self.assertEqual(trace['map-final']['paint'], trace['map']['paint'])
            self.assertEqual(trace['reopened']['paint']['allocations']['labs']['percent'], 50)
