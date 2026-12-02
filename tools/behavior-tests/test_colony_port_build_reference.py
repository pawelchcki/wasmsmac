"""Validate the two repeat-verified original Colony Pod actions at one coastal land base."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

ROOT = Path(__file__).with_name('ui')
CASES = ROOT / 'cases/colony-port-build.json'
OBSERVATIONS = ROOT / 'observations/smacx-gog-2.0-colony-port-build.json'
EXECUTABLE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
PORT = [19, 67]
REFUSAL = 'LAND UNITS MAY NOT PERFORM THIS FUNCTION IN SEA SQUARES, AND VICE VERSA.'
SEA = 'colony-port-build-sea-domain-refusal'
LAND = 'colony-port-build-stock-land-join'


class ColonyPortBuildReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = read_json(OBSERVATIONS)
        cls.results = validate_observations(cls.document, read_json(CASES))

    def test_pinned_original_pair_and_identical_fixture_at_the_decision(self):
        ref = self.document['reference']
        self.assertEqual(self.document['repeat'], 2)
        self.assertEqual((ref['contract'], ref['executable_sha256']), ('ui.colony_port_build.v1', EXECUTABLE))
        self.assertEqual(ref['map_sha256'], '5d65f2340473c37369dcb9dbaad7c6ffe51fe8e48b450f594a7dd6c7fd61341c')
        self.assertEqual(ref['gaian_source']['overridden_sha256'],
                         'c8e380ce58e9fe353100e2ccf475137f9fc60ac62a54336872b07ef58c669f49')
        marine, land = (self.results[key]['trace'][2] for key in (SEA, LAND))
        self.assertEqual(marine['terrain'], land['terrain'])
        projected = deepcopy(marine['state'])
        actor = projected['world']['units'][-1]
        self.assertEqual((actor['runtime_id'], actor['owner'], actor['home_base_id'], actor['prototype_id']), (7, 1, 0, 68))
        actor.update(prototype_id=0, prototype_name='Colony Pod')
        self.assertEqual(projected, land['state'])
        for start in (marine, land):
            self.assertEqual(start['state']['map_selection'], {'mode': 1, 'unit_runtime_id': 7})
            self.assertEqual(start['state']['editor'], {'active': False, 'used': True})
            self.assertEqual(start['state']['route_tiles'][0]['contour'], 64)
            self.assertEqual(start['state']['capital_viewport_point'], [528, 312])
            self.assertEqual([p['id'] for p in start['state']['world']['players']], list(range(1, 8)))
        designs = {row['slot']: row for row in land['state']['prototypes']}
        self.assertEqual([(designs[i]['chassis_id'], designs[i]['weapon_id'], designs[i]['armor_id']) for i in (0, 68)],
                         [(0, 17, 0), (3, 17, 1)])

    def test_ordinary_b_refuses_sea_pod_without_changing_original_state(self):
        _, _, before, after = self.results[SEA]['trace']
        self.assertEqual(after['input'], {'key': 'b'})
        self.assertEqual(after['id'], 'build-refused')
        self.assertEqual((after['state'], after['terrain']), (before['state'], before['terrain']))
        notice, = [e for e in after['locations']['elements'] if e['id'] == 'domain-refusal']
        self.assertEqual((notice['label'], notice['bounds']), (REFUSAL, [308, 528, 713, 539]))
        self.assertEqual(len(after['state']['world']['units']), 8)
        self.assertEqual(after['state']['world']['bases'][0]['population'], 1)

    def test_ordinary_b_consumes_stock_pod_and_joins_existing_city(self):
        _, _, before, after = self.results[LAND]['trace']
        self.assertEqual((after['id'], after['input']), ('joined', {'key': 'b'}))
        expected = deepcopy(before['state'])
        expected['world']['units'].pop()
        base = expected['world']['bases'][0]
        self.assertEqual((base['runtime_id'], base['owner'], [base['x'], base['y']]), (0, 1, PORT))
        base.update(population=2, workers=2)
        expected['map_selection'] = {'mode': 1, 'unit_runtime_id': 0}
        self.assertEqual(after['state'], expected)
        self.assertEqual(after['terrain'], before['terrain'])
        self.assertEqual((base['raw_nutrients'], base['raw_minerals'], base['project_id']), (1, 9, 1))
        digit, = [e for e in after['locations']['elements'] if e['id'] == 'population-digit']
        self.assertEqual((digit['label'], digit['bounds']), ('2', [484, 266, 491, 278]))
        self.assertFalse(any(e['id'] == 'domain-refusal' for e in after['locations']['elements']))

    def test_native_tiles_and_selected_chooser_controls_are_locatable(self):
        for key, focus_id, radius in ((SEA, 'create-option-5', [171, 365, 831, 381]),
                                      (LAND, 'create-option-0', [171, 270, 831, 286])):
            with self.subTest(case=key):
                output = self.results[key]
                self.assertEqual(output['viewport_size'], [1024, 768])
                self.assertEqual(output['coast']['shallow_tile_count'], 31)
                self.assertEqual(output['coast']['land_tile']['xy'], PORT)
                selected, = [e for e in output['chooser']['elements'] if e['role'] == 'option' and e.get('selected')]
                self.assertEqual((selected['id'], selected['bounds']), (focus_id, radius))
                place = output['trace'][0]['input']
                target, = [e for e in output['chooser']['elements'] if e['id'] == place['source_element']]
                x, y = place['click_viewport_point']
                left, top, right, bottom = target['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom)
                for stage in output['trace']:
                    tiles = stage['terrain']['tiles']
                    self.assertEqual(len({tuple(row[1:3]) for row in tiles}), 1600)
                    self.assertTrue(all(0 <= row[1] < 40 and 0 <= row[2] < 80 and (row[1]+row[2]) % 2 == 0
                                        for row in tiles))
                index = list(walk_geometry(output, ('point', 'rectangle')))
                self.assertTrue(any(row[4] == MAP_TILE and row[5] == PORT for row in index))
                self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == radius for row in index))
                self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == [528, 312] for row in index))
