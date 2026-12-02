"""Verify recorded original stock Former terrain changes and destination orders."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
ARCHIVE_ROOT = ROOT / 'state_trace' / 'observations'
CASE_ROOT = ROOT / 'state_trace' / 'cases'
WORK = 'gaian-former-aquifer-and-mine'
ROUTES = 'gaian-former-construction-to'
VIEWPORT = [1024, 768]
CAPTURE_ADAPTERS = {
    WORK: '025b91e1224658e8834f013adfcdd9f2ec36fa0fc3db62b09c4926c4e4630040',
    ROUTES: 'd448e73011241aef0678d831cfa5ea48b9085938e38d75d737d2e3659914ea2b',
}


def archive_path(group):
    return ARCHIVE_ROOT / f'smacx-gog-2.0-{group}.json'


class OriginalGaianFormerWorkAndRoutesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs = {}
        cls.archives = {}
        for group in (WORK, ROUTES):
            manifest = read_json(CASE_ROOT / f'{group}.json')
            archive = read_json(archive_path(group))
            cls.archives[group] = archive
            cls.outputs.update(validate_observations(archive, manifest))

    def test_exact_paired_original_provenance(self):
        self.assertEqual(len({record['reference']['map_sha256'] for record in self.archives.values()}), 1)
        field = self.outputs
        self.assertEqual(field['gaian-former-farm-mine-road']['fixture_faction_sha256'],
                         field['gaian-former-construct-road-to']['fixture_faction_sha256'])
        self.assertEqual(len({output['fixture_faction_sha256'] for output in field.values()}), 3)
        for group, archive in self.archives.items():
            with self.subTest(group=group):
                self.assertEqual(archive['repeat'], 2)
                reference = archive['reference']
                self.assertEqual(reference['kind'], 'original-executable')
                self.assertEqual(reference['executable_sha256'],
                                 '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
                self.assertEqual(reference['adapter_sha256'], CAPTURE_ADAPTERS[group])
                self.assertRegex(reference['map_sha256'], r'^[0-9a-f]{64}$')

    def test_each_checkpoint_keeps_all_factions_and_the_same_worker(self):
        players = set(range(1, 8))
        for case, output in self.outputs.items():
            for point in output['trace']:
                with self.subTest(case=case, phase=point['phase']):
                    world = point['world']
                    self.assertEqual(world['map'], {'width': 40, 'height': 80})
                    self.assertEqual({row['id'] for row in world['players']}, players)
                    self.assertEqual({row['owner'] for row in world['bases']}, players)
                    self.assertTrue(players.issubset({row['owner'] for row in world['units']}))
                    self.assertEqual(set(map(int, point['energy'])), players)
                    self.assertEqual(point['editor'], {'active': False, 'used': True})
                    worker = point['worker']
                    self.assertIn(worker, world['units'])
                    self.assertEqual([worker[key] for key in ('runtime_id', 'owner', 'prototype_id', 'home_base_id', 'damage')],
                                     [7, 1, 1, 0, 0])
                    self.assertRegex(point['tile_census_sha256'], r'^[0-9a-f]{64}$')

    def test_measured_command_captions_and_shortcuts_start_from_the_same_live_tile(self):
        labels = {
            'gaian-former-drill-to-aquifer': ('DRILL TO AQUIFER (18 TURNS)', 'Q'),
            'gaian-former-farm-mine-road': ('FARM+MINE+ROAD', 'CTRL+SHIFT+M'),
            'gaian-former-construct-road-to': ('CONSTRUCT ROAD TO', 'CTRL+R'),
            'gaian-former-construct-tube-to': ('CONSTRUCT TUBE TO', 'CTRL+T'),
        }
        for case, (label, shortcut) in labels.items():
            trace = {point['phase']: point for point in self.outputs[case]['trace']}
            menu = trace['terraform']
            with self.subTest(case=case):
                self.assertEqual(trace['year-2102']['world'], menu['world'])
                self.assertEqual(trace['year-2102']['tile_census_sha256'], menu['tile_census_sha256'])
                self.assertEqual((menu['modal'], menu['selection']), (1, [1, 7]))
                self.assertEqual([menu['worker'][axis] for axis in ('x', 'y')], [20, 68])
                row = menu['order_row']
                self.assertEqual((row['label'], row['shortcut'], row['tone']), (label, shortcut, 'light'))
                self.assertEqual(row['ocr_caption'], label.replace(' ', ''))
                for name in ('caption_bounds', 'right_glyph_bounds'):
                    left, top, right, bottom = row[name]
                    x1, y1, x2, y2 = row['bounds']
                    self.assertTrue(x1 <= left < right <= x2 and y1 <= top < bottom <= y2)

    def test_original_compound_mining_finishes_farm_then_mine_then_road(self):
        output = self.outputs['gaian-former-farm-mine-road']
        trace = {point['phase']: point for point in output['trace']}
        known = (
            ('assigned', 4, 2, 0),
            ('year-2103', 4, 4, 0),
            ('year-2104', 4, 6, 0),
            ('year-2105', 0, 0, 0x8000),
            ('year-2106', 6, 2, 0x8000),
            ('year-2107', 6, 4, 0x8000),
            ('year-2108', 6, 6, 0x8000),
            ('year-2109', 6, 8, 0x8000),
            ('year-2110', 6, 10, 0x8000),
            ('year-2111', 6, 12, 0x8000),
            ('after-gallery-2112', 6, 14, 0x8000),
            ('year-2113', 0, 0, 0x8010),
            ('year-2114', 0, 0, 0x8014),
        )
        for phase, order, work, improvements in known:
            with self.subTest(phase=phase):
                point = trace[phase]
                actor = point['worker']
                self.assertEqual((actor['x'], actor['y']), (20, 68))
                self.assertEqual((actor['order_code'], actor['work'], actor['movement_spent']), (order, work, 3))
                tile, = [tile for tile in point['tiles'] if [tile['x'], tile['y']] == [20, 68]]
                self.assertEqual(tile['items'] & 0x8014, improvements)
        self.assertEqual(list(trace)[-1], 'year-2114')
        for phase in ('biogenetics-2112', 'research-priorities-2112', 'after-priorities-2112', 'after-monument-2112'):
            point = trace[phase]
            self.assertEqual((point['modal'], point['worker']['order_code'], point['worker']['work']), (1, 6, 12))
        self.assertEqual(trace['year-2114']['worker_state_word'], 0x200)
        self.assertEqual(sum(point.get('action', {}).get('control') == 'FARM+MINE+ROAD'
                             for point in trace.values()), 1)

    def test_aquifer_work_pauses_at_the_actual_original_discovery_dialogs(self):
        output = self.outputs['gaian-former-drill-to-aquifer']
        trace = {point['phase']: point for point in output['trace']}
        for phase, turn, work in (('assigned', 2, 2), ('year-2108', 8, 14), ('biogenetics-2112', 12, 20),
                                  ('after-gallery-2112', 12, 22), ('year-2118', 18, 34),
                                  ('progenitor-psych-2119', 19, 34)):
            with self.subTest(phase=phase):
                point = trace[phase]
                actor = point['worker']
                self.assertEqual(point['world']['turn'], turn)
                self.assertEqual((actor['x'], actor['y'], actor['order_code'], actor['work']), (20, 68, 19, work))
        end = output['trace'][-1]
        self.assertEqual(end['phase'], 'after-breakthrough-2119')
        self.assertEqual((end['modal'], end['worker']['order_code'], end['worker']['work']), (0, 0, 0))
        self.assertEqual(end['action']['control'], 'breakthrough-ok')
        tile, = [tile for tile in end['tiles'] if [tile['x'], tile['y']] == [20, 68]]
        self.assertEqual((tile['items'], tile['climate'], tile['contour']), (0x101182, 104, 64))
        changes = end['changed_terrain']
        river_tiles = {tuple(change['tile_xy']) for change in changes if 'items' in change['columns']
                       and (change['columns']['items'][0] ^ change['columns']['items'][1]) & 0x80}
        climate_tiles = {tuple(change['tile_xy']) for change in changes if 'climate' in change['columns']}
        self.assertEqual((len(river_tiles), len(climate_tiles)), (59, 124))
        self.assertTrue({(20, 68), (19, 67), (37, 45)}.issubset(river_tiles))
        self.assertFalse(any('contour' in change['columns'] for change in changes))
        elements = {row['id']: row for row in end['locations']['elements']}
        self.assertEqual((elements['tile-line-0']['label'], elements['tile-line-1']['label']), ('FLAT & MOIST', 'RIVER'))
        self.assertEqual(elements['tile-line-1']['bounds'], [147, 653, 174, 662])

    def test_original_road_to_builds_source_then_destination_and_clears(self):
        output = self.outputs['gaian-former-construct-road-to']
        trace = {point['phase']: point for point in output['trace']}
        known = (
            ('choose-destination', [20, 68], 0, 0, [-1, -1], [False, False]),
            ('destination-assigned', [20, 68], 27, 3, [22, 68], [True, False]),
            ('year-2103', [22, 68], 27, 3, [22, 68], [True, False]),
            ('year-2104', [22, 68], 27, 3, [22, 68], [True, True]),
            ('year-2105', [22, 68], 0, 0, [22, 68], [True, True]),
        )
        for phase, xy, order, spent, waypoint, roads in known:
            with self.subTest(phase=phase):
                point = trace[phase]
                actor = point['worker']
                self.assertEqual([actor['x'], actor['y']], xy)
                self.assertEqual((actor['order_code'], actor['work'], actor['movement_spent']), (order, 0, spent))
                self.assertEqual(point['first_waypoint'], waypoint)
                tiles = {(tile['x'], tile['y']): tile for tile in point['route_tiles']}
                self.assertEqual([bool(tiles[tile]['items'] & 0x4) for tile in ((20, 68), (22, 68))], roads)
                self.assertFalse(any(tiles[tile]['items'] & 0x4 for tile in ((21, 67), (21, 69))))
        self.assertEqual(list(trace)[-1], 'year-2105')
        picker = trace['choose-destination']
        target, = [element for element in picker['locations']['elements'] if element['id'] == 'construction-destination']
        self.assertEqual(target['tile_xy'], [22, 68])
        self.assertEqual(target['measurement'], 'camera-projected-tile')
        self.assertEqual(target['bounds'], [648, 324, 696, 348])
        self.assertEqual(trace['destination-assigned']['action'], {
            'control': 'construction-destination', 'input_viewport_point': [672, 336],
            'input_target_bounds': target['bounds'],
        })

    def test_original_tube_to_builds_roads_and_tubes_on_two_bare_tiles(self):
        output = self.outputs['gaian-former-construct-tube-to']
        trace = {point['phase']: point for point in output['trace']}
        known = (
            ('choose-destination', [20, 68], 0, 0, 0, [0, 0]),
            ('destination-assigned', [20, 68], 28, 0, 3, [4, 0]),
            ('year-2103', [20, 68], 28, 2, 3, [4, 0]),
            ('year-2104', [20, 68], 28, 4, 3, [4, 0]),
            ('year-2105', [20, 68], 28, 0, 3, [12, 0]),
            ('year-2106', [22, 68], 28, 0, 3, [12, 0]),
            ('year-2107', [22, 68], 28, 0, 3, [12, 4]),
            ('year-2108', [22, 68], 28, 2, 3, [12, 4]),
            ('year-2109', [22, 68], 28, 4, 3, [12, 4]),
            ('year-2110', [22, 68], 28, 0, 3, [12, 12]),
            ('year-2111', [22, 68], 0, 0, 0, [12, 12]),
        )
        for phase, xy, order, work, spent, improvements in known:
            with self.subTest(phase=phase):
                point = trace[phase]
                actor = point['worker']
                self.assertEqual([actor['x'], actor['y']], xy)
                self.assertEqual((actor['order_code'], actor['work'], actor['movement_spent']), (order, work, spent))
                self.assertEqual(point['first_waypoint'], [-1, -1] if phase == 'choose-destination' else [22, 68])
                tiles = {(tile['x'], tile['y']): tile for tile in point['route_tiles']}
                self.assertEqual([tiles[tile]['items'] & 0xC for tile in ((20, 68), (22, 68))], improvements)
                self.assertFalse(any(tiles[tile]['items'] & 0xC for tile in ((21, 67), (21, 69))))
        self.assertEqual(list(trace)[-1], 'year-2111')

    def test_index_links_original_inputs_to_preceding_controls(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch) / 'state_trace' / 'observations'
            directory.mkdir(parents=True)
            for group in self.archives:
                source = archive_path(group)
                (directory / source.name).symlink_to(source)
            indexed = list(locations(Path(scratch), ('point', 'rectangle')))
        rows = {(row['case'], row['pointer']): row for row in indexed}
        self.assertEqual({tuple(row['viewport_size']) for row in indexed if row['space'] == VIEWPORT_SPACE},
                         {tuple(VIEWPORT)})
        for case, output in self.outputs.items():
            trace = output['trace']
            expected = [(trace[i - 1]['phase'], action['control'], action['input_viewport_point'], action['input_target_bounds'])
                        for i, stage in enumerate(trace) if 'input_viewport_point' in (action := stage.get('action', {}))]
            clicks = [row for row in indexed if row['case'] == case and row['pointer'].endswith('/action/input_viewport_point')]
            self.assertEqual(len(clicks), len(expected))
            self.assertTrue(expected)
            for row, (phase, control, xy, box) in zip(clicks, expected, strict=True):
                with self.subTest(case=case, phase=phase, control=control):
                    self.assertEqual((row['checkpoint'], row['control_id'], row['point']), (phase, control, xy))
                    self.assertEqual((row['space'], row['viewport_size']), (VIEWPORT_SPACE, VIEWPORT))
                    target = rows[case, row['control_pointer']]
                    self.assertEqual((target['checkpoint'], target['space'], target['bounds']), (phase, VIEWPORT_SPACE, box))
                    x, y = xy
                    left, top, right, bottom = box
                    self.assertTrue(left <= x < right and top <= y < bottom)


class OriginalFormerRelatedLocationTests(unittest.TestCase):
    def index_archive(self, source):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch) / source.parent.parent.name / 'observations'
            directory.mkdir(parents=True)
            (directory / source.name).symlink_to(source)
            rows = list(locations(Path(scratch), ('point', 'rectangle')))
        return {(row['case'], row['pointer']): row for row in rows}

    def assert_indexed_click(self, rows, case, pointer, xy, control, phase, bounds):
        row = rows[case, pointer]
        self.assertEqual((row['point'], row['control_id'], row['checkpoint']), (xy, control, phase))
        self.assertEqual((row['space'], row['viewport_size']), (VIEWPORT_SPACE, VIEWPORT))
        target = rows[case, row['control_pointer']]
        self.assertEqual((target['bounds'], target['checkpoint'], target['space']), (bounds, phase, VIEWPORT_SPACE))

    def test_automation_clicks_link_to_previous_original_controls(self):
        source = archive_path('gaian-former-automation')
        indexed = self.index_archive(source)
        for i, observation in enumerate(read_json(source)['observations']):
            trace = observation['output']['trace']
            case = observation['id']
            checked = 0
            for j, stage in enumerate(trace):
                action = stage.get('action', {})
                if 'input_viewport_point' not in action:
                    continue
                checked += 1
                self.assert_indexed_click(indexed, case, f'/observations/{i}/output/trace/{j}/action/input_viewport_point',
                                          action['input_viewport_point'], action['control'], trace[j - 1]['phase'],
                                          action['input_target_bounds'])
            self.assertGreaterEqual(checked, 3)

    def test_height_quotes_and_research_clicks_link_to_previous_original_controls(self):
        for action in ('raise', 'lower', 'level'):
            source = archive_path(f'land-former-height-{action}')
            indexed = self.index_archive(source)
            observation, = read_json(source)['observations']
            case, trace = observation['id'], observation['output']['trace']
            checked = set()
            for i, stage in enumerate(trace):
                receipt = stage.get('input') or {}
                control = receipt.get('source_element')
                if not i or not control or 'click_viewport_point' not in receipt:
                    continue
                previous = trace[i - 1]
                elements = [element for element in previous['locations']['elements'] if element['id'] == control]
                if not elements:
                    continue
                element, = elements
                checked.add(control)
                self.assert_indexed_click(indexed, case, f'/observations/0/output/trace/{i}/input/click_viewport_point',
                                          receipt['click_viewport_point'], control, previous['id'], element['bounds'])
            required = {'terraform-header', 'work-command'}
            if action != 'level':
                required.update(('expend', 'quote-ok', 'breakthrough-ok', 'research-ok', 'monument-control'))
            self.assertTrue(required.issubset(checked), (action, required - checked))

    def test_sea_former_clicks_link_to_original_controls_in_their_source_frames(self):
        for action in ('sea-fungus', 'sea-floor-raise'):
            with self.subTest(action=action):
                source = ROOT / 'ui' / 'observations' / f'smacx-gog-2.0-design-workshop-{action}.json'
                indexed = self.index_archive(source)
                observation, = read_json(source)['observations']
                case = observation['id']
                checked = 0
                for i, stage in enumerate(observation['output']['trace']):
                    receipt = stage.get('input') or {}
                    if 'click_viewport_point' not in receipt:
                        continue
                    control = receipt['control']
                    element, = [element for element in stage['locations']['elements'] if element['id'] == control]
                    self.assert_indexed_click(indexed, case, f'/observations/0/output/trace/{i}/input/click_viewport_point',
                                              receipt['click_viewport_point'], control, stage['id'], element['bounds'])
                    checked += 1
                self.assertGreaterEqual(checked, 4)
