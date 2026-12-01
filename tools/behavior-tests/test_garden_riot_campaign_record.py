"""Asset-free guards for the original Garden riot and Doctor continuation."""

import copy
from pathlib import Path
import unittest

from state_trace.garden_riot_campaign_record import read, validate, world_hash


RECORD = (Path(__file__).with_name('state_trace') / 'garden-riot-campaign-observations'
          / 'citizen-gaian-garden-doctor.json')


class GardenRiotCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read(RECORD)

    def change_primary_world(self, entry, edit):
        record = copy.deepcopy(self.record)
        row = record['primary'][entry]
        projected = copy.deepcopy(record['worlds'][row['world']])
        edit(projected)
        row['world'] = world_hash(projected)
        record['worlds'][row['world']] = projected
        return record

    def test_asset_free_normalized_primary_and_distinct_replay(self):
        validate(self.record)
        self.assertEqual(len(self.record['primary']), 13)
        self.assertEqual([x['exact_world'] for x in self.record['separate_save_replay']['comparisons']],
                         [True, False, False, False, False])

    def test_original_factions_cannot_be_omitted_even_with_a_recomputed_digest(self):
        record = self.change_primary_world(1, lambda world: world['native']['players'].pop())
        with self.assertRaisesRegex(ValueError, 'faction roster differs'):
            validate(record)

    def test_original_actor_tile_cannot_be_omitted(self):
        record = self.change_primary_world(1, lambda world: world['entity_locations']['units'][0].pop('tile'))
        with self.assertRaisesRegex(ValueError, 'actor location readback differs'):
            validate(record)

    def test_original_city_census_cannot_omit_the_garden(self):
        def omit_garden(world):
            world['native']['bases'].pop()
            world['entity_locations']['bases'].pop()
            world['queues'].pop()

        record = self.change_primary_world(6, omit_garden)
        with self.assertRaisesRegex(ValueError, 'Garden city record is missing'):
            validate(record)

    def test_falsified_doctor_native_effect_fails(self):
        def change_garden(world):
            world['native']['bases'][7]['doctor_codes'] = [2]

        record = self.change_primary_world(6, change_garden)
        with self.assertRaisesRegex(ValueError, 'Garden population or Doctor state differs'):
            validate(record)

    def test_falsified_doctor_control_geometry_fails(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][4]['paint']['observed']['rows'][2]['control_bounds'][0] += 10
        with self.assertRaisesRegex(ValueError, 'citizen job paint or geometry differs'):
            validate(altered)

    def test_riots_ended_paint_must_match_the_actual_primary_frame(self):
        altered = copy.deepcopy(self.record)
        altered['painted_ended']['primary']['viewport_frame_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'replay camera or viewport provenance differs'):
            validate(altered)

    def test_replay_camera_cannot_be_copied_to_primary_stage(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][8]['native_camera'] = altered['separate_save_replay']['native_camera']
        with self.assertRaisesRegex(ValueError, 'replay camera cannot be added'):
            validate(altered)

    def test_rival_position_differences_in_replay_are_checked(self):
        altered = copy.deepcopy(self.record)
        altered['separate_save_replay']['comparisons'][4]['differing_rival_units'].pop()
        with self.assertRaisesRegex(ValueError, 'replay world comparison differs'):
            validate(altered)

    def test_pinned_executable_provenance_must_match(self):
        altered = copy.deepcopy(self.record)
        altered['session_provenance']['executable_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'source provenance differs'):
            validate(altered)


if __name__ == '__main__':
    unittest.main()
