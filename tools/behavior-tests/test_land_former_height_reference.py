"""Check repeated original land Former height quotes, work and terrain results."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

ROOT = Path(__file__).with_name('state_trace')
ACTIONS = ('raise', 'lower', 'level')
ORIGINAL = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
MAP = 'abf9891a930f9cfe9a98fbce6d9baaa23f35353db68f19221a4f71f72e108514'
RULES = 'bb01e3ac23793da0a46713f4851d65e63b599c24aef8300ffe45e7e57b332c42'


def load(action):
    identifier = f'land-former-height-{action}'
    case = read_json(ROOT / 'cases' / f'{identifier}.json')
    doc = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{identifier}.json')
    output = validate_observations(doc, case)[identifier]
    return doc, output, {row['id']: row for row in output['trace']}


def element(stage, name):
    found, = [e for e in stage['locations']['elements'] if e['id'] == name]
    return found


class OriginalLandFormerHeightTests(unittest.TestCase):
    def test_pinned_independent_originals_and_common_prechoice_world(self):
        contexts = []
        for action in ACTIONS:
            with self.subTest(action=action):
                document, output, stages = load(action)
                ref = document['reference']
                self.assertEqual(document['repeat'], 2)
                self.assertEqual((ref['executable_sha256'], ref['map_sha256'], ref['original_rules_sha256']),
                                 (ORIGINAL, MAP, RULES))
                self.assertEqual(ref['gaian_source']['overridden_sha256'],
                                 'b1869a450342aa7bb93c809c8fd6e41f4619f239950f7365cffae5853ed5aa20')
                self.assertEqual((output['viewport_size'], output['work_site_xy']), ([1024, 768], [21, 67]))
                contexts.append(stages['ready'])
        self.assertEqual(contexts, [contexts[0]] * len(ACTIONS))

    def test_original_assigns_the_same_stock_worker_after_the_actual_menu_choice(self):
        for action, code in zip(ACTIONS, (20, 21, 22), strict=True):
            with self.subTest(action=action):
                _, output, stages = load(action)
                before, assigned = (stages[k] for k in ('terraform-menu', 'assigned'))
                worker = assigned['worker']
                self.assertEqual([worker[k] for k in ('runtime_id', 'owner', 'prototype_id', 'x', 'y', 'home_base_id',
                                                     'order_code', 'movement_spent', 'work')], [1, 1, 1, 21, 67, -1, code, 3, 2])
                self.assertEqual(assigned['work_tile'], before['work_tile'])
                self.assertEqual(assigned['energy'], {**before['energy'], '1': 262 - output['cost']})
                expected = deepcopy(before['world'])
                expected['units'][1].update(order_code=code, movement_spent=3, work=2)
                self.assertEqual(assigned['world'], expected)
                self.assertEqual(assigned['cities'], before['cities'])
                self.assertTrue(element(before, 'work-command')['enabled'])
                self.assertEqual(before['work_site_viewport_point'], [624, 312])

    def test_paid_quote_focus_keeps_state_until_confirmation(self):
        for action in ('raise', 'lower'):
            with self.subTest(action=action):
                _, output, stages = load(action)
                before, quote, focus = (stages[key] for key in ('terraform-menu', 'payment-offered', 'expend-selected'))
                cost = output['cost']
                self.assertEqual(cost, 9)
                for stage in (quote, focus):
                    self.assertEqual(stage['energy'], before['energy'])
                    self.assertEqual(stage['world'], before['world'])
                    self.assertEqual(stage['work_tile'], before['work_tile'])
                    label = element(stage, 'quote-cost-reserve')
                    self.assertEqual((label['cost'], label['reserve']), (cost, 262))
                    self.assertEqual(element(stage, 'quote-ok')['bounds'], [272, 392, 749, 412])
                self.assertTrue(element(quote, 'cancel')['selected'])
                self.assertTrue(element(focus, 'expend')['selected'])
                for previous, stage in ((before, quote), (quote, focus), (focus, stages['assigned'])):
                    receipt = stage['input']
                    x, y = receipt['click_viewport_point']
                    l, t, r, b = element(previous, receipt['source_element'])['bounds']
                    self.assertTrue(l <= x < r and t <= y < b)

    def test_whole_world_at_every_stage_and_direction_of_completed_terrain(self):
        for action, field, sign in (('raise', 'contour', 1), ('lower', 'contour', -1), ('level', 'rockiness_code', -1)):
            with self.subTest(action=action):
                _, output, stages = load(action)
                completed = stages['completed']
                result = output['completion']
                self.assertEqual(result['native_turn'], completed['world']['turn'])
                self.assertEqual(result['worker'], completed['worker'])
                self.assertEqual([result['worker'][k] for k in ('runtime_id', 'x', 'y', 'order_code', 'work')], [1, 21, 67, 0, 0])
                self.assertEqual(result['tile_after'], completed['work_tile'])
                self.assertGreater((result['tile_after'][field] - result['tile_before'][field]) * sign, 0)
                self.assertEqual(result['tile_before'], stages['ready']['work_tile'])
                for point in (stages['ready'], completed):
                    world = point['terrain']['tiles']
                    self.assertEqual(len({tuple(row[1:3]) for row in world}), 1600)
                    tile, = [row for row in world if row[1:3] == [21, 67]]
                    self.assertEqual(tile[4], point['work_tile']['contour'])
                for stage in output['trace']:
                    self.assertEqual([f['id'] for f in stage['world']['players']], list(range(1, 8)))
                    self.assertEqual(list(sorted(stage['energy'])), list('1234567'))
                    self.assertEqual(stage['locations']['space'], VIEWPORT_SPACE)
                index = list(walk_geometry(output, ('point', 'rectangle')))
                self.assertTrue(any(row[4] == MAP_TILE and row[5] == [21, 67] for row in index))
                self.assertTrue(any(row[4] == VIEWPORT_SPACE and row[5] == [624, 312] for row in index))

    def test_level_has_no_quote_and_preserves_altitude(self):
        _, output, stages = load('level')
        self.assertEqual(output['cost'], 0)
        self.assertNotIn('payment-offered', stages)
        result = output['completion']
        self.assertEqual(result['native_turn'], 9)
        before, after = (result[k] for k in ('tile_before', 'tile_after'))
        self.assertEqual((before['contour'], after['contour']), (84, 84))
        self.assertEqual((before['rockiness_code'], after['rockiness_code']), (2, 1))
        self.assertEqual([stages[f'work-{year}']['worker']['work'] for year in range(3, 10)], [4, 6, 8, 10, 12, 14, 0])
        self.assertEqual(element(stages['completed'], 'tile-surface')['label'], 'ROLLING & ARID')
        self.assertEqual(element(stages['completed'], 'tile-surface')['bounds'], [147, 639, 219, 650])
        self.assertEqual(element(stages['completed'], 'tile-height')['label'], 'ELEV: 1212M')

    def test_paid_routes_continue_the_same_turn_after_real_research_controls(self):
        for action, order in (('raise', 20), ('lower', 21)):
            with self.subTest(action=action):
                _, output, stages = load(action)
                phase_order = ['biogenetics', 'research-priorities', 'discovery-monument', 'monument-gallery', 'work-12']
                self.assertEqual([row['id'] for row in output['trace'] if row['id'] in phase_order], phase_order)
                for phase in phase_order[:-1]:
                    stage = stages[phase]
                    self.assertEqual((stage['world']['turn'], stage['modal_state']), (12, 1))
                    self.assertEqual([stage['worker'][k] for k in ('order_code', 'work', 'movement_spent')], [order, 20, 0])
                    self.assertIn(0, stage['world']['players'][0]['owned_tech_ids'])
                for stage, control, label, rectangle in (
                    ('biogenetics', 'breakthrough-ok', 'OK', [252, 649, 772, 669]),
                    ('research-priorities', 'research-ok', 'OK', [182, 436, 839, 456]),
                    ('discovery-monument', 'monument-control', 'BACK', [824, 748, 1024, 767]),
                    ('monument-gallery', 'monument-control', 'CLOSE', [824, 748, 1024, 767]),
                ):
                    item = element(stages[stage], control)
                    self.assertEqual((item['label'], item['bounds']), (label, rectangle))
                for before, after in zip(phase_order, phase_order[1:]):
                    receipt = stages[after]['input']
                    x, y = receipt['click_viewport_point']
                    l, t, r, b = element(stages[before], receipt['source_element'])['bounds']
                    self.assertTrue(l <= x < r and t <= y < b)
                settled = stages['work-12']
                self.assertEqual((settled['world']['turn'], settled['modal_state']), (12, 0))
                self.assertEqual([settled['worker'][k] for k in ('order_code', 'work', 'movement_spent')], [order, 22, 3])

    def test_precise_original_final_height_and_climate_rows(self):
        expected = {
            'raise': (13, 116, 160, 2, 'ELEV: 2812M', [147, 625, 213, 634],
                      [([17, 67], 128, 136), ([19, 67], 128, 136), ([21, 67], 128, 160)]),
            'lower': (13, 78, 96, 1, 'ELEV: 912M', [147, 625, 206, 634], [([21, 67], 128, 96)]),
            'level': (9, 84, 128, 1, 'ELEV: 1212M', [147, 625, 213, 634], []),
        }
        for action, values in expected.items():
            with self.subTest(action=action):
                _, output, stages = load(action)
                year, contour, climate, rockiness, elevation, bounds, climate_changes = values
                completion = output['completion']
                tile = completion['tile_after']
                self.assertEqual((completion['native_turn'], tile['contour'], tile['climate'], tile['rockiness_code']),
                                 (year, contour, climate, rockiness))
                hud = element(stages['completed'], 'tile-height')
                self.assertEqual((hud['label'], hud['bounds']), (elevation, bounds))
                start = stages['ready']['terrain']['tiles']
                end = stages['completed']['terrain']['tiles']
                pairs = list(zip(start, end, strict=True))
                self.assertEqual([(a[1:3], a[3], b[3]) for a, b in pairs if a[3] != b[3]], climate_changes)
                self.assertEqual([(a[1:3], a[4], b[4]) for a, b in pairs if a[4] != b[4]],
                                 [] if action == 'level' else [([21, 67], 84, contour)])
