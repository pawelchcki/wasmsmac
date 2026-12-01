import copy
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import solar_flare_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'solar-flare-campaign-observations' / 'citizen-gaian-my2666.json')


class SolarFlareCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = record.read(OBSERVATION)

    def setUp(self):
        self.observed = copy.deepcopy(self.original)

    def failure(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            record.validate(self.observed)

    def stage(self, index):
        return self.observed['route'][index]

    def test_notice_acknowledgment_and_city_tiles_keep_original_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'state_trace' / OBSERVATION.parent.name
            source.mkdir(parents=True)
            (source / OBSERVATION.name).symlink_to(OBSERVATION.resolve())
            locations = [row for row in campaign_locations(root, ('rectangle', 'point'))
                         if row['checkpoint'] == 'flare-announcement']
        control, = [row for row in locations if row['kind'] == 'rectangle' and row['label'] == 'OK']
        point, = [row for row in locations if row['pointer'] == '/original_acknowledgment/point']
        self.assertEqual((control['space'], control['bounds'], point['point']),
                         (VIEWPORT_SPACE, [182, 422, 840, 442], [511, 432]))
        cities = [row for row in locations if row.get('actor', {}).get('kind') == 'base']
        self.assertEqual(len(cities), 42)
        self.assertTrue(all(row['space'] == MAP_TILE for row in cities))

    def world(self, index):
        return self.observed['worlds'][self.stage(index)['world']]

    def intake(self, index, faction, tile=None):
        rows = self.stage(index)['native_intake']['city_stored_intakes']
        return next(row['intake'] for row in rows if row['owner'] == faction and (tile is None or row['tile'] == tile))

    def test_asset_free_normalized_original(self):
        record.validate(self.observed)

    def test_preserves_painted_report_and_measured_ok(self):
        self.stage(1)['paint'][-1]['bounds'][1] += 1
        self.failure('notice or confirmation geometry')

    def test_preserves_painted_mission_year_geometry(self):
        self.stage(3)['paint'][0]['bounds'][0] += 2
        self.failure('map HUD differs')

    def test_keeps_calendar_and_pending_modal_distinct(self):
        self.stage(1)['modal'] = 0
        self.failure('stage time, modality or actor census')

    def test_preserves_eliminated_faction_slots(self):
        self.world(1)['native']['players'].pop(2)
        self.failure('seven faction identities')

    def test_preserves_every_rival_actor_location(self):
        self.world(2)['entity_locations']['units'].pop(30)
        self.failure('native actor location census')

    def test_guards_exact_sources_even_for_a_well_formed_hash(self):
        self.stage(4)['source']['frame_sha256'] = 'a' * 64
        self.failure('source and world fingerprints')

    def test_rejects_an_unobserved_flare_phase(self):
        self.stage(4)['native_intake']['stored_flare_word'] = 3
        self.failure('stored flare word differs')

    def test_gaian_intake_tripled_on_first_following_map(self):
        self.intake(3, 1, [19, 67])['energy'] = 5
        self.failure('Gaian energy intake transition')

    def test_hive_intake_tripled_on_second_following_map(self):
        self.intake(4, 2)['energy'] += 1
        self.failure('Hive stored city intake phase')

    def test_peacekeeper_observation_preserves_its_distinct_aggregate(self):
        self.intake(4, 7)['energy'] -= 11
        self.failure('Peacekeeper stored city intake phase')

    def test_preserves_exact_all_player_accounting(self):
        self.stage(3)['native_intake']['native_treasuries']['player:2'] += 1
        self.failure('faction treasuries')

    def test_preserves_nonenergy_intake_witness_fields(self):
        self.intake(3, 7)['minerals'] -= 1
        self.failure('intake witness fingerprint')

    def test_reports_only_measured_intake_stages(self):
        self.stage(2)['native_intake'] = self.stage(1)['native_intake']
        self.failure('unwitnessed city intake data')

    def test_original_click_readback(self):
        self.observed['original_acknowledgment']['point'][1] = 550
        self.failure('acknowledgment timing or measured point')


if __name__ == '__main__':
    unittest.main()
