"""Validate the independently repeated original deep-ocean Colony Pod decision."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/colony-deep-ocean-found.json'
OBSERVATIONS = UI / 'observations/smacx-gog-2.0-colony-deep-ocean-found.json'
CASE = 'colony-deep-ocean-found'
SITE = [23, 67]


class ColonyDeepOceanFoundReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(OBSERVATIONS)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.stages = {stage['id']: stage for stage in cls.output['trace']}

    def test_pinned_input_and_all_native_factions_and_tiles(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(ref['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(ref['contract'], 'ui.colony_deep_ocean_found.v1')
        self.assertEqual(ref['baseline_map_sha256'], '5d65f2340473c37369dcb9dbaad7c6ffe51fe8e48b450f594a7dd6c7fd61341c')
        self.assertEqual(ref['map_sha256'], '768aafbb4e9247ae752238d2b847458e11539fb6aeaefc4a78466e75330e1b7a')
        self.assertEqual(self.cases['cases'][0]['input'],
                         {'fixture': 'design-workshop-sea-colony', 'tile': SITE, 'baseline_contour': 50, 'declared_contour': 36})
        self.assertEqual(len(self.stages), 13)
        self.assertEqual(self.output['viewport_size'], [1024, 768])
        for stage in self.stages.values():
            self.assertEqual([row['id'] for row in stage['world']['players']], list(range(1, 8)))
            self.assertEqual(stage['route_tiles'][2]['contour'], 36)
            if 'terrain' in stage:
                tiles = stage['terrain']['tiles']
                self.assertEqual(len({tuple(row[1:3]) for row in tiles}), 1600)
                tile, = [row for row in tiles if row[1:3] == SITE]
                self.assertEqual(tile[4], 36)
                places = {tuple(row[1:3]) for row in tiles}
                for kind in ('bases', 'units'):
                    self.assertTrue(all((actor['x'], actor['y']) in places for actor in stage['world'][kind]))

    def test_movement_naming_and_cancel_keep_the_same_actor_and_city_census(self):
        near = self.stages['attempt-adjacent-base']
        launch = self.stages['launch-offshore']
        self.assertEqual((near['input'], launch['input']), ('b', 'KP_Right'))
        near_actor = near['world']['units'][-1]
        actor = launch['world']['units'][-1]
        self.assertEqual((actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['home_base_id']), (7, 1, 68, 0))
        self.assertEqual(([near_actor['x'], near_actor['y'], near_actor['movement_spent']],
                          [actor['x'], actor['y'], actor['movement_spent']]), ([21, 67, 3], [23, 67, 6]))
        self.assertEqual(launch['editor'], {'active': False, 'used': True})
        self.assertEqual(launch['map_selection'], {'mode': 1, 'unit_runtime_id': 7})
        for name, modal in (('open-found-name', 1), ('cancel-found-name', 0), ('reopen-found-name', 1)):
            stage = self.stages[name]
            self.assertEqual(stage['world'], launch['world'])
            self.assertEqual(stage['modal_state'], modal)
            self.assertEqual(stage['route_tiles'], launch['route_tiles'])
        self.assertEqual(self.stages['cancel-found-name']['input'], [629, 345])
        self.assertEqual(self.stages['open-found-name']['locations'], self.stages['reopen-found-name']['locations'])

    def test_original_ok_consumes_pod_and_installs_pressure_dome_at_depth(self):
        before = self.stages['reopen-found-name']
        confirm = self.stages['confirm-sea-base']
        final = self.stages['close-founded-city']
        self.assertEqual(confirm['input'], [385, 345])
        expected = deepcopy(before['world'])
        expected['units'].pop()
        expected['bases'].append({'runtime_id': 7, 'owner': 1, 'x': 23, 'y': 67, 'population': 1, 'workers': 1,
                                  'specialists': 0, 'worked_mask': 3, 'raw_nutrients': 0, 'raw_minerals': 10,
                                  'project_id': 64, 'doctor_codes': []})
        self.assertEqual(confirm['world'], expected)
        self.assertEqual(final['world'], expected)
        self.assertEqual(confirm['cities'][-1], {'id': 7, 'name': 'Garden of the Deep', 'owner': 1, 'current': 64, 'waiting': []})
        self.assertEqual(confirm['production'][:-1], before['production'])
        self.assertEqual(confirm['production'][-1], {'id': 7, 'owner': 1, 'state_flags': 32768, 'minerals': 10,
                                                      'mineral_mirror': 10, 'facility_ids': [26]})
        self.assertEqual(confirm['route_tiles'][2], {'xy': SITE, 'contour': 36, 'region': 65, 'occupant_slot': 1,
                                                    'base_present': True, 'vehicle_present': False})
        self.assertEqual(final['map_selection'], {'mode': 1, 'unit_runtime_id': 0})

    def test_foundation_changes_native_territory_and_preserves_depth(self):
        launch = self.stages['launch-offshore']['terrain']
        confirm = self.stages['confirm-sea-base']['terrain']
        self.assertEqual(confirm, self.stages['close-founded-city']['terrain'])
        changed = [(before, after) for before, after in zip(launch['tiles'], confirm['tiles'], strict=True)
                   if before != after]
        self.assertEqual(len(changed), 28)
        self.assertTrue(all((before[7], after[7]) == (-1, 1) for before, after in changed))
        self.assertTrue(all(before[:7] == after[:7] and before[8] == after[8] and before[10] == after[10]
                            for before, after in changed))
        tile_before, tile_after = next((before, after) for before, after in changed if before[1:3] == SITE)
        self.assertEqual((tile_before[9], tile_after[9]), (1048578, 1052673))

    def test_depth_dialog_facility_and_map_name_use_measured_viewport_geometry(self):
        for stage, identity, label, rectangle in (
            ('launch-offshore', 'ocean', 'OCEAN', [147, 625, 181, 634]),
            ('launch-offshore', 'depth', 'DEPTH: 1162M', [147, 639, 223, 650]),
            ('reopen-found-name', 'ok', 'OK', [271, 334, 508, 354]),
            ('open-found-name', 'cancel', 'CANCEL', [514, 334, 751, 354]),
            ('acknowledge-founding', 'pressure-dome', 'PRESSURE DOME', [720, 126, 806, 135]),
            ('close-founded-city', 'offshore-city-label', 'GARDEN OF THE DEEP', [668, 331, 773, 342]),
        ):
            with self.subTest(stage=stage, element=identity):
                locations = self.stages[stage]['locations']
                self.assertEqual(locations['space'], VIEWPORT_SPACE)
                element, = [e for e in locations['elements'] if e['id'] == identity]
                self.assertEqual((element['label'], element['bounds']), (label, rectangle))
        indexed = list(walk_geometry(self.output, ('point', 'rectangle')))
        self.assertTrue(any(row[4] == MAP_TILE and row[5] == SITE for row in indexed))
        self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == [147, 639, 223, 650] for row in indexed))
