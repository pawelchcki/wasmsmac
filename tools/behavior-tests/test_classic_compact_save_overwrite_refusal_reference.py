"""Check the exact bounded original Classic compact overwrite refusal observation."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).resolve().parent / 'ui'
CASE = UI / 'cases/classic-compact-save-overwrite-refusal-pilot.json'
RECORD = UI / 'observations/smac-gog-classic-compact-save-overwrite-refusal.json'


class ClassicCompactSaveOverwriteRefusalReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = {step['id']: step for step in cls.output['trace']}

    def test_exact_v6_original_receipt(self):
        self.assertEqual(sha256(RECORD.read_bytes()).hexdigest(),
                         'eb6b11f61e490e7b2e62c286ece7093ce1ad6079617dfcb2a4dfec02b2b01ab4')
        reference = self.record['reference']
        self.assertEqual(reference['adapter_sha256'],
                         '974a3db2f03a83f2d06f22ccf09ccb6e09ebbf06a8239d59ac5a893479614495')
        self.assertEqual(reference['kind'], 'original-executable')
        self.assertEqual(reference['contract'], 'ui.classic_compact_save_overwrite_refusal_pilot.v3')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])

    def test_only_cleared_and_verified_path_fields_identify_the_destination(self):
        reopened = self.trace['reopened-save']['paint']['field']
        self.assertEqual(reopened, {'bounds': [250, 294, 550, 314], 'prefill': {
            'path_identity': 'unresolved', 'blue_paint': {'bounds': [250, 294, 550, 314]},
        }})
        self.assertEqual(self.trace['save-field-empty']['paint']['field']['state'], 'empty')
        self.assertEqual(self.trace['second-field-empty']['paint']['field']['text']['state'], 'empty')
        for name in ('save-path', 'second-save-path'):
            observed = self.trace[name]['paint']['field']['text']
            self.assertEqual(observed['label'], r'L:\REEF.SAV')
            self.assertEqual(observed['bounds'], [255, 300, 324, 309])
            self.assertEqual(observed['verification'], 'original-prefix-strokes-and-basename-ocr')

    def test_original_warning_and_exact_cancel_return(self):
        warning = self.trace['overwrite-warning']
        self.assertEqual(warning['input_viewport_point'], [325, 330])
        paint = warning['paint']
        self.assertEqual((paint['title']['label'], paint['title']['bounds']), ('WARNING', [366, 98, 432, 108]))
        self.assertEqual((paint['prompt']['label'], paint['prompt']['bounds']),
                         (r'L:\REEF.SAV ALREADY EXISTS. OVERWRITE?', [277, 125, 515, 138]))
        self.assertEqual([(control['glyph']['text'], control['bounds']) for control in paint['controls']],
                         [('OK', [239, 149, 397, 169]), ('CANCEL', [401, 149, 559, 169])])
        returned = self.trace['refusal-return']
        self.assertEqual(returned['input_viewport_point'], [480, 159])
        self.assertEqual(returned['refusal_control'], paint['controls'][1])
        self.assertEqual(returned['paint']['surface'], 'save-selector')
        selector = returned['paint']['selector']
        for field in ('controls', 'file_list_bounds', 'list_icon_ink_bounds'):
            self.assertEqual(selector[field], self.trace['reopened-save']['paint'][field])
        self.assertEqual(selector['field'], {'bounds': [250, 294, 550, 314], 'prefill': {
            'path_identity': 'unresolved', 'blue_paint': {'bounds': [250, 294, 550, 314], 'reading': 'unavailable'},
        }})
        self.assertEqual(list(self.trace)[-2:], ['overwrite-warning', 'refusal-return'])

    def test_original_all_owner_state_terrain_and_byte_receipt_stay_guarded(self):
        start = self.trace['before-buttons']
        self.assertEqual(start['camera']['target_tile_xy'], [30, 20])
        self.assertEqual([owner['slot'] for owner in start['world']['players']], list(range(1, 8)))
        self.assertEqual((len(start['world']['bases']), len(start['world']['units'])), (6, 10))
        for step in self.trace.values():
            for field in ('world', 'camera', 'tiles', 'waypoints', 'exploration_flags'):
                with self.subTest(checkpoint=step['id'], field=field):
                    self.assertEqual(step[field], start[field])
        self.assertEqual(self.output['terrain_census'], {
            'tile_count': 1152, 'fields_sha256': 'f21383a037a01ecf5683f6793d6b80b8b9d9f941a47912b97032122d95751f21',
        })
        self.assertTrue(self.output['dedicated_save_bytes_unchanged'])
        self.assertTrue(self.output['source']['bytes_preserved'])

    def test_warning_faces_and_actual_cancel_input_are_indexed_at_800_by_600(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / RECORD.name).symlink_to(RECORD)
            indexed = list(locations(root, ('rectangle', 'point')))
        controls = [row for row in indexed if row['checkpoint'] == 'overwrite-warning'
                    and '/paint/controls/' in row['pointer'] and row['pointer'].endswith('/bounds')]
        faces = [row for row in controls if row['bounds'] in ([239, 149, 397, 169], [401, 149, 559, 169])]
        self.assertEqual([(row['space'], row['bounds']) for row in faces],
                         [(VIEWPORT_SPACE, [239, 149, 397, 169]), (VIEWPORT_SPACE, [401, 149, 559, 169])])
        hit, = [row for row in indexed if row['checkpoint'] == 'refusal-return'
                and row['pointer'].endswith('/input_viewport_point')]
        self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, [480, 159]))
        self.assertTrue(all(row['viewport_size'] == [800, 600] for row in (*faces, hit)))
