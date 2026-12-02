"""Check the original default Yes and exact same-year production comparison."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_no_reference import NEW, OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, bundle, elements

STEM = 'workshop-t1180-quantum-apply-yes'
NO = 'workshop-t1180-quantum-apply-no'
PREFIX = ('loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker',
          'quantum-working-draft', 'production-offer-default')
PHASES = PREFIX + ('production-yes-confirmed',)


class WorkshopT1180QuantumApplyYesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}
        cls.no_case, cls.no_archive, cls.no_output, cls.no_digest = bundle(NO)
        cls.no_rows = {row['id']: row for row in cls.no_output['trace']}

    def test_exact_fresh_protected_source_and_same_original_offer(self):
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], self.no_archive['reference'][field])
        accepted = self.case['input']
        self.assertEqual((accepted['source_save_sha256'], accepted['declined_archive_sha256']), (SOURCE, self.no_digest))
        self.assertEqual((accepted['production_answer'], accepted['ordinary_turn_advances'], accepted['workshop_commits']),
                         ('default-yes', 0, 1))
        self.assertEqual((self.output['load'], self.output['isolation']), (self.no_output['load'], self.no_output['isolation']))
        self.assertEqual(tuple(self.output['replayed_checkpoints']), PREFIX)
        self.assertEqual(tuple(self.rows), PHASES)
        for phase in PREFIX:
            for k, v in self.no_rows[phase].items():
                if k != 'input':
                    self.assertEqual(self.rows[phase][k], v, f'{phase}/{k}')

    def test_only_the_default_yes_changes_oak_project_and_keeps_stored_minerals(self):
        pending, confirmed = (self.rows[name] for name in ('production-offer-default', 'production-yes-confirmed'))
        rejected = self.no_rows['production-no-confirmed']
        self.assertEqual(pending['city_queues'][1], OAK_QUEUE)
        self.assertEqual(confirmed['city_queues'], [pending['city_queues'][0], {**OAK_QUEUE, 'project': 74}])
        self.assertEqual(rejected['city_queues'], pending['city_queues'])
        for row in self.rows.values():
            self.assertEqual(row['native_turn'], 1181)
            self.assertEqual(row['all_faction_energy'], pending['all_faction_energy'])
            self.assertEqual(row['faction_vehicle_counts'], pending['faction_vehicle_counts'])
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        initial = {row['slot']: row for row in self.output['registered_recipes_initial']}
        final = {row['slot']: row for row in self.output['registered_recipes_final']}
        self.assertEqual(final, {**initial, 72: {**initial[72], 'obsolete': 2}, 74: NEW})
        self.assertEqual((pending['observed_trance_designs'], confirmed['observed_trance_designs']),
                         ([final[72], NEW], [final[72], NEW]))
        self.assertEqual(rejected['observed_trance_designs'], [{**initial[72], 'flags': 13}, NEW])
        self.assertEqual(confirmed['preview'], {'name': 'TRANCE SCOUT SQUAD', 'cost_minerals': 48, 'reactor': 'QUANTUM CHAMBER',
                                                'power': 3, 'status': 'EXAMINING PREVIOUS DESIGN',
                                                'prototype_text': 'PROTOTYPE COMPLETE'})
        self.assertEqual(confirmed['preview_readouts']['land_movement'], 1)
        self.assertNotEqual(pending['native_world_sha256'], confirmed['native_world_sha256'])

    def test_measured_default_focus_and_separate_ok_are_indexed(self):
        pending = self.rows['production-offer-default']
        self.assertEqual(pending['production_offer'], {'old_design': 72, 'target_design': 74, 'energy_quote': 0, 'focus': 'yes'})
        choices = elements(pending)
        self.assertEqual({key for key, value in choices.items() if value.get('selected')}, {'yes'})
        self.assertEqual(choices['ok']['bounds'], [182, 450, 839, 470])
        self.assertEqual(pending['input']['click_viewport_point'], [511, 460])
        actions = [(label, xy) for _, _, label, _, _, xy in trace_input_clicks(self.output)]
        self.assertEqual(actions, [('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]),
                                   ('apply', [295, 499]), ('ok', [511, 460])])
        for _, path, _, _, space, _ in [*trace_input_clicks(self.output), *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


    def test_exact_default_confirmation_and_other_actual_original_clicks_are_indexed(self):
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
        self.assertEqual(len(clicks), 8)
        self.assertFalse(any(row.get('control_id') in ('yes', 'no', 'yes-all') for row in clicks))
        original, = [r for r in clicks if r.get('control_id') == 'ok' and r['point'] == [511, 460]]
        self.assertEqual(rectangles[original['control_pointer']], [182, 450, 839, 470])


if __name__ == '__main__':
    unittest.main()
