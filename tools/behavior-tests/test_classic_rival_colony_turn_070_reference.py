"""Verify native Classic colony positions and turn-60/70 original save cadence."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-reload-turn-050'
CASE = 'classic-rival-colony-cadence-reload-turn-070'
STOPPED = 'classic-rival-colony-cadence-reload-stopped-turn-060'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


class ClassicRivalColonyTurn070Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.stopped = read_json(RECORDS / f'{STOPPED}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_save_and_original_load_controls(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2151]
        for field in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
            self.assertEqual(previous[field], current[field])
        source = self.record['provenance']['restart_source']
        receipt = self.parent['original_save_receipts'][-1]
        self.assertEqual((receipt['file'], receipt['year']), ('RIVALEMU.SAV', 2151))
        self.assertEqual(source['source_save_sha256'], receipt['sha256'])
        self.assertEqual(source['parent_trace_sha256'], self.parent['provenance']['raw_capture_sha256'])
        self.assertEqual(source['save_byte_count'], receipt['size'])
        self.assertEqual(source['source_world_sha256'], receipt['before_native_sha256'])
        self.assertEqual(source['source_world_sha256'], current['provenance']['native_world_sha256'])
        for flag in ('embedded_dest_absent_before_shadow', 'embedded_parent_resolves_to_new_private_game',
                     'owner_private_directory', 'different_source_destination_inode'):
            self.assertTrue(source[flag])
        overlap = self.record['source_native_overlap']
        self.assertTrue(overlap['parent_source_preserved'] and overlap['equal_all_native_fields'])
        self.assertEqual(overlap['native_changed_groups'], [])
        self.assertEqual(overlap['source_sha256'], overlap['loaded_sha256'])
        selector = self.checkpoints['reload-selector']['observed_elements']
        self.assertEqual(selector['filename_field']['label'], receipt['file'])
        self.assertEqual([row['label'] for row in selector['rows'] if row['selected']], [receipt['file']])
        confirms = self.checkpoints['reload-confirm-year']['observed_elements']
        self.assertEqual(confirms['mission_year']['label'], 'MISSION YEAR 2151')
        self.assertEqual(confirms['ok']['bounds'], [206, 468, 508, 488])
        load = self.record['load_inputs']
        self.assertEqual(load[-1]['to'], current['checkpoint'])
        self.assertEqual(load[-1]['bounds'], confirms['ok']['bounds'])
        for action in load:
            self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_all_seven_factions_and_original_turn_timing_at_each_settlement(self):
        self.assertEqual(self.record['observation_mode'], 'one-consecutive-original-campaign')
        source = self.record['provenance']
        self.assertEqual(source['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(source['viewport'], VIEWPORT)
        self.assertEqual(source['map_dimensions'], [80, 80])
        for key in ('assets_sha256', 'adapter_sha256', 'projector_sha256', 'raw_capture_sha256',
                    'predeclared_scope_sha256'):
            self.assertTrue(digest(source[key]), key)
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2151, 70, 70))
        self.assertEqual(list(self.turns), list(range(2151, 2172)))
        for year, turn in self.turns.items():
            with self.subTest(year=year):
                self.assertEqual(turn['completed_ordinary_turns'], year - 2101)
                self.assertEqual([row['slot'] for row in turn['all_factions']], list(range(1, 8)))
                self.assertTrue(digest(turn['tile_sample_sha256']))
                for faction in turn['all_factions'] + [{'slot': 0, 'units': turn['neutral_units'], 'cities': []}]:
                    for row in faction['cities'] + faction['units']:
                        x, y = row['tile']
                        self.assertEqual(row['owner'], faction['slot'])
                        self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
                        self.assertEqual(row['tile_offset_bytes'], 44 * (40 * y + x // 2))
                fields = self.checkpoints[turn['checkpoint']]
                self.assertEqual(fields['year'], year)
                self.assertEqual(fields['observed_elements']['view'], 'map')
                self.assertEqual(fields['observed_elements']['turn_complete']['bounds'], TURN_COMPLETE)
                self.assertEqual(fields['native_world_sha256'], turn['provenance']['native_world_sha256'])
        turns = [self.checkpoints[action['from']]['year'] for action in self.actions.values()
                 if action['label'] == 'TURN COMPLETE']
        self.assertEqual(turns, list(range(2151, 2171)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], [10, 20, 30, 40, 50])
        self.assertEqual(receipts[-1], self.parent['original_save_receipts'][-1])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2161, 2171),
                                       ('RIVALFOX.SAV', 'RIVALGNU.SAV'), strict=True):
            self.assertEqual((receipt['turns'], receipt['year'], receipt['file']), (year - 2101, year, name))
            self.assertGreater(receipt['size'], 4096)
            self.assertTrue(digest(receipt['sha256']))
            self.assertEqual(receipt['prior_saves_preserved'], prior)
            self.assertEqual(receipt['observed_game_relative_path'].casefold(), f'saves/{name.casefold()}')
            stage = self.turns[year]['checkpoint']
            selector, typed, returned = (f'my{year}-{end}' for end in ('save-selector', 'save-typed', 'after-save'))
            self.assertEqual((self.actions[stage]['key'], self.actions[stage]['to']), ('ctrl+s', selector))
            self.assertEqual((self.actions[selector]['key'], self.actions[selector]['to']), (name, typed))
            self.assertEqual((self.actions[typed]['label'], self.actions[typed]['to']), ('OK', returned))
            self.assertEqual(receipt['save_input_from'], typed)
            for boundary in (stage, selector, typed, returned):
                self.assertEqual(self.checkpoints[boundary]['native_world_sha256'], receipt['before_native_sha256'])
            paint = self.checkpoints[selector]['observed_elements']
            self.assertEqual(paint['filename']['bounds'], [362, 476, 662, 496])
            self.assertEqual(paint['ok']['bounds'], [364, 502, 510, 522])
            prior[name] = receipt['sha256']

    def test_stopped_selected_field_variant_and_different_native_city_projects(self):
        stopped = self.stopped
        self.assertEqual(stopped['outcome'], 'unresolved-original-interruption')
        self.assertEqual([row['year'] for row in stopped['settled_turns']], list(range(2151, 2162)))
        self.assertEqual(stopped['original_save_receipts'], [])
        receipt, = stopped['save_failures']
        self.assertEqual((receipt['turns'], receipt['measured_selector'], receipt['file_copied']), (60, True, False))
        boundary = stopped['unconfirmed_t60_selector']
        self.assertFalse(boundary['confirmed'])
        self.assertEqual(boundary['caret_difference_bounds'], [455, 479, 456, 493])
        self.assertEqual(boundary['unchanged_original_selection_excluding_caret_bounds'], [366, 479, 455, 493])
        self.assertEqual(stopped['human_measured_geometry'][-1]['checkpoint'], 'my2161-save-selector')
        self.assertFalse(any(row['from'] == 'my2161-save-selector' for row in stopped['actual_inputs']))
        compared = {row['pointer'].rsplit('/', 1)[-1]: row for row in campaign_locations(ROOT, ('rectangle',))
                    if row['case'] == STOPPED and row['pointer'].startswith('/unconfirmed_t60_selector/')}
        self.assertEqual(set(compared), {'caret_difference_bounds', 'unchanged_original_selection_excluding_caret_bounds'})
        for field, rectangle in compared.items():
            self.assertEqual(rectangle['bounds'], boundary[field])
            self.assertEqual(rectangle['viewport_sha256'], boundary['original_frame_sha256'])
            self.assertEqual(rectangle['comparison_viewport_sha256'], boundary['pretyping_frame_sha256'])
            self.assertEqual(rectangle['source_receipt_sha256'], boundary['native_pending_receipt_sha256'])
            self.assertNotIn('control_pointer', rectangle)
        self.assertEqual(stopped['source_native_overlap'], self.record['source_native_overlap'])
        self.assertEqual(stopped['source_save_receipts'], self.record['source_save_receipts'])
        first, retry = (run['first_new_rival_sites'][0] for run in (stopped, self.record))
        expected = (('Plasma Garrison', 258), ('Synthmetal Sentinels', 256))
        for entry, (design, project) in zip((first, retry), expected, strict=True):
            site = entry['site']
            self.assertEqual((entry['year'], site['x'], site['y'], site['owner'], site['name']),
                             (2159, 46, 38, 4, 'Morgan Studios'))
            self.assertEqual((site['population'], site['minerals'], site['project_design'], site['project']),
                             (1, 10, design, project))
        self.assertNotEqual(stopped['settled_turns'][-1]['provenance']['native_world_sha256'],
                            self.turns[2161]['provenance']['native_world_sha256'])

    def test_actual_recycling_tanks_notice_and_proceed_controls(self):
        previous, focused = ('my2163-operations-notice-before-proceed', 'my2163-advance')
        a, b = (self.checkpoints[name]['observed_elements'] for name in (previous, focused))
        self.assertIn('RECYCLING TANKS', a['message']['label'])
        for view, expected in ((a, 'ZOOM TO BASE CONTROL'), (b, 'PROCEED')):
            self.assertEqual([row['label'] for row in view['choices'] if row['selected']], [expected])
        for stage, label, bounds, target in (
                (previous, 'PROCEED', [183, 442, 838, 462], focused),
                (focused, 'OK', [514, 472, 838, 492], self.turns[2163]['checkpoint'])):
            action = self.actions[stage]
            self.assertEqual((action['label'], action['bounds'], action['to']), (label, bounds, target))
            self.assertTrue(contains(bounds, action['input_viewport_point']))

    def test_original_research_paint_and_default_no_follow_up(self):
        award, proposal = ('my2168-advance', 'my2168-advance-after-research-breakthrough')
        first, second = (self.checkpoints[name]['observed_elements'] for name in (award, proposal))
        self.assertEqual(first['technology'], {'label': 'DOCTRINE: MOBILITY', 'bounds': [382, 136, 645, 175]})
        self.assertEqual([row['label'] for row in second['choices'] if row['selected']], ['NO.'])
        for stage, bounds, target in ((award, [252, 649, 772, 669], proposal),
                                      (proposal, [182, 392, 839, 412], self.turns[2168]['checkpoint'])):
            action = self.actions[stage]
            self.assertEqual((action['label'], action['bounds'], action['to']), ('OK', bounds, target))
            self.assertTrue(contains(bounds, action['input_viewport_point']))

    def test_original_city_sites_growth_and_home_roster_change(self):
        changes = []
        for year in range(2152, 2172):
            previous, current = (cities(self.turns[key]) for key in (year - 1, year))
            for site in sorted(current.keys() - previous.keys()):
                city = current[site]
                self.assertEqual((city['population'], city['minerals'], city['waiting']), (1, 10, []))
                changes.append((year, site, city['owner'], city['name'], city['project']))
        self.assertEqual(changes, [
            (2159, (46, 38), 4, 'Morgan Studios', 256),
            (2165, (78, 60), 6, 'The Hand of God', 2),
            (2167, (70, 30), 2, 'Fecundity Tower', 130),
        ])
        for year, observed in ((2159, (2, -27, 37)), (2160, (3, 385, 39)), (2161, (3, 385, 16)),
                               (2171, (3, 0, 21))):
            city = cities(self.turns[year])[(9, 51)]
            self.assertEqual((city['population'], city['project'], city['minerals']), observed)
        for year, expected in ((2160, []), (2161, [[10, 48]])):
            positions = [actor['tile'] for actor in self.turns[year]['all_factions'][5]['units']
                         if actor['home'] == 7 and actor['prototype'] == 385]
            self.assertEqual(positions, expected)
        for year, project, stock, design in ((2164, -3, 0, 256), (2169, -3, 2, 258), (2171, -3, 4, 258)):
            city = cities(self.turns[year])[(46, 38)]
            self.assertEqual((city['owner'], city['population'], city['project'], city['minerals']), (4, 1, project, stock))
            garrison, = [actor for actor in self.turns[year]['all_factions'][3]['units']
                         if actor['home'] == 12 and actor['tile'] == [46, 38]]
            self.assertEqual(garrison['prototype'], design)

    def test_first_native_city_and_all_measured_original_location_records(self):
        initial = cities(self.turns[2151])
        first = self.record['first_new_rival_sites']
        newly_seen = [(year, {tile: row for tile, row in cities(turn).items()
                             if tile not in initial and row['owner'] != 1})
                      for year, turn in self.turns.items()]
        first_settlement = next(((year, rows) for year, rows in newly_seen if rows), None)
        self.assertEqual(bool(first), bool(first_settlement))
        indexed = [row for row in campaign_locations(ROOT, ('rectangle', 'point')) if row['case'] == CASE]
        if first_settlement:
            year, rows = first_settlement
            self.assertEqual(year, first[0]['year'])
            self.assertEqual(set(rows), {(entry['site']['x'], entry['site']['y']) for entry in first})
            for item in self.record['followed_cities']:
                world = cities(self.turns[item['year']])
                for city in item['cities']:
                    tile = (city['x'], city['y'])
                    self.assertEqual(world[tile]['population'], city['population'])
                    self.assertEqual(world[tile]['project'], city['project'])
                    self.assertEqual(world[tile]['owner'], city['owner'])
                    self.assertTrue(any(row['space'] == MAP_TILE and row['checkpoint'] == f"MY{item['year']}" and
                                        row['point'] == list(tile) and row['actor']['kind'] == 'base' for row in indexed))
        for receipt in self.record['original_save_receipts']:
            stage = receipt['save_input_from']
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == self.actions[stage]['bounds'] for row in indexed))
