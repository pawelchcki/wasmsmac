"""Check the exact original Sea Former fungus cycle without original assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from protocol import fingerprint
from test_workshop_sea_former import DESIGN, EXE, HOME, RECORD as SEA_FORMER_RECORD, SHELF


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/design-workshop-sea-fungus.json'
RECORD = UI / 'observations/smacx-gog-2.0-design-workshop-sea-fungus.json'
CLEAN, FUNGUS = 0x101002, 0x20


class WorkshopSeaFungusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite, cls.record = read_json(CASES), read_json(RECORD)
        cls.observed, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {phase['id']: phase for phase in cls.observed['trace']}

    def elements(self, phase):
        return {row['id']: row for row in self.trace[phase]['locations']['elements']}

    def test_exact_original_and_declared_extra_technology(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((metadata['executable_sha256'], metadata['contract']), (EXE, 'ui.workshop_sea_fungus.v1'))
        base = read_json(SEA_FORMER_RECORD)
        base_source = base['reference']
        self.assertEqual(metadata['inherited_source_sha256'], sha256(SEA_FORMER_RECORD.read_bytes()).hexdigest())
        self.assertEqual(metadata['map_sha256'], base_source['map_sha256'])
        self.assertEqual(metadata['gaian_source']['pre_extra_tech_sha256'], base_source['gaian_source']['overridden_sha256'])
        self.assertNotEqual(metadata['gaian_source']['overridden_sha256'], metadata['gaian_source']['pre_extra_tech_sha256'])
        initial = deepcopy(base['observations'][0]['output']['trace'][:19])
        for stage in initial:
            stage['world']['players'][0]['owned_tech_ids'].append(60)
        self.assertEqual(self.observed['prepared_native_tech_ids'], [1, 6, 36, 60])
        self.assertEqual(self.observed['verified_prefix'], [stage['id'] for stage in initial])
        self.assertEqual(self.observed['verified_prefix_sha256'], fingerprint(initial))
        self.assertEqual(initial[-1]['world']['units'], self.trace['clean-shelf-before-planting']['world']['units'])

    def test_plant_and_remove_rows_use_measured_real_controls(self):
        for phase, selection in (('plant-terraform-cascade', 5), ('remove-terraform-cascade', 4)):
            items = self.elements(phase)
            self.assertTrue(items['menu-5']['selected'])
            self.assertEqual(items['terraform']['bounds'], [140, 452, 450, 752])
            for index, verb, top in ((4, 'REMOVE', 532), (5, 'PLANT', 552)):
                option = items[f'terrain-row-{index}']
                self.assertEqual((option['label'], option['bounds'], option['enabled']),
                                 (f'{verb} SEA FUNGUS (6 TURNS)', [140, top, 450, top + 20], True))
            self.assertEqual(self.trace[phase]['input'], {
                'control': f'terrain-row-{selection}', 'click_viewport_point': [295, 542 if selection == 4 else 562],
                'messages': [512, 513, 514],
            })

    def test_same_shelf_gains_and_loses_the_fungus_bit(self):
        self.assertEqual(self.observed['outcome'], {
            'planting_order': 15, 'planting_settled_native_turn': 7, 'removal_order': 14,
            'removal_settled_native_turn': 13, 'same_site': SHELF, 'tile_item_words': [CLEAN, CLEAN | FUNGUS, CLEAN],
        })
        bare = self.trace['clean-shelf-before-planting']['work_site']
        planted = self.trace['plant-year-2107']['work_site']
        cleared = self.trace['remove-year-2113']['work_site']
        self.assertEqual(planted, {**bare, 'items': CLEAN | FUNGUS})
        self.assertEqual(cleared, bare)
        self.assertEqual(self.elements('plant-year-2107')['fungus-label']['label'], 'SEA FUNGUS')
        self.assertEqual(self.elements('restore-sea-movement-year-2108')['unit-movement']['label'], 'MOVES:4')
        self.assertEqual(self.elements('remove-start')['fungus-label']['label'], 'SEA FUNGUS')
        self.assertNotIn('fungus-label', self.elements('remove-year-2113'))

    def test_native_work_and_painted_countdowns_across_pauses(self):
        for phase, turn, order, work, spent, countdown in (
            ('plant-start', 2, 15, 2, 12, 6),
            ('plant-year-2103', 3, 15, 4, 12, 5),
            ('plant-year-2104', 4, 15, 6, 12, 4),
            ('plant-year-2105', 5, 15, 6, 0, 4),
            ('plant-year-2105-resumed', 5, 15, 8, 12, 3),
            ('plant-year-2106', 6, 15, 10, 12, 2),
            ('plant-year-2107', 7, 0, 0, 12, None),
            ('restore-sea-movement-year-2108', 8, 0, 0, 0, None),
            ('remove-start', 8, 14, 2, 12, 6),
            ('remove-year-2109', 9, 14, 4, 12, 5),
            ('remove-year-2110', 10, 14, 6, 12, 4),
            ('remove-year-2111', 11, 14, 8, 12, 3),
            ('remove-year-2112', 12, 14, 8, 0, None),
            ('remove-year-2112-resumed', 12, 14, 10, 12, 2),
            ('remove-year-2113', 13, 0, 0, 12, None),
        ):
            with self.subTest(phase=phase):
                point = self.trace[phase]
                actor = point['actor']
                self.assertEqual((point['native_turn'], actor['order_code'], actor['work'], actor['movement_spent']),
                                 (turn, order, work, spent))
                display = self.elements(phase).get('turns-to-go')
                self.assertEqual(display and display['label'], None if countdown is None else f'TURNSTOGO:{countdown}')
        for phase, control, label in (
            ('plant-year-2105', 'research-ok', 'OK'),
            ('remove-year-2112', 'breakthrough-ok', 'OK'),
            ('remove-biogenetics-priorities', 'research-ok', 'OK'),
            ('remove-monument', 'monument-control', 'BACK'),
            ('remove-monument-gallery', 'monument-control', 'CLOSE'),
        ):
            self.assertEqual(self.trace[phase]['input']['control'], control)
            self.assertEqual(self.elements(phase)[control]['label'], label)

    def test_all_factions_and_original_unit_remain_in_native_census(self):
        for phase, point in self.trace.items():
            with self.subTest(phase=phase):
                self.assertEqual(point['editor'], {'active': False, 'used': False})
                self.assertEqual(sorted(point['energy']), list('1234567'))
                self.assertEqual([row['id'] for row in point['world']['players']], list(range(1, 8)))
                self.assertEqual((point['base_name'], point['human_base']['project_id'], point['queue_size'], point['garrison']),
                                 ("Gaia's Landing", 68, 0, [0]))
                self.assertEqual(point['design'], DESIGN)
                actor, = (row for row in point['world']['units'] if row['runtime_id'] == 7)
                self.assertEqual(actor, point['actor'])
                self.assertEqual((actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['x'], actor['y'], actor['damage']),
                                 (1, 68, 0, *SHELF, 0))
                self.assertEqual(point['tile_anchors'][0]['xy'], HOME)

    def test_click_and_original_terrain_geometry_remain_indexable(self):
        for phase, point in self.trace.items():
            if 'input' not in point:
                continue
            delivery = point['input']
            control = self.elements(phase)[delivery['control']]
            left, top, right, bottom = control['bounds']
            x, y = delivery['click_viewport_point']
            self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertEqual(delivery['messages'], [512, 513, 514])
        records = list(walk_geometry(self.observed, ('rectangle', 'point')))
        rectangles = [row for row in records if row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE]
        projected = [row for row in records if row[0] == 'point' and row[4] == VIEWPORT_SPACE
                     and row[1][-1] in ('home_viewport_point', 'site_viewport_point')]
        self.assertEqual(len(rectangles), 703)
        self.assertEqual(len(projected), 44)
        self.assertEqual((self.trace['clean-shelf-before-planting']['home_viewport_point'],
                          self.trace['clean-shelf-before-planting']['site_viewport_point']), ([528, 312], [624, 312]))
        self.assertTrue(any(row[0] == 'rectangle' and row[3] == 'plant-terraform-cascade' and row[4] == VIEWPORT_SPACE
                            and row[5] == [140, 552, 450, 572] for row in records))
        self.assertTrue(any(row[0] == 'point' and row[3] == 'remove-year-2113' and row[4] == MAP_TILE
                            and row[5] == SHELF for row in records))


if __name__ == '__main__':
    unittest.main()
