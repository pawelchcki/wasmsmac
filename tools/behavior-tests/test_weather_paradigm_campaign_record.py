import copy
from pathlib import Path
import unittest

from state_trace import weather_paradigm_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'weather-paradigm-campaign-observations'
               / 'citizen-gaian-weather-paradigm.json')


class WeatherParadigmCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def point(self, identity):
        return next(row for row in self.observation['route'] if row['id'] == identity)

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_original_stage(self):
        self.observation['route'].pop(2)
        self.reject('stage census')

    def test_native_pending_clock(self):
        self.point('weather-built')['native_turn'] = 373
        self.reject('stage date, source or all-world census')

    def test_missing_seven_participant_slot(self):
        world = self.observation['worlds'][self.point('weather-built')['world']]
        world['native']['players'].pop(2)
        self.reject('seven faction identities')

    def test_foreign_actor_location(self):
        world = self.observation['worlds'][self.point('nearing-breakthrough')['world']]
        world['entity_locations']['units'][5]['tile'][1] += 2
        self.reject('actor location differs')

    def test_authorization_is_not_native_completion(self):
        self.point('weather-authorized')['project_measurement'] = {'weather_location_slot': 6}
        self.reject('unmeasured project slot')

    def test_near_breakthrough_location_is_unbuilt(self):
        self.point('nearing-breakthrough')['project_measurement']['weather_location_slot'] = 6
        self.reject('Weather Paradigm completion location')

    def test_persisted_original_native_location_index(self):
        measurement = self.point('persisted-next-year')['project_measurement']
        measurement['raw_location_slots'][2] = -1
        self.reject('Weather Paradigm completion location')

    def test_project_stock_chronology(self):
        current = next(row for row in self.observation['queue_progress'] if row['year'] == 2472)
        current['queue']['minerals'] = 195
        self.reject('observed capital mineral history')

    def test_next_authorization_not_confused_with_weather_build(self):
        self.point('merchant-authorized')['paint'][2]['label'] = 'THE WEATHER PARADIGM'
        self.reject('project announcement or measured OK')

    def test_original_build_acknowledgment_geometry(self):
        self.point('weather-built')['paint'][-1]['bounds'][1] = 422
        self.reject('project announcement or measured OK')

    def test_original_acknowledgment_timing(self):
        self.observation['acknowledgment'][2]['native_year'] = 2473
        self.reject('acknowledgment input or native timing')

    def test_source_save_fingerprint(self):
        self.observation['source_save']['sha256'] = 'a' * 64
        self.reject('Save Game provenance')


if __name__ == '__main__':
    unittest.main()
