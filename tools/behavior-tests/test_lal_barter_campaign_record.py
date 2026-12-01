import copy
from pathlib import Path
import unittest

from state_trace import lal_barter_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'lal-barter-campaign-observations'
               / 'citizen-gaian-lal-barter.json')


class LalBarterCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.document = copy.deepcopy(self.observed)

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.document)

    def test_original_normalized_record_without_original_assets(self):
        record.validate(self.document)

    def test_missing_original_stage(self):
        del self.document['route'][4]
        self.reject('checkpoint census')

    def test_misattributed_acquisition(self):
        self.document['next_settled_acquisition']['attribution'] = 'ordinary research'
        self.reject('barter attribution')

    def test_missing_research_followup_transition(self):
        self.document['later_owned_target']['technology']['target_after'] = 53
        self.reject('later research target')

    def test_trade_visibility_direction(self):
        tile = next(row for row in self.document['trade_visibility_changes'] if row[3] ^ row[2] == 128)
        tile[2] &= ~2
        tile[3] = tile[2] | 2
        self.reject('human and Peacekeeper visibility difference')

    def test_trade_visibility_location(self):
        self.document['trade_visibility_changes'][0][0] = 40
        self.reject('visibility or tile coordinate')

    def test_missing_native_faction(self):
        world = next(iter(self.document['worlds'].values()))
        del world['native']['players'][-1]
        self.reject('seven faction census')

    def test_wrong_native_actor_coordinate(self):
        world = next(iter(self.document['worlds'].values()))
        world['entity_locations']['units'][0]['tile'][0] += 2
        self.reject('actor tile or ownership')

    def test_wrong_focus(self):
        options = [row for row in self.document['route'][4]['paint'] if row['role'] == 'choice']
        options[0]['selected'], options[1]['selected'] = True, False
        self.reject('choice or focus')

    def test_tutorial_control_geometry(self):
        point = self.document['route'][7]
        point['paint'][0]['bounds'][1] += 1
        self.reject('painted OK')

    def test_tutorial_painted_content_present(self):
        self.document['route'][7]['paint'].pop()
        self.reject('painted text differs at commerce-tutorial')

    def test_capital_painted_value(self):
        elements = self.document['later_capital_commerce']['paint']
        entry = next(row for row in elements if row['id'] == 'peacekeeper-commerce')
        entry['label'] = 'PEACEKEEPERS: +1'
        self.reject('Commerce display')

    def test_source_save_provenance(self):
        self.document['source_save']['sha256'] = 'a' * 64
        self.reject('Save Game provenance')

    def test_treaty_after_settlement_status(self):
        self.document['next_settled_acquisition']['bilateral_status'][0] = record.TREATY_STATUS
        self.reject('barter attribution')


if __name__ == '__main__':
    unittest.main()
