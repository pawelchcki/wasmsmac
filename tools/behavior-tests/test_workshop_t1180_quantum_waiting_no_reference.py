"""Check genuine explicit No and the active and waiting project references it preserves."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_no_reference import NEW, OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements
from test_workshop_t1180_quantum_waiting_project_reference import SCOUT, WAITING

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-quantum-waiting-no'
WAITING_STEM = 'workshop-t1180-quantum-waiting-project'
PUBLISHED = ('capital-waiting-confirmed', 'production-offer-default', 'production-offer-no-focused',
             'production-no-confirmed')


class WorkshopT1180QuantumWaitingNoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cls.output = validate_observations(cls.archive, suite)[STEM]
        cls.spec = suite['cases'][0]['input']
        cls.rows = {row['id']: row for row in cls.output['trace']}
        cls.waiting_path = ROOT / 'observations' / f'smacx-gog-2.0-{WAITING_STEM}.json'
        cls.prefix_archive = read_json(cls.waiting_path)
        verified = validate_observations(cls.prefix_archive, read_json(ROOT / 'cases' / f'{WAITING_STEM}.json'))
        cls.positive = verified[cls.spec['waiting_prefix_case']]

    def test_exact_fresh_waiting_prefix_and_protected_original_save(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.spec['source_save_sha256'], SOURCE)
        self.assertEqual(self.spec['waiting_prefix_archive_sha256'], sha256(self.waiting_path.read_bytes()).hexdigest())
        self.assertEqual((self.spec['production_answer'], self.spec['ordinary_turn_advances'],
                          self.spec['matching_current_projects'], self.spec['matching_waiting_entries']), ('no', 0, 1, 1))
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], self.prefix_archive['reference'][field])
        for field in ('load', 'isolation'):
            self.assertEqual(self.output[field], self.positive[field])
        self.assertEqual(tuple(self.rows), PUBLISHED)
        self.assertEqual(self.output['replayed_prefix'], [row['id'] for row in self.positive['trace'][:-1]])
        before = {row['id']: row for row in self.positive['trace']}
        self.assertEqual(self.rows[PUBLISHED[0]], before[PUBLISHED[0]])
        self.assertEqual({key: value for key, value in self.rows[PUBLISHED[1]].items() if key != 'input'},
                         {key: value for key, value in before[PUBLISHED[1]].items() if key != 'input'})

    def test_explicit_no_highlight_and_ok_preserve_active_waiting_and_stock(self):
        capital, offer, focused, final = (self.rows[name] for name in PUBLISHED)
        for row in (capital, offer, focused, final):
            self.assertEqual(row['city_queues'], [WAITING, OAK_QUEUE])
            self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (1181, capital['all_faction_energy'], capital['faction_vehicle_counts']))
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        self.assertEqual(self.output['matching_owned_production_before_answer'], [WAITING, OAK_QUEUE])
        self.assertEqual(focused['native_world_sha256'], offer['native_world_sha256'])
        self.assertEqual(focused['production_offer'], {'old_design': 72, 'target_design': 74, 'energy_quote': 0, 'focus': 'no'})
        self.assertEqual({key for key, value in elements(focused).items() if value.get('selected')}, {'no'})
        self.assertEqual({key for key, value in elements(offer).items() if value.get('selected')}, {'yes'})
        self.assertEqual(self.positive['trace'][-1]['city_queues'], [{**SCOUT, 'waiting': [74]}, {**OAK_QUEUE, 'project': 74}])

    def test_no_restores_original_fission_flags_and_keeps_registered_quantum(self):
        offer = self.rows['production-offer-default']
        focused = self.rows['production-offer-no-focused']
        final = self.rows['production-no-confirmed']
        old, new = offer['observed_trance_designs']
        self.assertEqual((old['slot'], old['reactor'], old['obsolete'], old['flags']), (72, 1, 2, 5))
        self.assertEqual(new, NEW)
        self.assertEqual(focused['observed_trance_designs'], [old, new])
        self.assertEqual(final['observed_trance_designs'], [{**old, 'obsolete': 0, 'flags': 13}, new])
        recipes = {row['slot']: row for row in self.output['registered_recipes_final']}
        self.assertEqual([recipes[72], recipes[74]], final['observed_trance_designs'])
        self.assertNotEqual(final['native_world_sha256'], self.positive['trace'][-1]['native_world_sha256'])

    def test_capture_keeps_original_waiting_glyph_and_separate_physical_controls(self):
        capital = elements(self.rows['capital-waiting-confirmed'])
        self.assertEqual(capital['waiting-row-1-glyph']['native_id'], 72)
        self.assertEqual(capital['waiting-row-1-glyph']['bounds'], [149, 602, 232, 609])
        self.assertEqual(capital['queue']['bounds'], [143, 574, 238, 594])
        for phase in ('production-offer-default', 'production-offer-no-focused'):
            modal = elements(self.rows[phase])
            self.assertEqual({name: modal[name]['bounds'] for name in ('yes', 'no', 'yes-all', 'ok')},
                             {'yes': [182, 376, 839, 396], 'no': [182, 398, 839, 418],
                              'yes-all': [182, 420, 839, 440], 'ok': [182, 450, 839, 470]})
        inputs = list(trace_input_clicks(self.output))
        self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs],
                         [('close-city', [648, 524]), ('no', [222, 408]), ('ok', [511, 460])])
        for _, path, _, _, space, _ in [*inputs, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


    def test_scoped_original_location_index_keeps_load_and_refusal_controls(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{STEM}.json'
        self.assertEqual(sha256((ROOT.parent / relative).read_bytes()).hexdigest(),
                         'efeeff478fcdef1a2b815a839a80341e7df1d518a7c3a815ca5441a56b046394')
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT.parent / relative, destination)
            rows = list(locations(root, ('rectangle', 'point')))
        coordinates = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['pointer'].endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 6)
        self.assertEqual(sum(row['checkpoint'].startswith('load-') for row in clicks), 3)
        self.assertEqual(sum(row['kind'] == 'rectangle' and row['space'] == VIEWPORT_SPACE for row in rows), 130)
        for click in clicks:
            target = coordinates[click['control_pointer']]
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1, click)


if __name__ == '__main__':
    unittest.main()
