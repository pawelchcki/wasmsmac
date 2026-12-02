"""Validate the independently repeated original deep-water Raise without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from protocol import fingerprint
from test_workshop_sea_former import DESIGN, EXE, HOME, RECORD as SEA_FORMER_RECORD, SHELF


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/design-workshop-sea-floor-raise.json'
RECORD = UI / 'observations/smacx-gog-2.0-design-workshop-sea-floor-raise.json'
SPLIT_GLYPH = UI / 'design-workshop-sea-floor-raise-countdown-readback.json'
DEEP = [23, 67]


class DeepSeaRaiseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite, cls.record = read_json(CASES), read_json(RECORD)
        cls.observed, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {phase['id']: phase for phase in cls.observed['trace']}

    def elements(self, phase):
        return {row['id']: row for row in self.trace[phase]['locations']['elements']}

    def test_exact_engine_and_declared_private_inputs(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((metadata['executable_sha256'], metadata['contract']), (EXE, 'ui.workshop_sea_floor_raise.v1'))
        self.assertEqual(metadata['sealed_sea_former_sha256'], sha256(SEA_FORMER_RECORD.read_bytes()).hexdigest())
        self.assertEqual(metadata['original_coastal_map_sha256'], '5d65f2340473c37369dcb9dbaad7c6ffe51fe8e48b450f594a7dd6c7fd61341c')
        self.assertEqual(metadata['map_sha256'], '768aafbb4e9247ae752238d2b847458e11539fb6aeaefc4a78466e75330e1b7a')
        self.assertEqual(metadata['single_map_byte_edit'], 62184)
        self.assertEqual(metadata['gaian_source']['overridden_sha256'], '4a244c2ad797f4e7f3d179bb618a908ebc7a0f2fb39b77be7d2f7396d3a12a72')
        source = read_json(SEA_FORMER_RECORD)['observations'][0]['output']['trace'][:19]
        self.assertEqual(self.observed['verified_prefix'], [row['id'] for row in source])
        self.assertEqual(self.trace['inherited-shelf-selection']['world']['players'][0]['owned_tech_ids'], [1, 6, 36, 59])
        initial = self.suite['cases'][0]['input']
        self.assertEqual(initial['initial_depth_edit'], {'tile': DEEP, 'prior_contour': 50, 'loaded_contour': 36})
        self.assertEqual(initial['starting_source'], {'added_tech': 'EnvEcon', 'prior_energy_bonus': 250, 'funded_energy_bonus': 350})

    def test_actual_deep_sea_move_and_enabled_height_control(self):
        before, deep = (self.trace[name] for name in ('inherited-shelf-selection', 'arrived-deep-site'))
        self.assertEqual(before['input'], {'key': 'KP_Right'})
        self.assertEqual([before['actor'][key] for key in ('x', 'y', 'movement_spent')], [*SHELF, 3])
        self.assertEqual(deep['actor'], {**before['actor'], 'x': DEEP[0], 'y': DEEP[1], 'movement_spent': 6})
        self.assertEqual((before['focus'], deep['focus']), ([1, 7], [1, 7]))
        self.assertEqual(deep['energy'], before['energy'])
        self.assertEqual(self.elements('arrived-deep-site')['tile-depth']['label'], 'DEPTH: 1162M')
        self.assertEqual((deep['target_tile']['contour'], deep['target_tile']['region'], deep['target_tile']['climate']), (36, 65, 40))
        menu = self.elements('deep-terraform')
        row = menu['terrain-row-6']
        self.assertEqual((row['label'], row['bounds'], row['enabled']), ('TERRAFORM UP (12 TURNS)', [140, 250, 450, 270], True))
        self.assertEqual(menu['terrain-row-6-shortcut']['label'], ']')
        self.assertEqual(self.trace['deep-terraform']['input']['click_viewport_point'], [295, 260])

    def test_paid_native_change_waits_for_confirmed_expenditure(self):
        initial, focused, paid = (self.trace[name] for name in ('deep-raise-quote', 'deep-raise-expend-focus', 'deep-raise-start'))
        for phase, selection in (('deep-raise-quote', (True, False)), ('deep-raise-expend-focus', (False, True))):
            elements = self.elements(phase)
            self.assertEqual((elements['raise-cancel']['selected'], elements['raise-expend']['selected']), selection)
            self.assertEqual(elements['raise-expend']['bounds'], [272, 362, 749, 382])
            self.assertEqual(elements['raise-ok']['bounds'], [272, 392, 749, 412])
            self.assertEqual(elements['raise-expend']['label'], 'EXPEND 128 CREDITS.')
        same = ('world', 'energy', 'local_tiles', 'native_registry_sha256')
        self.assertEqual(tuple(initial[key] for key in same), tuple(focused[key] for key in same))
        self.assertEqual((initial['energy']['1'], paid['energy']['1']), (142, 14))
        self.assertEqual(paid['energy'], {**focused['energy'], '1': 14})
        self.assertEqual(paid['local_tiles'], focused['local_tiles'])
        world = deepcopy(focused['world'])
        former, = (row for row in world['units'] if row['runtime_id'] == 7)
        former.update(order_code=20, work=2, movement_spent=12)
        self.assertEqual(paid['world'], world)

    def test_original_work_survives_notices_and_completes_in_place(self):
        for year in range(3, 13):
            if year in (5, 12):
                pending = self.trace[f'raise-year-{2100 + year}']
                self.assertEqual((pending['modal_state'], pending['actor']['work'], pending['actor']['movement_spent']),
                                 (1, 2 * (year - 2), 0))
            phase = f'raise-year-{2100 + year}' + ('-resumed' if year in (5, 12) else '')
            observed = self.trace[phase]
            with self.subTest(year=year):
                self.assertEqual((observed['actor']['order_code'], observed['actor']['work'], observed['actor']['movement_spent']),
                                 (20, 2 * (year - 1), 12))
                self.assertEqual(observed['target_tile']['contour'], 36)
                # The exact recorder keeps its full-line OCR result. The separate
                # two-frame readback tests the indistinct numeral in isolation.
                visible = 'TURNSTOGO:?' if year == 7 else f'TURNSTOGO:{14 - year}'
                self.assertEqual(self.elements(phase)['work-remaining']['label'], visible)
        self.assertEqual(self.observed['outcome'], {'paid_energy': 128, 'work_order': 20, 'native_completion_turn': 13,
                                                   'target': DEEP, 'contour_before': 36, 'contour_after': 56})
        before, done = (self.trace[name] for name in ('deep-raise-start', 'raise-year-2113'))
        self.assertEqual(done['actor'], {**before['actor'], 'order_code': 0, 'work': 0})
        self.assertEqual(done['target_tile'], {**before['target_tile'], 'contour': 56, 'climate': 72, 'landmarks': 4282384384})
        self.assertEqual([row for row in before['local_tiles'] if [row['x'], row['y']] != DEEP],
                         [row for row in done['local_tiles'] if [row['x'], row['y']] != DEEP])
        display = self.elements('raise-year-2113')
        self.assertEqual((display['tile-kind']['label'], display['tile-depth']['label'], display['unit-order']['label']),
                         ('OCEAN SHELF', 'DEPTH: 162M', 'NO ORDERS'))

    def test_split_glyph_reads_original_countdown_seven_in_both_source_frames(self):
        split = read_json(SPLIT_GLYPH)
        phase = 'raise-year-2107'
        self.assertEqual((split['case'], split['checkpoint'], split['main_archive_full_line_ocr']),
                         ('workshop-sea-former-funded-deep-raise', phase, 'TURNSTOGO:?'))
        self.assertEqual(split['main_archive_sha256'], sha256(RECORD.read_bytes()).hexdigest())
        checkpoint = {key: value for key, value in self.trace[phase].items() if key != 'input'}
        self.assertEqual([row['original_run'] for row in split['originals']], [1, 2])
        for item in split['originals']:
            self.assertRegex(item['viewport_frame_sha256'], r'^[0-9a-f]{64}$')
            self.assertEqual(item['native_checkpoint_sha256'], fingerprint(checkpoint))
            capture = item['capture']
            self.assertEqual((capture['space'], capture['size']), (VIEWPORT_SPACE, [1024, 768]))
            self.assertEqual([(row['label'], row['bounds']) for row in capture['elements']],
                             [('TURNS TO GO:', [14, 712, 98, 721]), ('7', [103, 712, 108, 721])])

    def test_native_factions_and_measured_location_geometry(self):
        for phase, point in self.trace.items():
            with self.subTest(phase=phase):
                self.assertEqual(point['size'], [1024, 768])
                self.assertEqual(point['editor'], {'active': False, 'used': False})
                self.assertEqual(sorted(point['energy']), list('1234567'))
                self.assertEqual([row['id'] for row in point['world']['players']], list(range(1, 8)))
                self.assertEqual(point['design'], DESIGN)
                self.assertEqual((point['tile_anchors'][0]['xy'], point['human_base']['project_id'], point['queue_size']), (HOME, 68, 0))
                self.assertEqual((point['actor']['owner'], point['actor']['home_base_id'], point['actor']['prototype_id']), (1, 0, 68))
                self.assertEqual((point['home_viewport_point'], point['target_viewport_point']), ([528, 312], [720, 312]))
                receipt = point.get('input', {})
                if 'click_viewport_point' in receipt:
                    x, y = receipt['click_viewport_point']
                    left, top, right, bottom = self.elements(phase)[receipt['control']]['bounds']
                    self.assertTrue(left <= x < right and top <= y < bottom)
                    self.assertEqual(receipt['messages'], [512, 513, 514])
        geometry = list(walk_geometry(self.observed, ('rectangle', 'point')))
        self.assertTrue(any(row[0] == 'rectangle' and row[3] == 'deep-terraform' and row[4] == VIEWPORT_SPACE
                            and row[5] == [140, 250, 450, 270] for row in geometry))
        self.assertTrue(any(row[0] == 'point' and row[3] == 'raise-year-2113' and row[4] == MAP_TILE and row[5] == DEEP
                            for row in geometry))


if __name__ == '__main__':
    unittest.main()
