import copy
from pathlib import Path
import unittest

from state_trace import university_elimination_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'university-elimination-campaign-observations'
               / 'citizen-gaian-university-elimination.json')


class UniversityEliminationCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def point(self, index):
        return self.observation['route'][index]

    def world(self, index):
        return self.observation['worlds'][self.point(index)['world']]

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def reject_university(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.university_state(self.observation['route'], self.observation['worlds'])

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_pending_stage(self):
        self.observation['route'].pop(1)
        self.reject('three-stage census')

    def test_native_clock_advances_after_notice(self):
        self.point(1)['native_turn'] = 361
        self.reject('stage, census or modality')

    def test_missing_eliminated_participant_row(self):
        self.world(2)['native']['players'].pop(2)
        self.reject('seven faction identities')

    def test_university_is_inactive_before_acknowledgment(self):
        self.world(1)['native']['players'][2]['alive'] = True
        self.reject_university('University alive flag')

    def test_last_university_city_transfers_before_acknowledgment(self):
        self.world(1)['native']['bases'][13]['owner'] = 3
        self.reject_university('final University city')

    def test_removed_university_actors(self):
        removed = next(unit for unit in self.world(0)['native']['units'] if unit['owner'] == 3)
        self.world(1)['native']['units'].append(removed)
        self.reject_university('University surviving actors')

    def test_new_owner_actor_compaction_boundary(self):
        current = next(unit for unit in self.world(2)['native']['units'] if [unit['x'], unit['y']] == [17, 1])
        current['runtime_id'] = 25
        self.reject_university('tile unit slots differ')

    def test_inactive_faction_research_holdings_recorded(self):
        self.world(2)['native']['players'][2]['owned_tech_ids'].pop()
        self.reject_university('retained technology ownership')

    def test_exact_painted_announcement(self):
        self.point(1)['paint'][0]['label'] = 'SOMETHING ELSE'
        self.reject('Security Chief notice paint')

    def test_exact_painted_button_geometry(self):
        self.point(1)['paint'][-1]['bounds'][1] += 1
        self.reject('Security Chief notice paint')

    def test_acknowledgment_point(self):
        self.observation['observed_turn']['acknowledgment']['point'] = [511, 431]
        self.reject('round or acknowledgment provenance')

    def test_actual_save_provenance(self):
        self.observation['terminal_save']['sha256'] = 'a' * 64
        self.reject('Save Game provenance')


if __name__ == '__main__':
    unittest.main()
