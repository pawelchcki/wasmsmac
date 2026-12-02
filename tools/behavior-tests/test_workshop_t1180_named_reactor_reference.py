"""Check original custom draft-name retention across a subsequent reactor choice."""

import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_draft_cancel_reference import ROOT, SIZE, SOURCE, bundle, elements


STEM = 'workshop-t1180-named-reactor'
BASE = 'workshop-t1180-quantum-draft-cancel'
PREFIX = ('loaded-map', 'workshop-default-draft', 'fission-trance', 'fission-picker', 'quantum-working-draft')
EDIT = ('reactor-name-edit-opened', 'reactor-name-typed', 'named-quantum-draft',
        'named-reactor-picker', 'fusion-after-named-quantum')
CANCEL = ('named-draft-cancelled', 'named-draft-workshop-reopened', 'named-draft-fission-reopened',
          'named-draft-final-map')
APPLY_CASE = f'{STEM}-apply-no'
APPLY = ('named-apply-offer', 'named-apply-no-focused', 'named-apply-no-confirmed',
         'named-apply-workshop-done', 'named-apply-workshop-reopened', 'named-apply-design-reopened')


class WorkshopT1180NamedReactorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.apply_case, = (case for case in suite['cases'] if case['id'] == APPLY_CASE)
        cls.applied = validate_observations(cls.archive, suite)[APPLY_CASE]
        cls.apply_rows = {row['id']: row for row in cls.applied['trace']}

    def test_exact_fresh_protected_source_and_original_opening(self):
        _, prior_archive, baseline, digest = bundle(BASE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], prior_archive['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['base_draft_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['ordinary_turn_advances'], spec['workshop_commits']), (0, 0))
        self.assertEqual(self.output['load'], baseline['load'])
        self.assertEqual(self.output['isolation'], baseline['isolation'])
        self.assertEqual(tuple(self.output['replayed_checkpoints']), PREFIX)
        self.assertEqual(tuple(self.rows), PREFIX + EDIT + CANCEL)
        for phase, observed in zip(PREFIX, baseline['trace'][:5], strict=True):
            here = self.rows[phase]
            self.assertEqual({key: here[key] for key in observed if key != 'input'},
                             {key: value for key, value in observed.items() if key != 'input'})

    def test_original_name_takes_effect_only_after_dialog_ok(self):
        editor, typed, quantum = (self.rows[name] for name in EDIT[:3])
        self.assertTrue(editor['name_editor']['selected_default'])
        self.assertEqual(typed['name_editor'], {'value': 'ASTER SCOUT', 'selected_default': False})
        self.assertEqual(typed['draft'], editor['draft'])
        self.assertEqual(typed['draft']['custom_name'], '')
        self.assertEqual(quantum['draft'], {**typed['draft'], 'custom_name': 'Aster Scout'})
        self.assertEqual(elements(editor)['name-field']['bounds'], [178, 366, 844, 398])
        self.assertEqual(elements(editor)['name-dialog']['bounds'], [169, 329, 855, 440])
        self.assertEqual(elements(editor)['name-selection']['bounds'], [233, 370, 370, 390])
        self.assertEqual(elements(editor)['default-name']['label'], 'TRANCE SCOUT SQUAD')
        self.assertEqual(elements(typed)['name-text']['bounds'], [233, 374, 313, 386])
        self.assertEqual(elements(typed)['name-caret']['bounds'], [313, 370, 314, 390])

    def test_subsequent_fusion_selection_keeps_the_native_name_and_other_components(self):
        quantum, picker, fusion = (self.rows[name] for name in EDIT[2:])
        self.assertEqual(picker['draft'], quantum['draft'])
        self.assertEqual(fusion['draft'], {**quantum['draft'], 'reactor_id': 2})
        self.assertEqual((fusion['draft']['slot'], fusion['draft']['ability_flags']), (74, 262144))
        choice = elements(picker)['reactor-2']
        self.assertEqual((choice['label'], choice['bounds']), ('FUSION REACTOR', [351, 172, 456, 263]))
        self.assertTrue(choice['enabled'])
        self.assertFalse(choice['selected'])
        self.assertTrue(elements(picker)['reactor-3']['selected'])
        for row, name, power, price, status in (
                (quantum, 'QUANTUM CHAMBER', 3, 48, 'NEW DESIGN BASED ON OLD'),
                (fusion, 'FUSION REACTOR', 2, 32, 'DESIGNING NEW UNIT (SLOT #11)')):
            self.assertEqual(row['preview'], {'name': 'ASTER SCOUT', 'reactor': name, 'power': power,
                                              'cost_minerals': price, 'status': status,
                                              'prototype_text': 'PROTOTYPE COMPLETE'})
            self.assertEqual(elements(row)['preview-name']['bounds'], [454, 209, 569, 221])
            readouts = row['preview_readouts']
            self.assertEqual((readouts['land_movement'], readouts['data_reactor'], readouts['stats_summary']),
                             (1, f'R:{power}', f'1-1T-1*{power} TRANCE'))
        self.assertEqual(elements(fusion['preview_readouts'])['stats-summary']['bounds'], [455, 426, 567, 438])

    def test_cancel_reopens_the_original_design_with_full_world_unchanged(self):
        original, restored = (self.rows[name] for name in ('fission-trance', 'named-draft-fission-reopened'))
        self.assertEqual((restored['draft'], restored['preview']), (original['draft'], original['preview']))
        self.assertEqual((restored['draft']['reactor_id'], restored['preview']['cost_minerals']), (1, 8))
        self.assertEqual(self.output['working_draft_slot_remained_unregistered'], 74)
        self.assertEqual([row['slot'] for row in self.output['registered_recipes']], [71, 72, 73])
        self.assertEqual(len({row['native_world_sha256'] for row in self.rows.values()}), 1)
        first = self.rows['loaded-map']
        for row in self.rows.values():
            self.assertEqual((row['native_turn'], row['recon_raw_flags']), (1181, 197))
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual((row['city_queues'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (first['city_queues'], first['all_faction_energy'], first['faction_vehicle_counts']))

    def test_measured_mouse_input_name_field_and_location_index(self):
        actions = [(label, point) for _, _, label, _, _, point in trace_input_clicks(self.output)]
        self.assertEqual(actions, [('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]),
                                   ('rename', [403, 525]), ('name-ok', [344, 420]), ('reactor', [727, 217]),
                                   ('reactor-2', [403, 217]), ('cancel', [727, 525]), ('roster-2', [206, 731]),
                                   ('cancel', [727, 525])])
        for output in (self.output, self.applied):
            indexed = list(walk_geometry(output, ('rectangle', 'point')))
            for _, path, _, _, space, _ in [*trace_input_clicks(output), *indexed]:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], SIZE, path)

    def test_apply_registers_before_the_original_production_choice(self):
        self.assertEqual(tuple(self.apply_rows), PREFIX + EDIT + APPLY)
        self.assertEqual(self.apply_case['input']['workshop_commits'], 1)
        self.assertEqual(self.applied['load'], self.output['load'])
        self.assertEqual(self.applied['isolation'], self.output['isolation'])
        for phase in PREFIX + EDIT:
            self.assertEqual({key: value for key, value in self.apply_rows[phase].items() if key != 'input'},
                             {key: value for key, value in self.rows[phase].items() if key != 'input'})
        default, focused = (self.apply_rows[name] for name in APPLY[:2])
        self.assertEqual(default['production_offer'], {'old_design': 72, 'target_design': 74, 'energy_quote': 0, 'focus': 'yes'})
        self.assertEqual(focused['production_offer'], {**default['production_offer'], 'focus': 'no'})
        self.assertEqual(default['trance_recipes'], focused['trance_recipes'])
        old, new = default['trance_recipes']
        self.assertEqual((old['slot'], old['obsolete'], old['flags']), (72, 2, 5))
        self.assertEqual(new, {'slot': 74, 'name': 'Aster Scout', 'chassis': 0, 'weapon': 0, 'armor': 0,
                               'reactor': 2, 'capacity': 0, 'cost': 4, 'abilities': 262144, 'obsolete': 0,
                               'flags': 263, 'prototyped': True})
        for choice, bounds in (('yes', [182, 376, 839, 396]), ('no', [182, 398, 839, 418]),
                               ('yes-all', [182, 420, 839, 440]), ('ok', [182, 450, 839, 470])):
            self.assertEqual(elements(default)[choice]['bounds'], bounds)
            self.assertEqual(elements(focused)[choice]['bounds'], bounds)
        self.assertTrue(elements(default)['yes']['selected'])
        self.assertTrue(elements(focused)['no']['selected'])
        self.assertEqual(focused['input']['click_viewport_point'], [511, 460])

    def test_no_preserves_the_queue_and_done_reopens_the_named_recipe(self):
        default, _, confirmed, closed, reopened, design = (self.apply_rows[name] for name in APPLY)
        old, new = default['trance_recipes']
        self.assertEqual(confirmed['trance_recipes'], [{**old, 'obsolete': 0, 'flags': 13}, new])
        self.assertEqual(self.applied['registered_named_recipe'], new)
        self.assertEqual((closed['modal'], closed['draft']), (0, None))
        self.assertEqual(reopened['draft']['slot'], 75)
        self.assertEqual(elements(reopened)['roster-3']['label'], '11. ASTER')
        self.assertTrue(elements(design)['roster-3']['selected'])
        self.assertEqual(elements(design)['roster-3']['bounds'], [243, 706, 313, 756])
        self.assertEqual(elements(design)['roster-3-label']['bounds'], [249, 710, 289, 717])
        self.assertEqual(design['draft'], confirmed['draft'])
        self.assertEqual(design['preview'], confirmed['preview'])
        self.assertEqual((design['draft']['custom_name'], design['preview']['cost_minerals']), ('Aster Scout', 32))
        first = self.apply_rows['loaded-map']
        self.assertEqual(first['city_queues'][1]['project'], 72)
        for row in self.apply_rows.values():
            self.assertEqual((row['city_queues'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (first['city_queues'], first['all_faction_energy'], first['faction_vehicle_counts']))
        self.assertEqual(len({row['native_world_sha256'] for row in self.apply_rows.values()}), 3)


    def test_public_locations_link_all_original_naming_and_reactor_inputs(self):
        rows = [r for r in locations(ROOT.parent, ('point', 'rectangle')) if r['case'] in (STEM, APPLY_CASE)]
        for case, route_clicks in ((STEM, 10), (APPLY_CASE, 12)):
            index = {r['pointer']: r for r in rows if r['case'] == case and r['kind'] == 'rectangle'}
            clicks = [r for r in rows if r['case'] == case and r['kind'] == 'point' and 'control_id' in r]
            self.assertEqual(len(clicks), len({r['pointer'] for r in clicks}))
            self.assertEqual(len(clicks), route_clicks + 3)
            self.assertEqual([r['point'] for r in clicks if '/load/' in r['pointer']],
                             [[425,216],[438,512],[357,469]])
            for click in clicks:
                self.assertEqual((click['space'], click['viewport_size'], click['repeat']), (VIEWPORT_SPACE, SIZE, 2))
                control = index[click['control_pointer']]
                self.assertEqual(click['checkpoint'], control['checkpoint'])
                x, y = click['point']
                left, top, right, bottom = control['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertTrue(any(r['control_id'] == 'name-ok' and r['point'] == [344,420] for r in clicks))
            self.assertTrue(any(r['control_id'] == 'reactor-2' and r['point'] == [403,217] for r in clicks))
