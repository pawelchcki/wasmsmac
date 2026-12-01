from collections import Counter
import copy
from pathlib import Path
import unittest

from state_trace import rival_expansion_campaign_record as record
from state_trace.original_route_locations import rival_expansion_campaign_locations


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


class RivalExpansionLocationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.document = record.read(OBSERVATION)
        cls.rows = list(rival_expansion_campaign_locations(root, ('point', 'rectangle')))

    def resolve(self, pointer):
        value = self.document
        for token in pointer[1:].split('/'):
            value = value[int(token)] if isinstance(value, list) else value[token]
        return value

    def test_exact_native_tile_actor_and_hud_locations(self):
        self.assertEqual(Counter(row['kind'] for row in self.rows), {'point': 1537, 'rectangle': 42})
        self.assertEqual(len({(r['checkpoint_pointer'], r['pointer']) for r in self.rows}), 1579)
        for row in self.rows:
            value = self.resolve(row['pointer'])
            phase = self.resolve(row['checkpoint_pointer'])
            receipt = phase['settled_frame_sha256'] if 'settled_frame_sha256' in phase else phase['source']['frame_sha256']
            self.assertEqual(row['viewport_sha256'], receipt)
            if row['kind'] == 'rectangle':
                self.assertEqual((row['bounds'], row['viewport_size']), (value, [1024, 768]))
            elif 'fields' in row:
                self.assertEqual(row['point'], [value[i] for i in row['fields']])
                self.assertEqual((row['visibility_mask'], row['territory_owner_slot']), tuple(value[5:7]))
            else:
                self.assertEqual(row['point'], value)

    def test_ownership_change_and_later_named_city_at_same_tile(self):
        coordinates = [row for row in self.rows if row.get('point') == [1, 53]
                       and row.get('actor', {}).get('kind') == 'base']
        expected = {'MY2444': 4, 'MY2445': 7, 'MY2446': 4, 'MY2451-city-names': 4}
        self.assertEqual({row['checkpoint']: row['actor']['owner_slot'] for row in coordinates
                          if row['checkpoint'] in expected}, expected)
        named, = [r for r in coordinates if r['checkpoint'] == 'MY2451-city-names']
        self.assertEqual(named['label'], 'Morgan Collections')


if __name__ == '__main__':
    unittest.main()
