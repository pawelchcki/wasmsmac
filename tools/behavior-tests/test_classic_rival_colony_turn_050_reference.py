"""Verify native Classic colony positions and turn-40/50 original save cadence."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-reload-save-turn-030'
CASE = 'classic-rival-colony-cadence-reload-turn-050'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


class ClassicRivalColonyTurn050Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_save_and_original_load_controls(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2131]
        for field in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
            self.assertEqual(previous[field], current[field])
        source = self.record['provenance']['restart_source']
        receipt, = self.parent['original_save_receipts']
        self.assertEqual((receipt['file'], receipt['year']), ('RIVALCAT.SAV', 2131))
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
        self.assertEqual(confirms['mission_year']['label'], 'MISSION YEAR 2131')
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
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2131, 50, 50))
        self.assertEqual(list(self.turns), list(range(2131, 2152)))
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
        self.assertEqual(turns, list(range(2131, 2151)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], [10, 20, 30])
        self.assertEqual(receipts[-1], self.parent['original_save_receipts'][0])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2141, 2151),
                                       ('RIVALDOG.SAV', 'RIVALEMU.SAV'), strict=True):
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

    def test_measured_operations_proceed_and_monument_return(self):
        names = ('my2143-operations-notice-before-proceed', 'my2143-advance',
                 'my2143-first-facility-monument', 'my2143-first-facility-gallery')
        first, focused, monument, gallery = (self.checkpoints[name]['observed_elements'] for name in names)
        self.assertEqual([row['label'] for row in first['choices'] if row['selected']], ['ZOOM TO BASE CONTROL'])
        self.assertEqual([row['label'] for row in focused['choices'] if row['selected']], ['PROCEED'])
        self.assertIn('RECREATION COMMONS', first['message']['label'])
        self.assertIn('FIRST BASE FACILITY', monument['caption'][0]['label'])
        self.assertEqual(gallery['view'], 'monument-gallery')
        original = (('PROCEED', [183, 442, 838, 462]), ('OK', [514, 472, 838, 492]),
                    ('BACK', [824, 747, 1024, 768]), ('CLOSE', [824, 747, 1024, 768]))
        following = (*names[1:], self.turns[2143]['checkpoint'])
        for name, next_stage, (label, bounds) in zip(names, following, original, strict=True):
            action = self.actions[name]
            self.assertEqual((action['label'], action['bounds'], action['to']), (label, bounds, next_stage))
            self.assertTrue(contains(bounds, action['input_viewport_point']))

    def test_observed_colony_growth_and_owner_home_locations(self):
        expected = (
            (2133, 'From On High', 6, (9, 51), 2),
            (2135, 'Baikonur', 3, (50, 22), 192),
            (2136, 'Morgan Collections', 4, (49, 45), 256),
            (2139, 'U.N. Planetary Trust', 7, (12, 40), 448),
            (2146, 'Righteous Sentence', 6, (0, 54), 2),
        )
        observed = []
        for year in range(2132, 2152):
            before, after = (cities(self.turns[key]) for key in (year - 1, year))
            additions = after.keys() - before.keys()
            for point in sorted(additions):
                row = after[point]
                self.assertEqual((row['population'], row['minerals'], row['waiting']), (1, 10, []))
                observed.append((year, row['name'], row['owner'], point, row['project']))
        self.assertEqual(observed, list(expected))
        first_colony = (9, 51)
        states = {2133: (1, 2, 10), 2134: (1, 384, 11), 2139: (1, 384, 25), 2140: (1, -27, 1),
                  2144: (1, 1, 7), 2147: (2, 1, 13), 2151: (2, 1, 21)}
        for year, (population, project, minerals) in states.items():
            row = cities(self.turns[year])[first_colony]
            self.assertEqual((row['owner'], row['runtime_id'], row['population'], row['project'], row['minerals']),
                             (6, 7, population, project, minerals))
        for year, point in ((2131, [8, 52]), (2132, [9, 51]), (2133, None)):
            pods = [row['tile'] for row in self.turns[year]['all_factions'][5]['units']
                    if row['prototype'] == 0 and row['home'] == 5]
            self.assertEqual(pods, [point] if point else [])
        for year, positions in ((2139, []), (2140, [[10, 48]]), (2151, [[12, 38]])):
            relevant = [row['tile'] for row in self.turns[year]['all_factions'][5]['units']
                        if row['prototype'] == 384 and row['home'] == 7]
            self.assertEqual(relevant, positions)

    def test_first_native_city_and_all_measured_original_location_records(self):
        initial = cities(self.turns[2131])
        first = self.record['first_new_rival_sites']
        newly_seen = [(year, {tile: row for tile, row in cities(turn).items()
                             if tile not in initial and row['owner'] != 1})
                      for year, turn in self.turns.items()]
        first_settlement = next(((year, rows) for year, rows in newly_seen if rows), None)
        self.assertEqual(bool(first), bool(first_settlement))
        indexed = [row for row in campaign_locations(ROOT, ('rectangle', 'point')) if row['case'] == CASE]
        rects = {row['pointer']: row for row in indexed if row['kind'] == 'rectangle'}
        clicks = [row for row in indexed if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE]
        native = [row for row in indexed if row.get('actor')]
        self.assertEqual((len(rects), len(clicks), len(native)), (830, 70, 852))
        for original in clicks:
            control = rects[original['control_pointer']]
            self.assertEqual(control['viewport_sha256'], original['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], original['point']))
        self.assertEqual([row['original_save_completed_turns'] for row in clicks if 'original_save_sha256' in row],
                         [40, 50])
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
