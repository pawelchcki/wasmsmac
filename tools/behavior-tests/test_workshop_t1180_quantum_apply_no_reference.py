"""Verify original Quantum Trance registration, No, and same-year reopen."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, bundle, elements

STEM = 'workshop-t1180-quantum-apply-no'
DRAFT = 'workshop-t1180-quantum-draft-cancel'
PREFIX = ('loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker', 'quantum-working-draft')
PHASES = PREFIX + ('production-offer-default', 'production-offer-no-focused', 'production-no-confirmed',
                   'workshop-done', 'workshop-reopened', 'registered-quantum-reopened')
OAK_QUEUE = {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 5}
NEW = {'slot': 74, 'name': 'Trance Scout Squad', 'chassis': 0, 'weapon': 0, 'armor': 0, 'reactor': 3,
       'capacity': 0, 'cost': 6, 'abilities': 262144, 'obsolete': 0, 'flags': 261, 'prototyped': True}


class WorkshopT1180QuantumApplyNoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_source_and_accepted_draft_prefix(self):
        _, prefix_archive, original, digest = bundle(DRAFT)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], prefix_archive['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['working_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['production_answer'], spec['ordinary_turn_advances'], spec['workshop_commits']), ('no', 0, 1))
        self.assertEqual(self.output['load'], original['load'])
        self.assertEqual(self.output['isolation'], original['isolation'])
        self.assertEqual(tuple(self.output['replayed_checkpoints']), PREFIX)
        self.assertEqual(tuple(self.rows), PHASES)
        for phase, observed in zip(PREFIX, original['trace'][:5], strict=True):
            here = self.rows[phase]
            self.assertEqual({key: here[key] for key in observed if key != 'input'},
                             {key: value for key, value in observed.items() if key != 'input'})

    def test_apply_registers_before_the_production_offer_and_no_changes_old_flags(self):
        baseline, final = ({row['slot']: row for row in self.output[f'registered_recipes_{phase}']}
                           for phase in ('initial', 'final'))
        self.assertEqual(set(baseline), {71, 72, 73})
        self.assertEqual(final, {**baseline, 72: {**baseline[72], 'flags': 13}, 74: NEW})
        for phase in ('production-offer-default', 'production-offer-no-focused'):
            row = self.rows[phase]
            self.assertEqual(row['observed_trance_designs'], [{**baseline[72], 'obsolete': 2}, NEW])
            self.assertEqual(row['modal'], 2)
            self.assertEqual(row['draft']['custom_name'], 'Trance Scout Squad')
        for phase in PHASES[7:]:
            row = self.rows[phase]
            self.assertEqual(row['observed_trance_designs'], [final[72], NEW])
            self.assertEqual(row['recon_raw_flags'], 197)
        self.assertEqual(self.rows['production-no-confirmed']['draft']['custom_name'], '')
        before = self.rows['loaded-map']
        for row in self.rows.values():
            self.assertEqual(row['native_turn'], 1181)
            self.assertEqual(row['city_queues'][1], OAK_QUEUE)
            self.assertEqual((row['city_queues'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (before['city_queues'], before['all_faction_energy'], before['faction_vehicle_counts']))
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        digests = [self.rows[phase]['native_world_sha256'] for phase in PHASES]
        self.assertEqual(digests, [digests[0]] * 5 + [digests[5]] * 2 + [digests[7]] * 4)
        self.assertEqual(len(set(digests)), 3)

    def test_measured_default_yes_no_focus_ok_and_original_viewport(self):
        controls = {'yes': [182, 376, 839, 396], 'no': [182, 398, 839, 418],
                    'yes-all': [182, 420, 839, 440], 'ok': [182, 450, 839, 470]}
        for phase, selected in (('production-offer-default', 'yes'), ('production-offer-no-focused', 'no')):
            row = self.rows[phase]
            self.assertEqual(row['production_offer'], {'old_design': 72, 'target_design': 74, 'energy_quote': 0, 'focus': selected})
            observed = elements(row)
            self.assertEqual({key: observed[key]['bounds'] for key in controls}, controls)
            self.assertEqual({key for key, item in observed.items() if item.get('selected')}, {selected})
        clicks = [(label, point) for _, _, label, _, _, point in trace_input_clicks(self.output)]
        self.assertEqual(clicks, [('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]),
                                  ('apply', [295, 499]), ('no', [222, 408]), ('ok', [511, 460]),
                                  ('done', [295, 525]), ('roster-3', [278, 731])])
        for _, path, _, _, space, _ in [*trace_input_clicks(self.output), *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)

    def test_done_and_reopen_reselect_the_actual_quantum_recipe_without_a_turn(self):
        self.assertEqual(self.rows['workshop-done']['modal'], 0)
        self.assertIsNone(self.rows['workshop-done']['draft'])
        self.assertEqual(self.rows['workshop-reopened']['draft']['slot'], 75)
        self.assertEqual(elements(self.rows['workshop-reopened'])['roster-3']['label'], '11. TRANCE')
        row = self.rows['registered-quantum-reopened']
        self.assertEqual(row['draft'], {'slot': 74, 'chassis_id': 0, 'weapon_id': 0, 'armor_id': 0, 'reactor_id': 3,
                                       'ability_flags': 262144, 'custom_name': ''})
        self.assertEqual(row['preview'], {'name': 'TRANCE SCOUT SQUAD', 'cost_minerals': 48, 'reactor': 'QUANTUM CHAMBER',
                                          'power': 3, 'status': 'EXAMINING PREVIOUS DESIGN',
                                          'prototype_text': 'PROTOTYPE COMPLETE'})
        self.assertEqual(row['preview_readouts']['land_movement'], 1)
        self.assertEqual(row['preview_readouts']['data_reactor'], 'R:3')
        self.assertEqual(row['observed_trance_designs'][1]['capacity'], 0)


    def test_apply_and_production_offer_actions_resolve_to_original_control_geometry(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{STEM}.json'
        source = Path(__file__).parent / relative
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(source, destination)
            rows = list(locations(root, ('rectangle', 'point')))
        rectangles = {row['pointer']: row['bounds'] for row in rows if row['kind'] == 'rectangle'}
        clicks = [row for row in rows if row['kind'] == 'point' and
                  row['space'] == VIEWPORT_SPACE and row['pointer'].endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 11)
        for original in clicks:
            x, y = original['point']
            x0, y0, x1, y1 = rectangles[original['control_pointer']]
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1, original)
        self.assertEqual({row['control_id']: row['point'] for row in clicks if row['control_id'] in ('apply', 'no')},
                         {'apply': [295, 499], 'no': [222, 408]})


if __name__ == '__main__':
    unittest.main()
