"""Verify the visible original compact Workshop guide pointer locations."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).resolve().parent / 'ui'
CASES = UI / 'cases/crossfire-workshop-tour-pointers.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-tour-pointers.json'
ROUTE = UI / 'observations/smacx-gog-2.0-crossfire-workshop-tour.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'


class CrossfireWorkshopTourPointerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, read_json(CASES)).values()
        cls.points = {row['id']: row['pointer']['bounds'] for row in cls.output['trace']}

    def test_pinned_provenance_and_route(self):
        meta = self.record['reference']
        self.assertEqual((self.record['repeat'], meta['executable_sha256']), (2, CROSSFIRE))
        self.assertEqual((meta['contract'], meta['engine_version']),
                         ('ui.crossfire_workshop_tour_pointers.v1', 'wine-11.20'))
        self.assertEqual(meta['route_reference_sha256'], sha256(ROUTE.read_bytes()).hexdigest())
        self.assertEqual(self.output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(list(self.points), ['offer', *(f'lesson-{n:02}' for n in range(1, 18))])

    def test_measured_positions_follow_the_guide(self):
        examples = {
            'offer': [224, 163, 400, 388],
            'lesson-03': [182, 236, 226, 507],
            'lesson-04': [574, 48, 616, 473],
            'lesson-09': [17, 155, 226, 564],
            'lesson-16': [574, 330, 616, 473],
            'lesson-17': [574, 356, 616, 456],
        }
        for phase, bounds in examples.items():
            self.assertEqual(self.points[phase], bounds)
        for x1, y1, x2, y2 in self.points.values():
            self.assertTrue(0 <= x1 < x2 <= 800 and 0 <= y1 < y2 <= 600)

    def test_index_carries_each_original_checkpoint_and_display(self):
        rows = list(walk_geometry(self.output, ('rectangle',)))
        self.assertEqual(len(rows), 18)
        for _, path, _, checkpoint, space, bounds in rows:
            self.assertEqual((space, bounds), (VIEWPORT_SPACE, self.points[checkpoint]))
            self.assertEqual(element_metadata(self.output, path, space), {'viewport_size': [800, 600]})
