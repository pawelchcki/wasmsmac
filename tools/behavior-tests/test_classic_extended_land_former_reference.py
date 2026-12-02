"""Verify paired original Classic land Former work and its measured controls."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from protocol import fingerprint
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

ROOT = Path(__file__).with_name('state_trace')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER = '2eb2129566f7661c2e6836e40fc50b464d0e4f572f39291e720cbe57be856564'
PACKS = ('classic-extended-land-former', 'classic-land-former-installations')


def control(point, identity):
    result, = [e for e in point['locations']['elements'] if e['id'] == identity]
    return result


class ClassicExtendedFormerReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results, cls.specs, cls.references = {}, {}, {}
        for pack in PACKS:
            manifest = read_json(ROOT / 'cases' / f'{pack}.json')
            archive = read_json(ROOT / 'observations' / f'smac-gog-{pack}.json')
            cls.specs.update({case['id']: case['input'] for case in manifest['cases']})
            cls.results.update(validate_observations(archive, manifest))
            cls.references[pack] = archive

    def test_exact_original_reference_and_all_player_checkpoints(self):
        for pack, archive in self.references.items():
            with self.subTest(pack=pack):
                self.assertEqual(archive['repeat'], 2)
                self.assertEqual(archive['reference']['executable_sha256'], CLASSIC)
                self.assertEqual(archive['reference']['adapter_sha256'], ADAPTER)
                self.assertEqual(archive['reference']['contract'], 'state_trace.classic_extended_land_former.v1')
        for case, result in self.results.items():
            with self.subTest(case=case):
                self.assertEqual(result['seed'], {'crt': 1, 'game': 1})
                self.assertEqual(result['viewport_size'], [1024, 768])
                for stage in result['trace']:
                    world = stage['world']
                    self.assertEqual([p['slot'] for p in world['players']], list(range(1, 8)))
                    self.assertEqual(sorted(stage['energy']), list('1234567'))
                    self.assertEqual(stage['alive_mask'] & 254, 254)
                    worker = stage['worker']
                    self.assertIn(worker, world['units'])
                    self.assertEqual([worker[k] for k in ('slot', 'owner', 'prototype_id', 'home_slot')], [1, 1, 1, -1])
                    self.assertEqual([worker['x'], worker['y']], result['work_site_xy'])

    def test_native_assignments_and_complete_world_terminal_census(self):
        order_codes = {'raise': 20, 'lower': 21, 'level': 22, 'aquifer': 19, 'bunker': 11, 'airbase': 12, 'borehole': 18}
        for case, result in self.results.items():
            with self.subTest(case=case):
                trace = {p['id']: p for p in result['trace']}
                before, assigned, final = (trace[key] for key in ('ready', 'assigned', 'completed'))
                self.assertEqual(before['selection'], [1, 1])
                self.assertEqual((before['world']['turn'], assigned['world']['turn']), (2, 2))
                self.assertEqual([assigned['worker'][k] for k in ('order', 'work', 'spent')],
                                 [order_codes[self.specs[case]['effect']], 2, 3])
                self.assertEqual(assigned['work_tile'], before['work_tile'])
                self.assertEqual((final['worker']['order'], final['worker']['work']), (0, 0))
                self.assertEqual(assigned['energy'], {**before['energy'], '1': before['energy']['1'] - result['cost']})
                for point in (before, final):
                    grid = point['terrain']
                    self.assertEqual(fingerprint(grid), point['tile_census_sha256'])
                    self.assertEqual(len({tuple(row[:2]) for row in grid['tiles']}), 1600)
                    row, = [row for row in grid['tiles'] if row[:2] == result['work_site_xy']]
                    self.assertEqual(point['work_tile'], dict(zip(grid['tile_columns'], row, strict=True)))

    def test_original_clicks_hit_the_measured_preceding_controls(self):
        for case, result in self.results.items():
            with self.subTest(case=case):
                identities = set()
                for before, after in zip(result['trace'], result['trace'][1:]):
                    click = after['input']
                    if not click or 'click_viewport_point' not in click:
                        continue
                    identity = click['control']
                    identities.add(identity)
                    x, y = click['click_viewport_point']
                    l, t, r, b = click['target_bounds']
                    self.assertEqual(control(before, identity)['bounds'], [l, t, r, b])
                    self.assertTrue(l <= x < r and t <= y < b)
                self.assertTrue({'menu', 'terraform-header', 'work-command', 'turn-complete'} <= identities)
                for stage in result['trace']:
                    self.assertEqual(stage['locations']['space'], VIEWPORT_SPACE)
                geometry = list(walk_geometry(result, ('point', 'rectangle')))
                self.assertTrue(any(row[4] == MAP_TILE and row[5] == result['work_site_xy'] for row in geometry))
                self.assertIn(('point', ('trace', 0, 'work_site_viewport_point'), VIEWPORT_SPACE),
                              [(row[0], row[1], row[4]) for row in geometry])

    def test_paid_actions_keep_default_and_focused_quotes_separate(self):
        for effect in ('raise', 'lower'):
            case = f'classic-extended-land-former-{effect}'
            result = self.results[case]
            trace = {p['id']: p for p in result['trace']}
            before, offer, focus, paid = (trace[k] for k in ('ready', 'payment-offered', 'expend-selected', 'assigned'))
            with self.subTest(effect=effect):
                self.assertEqual(result['cost'], 9)
                self.assertEqual((before['energy']['1'], offer['energy']['1'], focus['energy']['1'], paid['energy']['1']),
                                 (262, 262, 262, 253))
                self.assertTrue(control(offer, 'cancel')['selected'])
                self.assertTrue(control(focus, 'expend')['selected'])
                self.assertEqual(control(focus, 'quote-ok')['bounds'], [272, 392, 749, 412])
                self.assertEqual(offer['world'], focus['world'])

    def test_classic_level_preserves_the_measured_height(self):
        result = self.results['classic-extended-land-former-level']
        stages = {p['id']: p for p in result['trace']}
        before, final = stages['ready'], stages['completed']
        self.assertEqual((result['cost'], final['world']['turn'], result['work_site_xy']), (0, 9, [38, 52]))
        self.assertEqual((before['work_tile']['rockiness'], final['work_tile']['rockiness']), (2, 1))
        self.assertEqual((before['work_tile']['contour'], final['work_tile']['contour']), (84, 84))
        self.assertEqual(control(before, 'tile-height')['label'], control(final, 'tile-height')['label'])
        self.assertEqual((control(before, 'tile-surface')['label'], control(final, 'tile-surface')['label']),
                         ('ROCKY & ARID', 'ROLLING & ARID'))

    def test_height_joins_paid_assignment_to_original_elevation(self):
        for effect, contour, climate, rockiness, elevation in (
                ('raise', 114, 160, 2, 'ELEV: 2728M'), ('lower', 74, 96, 1, 'ELEV: 728M')):
            with self.subTest(effect=effect):
                result = self.results[f'classic-extended-land-former-{effect}']
                trace = {p['id']: p for p in result['trace']}
                before, final = trace['ready'], trace['completed']
                self.assertEqual(result['work_site_xy'], [38, 52])
                self.assertEqual(final['world']['turn'], 13)
                self.assertEqual((before['work_tile']['contour'], final['work_tile']['contour']), (84, contour))
                self.assertEqual((before['work_tile']['climate'], final['work_tile']['climate']), (128, climate))
                self.assertEqual((before['work_tile']['rockiness'], final['work_tile']['rockiness']), (2, rockiness))
                self.assertEqual((control(before, 'tile-height')['label'], control(final, 'tile-height')['label']),
                                 ('ELEV: 1228M', elevation))
                self.assertEqual(trace['social-psych-2112']['worker']['work'], 20)
                self.assertEqual(trace['year-2112']['worker']['work'], 22)

    def test_aquifer_creates_a_repeatable_river_footprint(self):
        result = self.results['classic-extended-land-former-aquifer']
        trace = {p['id']: p for p in result['trace']}
        before, prior, terminal, final = (trace[key] for key in ('ready', 'year-2118', 'year-2119', 'completed'))
        self.assertEqual((result['cost'], result['work_site_xy']), (0, [37, 53]))
        self.assertEqual((prior['worker']['order'], prior['worker']['work']), (19, 34))
        self.assertEqual((terminal['worker']['order'], terminal['worker']['work']), (0, 0))
        self.assertEqual((before['work_tile']['climate'], final['work_tile']['climate']), (97, 105))
        self.assertEqual(before['work_tile']['items'] & 128, 0)
        self.assertEqual(final['work_tile']['items'] & 128, 128)
        self.assertEqual((control(before, 'tile-surface')['label'], control(final, 'tile-surface')['label']),
                         ('FLAT & ARID', 'FLAT & MOIST'))
        changes = [row['fields'] for row in terminal['changed_terrain']]
        self.assertEqual(sum('climate' in row for row in changes), 67)
        self.assertEqual(sum('items' in row and not row['items'][0] & 128 and bool(row['items'][1] & 128)
                             for row in changes), 29)

    def test_military_orders_install_their_native_items(self):
        for effect, turn, item in (('bunker', 6, 2048), ('airbase', 11, 262144)):
            with self.subTest(effect=effect):
                result = self.results[f'classic-extended-land-former-{effect}']
                trace = {p['id']: p for p in result['trace']}
                self.assertEqual((result['cost'], result['work_site_xy']), (0, [37, 53]))
                self.assertEqual(trace['completed']['world']['turn'], turn)
                self.assertEqual(trace['ready']['work_tile']['items'] ^ trace['completed']['work_tile']['items'], item)

    def test_borehole_replaces_farm_at_completion_after_original_confirmation(self):
        result = self.results['classic-extended-land-former-borehole']
        trace = {p['id']: p for p in result['trace']}
        offered, focused, assigned, final = (trace[key] for key in (
            'replacement-offered', 'replacement-focused', 'assigned', 'completed'))
        self.assertEqual((result['cost'], result['work_site_xy']), (0, [37, 53]))
        self.assertEqual(offered['world'], focused['world'])
        self.assertTrue(control(offered, 'replacement-cancel')['selected'])
        self.assertTrue(control(focused, 'replacement-continue')['selected'])
        self.assertEqual(control(focused, 'replacement-ok')['bounds'], [272, 392, 749, 412])
        for stage in (offered, focused, assigned):
            self.assertEqual(stage['work_tile']['items'] & (32768 | 16777216), 32768)
        self.assertEqual(final['work_tile']['items'] & (32768 | 16777216), 16777216)
        self.assertEqual((trace['year-2124']['worker']['work'], final['world']['turn']), (46, 25))
        self.assertEqual((trace['year-2124']['work_tile']['climate'], final['work_tile']['climate']), (97, 98))
        prompt, focused, settled = (trace[key] for key in ('starvation-2118', 'starvation-proceed-2118', 'year-2118'))
        self.assertEqual((prompt['worker']['work'], focused['worker']['work'], settled['worker']['work']), (32, 32, 34))
        self.assertTrue(control(prompt, 'starvation-zoom')['selected'])
        self.assertTrue(control(focused, 'starvation-proceed')['selected'])
