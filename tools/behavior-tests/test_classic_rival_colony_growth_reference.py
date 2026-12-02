"""Check stock Classic colony observations and their original Save/Load boundary."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
ORIGIN = 'classic-rival-colony-cadence-origin-turn-020'
FOUND = 'classic-rival-colony-cadence-reload-founding-turn-030'
RESUME = 'classic-rival-colony-cadence-reload-save-turn-030'
CAMPAIGNS = ROOT / 'state_trace' / 'original-campaign-observations'
VIEWPORT = [1024, 768]
TURN = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


def positions(turn):
    for player in turn['all_factions']:
        for row in player['cities'] + player['units']:
            yield player['slot'], row
    for row in turn['neutral_units']:
        yield 0, row


def checkpoints(run):
    return {row['checkpoint']: row for row in run['human_measured_geometry']}


def actual_inputs(run):
    return {row['from']: row for row in run['actual_inputs']}


def settlement(run, year):
    turn, = (turn for turn in run['settled_turns'] if turn['year'] == year)
    return turn


class ClassicRivalColonyGrowthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.origin, cls.found, cls.resumed = (read_json(CAMPAIGNS / f'{case}.json') for case in (ORIGIN, FOUND, RESUME))

    def test_calendar_boundaries_and_original_native_locations_in_both_processes(self):
        for run, first, last in ((self.origin, 2101, 2123), (self.found, 2121, 2131), (self.resumed, 2121, 2131)):
            self.assertEqual(run['observation_mode'], 'one-consecutive-original-campaign')
            source = run['provenance']
            self.assertEqual(source['executable_sha256'], CLASSIC_SHA256)
            self.assertEqual(source['viewport'], VIEWPORT)
            self.assertEqual(source['map_dimensions'], [80, 80])
            for key in ('assets_sha256', 'adapter_sha256', 'projector_sha256', 'raw_capture_sha256',
                        'predeclared_scope_sha256'):
                self.assertTrue(digest(source[key]), key)
            self.assertEqual((run['first_year'], run['settled_ordinary_turns']), (first, last - 2101))
            self.assertEqual(run['turn_limit'], 30)
            self.assertEqual([turn['year'] for turn in run['settled_turns']], list(range(first, last + 1)))
            by_stage = checkpoints(run)
            for turn in run['settled_turns']:
                with self.subTest(epoch=first, year=turn['year']):
                    self.assertEqual(turn['completed_ordinary_turns'], turn['year'] - 2101)
                    self.assertEqual([player['slot'] for player in turn['all_factions']], list(range(1, 8)))
                    self.assertTrue(digest(turn['tile_sample_sha256']))
                    for owner, row in positions(turn):
                        x, y = row['tile']
                        self.assertEqual(row['owner'], owner)
                        self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
                        self.assertEqual(row['tile_offset_bytes'], 44 * (40 * y + x // 2))
                    checkpoint = by_stage[turn['checkpoint']]
                    self.assertEqual(checkpoint['year'], turn['year'])
                    self.assertEqual(checkpoint['observed_elements']['view'], 'map')
                    self.assertEqual(turn['provenance'], {key: checkpoint[key] for key in
                                     ('frame_sha256', 'native_world_sha256')})

    def test_real_original_turn_controls_and_pending_alert_acknowledgment(self):
        for run, first, last in ((self.origin, 2101, 2123), (self.found, 2121, 2130), (self.resumed, 2121, 2130)):
            by_stage = checkpoints(run)
            actions = actual_inputs(run)
            round_years = []
            order = [stage for stage in by_stage if not stage.startswith('reload-')]
            self.assertEqual(len(actions), len(order) - 1)
            for before, after in zip(order, order[1:]):
                action = actions[before]
                self.assertEqual(action['to'], after)
                if 'input_viewport_point' in action:
                    self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                    self.assertTrue(contains(action['bounds'], action['input_viewport_point']))
                if action['label'] == 'TURN COMPLETE':
                    self.assertEqual(action['bounds'], TURN)
                    paint = by_stage[before]['observed_elements']
                    self.assertEqual(paint['turn_complete']['bounds'], TURN)
                    round_years.append(by_stage[before]['year'])
            self.assertEqual(round_years, list(range(first, last + 1)))
        self.assertEqual(self.origin['outcome'], 'unresolved-original-interruption')
        same_modal = 'my2124-advance'
        self.assertNotIn(same_modal, actual_inputs(self.origin))
        for run in (self.origin, self.found, self.resumed):
            view = checkpoints(run)[same_modal]['observed_elements']
            self.assertEqual(view['title']['label'], 'SECRETS OF THE HUMAN BRAIN')
            self.assertEqual(view['ok']['bounds'], [181, 342, 841, 362])
        resumed_action = actual_inputs(self.resumed)[same_modal]
        self.assertEqual((resumed_action['label'], resumed_action['to']), ('OK', 'my2124-advance-after-university-discovery'))

    def test_native_world_and_genuine_control_receipts_at_the_load_seam(self):
        before = settlement(self.origin, 2121)
        for run in (self.found, self.resumed):
            loaded = settlement(run, 2121)
            for key in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
                self.assertEqual(before[key], loaded[key])
            source = run['provenance']['restart_source']
            receipt = self.origin['original_save_receipts'][-1]
            self.assertEqual(source['source_save_sha256'], receipt['sha256'])
            self.assertEqual(source['parent_trace_sha256'], self.origin['provenance']['raw_capture_sha256'])
            self.assertEqual(source['source_world_sha256'], receipt['before_native_sha256'])
            self.assertEqual(source['save_byte_count'], receipt['size'])
            for key in ('embedded_dest_absent_before_shadow', 'embedded_parent_resolves_to_new_private_game',
                        'owner_private_directory', 'different_source_destination_inode'):
                self.assertTrue(source[key], key)
            overlap = run['source_native_overlap']
            self.assertTrue(overlap['parent_source_preserved'] and overlap['equal_all_native_fields'])
            self.assertEqual(overlap['native_changed_groups'], [])
            self.assertEqual(overlap['source_sha256'], overlap['loaded_sha256'])
            self.assertEqual(overlap['loaded_sha256'], loaded['provenance']['native_world_sha256'])
            self.assertEqual(run['source_save_receipts'], self.origin['original_save_receipts'])
            stages = checkpoints(run)
            title, selector, confirmation = (stages[stage]['observed_elements'] for stage in
                                             ('reload-title', 'reload-selector', 'reload-confirm-year'))
            self.assertIn('LOAD GAME', [row['label'] for row in title['buttons']])
            self.assertEqual(selector['filename_field']['label'], receipt['file'])
            self.assertEqual(confirmation['mission_year']['label'], 'MISSION YEAR 2121')
            self.assertEqual(confirmation['ok']['bounds'], [206, 468, 508, 488])
            self.assertEqual(confirmation['cancel']['bounds'], [514, 468, 816, 488])
            controls = run['load_inputs']
            self.assertEqual(controls[-1]['to'], loaded['checkpoint'])
            self.assertEqual(controls[-1]['bounds'], confirmation['ok']['bounds'])
            for action in controls:
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_all_three_actual_saves_match_native_boundaries_and_keep_earlier_files(self):
        prior = {}
        runs = (self.origin, self.origin, self.resumed)
        receipts = self.origin['original_save_receipts'] + self.resumed['original_save_receipts']
        names = ('RIVALEGA.SAV', 'RIVALBEE.SAV', 'RIVALCAT.SAV')
        for run in runs:
            self.assertEqual(run['save_failures'], [])
        for run, receipt, turns, name in zip(runs, receipts, (10, 20, 30), names, strict=True):
            actions, by_stage = actual_inputs(run), checkpoints(run)
            year = 2101 + turns
            self.assertEqual((receipt['turns'], receipt['year'], receipt['file']), (turns, year, name))
            self.assertEqual(receipt['observed_game_relative_path'].casefold(), f'saves/{name.casefold()}')
            self.assertGreater(receipt['size'], 4096)
            self.assertTrue(digest(receipt['sha256']))
            self.assertEqual(receipt['prior_saves_preserved'], prior)
            listing = ['..', 'AUTO', *sorted(prior)]
            focused = next(reversed(prior)) if prior else '..'
            prior[name] = receipt['sha256']
            original = settlement(run, year)['checkpoint']
            selector, typed, returned = (f'my{year}-{end}' for end in ('save-selector', 'save-typed', 'after-save'))
            self.assertEqual((actions[original]['key'], actions[original]['to']), ('ctrl+s', selector))
            self.assertEqual((actions[selector]['key'], actions[selector]['to']), (name, typed))
            self.assertEqual((actions[typed]['label'], actions[typed]['to']), ('OK', returned))
            self.assertEqual(receipt['save_input_from'], typed)
            selectors = [by_stage[stage]['observed_elements'] for stage in (selector, typed)]
            self.assertTrue(selectors[0]['filename']['selected'])
            self.assertFalse(selectors[1]['filename']['selected'])
            self.assertEqual(selectors[1]['filename']['expected_private_alias'], name)
            for view in selectors:
                self.assertEqual([entry['label'] for entry in view['entries']], listing)
                self.assertEqual([entry['label'] for entry in view['entries'] if entry['selected']], [focused])
                self.assertEqual(view['bounds'], [354, 154, 670, 546])
                self.assertEqual(view['ok']['bounds'], [364, 502, 510, 522])
                self.assertEqual(view['cancel']['bounds'], [513, 502, 660, 522])
            for checkpoint in (original, selector, typed, returned):
                self.assertEqual(by_stage[checkpoint]['native_world_sha256'], receipt['before_native_sha256'])

    def test_first_rival_site_and_production_occupancy_are_independently_indexed(self):
        first, = self.found['first_new_rival_sites']
        self.assertEqual((first['year'], first['stage']), (2131, 'my2131-advance'))
        site = first['site']
        self.assertEqual((site['name'], site['owner'], site['slot'], site['x'], site['y']),
                         ('Fecundity Tower', 2, 7, 5, 41))
        self.assertEqual((site['population'], site['project'], site['minerals'], site['waiting']), (1, 128, 10, []))
        for run in (self.found, self.resumed):
            previous = set(cities(run['settled_turns'][0]))
            for after in run['settled_turns'][1:]:
                current = cities(after)
                newcomers = {tile for tile, row in current.items() if row['owner'] != 1 and tile not in previous}
                self.assertEqual(newcomers, {(5, 41)} if run is self.found and after['year'] == 2131 else set())
                previous = set(current)
        follow, = self.found['followed_cities']
        self.assertEqual(follow, {'year': 2131, 'stage': 'my2131-advance', 'cities': [site]})
        self.assertEqual((self.resumed['first_new_rival_sites'], self.resumed['followed_cities']), ([], []))
        profiles = list(zip(self.found['settled_turns'], self.resumed['settled_turns'], strict=True))
        difference = next(left['year'] for left, right in profiles
                          if left['provenance']['native_world_sha256'] != right['provenance']['native_world_sha256'])
        self.assertEqual(difference, 2122)
        found_end, saved_end = (settlement(run, 2131) for run in (self.found, self.resumed))
        self.assertNotEqual(found_end['provenance']['native_world_sha256'], saved_end['provenance']['native_world_sha256'])

        def hive_pods(turn):
            return [row for row in turn['all_factions'][1]['units'] if row['prototype'] == 0]

        last, = hive_pods(settlement(self.found, 2130))
        self.assertEqual((last['home'], last['tile']), (1, [4, 40]))
        self.assertEqual(hive_pods(found_end), [])
        last, = hive_pods(saved_end)
        self.assertEqual((last['home'], last['tile']), (1, [3, 37]))
        self.assertEqual(self.found['original_save_receipts'], [])
        self.assertFalse(self.found['stopped_native_world']['save_confirmed'])
        self.assertNotIn('my2131-save-typed', actual_inputs(self.found))
        self.assertEqual(self.found['save_failures'][0]['file_copied'], False)
        indexed = [row for row in campaign_locations(ROOT, ('rectangle', 'point')) if row['case'] in (ORIGIN, FOUND, RESUME)]
        rects = {(row['case'], row['pointer']): row for row in indexed if row['kind'] == 'rectangle'}
        clicks = [row for row in indexed if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE]
        native = [row for row in indexed if row.get('actor')]
        self.assertEqual((len(rects), len(clicks), len(native)), (1690, 148, 1164))
        for original in clicks:
            control = rects[original['case'], original['control_pointer']]
            self.assertEqual(original['viewport_sha256'], control['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], original['point']))
        ordered = dict(zip((ORIGIN, FOUND, RESUME), (self.origin, self.found, self.resumed), strict=True))
        for row in native:
            turn = settlement(ordered[row['case']], int(row['checkpoint'].removeprefix('MY')))
            self.assertEqual(row['source_receipt_sha256'], turn['provenance']['native_world_sha256'])
        self.assertEqual(sorted(row['original_save_completed_turns'] for row in clicks if 'original_save_sha256' in row),
                         [10, 20, 30])
        for run, case in ((self.origin, ORIGIN), (self.resumed, RESUME)):
            for receipt in run['original_save_receipts']:
                stage = receipt['save_input_from']
                bounds = actual_inputs(run)[stage]['bounds']
                self.assertTrue(any(row['case'] == case and row['checkpoint'] == stage and
                                    row['space'] == VIEWPORT_SPACE and row['bounds'] == bounds for row in indexed))
        self.assertTrue(any(item['case'] == FOUND and item['checkpoint'] == 'MY2131' and
                            item['space'] == MAP_TILE and item['point'] == [5, 41] and
                            item['actor'] == {'kind': 'base', 'owner_slot': 2, 'native_slot': 7}
                            for item in indexed))
