"""Verify the sealed continuation of the uninterrupted original campaign."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json
from original_locations import MAP_TILE, ROOT, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_tail import BASE, materialize


TAIL_DIRECTORY = 'original-campaign-tail-observations'
CASE = 'citizen-gaian-farm-tail-498'
ARCHIVE = ROOT / 'state_trace' / TAIL_DIRECTORY / f'{CASE}.json'


class OriginalCampaignTailReferenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_json(BASE)
        cls.tail = read_json(ARCHIVE)

    def test_exact_continuation_preserves_the_original_prefix_and_milestones(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '8040076ed1c2fb35fd5f587c3fb7972722a5e319f48da13da857b5748a449388')
        expanded = materialize(self.base, self.tail)
        self.assertEqual(expanded['settled_turns'][:281], self.base['settled_turns'])
        self.assertEqual(expanded['save_receipts'][:29], self.base['save_receipts'])
        self.assertEqual([row['completed_turns'] for row in expanded['save_receipts']], list(range(0, 491, 10)))
        self.assertEqual(len(expanded['settled_turns']), 499)
        self.assertEqual(self.tail['settled_turns'][0]['year'], 2382)
        final = self.tail['settled_turns'][-1]
        self.assertEqual((final['native_turn'], final['year']), (499, 2599))
        self.assertEqual([row['id'] for row in final['all_factions'] if row['alive']], [1, 2, 7])
        self.assertEqual(sum(len(row['cities']) for row in final['all_factions']), 30)
        self.assertEqual(sum(len(row['units']) for row in final['all_factions']) + len(final['neutral_units']), 82)

    def test_morganite_transition_preserves_all_faction_slots_and_native_location(self):
        turns = {row['year']: row for row in self.tail['settled_turns']}
        before, after = (turns[year]['all_factions'] for year in (2570, 2571))
        for rows in (before, after):
            self.assertEqual([row['id'] for row in rows], list(range(1, 8)))
        self.assertTrue(before[3]['alive'])
        self.assertFalse(after[3]['alive'])
        self.assertEqual(after[3]['cities'], [])
        before_base, = [city for city in before[3]['cities'] if city['runtime_id'] == 8]
        after_base, = [city for city in after[6]['cities'] if city['runtime_id'] == 8]
        self.assertEqual([(city['owner'], city['tile'], city['population']) for city in (before_base, after_base)],
                         [(4, [4, 76], 3), (7, [4, 76], 3)])

    def test_catalogue_indexes_tail_actors_and_absolute_hud_against_the_real_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for archive in (BASE, ARCHIVE):
                directory = root / 'state_trace' / archive.parent.name
                directory.mkdir(parents=True)
                (directory / archive.name).symlink_to(archive)
            rows = [row for row in campaign_locations(root, ('rectangle', 'point'))
                    if row['case'] == CASE and row['checkpoint'] == 'MY2571']
        city, = [row for row in rows if row.get('actor') ==
                 {'kind': 'base', 'owner_slot': 7, 'native_slot': 8}]
        label, = [row for row in rows if row['pointer'].endswith('/settled_hud/0/bounds')]
        self.assertEqual((city['space'], city['point']), (MAP_TILE, [4, 76]))
        self.assertEqual((label['space'], label['bounds'], label['viewport_size']),
                         (VIEWPORT_SPACE, [789, 729, 889, 738], [1024, 768]))
        self.assertEqual(city['source'], f'state_trace/{TAIL_DIRECTORY}/{ARCHIVE.name}')
