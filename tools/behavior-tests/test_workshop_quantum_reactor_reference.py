"""Check paired original Reactor catalogues and the existing design-view side effect."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-quantum-reactor'
SIZE = [1024, 768]
SOURCE = {
    1170: 'ed549ddb6544781bef36762d5e2d32476bc8aadd0a9b7dcfd22686365555fc8b',
    1180: '0b10e6e6329de0dab136580a5ea996ef73bf72976d4fcd4241665b1020eb8989',
}
BASE = ['loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker', 'fission-picker-dismissed']
QUANTUM = ['quantum-recon', 'quantum-picker', 'quantum-picker-dismissed']


def elements(row):
    return {element['id']: element for element in row['locations']['elements']}


def out_recipes(output, end):
    return {row['slot']: row for row in output[f'registered_recipes_{end}']}


class WorkshopQuantumReactorReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, cls.outputs, cls.rows, cls.inputs = {}, {}, {}, {}
        for scope in (1170, 1180):
            target = f'{STEM}-{scope}'
            suite = read_json(ROOT / 'cases' / f'{target}.json')
            archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{target}.json')
            cls.records[scope] = archive
            cls.inputs[scope] = suite['cases'][0]['input']
            output = cls.outputs[scope] = validate_observations(archive, suite)[target]
            cls.rows[scope] = {point['id']: point for point in output['trace']}

    def test_exact_fresh_roles_and_original_protected_save_contracts(self):
        references = [r['reference'] for r in self.records.values()]
        for field in ('adapter_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(references[0][field], references[1][field])
        for scope in (1170, 1180):
            output, rows, origin = self.outputs[scope], self.rows[scope], self.inputs[scope]
            self.assertEqual(self.records[scope]['repeat'], 2)
            self.assertEqual(self.records[scope]['reference']['source_save_sha256'], SOURCE[scope])
            self.assertEqual(origin['save'], {'name': f'TRACE{scope}.SAV', 'sha256': SOURCE[scope],
                                              'byte_count': 333600, 'native_turn': scope + 1})
            self.assertEqual((origin['ordinary_turn_advances'], origin['workshop_commits']), (0, 0))
            self.assertEqual(output['load']['filename'], f'TRACE{scope}.SAV')
            self.assertEqual(output['isolation'], {'native_wine_source_sha256': SOURCE[scope], 'source_read_only': True,
                                                   'older_original_trees_hidden': True})
            self.assertEqual(list(rows), BASE + (QUANTUM if scope == 1180 else []) + ['returned-map'])
            self.assertEqual([row['native_turn'] for row in rows.values()], [scope + 1] * len(rows))
            self.assertEqual([rows[phase]['modal'] for phase in ('loaded-map', 'returned-map')], [0, 0])

    def test_actual_picker_states_and_fission_control_share_the_same_recipe(self):
        for scope in (1170, 1180):
            rows = self.rows[scope]
            trance = rows['fission-trance']
            self.assertEqual(trance['draft'], {'slot': 72, 'chassis_id': 0, 'weapon_id': 0, 'armor_id': 0,
                                               'reactor_id': 1, 'ability_flags': 262144, 'custom_name': ''})
            self.assertEqual(trance['draft'], rows['fission-picker-dismissed']['draft'])
            self.assertEqual(trance['preview'], {'name': 'TRANCE SCOUT INFANTRY', 'cost_minerals': 8,
                                                 'reactor': 'FISSION PLANT', 'power': 1,
                                                 'status': 'EXAMINING PREVIOUS DESIGN',
                                                 'prototype_text': 'PROTOTYPE COMPLETE'})
            picker = rows['fission-picker']
            self.assertEqual(picker['modal'], 2)
            self.assertEqual(picker['draft'], trance['draft'])
            names = ['FISSION PLANT', 'FUSION REACTOR', 'QUANTUM CHAMBER' if scope == 1180 else None, None]
            self.assertEqual(picker['reactor_options'], [
                {'reactor_id': i, 'label': label, 'power': i if label else None, 'selected': i == 1,
                 'highlighted': i == 1, 'available': bool(label)} for i, label in enumerate(names, 1)])
            auto = rows['workshop-default-draft']
            self.assertEqual((auto['draft']['slot'], auto['draft']['reactor_id'], auto['preview']['cost_minerals']),
                             (73, 2, 72) if scope == 1170 else (74, 3, 40))
            self.assertEqual({row['quantum_power_owned']['player:1'] for row in rows.values()}, {scope == 1180})
        older, newer = (out_recipes(self.outputs[scope], 'initial') for scope in (1170, 1180))
        self.assertEqual({k: v for k, v in older[72].items() if k != 'flags'},
                         {k: v for k, v in newer[72].items() if k != 'flags'})
        self.assertEqual((older[71]['obsolete'], newer[71]['obsolete']), (0, 2))
        self.assertNotIn(73, older)

    def test_actual_recon_selection_changes_only_observed_flags_and_survives_cancel(self):
        output = self.outputs[1180]
        baseline, final = (out_recipes(output, name) for name in ('initial', 'final'))
        self.assertEqual(baseline[73], {'slot': 73, 'name': 'Recon Hovertank', 'chassis': 2, 'weapon': 1,
                                       'armor': 0, 'reactor': 3, 'capacity': 0, 'cost': 5, 'abilities': 0,
                                       'obsolete': 0, 'flags': 197, 'prototyped': True})
        self.assertEqual(final, {**baseline, 73: {**baseline[73], 'flags': 69}})
        rows = self.rows[1180]
        self.assertEqual([r['recon_raw_flags'] for r in rows.values()], [197] * len(BASE) + [69] * (len(QUANTUM) + 1))
        self.assertEqual(len({r['native_world_sha256'] for r in rows.values()}), 2)
        self.assertEqual(rows['quantum-recon']['draft'], {'slot': 73, 'chassis_id': 2, 'weapon_id': 1, 'armor_id': 0,
                                                         'reactor_id': 3, 'ability_flags': 0, 'custom_name': ''})
        self.assertEqual(rows['quantum-recon']['preview'], {'name': 'RECON HOVERTANK', 'cost_minerals': 40,
                                                          'reactor': 'QUANTUM CHAMBER', 'power': 3,
                                                          'status': 'EXAMINING PREVIOUS DESIGN',
                                                          'prototype_text': 'PROTOTYPE COMPLETE'})
        picker = rows['quantum-picker']
        self.assertEqual([r['reactor_id'] for r in picker['reactor_options'] if r['highlighted'] or r['selected']], [3])
        self.assertEqual(rows['quantum-recon']['draft'], rows['quantum-picker-dismissed']['draft'])
        for scope in (1170, 1180):
            scoped = list(self.rows[scope].values())
            self.assertEqual(len({r['guarded_world_sha256'] for r in scoped}), 1)
            for row in scoped:
                self.assertEqual((row['faction_vehicle_counts'], row['all_faction_energy'], row['city_queues']),
                                 (scoped[0]['faction_vehicle_counts'], scoped[0]['all_faction_energy'], scoped[0]['city_queues']))
                self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
                self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        self.assertEqual(out_recipes(self.outputs[1170], 'initial'), out_recipes(self.outputs[1170], 'final'))

    def test_actor_and_control_locations_are_bound_to_actual_viewport(self):
        for scope, trance_click in ((1170, [350, 731]), (1180, [206, 731])):
            rows, out = self.rows[scope], self.outputs[scope]
            self.assertEqual(rows['workshop-default-draft']['input']['click_viewport_point'], trance_click)
            picker = elements(rows['fission-picker'])
            self.assertEqual(picker['picker-frame']['bounds'], [239, 168, 784, 546])
            self.assertEqual(picker['reactor-3']['bounds'], [459, 172, 564, 263])
            self.assertEqual(picker['reactor-4']['bounds'], [567, 172, 672, 263])
            self.assertEqual(elements(rows['fission-trance'])['reactor']['bounds'], [675, 172, 780, 263])
            self.assertEqual(rows['returned-map']['city_projection'], {
                'capital': {'tile_xy': [0, 38], 'tile_viewport_point': [528, 312]},
                'oak': {'tile_xy': [4, 38], 'tile_viewport_point': [720, 312]},
            })
            indexed = list(walk_geometry(out, ('point', 'rectangle')))
            self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == [4, 38]
                                for kind, _, _, _, space, value in indexed))
            for _, path, _, _, space, _ in [*trace_input_clicks(out), *indexed]:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(out, path, space)['viewport_size'], SIZE, path)
            for row in rows.values():
                inputs = row.get('input', {})
                if 'click_viewport_point' in inputs:
                    l, t, r, b = elements(row)[inputs['control']]['bounds']
                    x, y = inputs['click_viewport_point']
                    self.assertTrue(l <= x < r and t <= y < b)
                    self.assertEqual(inputs['messages'], [512, 513, 514])
        rows = self.rows[1180]
        self.assertEqual(rows['fission-picker-dismissed']['input']['click_viewport_point'], [278, 731])
        self.assertEqual(elements(rows['quantum-picker'])['reactor-3-power-value']['bounds'], [554, 250, 561, 259])
        self.assertEqual(rows['quantum-picker-dismissed']['input']['control'], 'cancel')


    def test_exact_published_original_viewport_links(self):
        expected = {
            1170: 'd1eadca08b3079f9098cd028e6646cb541b5a9fb03387242476f9a87251e393e',
            1180: '16589522ca1c186d3269ab0cbc56b95c2a7f7406695d67ac875095c91c5001b3',
        }
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            destination = directory / 'state_trace' / 'observations'
            destination.mkdir(parents=True)
            for scope, digest in expected.items():
                archive = ROOT / 'observations' / f'smacx-gog-2.0-{STEM}-{scope}.json'
                self.assertEqual(sha256(archive.read_bytes()).hexdigest(), digest)
                copyfile(archive, destination / archive.name)
            indexed = list(locations(directory, ('rectangle', 'point')))
        for scope, count in ((1170, 6), (1180, 8)):
            rows = {row['pointer']: row for row in indexed if row['case'] == f'{STEM}-{scope}'}
            clicks = [row for pointer, row in rows.items() if pointer.endswith('/click_viewport_point')]
            self.assertEqual(len(clicks), count)
            for click in clicks:
                control = rows[click['control_pointer']]
                self.assertEqual((click['space'], click['viewport_size'], click['checkpoint']),
                                 (VIEWPORT_SPACE, SIZE, control['checkpoint']))
                left, top, right, bottom = control['bounds']
                x, y = click['point']
                self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertFalse(any(row['checkpoint'] == 'loaded-map' for row in clicks))


if __name__ == '__main__':
    unittest.main()
