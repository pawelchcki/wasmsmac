import copy
from pathlib import Path
import unittest

from state_trace import prometheus_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'prometheus-campaign-observations' / 'citizen-gaian-my2534.json')


class PrometheusCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = record.read(OBSERVATION)

    def setUp(self):
        self.observed = copy.deepcopy(self.original)

    def validation_fails(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            record.validate(self.observed)

    def world(self, index):
        return self.observed['worlds'][self.observed['route'][index]['world']]

    def population_fails(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            record.verify_populations([self.world(index) for index in range(4)])

    def test_asset_free_normalized_original(self):
        record.validate(self.observed)

    def test_preserves_notice_body_and_measured_ok(self):
        self.observed['route'][1]['paint'][-1]['bounds'][1] += 1
        self.validation_fails('notice or measured acknowledgment')

    def test_preserves_medical_exception_as_notice_text(self):
        self.observed['route'][1]['paint'][3]['label'] = 'ALL CITIES IN RANGE'
        self.validation_fails('notice or measured acknowledgment')

    def test_keeps_pre_turn_and_pending_clock_separate(self):
        self.observed['route'][1]['native_turn'] = 433
        self.validation_fails('checkpoint calendar')

    def test_preserves_inactive_university_slot(self):
        self.world(1)['native']['players'].pop(2)
        self.validation_fails('seven faction identities')

    def test_preserves_other_rival_actor_locations(self):
        self.world(2)['entity_locations']['units'].pop(30)
        self.validation_fails('actor location census')

    def test_hive_city_drops_to_two(self):
        self.world(1)['native']['bases'][2]['population'] = 3
        self.population_fails('affected city slot, owner or population')

    def test_only_two_population_decreases(self):
        self.world(1)['native']['bases'][4]['population'] = 12
        self.population_fails('observed city reductions')

    def test_observed_next_year_population_of_new_jerusalem(self):
        self.world(3)['native']['bases'][5]['population'] = 4
        self.population_fails('affected city slot, owner or population')

    def test_save_provenance(self):
        self.observed['source_save']['sha256'] = 'a' * 64
        self.validation_fails('Save Game receipt')

    def test_original_ok_action(self):
        self.observed['original_acknowledgment']['point'][0] = 81
        self.validation_fails('acknowledgment timing or point')


if __name__ == '__main__':
    unittest.main()
