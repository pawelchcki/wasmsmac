import copy
from pathlib import Path
import unittest

from state_trace import rival_expansion_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'rival-expansion-campaign-observations'
               / 'citizen-gaian-rival-cities.json')


class RivalExpansionCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def row(self, year):
        return self.observation['timeline'][year - record.YEARS[0]]

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_settled_checkpoint(self):
        self.observation['timeline'].pop(1)
        self.reject('consecutive expansion calendar')

    def test_native_world_fingerprints(self):
        world = self.observation['worlds'][self.row(2433)['world']]
        world['native']['players'].pop()
        self.reject('checkpoint world or date differs')

    def test_original_required_seven_factions(self):
        world = self.observation['worlds'][self.row(2433)['world']]
        world['native']['players'].pop()
        with self.assertRaisesRegex(ValueError, 'seven faction identities'):
            record.validate_native(world)

    def test_native_unit_map_coordinate(self):
        world = self.observation['worlds'][self.row(2433)['world']]
        world['entity_locations']['units'][0]['tile'][0] += 2
        with self.assertRaisesRegex(ValueError, 'actor location differs'):
            record.validate_native(world)

    def test_hive_candidate_multiplicity(self):
        arrivals = self.observation['changes']['new_sites']
        target = next(row for row in arrivals if row['tile'] == [31, 1])
        del target['prior_same_owner_pod_slots'][0]
        self.reject('derived city and pod events')

    def test_spartan_candidate_absence(self):
        arrivals = self.observation['changes']['new_sites']
        target = next(row for row in arrivals if row['tile'] == [36, 20])
        target['prior_same_owner_pod_slots'] = [7]
        self.reject('derived city and pod events')

    def test_city_removal_remains_distinct_from_ownership(self):
        self.observation['changes']['disappeared_cities'] = []
        self.reject('derived city and pod events')

    def test_spartan_city_removal_native_tiles(self):
        self.row(2437)['site_tiles'] = [tile for tile in self.row(2437)['site_tiles'] if tile[:2] != [36, 70]]
        self.reject('scoped terrain coordinates')

    def test_original_morgan_discrete_return_transfer(self):
        self.observation['changes']['ownership_transfers'][1]['owner_before'] = 4
        self.reject('derived city and pod events')

    def test_city_name_bound_to_native_location(self):
        self.observation['later_names']['locations'][2]['owner'] = 3
        self.reject('city names and native locations')

    def test_measured_hud_geometry(self):
        paint = self.row(2436)['paint'][0]
        paint['bounds'] = [2, 3, 5, 6]
        self.reject('mission-year or Turn Complete glyph')

    def test_source_save_fingerprint(self):
        self.observation['terminal_save']['sha256'] = 'a' * 64
        self.reject('Save Game provenance')


if __name__ == '__main__':
    unittest.main()
