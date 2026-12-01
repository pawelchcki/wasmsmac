import copy
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import asteroid_campaign_record as record


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'asteroid-campaign-observations' / 'citizen-gaian-my2682.json')


class AsteroidCampaignRecordTest(unittest.TestCase):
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

    def world(self, index):
        return self.observed['worlds'][self.stage(index)['world']]

    def test_asset_free_normalized_original(self):
        record.validate(self.observed)

    def test_notice_locations_index_all_changed_tiles_and_distinct_confirmation_hits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / OBSERVATION.parent.name
            directory.mkdir(parents=True)
            (directory / OBSERVATION.name).symlink_to(OBSERVATION.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        controls = {entry['checkpoint']: entry['bounds'] for entry in indexed
                    if entry['space'] == VIEWPORT_SPACE and entry['kind'] == 'rectangle' and entry['label'] == 'OK'}
        hits = {entry['checkpoint']: entry['point'] for entry in indexed
                if entry['space'] == VIEWPORT_SPACE and entry['kind'] == 'point' and entry['label'] == 'OK'}
        self.assertEqual(controls, {
            'asteroid-notice': [182, 422, 840, 442],
            'maritime-completion-notice': [182, 488, 840, 508],
            'dust-abated-notice': [182, 422, 840, 442],
        })
        self.assertEqual(hits, {
            'asteroid-notice': [511, 432],
            'maritime-completion-notice': [511, 498],
            'dust-abated-notice': [511, 432],
        })
        changed = [entry for entry in indexed if entry['label'] == 'Changed impact tile']
        self.assertEqual(len(changed), 455)
        self.assertTrue(all(entry['checkpoint'] == 'asteroid-notice' and entry['space'] == MAP_TILE
                            for entry in changed))
        self.assertIn([12, 8], [entry['point'] for entry in changed])

    def test_keeps_asteroid_notice_and_confirmation_geometry(self):
        self.stage(1)['paint'][-1]['bounds'][1] += 1
        self.failure('notice geometry differs')

    def test_keeps_abatement_notice_distinct(self):
        self.stage(8)['paint'][1]['label'] = 'ASTEROID STRIKE'
        self.failure('notice geometry differs')

    def test_keeps_exact_pending_project_clock(self):
        self.stage(5)['native_turn'] = 585
        self.failure('stage clock, modality or actor census')

    def test_guards_all_faction_slots_including_eliminated_university(self):
        self.world(1)['native']['players'].pop(2)
        self.failure('seven faction identities')

    def test_guards_every_rival_actor_location(self):
        self.world(2)['entity_locations']['units'].pop(30)
        self.failure('actor location census')

    def test_guards_exact_sources_for_well_formed_hash(self):
        self.stage(4)['source']['frame_sha256'] = 'a' * 64
        self.failure('source and world fingerprints')

    def test_lost_city_keeps_earlier_population_and_owner(self):
        self.world(0)['native']['bases'][2]['population'] = 9
        with self.assertRaisesRegex(ValueError, 'lost city identity, ownership, or pre-strike population'):
            record.verify_impact([self.world(i) for i in range(len(record.STAGES))], self.observed['scoped_terrain'])

    def test_retains_every_changed_world_tile(self):
        self.observed['scoped_terrain']['impact_changes'].pop()
        self.failure('impact terrain tile coverage')

    def test_guards_changed_contours_through_abatement(self):
        contour = next(row for row in self.observed['scoped_terrain']['contour_checkpoints'] if row['tile'] == [12, 8])
        contour['values'][-1] = 64
        self.failure('contour and epicenter persistence')

    def test_catches_plausible_corruption_of_terrain_value(self):
        terrain = self.observed['scoped_terrain']['impact_changes']
        change = next(row for row in terrain if row['before'][0] != row['pending'][0])
        change['pending'][0] += 2
        self.failure('terrain witness fingerprint')

    def test_expiry_is_actual_zero(self):
        self.stage(8)['native_dust']['stored_dust_cloud_word'] = 1
        self.failure('stored dust-cloud word')

    def test_dust_observation_keeps_city_owner_and_location(self):
        self.stage(7)['native_dust']['city_stored_intakes'][0]['tile'][0] += 2
        self.failure('city intake coverage')

    def test_dust_treasury_values_are_exact(self):
        self.stage(3)['native_dust']['native_treasuries']['player:2'] += 10
        self.failure('dust witness fingerprint')

    def test_records_no_unmeasured_dust_value(self):
        self.stage(4)['native_dust'] = self.stage(3)['native_dust']
        self.failure('unwitnessed dust data')

    def test_distinguishes_project_completion_from_project_queue(self):
        self.stage(5)['maritime']['project_location_slot'] = -1
        self.failure('Maritime installed project witness')

    def test_project_ownership_uses_actual_stable_city_site(self):
        self.stage(6)['maritime']['project_city_queue']['tile'] = [14, 60]
        self.failure('Maritime city queue or location')

    def test_preserves_saved_original_order(self):
        self.observed['source_saves'].reverse()
        self.failure('Save Game receipts')

    def test_guards_the_ordinary_click(self):
        self.observed['original_acknowledgments'][2]['point'][1] = 500
        self.failure('acknowledgment timing or point')


if __name__ == '__main__':
    unittest.main()
