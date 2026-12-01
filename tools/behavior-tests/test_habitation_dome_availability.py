"""Asset-free checks for the exact original MY3171 sidecar."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import campaign_locations
from state_trace import habitation_dome_availability as dome


class HabitationDomeAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parent
        self.path = self.root / dome.ARCHIVE
        self.encoded = self.path.read_bytes()
        self.document = json.loads(self.encoded)

    def test_exact_archive_and_observed_scope(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), dome.ARCHIVE_SHA256)
        self.assertEqual(dome.encode(self.document), self.encoded)
        dome.validate(self.document)
        self.assertEqual([self.document['trace'][i]['native_picker']['selected_index'] for i in (2, 3)], [24, 18])
        self.assertEqual(self.document['trace'][0]['original_world']['sha256'],
                         self.document['trace'][-1]['original_world']['sha256'])
        self.assertFalse(self.document['outcome']['picker_ok_issued'])

    def test_locations_resolve_original_points_controls_and_frames(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            path = root / dome.ARCHIVE
            path.parent.mkdir(parents=True)
            path.symlink_to(self.path.resolve())
            rows = list(campaign_locations(root, ('point', 'rectangle')))
        self.assertEqual(Counter(row['kind'] for row in rows), {'point': 6, 'rectangle': 17})
        indexed = {row['pointer']: row for row in rows}
        self.assertEqual(len(indexed), len(rows))
        for row in rows:
            value = self.document
            for part in row['pointer'].strip('/').split('/'):
                value = value[int(part)] if isinstance(value, list) else value[part]
            self.assertEqual(row.get('bounds', row.get('point')), value)
        inputs = [row for row in rows if 'original_action_index' in row]
        self.assertEqual([r['point'] for r in inputs], list(dome.POINTS))
        for i, row in enumerate(inputs):
            stage = self.document['trace'][i]
            self.assertEqual(row['viewport_sha256'], stage['original_input']['before']['sha256'])
            self.assertEqual(row['after_viewport_sha256'], stage['original_input']['after']['sha256'])
            if i:
                control = indexed[row['control_pointer']]
                self.assertEqual(control['viewport_sha256'], row['viewport_sha256'])
                self.assertTrue(dome.contains(control['bounds'], row['point']))
            else:
                self.assertNotIn('control_pointer', row)
                self.assertEqual(indexed[row['target_tile_pointer']]['point'], [0, 38])
                self.assertNotEqual(row['viewport_sha256'], stage['original_frame']['sha256'])
        self.assertNotEqual(inputs[-1]['after_viewport_sha256'], self.document['trace'][-1]['original_frame']['sha256'])

    def test_rejects_changed_queue_and_guessed_price(self):
        for changed, error in (
                (('city', 'queue', 'project', -25), 'queue'),
                (('outcome', None, 'displayed_numeric_price', 120), 'price')):
            group, inner, key, value = changed
            document = deepcopy(self.document)
            target = document[group]
            if inner:
                target = target[inner]
            target[key] = value
            with self.assertRaisesRegex(ValueError, error):
                dome.validate(document)
        with self.assertRaisesRegex(ValueError, 'digest'):
            dome.project(b'{}')
