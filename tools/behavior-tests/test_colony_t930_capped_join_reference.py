"""Check the original Colony Pod join at a natural population-seven boundary."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

ROOT = Path(__file__).with_name('state_trace')
CASE = ROOT / 'cases/colony-t930-capped-join.json'
OBSERVATION = ROOT / 'observations/smacx-gog-2.0-colony-t930-capped-join.json'
ORIGINAL = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
SAVE = '78ecbdd985edcf58148820771f52ddc4490fa3d1848d2e01f3711b1979bc6045'
POPULATION_MASKS = ('81034d5f8f149ca62be2f879fccd571050a17b79da475233ea993017d8e558a6',
                    'c581ff01fe5ab78596c450db78fb67ab57fa6fb707032705190c889479c893a2')


class CappedColonyJoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.doc = read_json(CASE), read_json(OBSERVATION)
        output, = validate_observations(cls.doc, suite).values()
        cls.output = output
        cls.stages = {p['id']: p for p in output['trace']}

    def elements(self, stage):
        return {r['id']: r for r in self.stages[stage]['locations']['elements']}

    def test_pinned_load_and_actual_selected_stock_pod(self):
        ref = self.doc['reference']
        self.assertEqual(self.doc['repeat'], 2)
        self.assertEqual((ref['contract'], ref['executable_sha256']), ('state_trace.colony_t930_capped_join.v1', ORIGINAL))
        self.assertEqual((ref['replay_source']['name'], ref['replay_source']['sha256'], ref['replay_source']['native_turn']),
                         ('TRACE930.SAV', SAVE, 931))
        self.assertEqual(self.output['load']['requested_year'], 3031)
        unit = self.output['ready_native_actor']
        self.assertEqual((unit['runtime_id'], unit['owner'], unit['prototype_id'], unit['x'], unit['y'],
                          unit['home_base_id'], unit['damage'], unit['order_code'], unit['movement_spent']),
                         (12, 1, 0, 0, 38, -1, 0, 0, 0))
        self.assertEqual(self.stages['stock-pod-selected']['key_input'], {'key': 'b'})

    def test_native_population_exceeds_seven_and_no_hab_complex_appears(self):
        before, after = (self.output[k] for k in ('native_selected_before', 'native_joined_after'))
        self.assertEqual((before['native']['turn'], after['native']['turn']), (931, 931))
        self.assertEqual([p['id'] for p in before['native']['players']], list(range(1, 8)))
        self.assertEqual(after['active_selection'], {'mode': 0, 'selected_native_slot': -1})
        expected = deepcopy(before['native'])
        city = expected['bases'][39]
        self.assertEqual([city[k] for k in ('owner', 'x', 'y', 'population', 'workers', 'specialists', 'worked_mask',
                                           'raw_nutrients', 'raw_minerals', 'project_id', 'doctor_codes')],
                         [1, 0, 38, 7, 5, 2, 63, 35, 1, 71, [1, 1]])
        city.update(population=8, workers=6)
        expected['units'].pop(12)
        for i, unit in enumerate(expected['units']):
            unit['runtime_id'] = i
        self.assertEqual(after['native'], expected)
        self.assertEqual((len(expected['bases']), len(before['native']['units']), len(expected['units'])), (41, 313, 312))
        for key in ('queues', 'prototype_registry', 'all_faction_diplomacy', 'world_tiles'):
            self.assertEqual(before[key], after[key])
        self.assertEqual(len(after['world_tiles']['tiles']), 1600)
        for key, population in (('capital-located', 7), ('stock-pod-selected', 7), ('joined-tip', 8), ('joined-tip-closed', 8)):
            city = self.stages[key]['city']
            self.assertEqual(city['population'], population)
            self.assertEqual(city['facilities'], [1, 3, 4, 6, 7, 29])

    def test_actual_activation_tutorial_exit_and_population_locations(self):
        centered = self.stages['capital-located']
        self.assertEqual(centered['secondary_mouse'], {'viewport_point': [384, 288], 'native_tile': [0, 38], 'button': 3})
        self.assertEqual(self.elements('capital-located')['city-map-label']['bounds'], [339, 307, 429, 316])
        self.assertEqual(self.elements('capital-context')['activate-units-here']['bounds'], [385, 309, 638, 329])
        picker = [r for r in self.elements('activate-picker').values() if r['role'] == 'option']
        self.assertEqual(len(picker), 8)
        focus, = [r for r in picker if r['selected']]
        self.assertEqual((focus['label'], focus['bounds']), ('VERY GREEN COLONY POD', [265, 236, 429, 251]))
        self.assertEqual(self.elements('activate-picker')['ok']['bounds'], [211, 559, 508, 579])
        before, after = (self.elements(key)['population-digit'] for key in ('stock-pod-selected', 'joined-tip'))
        self.assertEqual((before['label'], after['label']), ('7', '8'))
        self.assertEqual((before['glyph_sha256'], after['glyph_sha256']), POPULATION_MASKS)
        self.assertEqual(self.elements('joined-tip')['close-tip']['bounds'], [24, 725, 474, 745])
        self.assertNotIn('colony-tip', self.elements('joined-tip-closed'))
        self.assertEqual(self.stages['joined-tip']['city'], self.stages['joined-tip-closed']['city'])
        index = list(walk_geometry(self.output, ('point', 'rectangle')))
        self.assertTrue(any(row[4] == MAP_TILE and row[5] == [0, 38] for row in index))
        self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == [384, 288] for row in index))
        self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == [24, 725, 474, 745] for row in index))
