import copy
from pathlib import Path
import unittest

from state_trace import new_jerusalem_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'new-jerusalem-campaign-observations'
               / 'believer-new-jerusalem.json')


class NewJerusalemCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def row(self, year):
        return self.observation['primary'][year - record.YEARS[0]]

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_settled_year(self):
        self.observation['primary'].pop(1)
        self.reject('calendar is incomplete')

    def test_wrong_base_location(self):
        self.row(2377)['location']['tile'] = [11, 13]
        self.reject('city location or workforce')

    def test_census_missing_faction(self):
        world = self.observation['worlds'][self.row(2401)['world']]
        world['native']['players'].pop()
        self.reject('seven faction census')

    def test_missing_real_actors(self):
        world = self.observation['worlds'][self.row(2401)['world']]
        world['entity_locations']['units'].pop()
        self.reject('entity location roster')

    def test_unjustified_installation_date(self):
        self.observation['facility_live_readbacks'][0]['year'] = 2397
        self.reject('live facility dates')

    def test_hospital_queued_and_hab_installed_are_distinct(self):
        early, late = self.observation['facility_save_readbacks']
        early['facilities'][5]['installed_ids'] = late['facilities'][5]['installed_ids']
        self.reject('installed New Jerusalem facilities differ')

    def test_hologram_theatre_later_removal(self):
        row = next(point for point in self.observation['facility_live_readbacks'] if point['year'] == 2410)
        row['facilities'][5]['installed_ids'].insert(3, 11)
        self.reject('installed New Jerusalem facilities differ')

    def test_missing_other_city_facility_readback(self):
        self.observation['facility_live_readbacks'][0]['facilities'][4]['owner'] = 6
        self.reject('facility city ownership')

    def test_fresh_reload_preserves_relationships_and_resets_last_peer(self):
        self.observation['facility_save_readbacks'][1]['native_reload']['dialog_peer_slot_before_after'] = [7, 7]
        self.reject('fresh save equality or peer reset')

    def test_fresh_load_choice_geometry(self):
        self.observation['facility_save_readbacks'][1]['native_reload']['summary_controls'][0]['bounds'][0] += 1
        self.reject('fresh save painted controls')

    def test_save_source_bytes_bound_to_original(self):
        self.observation['facility_save_readbacks'][0]['source_save']['sha256'] = 'a' * 64
        self.reject('paired Save Game provenance')

    def test_queue_and_native_minerals_conflict(self):
        self.row(2397)['queue']['minerals'] = 77
        self.reject('queue disagrees with native project and stock')


if __name__ == '__main__':
    unittest.main()
