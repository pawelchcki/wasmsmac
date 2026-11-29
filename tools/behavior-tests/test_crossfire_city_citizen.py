"""Verify the original compact citizen chooser geometry and guarded outcome."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, walk_geometry


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASES = UI / 'cases/crossfire-city-citizen.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-city-citizen.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
WORKER_PHASES = ('worker-keyboard', 'worker-clicked', 'manual-worker-focused')


class CrossfireCityCitizenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.steps = suite['cases'][0]['input']['steps']
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, suite).values()
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_original_provenance_viewport_and_seeded_world(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], metadata['executable_sha256']), (2, CROSSFIRE))
        self.assertEqual((metadata['contract'], metadata['engine_version']),
                         ('ui.crossfire_city_citizen.v1', 'wine-11.20'))
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(tuple(self.trace), tuple(step['id'] for step in self.steps))
        world = self.output['world']
        self.assertEqual([len(world[name]) for name in ('players', 'units', 'bases')], [7] * 3)
        city = world['bases'][0]
        self.assertEqual((city['owner'], city['x'], city['y'], world['turn']), (1, 19, 67, 1))
        self.assertEqual([city[name] for name in ('population', 'workers', 'specialists', 'worked_mask',
                                                    'doctor_codes', 'raw_minerals', 'project_id')],
                         [1, 0, 1, 1, [1], 9, 1])

    def test_every_original_activation_and_focus_match(self):
        for step in self.steps:
            name = step['id']
            point = self.trace[name]
            with self.subTest(name=name):
                self.assertEqual(point['view'], step['view'])
                expected = {'governor_byte': step['governor'], 'modal_state': int(point['view'] == 'chooser'),
                            'queue_size': 0, 'project_id': 1, 'minerals': 9}
                self.assertEqual(point['native_citizen_context'], expected)
                if point['view'] != 'chooser':
                    continue
                shown = point['paint']
                labels = [role['label'] for role in shown['controls'].values() if role.get('selected')]
                self.assertEqual(labels, ['WORKER' if name in WORKER_PHASES else 'DOCTOR'])
                self.assertEqual(shown['doctor_effect']['label'], '+2 PSYCH')
        self.assertEqual(self.trace['doctor-after-cancel']['paint'], self.trace['doctor-default']['paint'])
        self.assertEqual(self.trace['doctor-after-confirm']['paint'], self.trace['doctor-default']['paint'])
        self.assertEqual(self.trace['manual-doctor-restored']['paint'], self.trace['manual-doctor']['paint'])

    def test_original_cancel_and_both_confirmations_restore_the_seeded_city(self):
        opening = self.trace['city']['paint']
        for phase in ('worker-canceled', 'worker-confirmed', 'chooser-escaped',
                      'manual-worker-confirmed', 'manual-chooser-escaped'):
            point = self.trace[phase]
            self.assertEqual(point['paint']['lower'], opening['lower'])
            self.assertEqual(point['paint']['upper']['central_content'], opening['upper']['central_content'])
            self.assertEqual(point['native']['queues'], self.trace['city']['native']['queues'])
        self.assertEqual(self.trace['closed-map']['paint']['base_label']['label'], "GAIA'S LANDING")
        caption = self.trace['closed-map']['paint']['production_label']
        self.assertEqual((caption['label'], caption['bounds']), ('(FORMERS)', [407, 249, 460, 258]))
        self.assertEqual(caption['parenthesis_glyphs'], [[407, 249, 409, 258], [458, 249, 460, 258]])

    def test_original_dialog_geometry_and_index_focus(self):
        note = self.trace['doctor-default']['paint']
        self.assertEqual((note['exterior_bounds'], note['frame']), ([181, 214, 618, 385], [188, 221, 611, 380]))
        self.assertEqual(note['title']['label'], 'SELECT A JOB FOR THIS CITIZEN')
        self.assertEqual({key: control['bounds'] for key, control in note['controls'].items()}, {
            'worker': [200, 300, 597, 319], 'doctor': [200, 322, 597, 341],
            'ok': [201, 350, 397, 370], 'cancel': [401, 350, 597, 370],
        })
        self.assertEqual(len(note['text_lines']), 2)
        rows = list(walk_geometry(self.output, ('rectangle',)))
        for phase, selected in (('doctor-default', False), ('worker-keyboard', True)):
            _, path, _, _, space, _ = next(row for row in rows if row[3] == phase
                                            and row[1][-3:] == ('controls', 'worker', 'bounds'))
            self.assertEqual((space, element_metadata(self.output, path, space)), (VIEWPORT_SPACE, {
                'element_state': {'selected': selected}, 'viewport_size': [800, 600],
            }))
