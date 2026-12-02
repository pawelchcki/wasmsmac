"""Check the original Quantum Trance working draft, measured Cancel, and reopen."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import (QUANTUM_DRAFT_TITLE_GEOMETRY, VIEWPORT_SPACE, element_metadata, locations,
                                trace_input_clicks, walk_geometry)

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-quantum-draft-cancel'
BASE = 'workshop-quantum-reactor-1180'
SOURCE = '0b10e6e6329de0dab136580a5ea996ef73bf72976d4fcd4241665b1020eb8989'
SIZE = [1024, 768]
PREFIX = ('loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker')
PHASES = PREFIX + ('quantum-working-draft', 'quantum-picker-refocused', 'quantum-picker-dismissed',
                   'cancelled-map', 'workshop-reopened', 'fission-trance-reopened', 'returned-map')


def bundle(slug):
    suite = read_json(ROOT / 'cases' / f'{slug}.json')
    path = ROOT / 'observations' / f'smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(row):
    return {element['id']: element for element in row['locations']['elements']}


class WorkshopT1180QuantumDraftCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_source_and_repeated_opening(self):
        _, prior_archive, baseline, digest = bundle(BASE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], prior_archive['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['replayed_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['ordinary_turn_advances'], spec['workshop_commits']), (0, 0))
        self.assertEqual(self.output['load'], baseline['load'])
        self.assertEqual(self.output['isolation'], baseline['isolation'])
        self.assertEqual(tuple(self.output['replayed_checkpoints']), PREFIX)
        self.assertEqual(tuple(self.rows), PHASES)
        for phase, observed in zip(PREFIX, baseline['trace'][:4], strict=True):
            here = self.rows[phase]
            self.assertEqual({key: here[key] for key in observed if key != 'input'},
                             {key: value for key, value in observed.items() if key != 'input'})

    def test_quantum_choice_makes_an_unregistered_working_draft_with_measured_readouts(self):
        before, chosen = (self.rows[name] for name in ('fission-trance', 'quantum-working-draft'))
        self.assertEqual(before['draft'], {'slot': 72, 'chassis_id': 0, 'weapon_id': 0, 'armor_id': 0,
                                          'reactor_id': 1, 'ability_flags': 262144, 'custom_name': ''})
        self.assertEqual(chosen['draft'], {**before['draft'], 'slot': 74, 'reactor_id': 3})
        self.assertEqual(chosen['preview'], {'cost_minerals': 48, 'reactor': 'QUANTUM CHAMBER', 'power': 3,
                                           'status': 'NEW DESIGN BASED ON OLD', 'prototype_text': 'PROTOTYPE COMPLETE',
                                           'title_varies_between_captures': True})
        self.assertEqual(self.case['input']['working_preview_titles'], ['TRANCE SCOUT INFANTRY', 'TRANCE SCOUT SQUAD'])
        self.assertNotIn('preview-name', elements(chosen))
        self.assertEqual(before['preview']['cost_minerals'], 8)
        for row, reactor, summary in ((before, 1, '1-1T-1 TRANCE'), (chosen, 3, '1-1T-1*3 TRANCE')):
            readouts = row['preview_readouts']
            self.assertEqual((readouts['land_movement'], readouts['data_chassis'], readouts['data_reactor'],
                              readouts['stats_summary'], readouts['capacity_text_in_data']), (1, 'C:1', f'R:{reactor}', summary, False))
        picker = self.rows['fission-picker']
        self.assertEqual(picker['input']['control'], 'reactor-3')
        self.assertEqual(elements(picker)['reactor-3']['bounds'], [459, 172, 564, 263])
        self.assertTrue(elements(picker)['reactor-3']['enabled'])
        self.assertFalse(elements(picker)['reactor-3']['selected'])
        refocused = self.rows['quantum-picker-refocused']
        self.assertEqual(refocused['draft'], chosen['draft'])
        self.assertTrue(elements(refocused)['reactor-3']['selected'])
        self.assertTrue(elements(refocused)['reactor-3']['highlighted'])

    def test_picker_dismissal_moves_roster_focus_and_cancel_restores_the_original_recipe(self):
        changed, dismissed, away, reopened, existing = (self.rows[name] for name in (
            'quantum-working-draft', 'quantum-picker-dismissed', 'cancelled-map', 'workshop-reopened', 'fission-trance-reopened'))
        self.assertEqual(dismissed['draft'], changed['draft'])
        self.assertEqual(dismissed['preview'], {**changed['preview'], 'status': 'DESIGNING NEW UNIT (SLOT #11)'})
        self.assertEqual([[r['column'] for r in row['roster'] if r['selected']] for row in (changed, dismissed)], [[2], [5]])
        self.assertEqual((away['modal'], away['draft']), (0, None))
        self.assertEqual(reopened['draft'], self.rows['workshop-default-draft']['draft'])
        self.assertEqual((existing['draft'], existing['preview']),
                         (self.rows['fission-trance']['draft'], self.rows['fission-trance']['preview']))
        self.assertEqual(self.output['working_draft_slot_remained_unregistered'], 74)
        recipes = {recipe['slot']: recipe for recipe in self.output['registered_recipes']}
        self.assertEqual(set(recipes), {71, 72, 73})
        self.assertEqual((recipes[72]['reactor'], recipes[72]['capacity'], recipes[72]['abilities'], recipes[72]['flags']),
                         (1, 0, 262144, 5))
        self.assertEqual(recipes[73]['flags'], 197)
        self.assertEqual(len({row['native_world_sha256'] for row in self.rows.values()}), 1)
        first = self.rows['loaded-map']
        for row in self.rows.values():
            self.assertEqual((row['native_turn'], row['recon_raw_flags']), (1181, 197))
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual((row['city_queues'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (first['city_queues'], first['all_faction_energy'], first['faction_vehicle_counts']))

    def test_original_inputs_and_new_stat_locations_have_physical_viewport_dimensions(self):
        actions = [(label, point) for _, _, label, _, _, point in trace_input_clicks(self.output)]
        self.assertEqual(actions, [('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]),
                                   ('reactor', [727, 217]), ('cancel', [727, 525]), ('roster-2', [206, 731]),
                                   ('cancel', [727, 525])])
        for name in ('quantum-working-draft', 'fission-trance-reopened'):
            readouts = elements(self.rows[name]['preview_readouts'])
            self.assertEqual(readouts['land-movement']['bounds'], [280, 251, 311, 258])
            self.assertEqual(readouts['data-chassis']['bounds'], [376, 318, 398, 327])
            self.assertEqual(readouts['data-reactor']['bounds'],
                             [377, 333, 399, 342] if name == 'quantum-working-draft' else [377, 333, 398, 342])
        indexed = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in [*trace_input_clicks(self.output), *indexed]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


    def test_original_title_variants_and_all_containing_controls_are_indexed(self):
        sidecar = ROOT.parent / QUANTUM_DRAFT_TITLE_GEOMETRY
        archive = ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json'
        self.assertEqual(sha256(sidecar.read_bytes()).hexdigest(),
                         '955c517642041053b9535ecccc88cd74b7b5730077b20683f98b81e8025d4cb0')
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            for source, relative in ((sidecar, QUANTUM_DRAFT_TITLE_GEOMETRY),
                                     (archive, Path('state_trace/observations') / archive.name)):
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                copyfile(source, destination)
            found = list(locations(root, ('rectangle', 'point')))
        glyphs = [row for row in found if row['source'] == QUANTUM_DRAFT_TITLE_GEOMETRY.as_posix()]
        self.assertEqual(len(glyphs), 7)
        self.assertEqual([row['label'] for row in glyphs if row['original_capture'] == 'alternate-completion'],
                         ['TRANCE SCOUT INFANTRY', 'TRANCE SCOUT SQUAD'])
        self.assertEqual({row['repeat'] for row in glyphs}, {1})
        self.assertEqual({tuple(row['bounds']) for row in glyphs}, {(403, 209, 617, 221), (415, 209, 605, 224)})
        rects = {row['pointer']: row['bounds'] for row in found if row['kind'] == 'rectangle' and
                 row['source'] != QUANTUM_DRAFT_TITLE_GEOMETRY.as_posix()}
        pointer_inputs = [row for row in found if row['kind'] == 'point' and
                          row['pointer'].endswith('/click_viewport_point') and row['space'] == VIEWPORT_SPACE]
        self.assertEqual(len(pointer_inputs), 10)
        for original in pointer_inputs:
            x, y = original['point']
            x0, y0, x1, y1 = rects[original['control_pointer']]
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1, original)


if __name__ == '__main__':
    unittest.main()
