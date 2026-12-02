"""Verify native Classic colony positions and turn-80/90 original save cadence."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-reload-turn-070'
CASE = 'classic-rival-colony-cadence-reload-turn-090'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


class ClassicRivalColonyTurn090Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_save_and_original_load_controls(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2171]
        for field in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
            self.assertEqual(previous[field], current[field])
        source = self.record['provenance']['restart_source']
        receipt = self.parent['original_save_receipts'][-1]
        self.assertEqual((receipt['file'], receipt['year']), ('RIVALGNU.SAV', 2171))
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
        self.assertEqual(confirms['mission_year']['label'], 'MISSION YEAR 2171')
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
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2171, 90, 90))
        self.assertEqual(list(self.turns), list(range(2171, 2192)))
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
        self.assertEqual(turns, list(range(2171, 2191)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], [10, 20, 30, 40, 50, 60, 70])
        self.assertEqual(receipts[-1], self.parent['original_save_receipts'][-1])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2181, 2191),
                                       ('RIVALHEN.SAV', 'RIVALJAY.SAV'), strict=True):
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

    def test_original_perihelion_award_and_monument_controls(self):
        stages = ('my2190-advance', 'my2190-advance-after-planetologist-hercules-perihelion',
                  'my2190-secrets-of-human-brain-monument', 'my2190-secrets-of-human-brain-gallery')
        views = [self.checkpoints[stage]['observed_elements'] for stage in stages]
        self.assertIn('PERIHELION', views[0]['message'][0]['label'])
        self.assertIn('NEXT 20 YEARS', views[0]['message'][1]['label'])
        self.assertEqual(views[1]['technology'], {'label': 'SECRETS OF THE HUMAN BRAIN', 'bounds': [301, 136, 723, 167]})
        self.assertIn('M.Y. 2123', views[2]['caption'][1]['label'])
        self.assertEqual(views[3]['view'], 'monument-gallery')
        measured = (('OK', [182, 422, 840, 442]), ('OK', [252, 649, 772, 669]),
                    ('BACK', [824, 747, 1024, 768]), ('CLOSE', [824, 747, 1024, 768]))
        following = (*stages[1:], self.turns[2190]['checkpoint'])
        for stage, action, to in zip(stages, measured, following, strict=True):
            recorded = self.actions[stage]
            self.assertEqual((recorded['label'], recorded['bounds'], recorded['to']), (*action, to))
        self.assertEqual(self.record['incoming_channel_checkpoints'], [])

    def test_original_city_census_transitions_and_later_units(self):
        added, removed = [], []
        for year in range(2172, 2192):
            before, after = (cities(self.turns[n]) for n in (year - 1, year))
            for site in sorted(after.keys() - before.keys()):
                city = after[site]
                added.append((year, site, city['owner'], city['name'], city['project'], city['minerals']))
            for site in sorted(before.keys() - after.keys()):
                removed.append((year, site, before[site]['name']))
        self.assertEqual(added, [
            (2179, (57, 41), 4, 'Morgan Distribution', 258, 0),
            (2180, (10, 56), 6, 'The Glory of God', 386, 10),
            (2184, (49, 45), 4, 'Morgan Robotics', 258, 0),
            (2185, (7, 61), 5, 'Ironholm', 324, 10),
            (2191, (66, 34), 2, 'Great Collective', 130, 10),
        ])
        self.assertEqual(removed, [(2179, (49, 45), 'Morgan Collections'), (2185, (49, 45), 'Morgan Robotics')])
        for year, expected in ((2184, (1, 258, 25)), (2185, (1, 0, 2)), (2191, (2, 0, 13))):
            city = cities(self.turns[year])[(57, 41)]
            self.assertEqual((city['population'], city['project'], city['minerals']), expected)
            self.assertEqual(city['waiting'], [])
        for year, expected in ((2184, []), (2185, [[57, 41]]), (2191, [[57, 41]])):
            units = [row['tile'] for row in self.turns[year]['all_factions'][3]['units']
                     if row['prototype'] == 258 and row['home'] == 14]
            self.assertEqual(units, expected)
        for year, expected in ((2176, []), (2177, [[9, 53]]), (2178, [[9, 55]]),
                               (2179, [[10, 56]]), (2180, [])):
            pods = [row['tile'] for row in self.turns[year]['all_factions'][5]['units']
                    if row['prototype'] == 0 and row['home'] == 7]
            self.assertEqual(pods, expected)

    def test_first_native_city_and_all_measured_original_location_records(self):
        initial = cities(self.turns[2171])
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
