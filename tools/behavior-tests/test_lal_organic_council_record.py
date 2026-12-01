"""Asset-free guards for the original rival-convened Planetary Council."""

import copy
from pathlib import Path
import unittest

from state_trace.lal_organic_council_record import read, validate, world_hash


RECORD = (Path(__file__).with_name('state_trace') / 'lal-organic-council-observations'
          / 'citizen-gaian-lal-governor.json')


class LalOrganicCouncilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read(RECORD)

    def changed_world(self, edit):
        record = copy.deepcopy(self.record)
        row = record['primary'][0]
        modified = copy.deepcopy(record['worlds'][row['world']])
        edit(modified)
        row['world'] = world_hash(modified)
        record['worlds'][row['world']] = modified
        return record

    def test_asset_free_normalized_six_stages_and_later_readback(self):
        validate(self.record)
        self.assertEqual(len(self.record['primary']), 6)
        self.assertEqual(self.record['later_governor_readback']['native_turn'], 191)

    def test_a_faction_cannot_be_omitted_even_with_a_recomputed_digest(self):
        altered = self.changed_world(lambda world: world['native']['players'].pop())
        with self.assertRaisesRegex(ValueError, 'seven faction census differs'):
            validate(altered)

    def test_native_actor_locations_cannot_be_omitted(self):
        altered = self.changed_world(lambda world: world['entity_locations']['units'][0].pop('tile'))
        with self.assertRaisesRegex(ValueError, 'actor tile or ownership differs'):
            validate(altered)

    def test_motion_cannot_be_placed_at_an_unobserved_location(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][0]['observed']['agenda']['bounds'][0] += 10
        with self.assertRaisesRegex(ValueError, 'convening notice geometry differs'):
            validate(altered)

    def test_painted_seat_geometry_cannot_be_shifted(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][1]['observed']['paint']['seats'][1]['bounds'][0] += 1
        with self.assertRaisesRegex(ValueError, 'painted seat geometry differs'):
            validate(altered)

    def test_native_vote_weights_are_fixed_to_original_seats(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][4]['observed']['actual_session']['vote_weights'][0] += 5
        with self.assertRaisesRegex(ValueError, 'vote register differs'):
            validate(altered)

    def test_painted_tally_is_independently_bound_to_the_native_vote(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][4]['observed']['paint']['deirdre']['text'] = 'DEIRDRE: 26'
        with self.assertRaisesRegex(ValueError, 'Governor tally differs'):
            validate(altered)

    def test_choice_focus_must_move_to_actual_deirdre_row(self):
        altered = copy.deepcopy(self.record)
        picker = altered['primary'][3]['observed']['rows']
        picker[0]['highlighted'] = True
        picker[1]['highlighted'] = False
        with self.assertRaisesRegex(ValueError, 'candidate selection or geometry differs'):
            validate(altered)

    def test_later_readback_cannot_claim_a_changed_governor(self):
        altered = copy.deepcopy(self.record)
        altered['later_governor_readback']['observed']['actual_session']['governor'] = 1
        with self.assertRaisesRegex(ValueError, 'Lal Governor or closed window readback differs'):
            validate(altered)

    def test_painted_and_native_frame_provenance_match(self):
        altered = copy.deepcopy(self.record)
        altered['primary'][1]['observed']['frame_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'report provenance differs'):
            validate(altered)

    def test_source_pinned_before_original_council(self):
        altered = copy.deepcopy(self.record)
        altered['source_save']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Save Game provenance differs'):
            validate(altered)


if __name__ == '__main__':
    unittest.main()
