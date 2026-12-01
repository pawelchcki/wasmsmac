import copy
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import retirement_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'retirement-campaign-observations'
               / 'citizen-gaian-my2600.json')


class RetirementCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = record.read(OBSERVATION)

    def setUp(self):
        self.observed = copy.deepcopy(self.original)

    def stage(self, identity):
        return next(stage for stage in self.observed['route'] if stage['id'] == identity)

    def paint(self, stage, identity):
        return next(elt for elt in self.stage(stage)['paint'] if elt['id'] == identity)

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            record.validate(self.observed)

    def test_asset_free_normalized_original(self):
        record.validate(self.observed)

    def test_warning_keeps_actual_date_and_paint(self):
        self.paint('warning', 'notice-2')['label'] = 'GAME WILL END IN M.Y. 2580'
        self.reject('mandatory retirement notice')

    def test_retirement_first_actual_ok(self):
        self.paint('retirement', 'notice-4')['bounds'][1] -= 40
        self.reject('mandatory retirement notice')

    def test_primary_calendar_stops_before_choice(self):
        self.observed['primary_calendar']['last_settled_year'] = 2600
        self.reject('pre-retirement and continuation calendars')

    def test_original_continuation_native_calendar(self):
        self.observed['continuation_calendar']['post_retirement_turn_count'] += 1
        self.reject('pre-retirement and continuation calendars')

    def test_original_score_components(self):
        self.paint('score', 'value-1')['label'] = '+20'
        self.reject('retirement score rows')

    def test_original_score_value_and_location(self):
        self.paint('score', 'value-4')['bounds'][0] = 800
        self.reject('retirement score rows')

    def test_original_archives_rating(self):
        self.paint('archives', 'rating')['label'] = 'ALPHA CENTAURI RATING: 2%'
        self.reject('Archives rating')

    def test_original_highest_score_year(self):
        self.paint('highest-score', 'rank-2')['label'] = '1% M.Y.2599'
        self.reject('highest score entry')

    def test_replay_is_presentation_only(self):
        self.stage('replay-final')['world'] = self.stage('retirement')['world']
        self.reject('replay is not a settled campaign world')

    def test_replay_dates_and_readback_boundary(self):
        self.stage('replay-final')['replay']['native_reader_diagnostic'] = 'complete'
        self.reject('Replay paint or readback boundary')

    def test_all_seven_faction_slots_survive_in_terminal_observation(self):
        world = self.observed['worlds'][self.stage('retirement')['world']]
        world['native']['players'].pop(2)
        self.reject('seven faction identities')

    def test_actor_locations_including_rivals(self):
        world = self.observed['worlds'][self.stage('one-extra-turn-saved')['world']]
        world['entity_locations']['units'].pop(50)
        self.reject('actor location census')

    def test_measured_default_focus_and_changed_wait_focus(self):
        self.paint('choose-wait', 'choice-1')['selected'] = False
        self.reject('Game Over continuation focus')

    def test_same_year_return_clears_modal(self):
        self.stage('map-resumed')['native']['modal_flag'] = 1
        self.reject('stage clock, native modal or census')

    def test_keep_seals_distinct(self):
        self.observed['provenance']['sealed_manifest_sha256']['retirement-continuation-seal'] = 'b' * 64
        self.reject('retirement source provenance')

    def test_preserve_exact_one_turn_after_end(self):
        self.observed['original_inputs'].append({'index': 1455, 'action': 'turn-complete', 'native_year': 2601, 'point': [890, 584]})
        self.reject('single continuation input sequence')

    def test_post_retirement_save_hash(self):
        self.observed['source_saves'][-1]['sha256'] = 'a' * 64
        self.reject('Save Game receipts')

    def test_locations_keep_painted_replay_apart_from_live_actor_points(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'state_trace' / OBSERVATION.parent.name
            source.mkdir(parents=True)
            (source / OBSERVATION.name).symlink_to(OBSERVATION.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        replay = [row for row in rows if row['checkpoint'] == 'replay-final']
        self.assertEqual(len([row for row in replay if '/layers/' in row['pointer']]), 4)
        self.assertTrue(all(row['space'] == VIEWPORT_SPACE for row in replay))
        click, = [row for row in replay if row['kind'] == 'point']
        self.assertEqual(click['point'], [512, 671])
        archives_close, = [row for row in rows if row['checkpoint'] == 'archives' and row['kind'] == 'point'
                           and row['space'] == VIEWPORT_SPACE]
        self.assertEqual(archives_close['point'], [827, 659])
        self.assertFalse(any(row['checkpoint'] == 'highest-score' and row['kind'] == 'point'
                             and row['space'] == VIEWPORT_SPACE for row in rows))
        returned = [row for row in rows if row['checkpoint'] == 'map-resumed' and row['space'] == MAP_TILE]
        self.assertEqual(len(returned), 113)
        self.assertEqual({row['actor']['owner_slot'] for row in returned}, {0, 1, 2, 7})
        wait, = [row for row in rows if row['checkpoint'] == 'choose-wait'
                 and row['label'] == 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...']
        self.assertEqual((wait['space'], wait['bounds'], wait['viewport_size'], wait['element_state']),
                         (VIEWPORT_SPACE, [183, 442, 838, 462], [1024, 768], {'selected': True}))


if __name__ == '__main__':
    unittest.main()
