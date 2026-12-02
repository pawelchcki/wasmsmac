"""Check the genuine Yes to All focus and single-project original result."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_no_reference import OAK_QUEUE
from test_workshop_t1180_quantum_apply_yes_reference import PREFIX
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, bundle, elements

STEM = 'workshop-t1180-quantum-apply-all'
YES = 'workshop-t1180-quantum-apply-yes'
PHASES = PREFIX + ('production-offer-yes-all-focused', 'production-yes-all-confirmed')
CAPITAL = {'base_slot': 35, 'owner': 1, 'tile': [0, 38], 'project': -69, 'waiting': [], 'minerals': 0}


class WorkshopT1180QuantumApplyAllTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}
        _, cls.yes_archive, cls.yes_output, cls.yes_digest = bundle(YES)
        cls.yes_rows = {row['id']: row for row in cls.yes_output['trace']}

    def test_exact_fresh_protected_source_and_same_original_offer(self):
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], self.yes_archive['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['affirmative_archive_sha256']), (SOURCE, self.yes_digest))
        self.assertEqual((spec['production_answer'], spec['ordinary_turn_advances'], spec['owned_matching_active_projects']),
                         ('yes-to-all', 0, 1))
        self.assertEqual((self.output['load'], self.output['isolation']), (self.yes_output['load'], self.yes_output['isolation']))
        self.assertEqual(tuple(self.output['replayed_checkpoints']), PREFIX)
        self.assertEqual(tuple(self.rows), PHASES)
        for phase in PREFIX:
            for k, v in self.yes_rows[phase].items():
                if k != 'input':
                    self.assertEqual(self.rows[phase][k], v, f'{phase}/{k}')

    def test_single_matching_active_queue_and_same_terminal_state_as_default_yes(self):
        pending, focused, final = (self.rows[name] for name in PHASES[-3:])
        self.assertEqual(self.output['matching_owned_active_projects_before_answer'], [OAK_QUEUE])
        self.assertEqual(pending['city_queues'], [CAPITAL, OAK_QUEUE])
        self.assertEqual((focused['city_queues'], focused['native_world_sha256'], focused['observed_trance_designs']),
                         (pending['city_queues'], pending['native_world_sha256'], pending['observed_trance_designs']))
        self.assertEqual(final['city_queues'], [CAPITAL, {**OAK_QUEUE, 'project': 74}])
        self.assertEqual({k: v for k, v in final.items() if k != 'id'},
                         {k: v for k, v in self.yes_rows['production-yes-confirmed'].items() if k != 'id'})
        for row in self.rows.values():
            self.assertEqual(row['native_turn'], 1181)
            self.assertEqual(row['all_faction_energy'], pending['all_faction_energy'])
            self.assertEqual(row['faction_vehicle_counts'], pending['faction_vehicle_counts'])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)

    def test_measured_yes_to_all_focus_stays_distinct_from_separate_ok(self):
        pending, focused = (self.rows[name] for name in PHASES[-3:-1])
        for row, selected in ((pending, 'yes'), (focused, 'yes-all')):
            self.assertEqual(row['production_offer'], {'old_design': 72, 'target_design': 74, 'energy_quote': 0, 'focus': selected})
            controls = elements(row)
            self.assertEqual({k for k, x in controls.items() if x.get('selected')}, {selected})
            self.assertEqual(controls['yes-all']['bounds'], [182, 420, 839, 440])
            self.assertEqual(controls['ok']['bounds'], [182, 450, 839, 470])
        actions = [(label, xy) for _, _, label, _, _, xy in trace_input_clicks(self.output)]
        self.assertEqual(actions, [('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]),
                                   ('apply', [295, 499]), ('yes-all', [225, 430]), ('ok', [511, 460])])
        for _, path, _, _, space, _ in [*trace_input_clicks(self.output), *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


    def test_exact_focus_and_confirm_buttons_have_their_original_pointer_locations(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{STEM}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, destination)
            rows = list(locations(root, ('rectangle', 'point')))
        rectangles = {row['pointer']: row['bounds'] for row in rows if row['kind'] == 'rectangle'}
        clicks = [row for row in rows if row['kind'] == 'point' and
                  row['space'] == VIEWPORT_SPACE and row['pointer'].endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 9)
        for action in clicks:
            x, y = action['point']
            x0, y0, x1, y1 = rectangles[action['control_pointer']]
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1, action)
        focus, = [row for row in clicks if row['control_id'] == 'yes-all']
        self.assertEqual((focus['point'], rectangles[focus['control_pointer']]), ([225, 430], [182, 420, 839, 440]))


if __name__ == '__main__':
    unittest.main()
