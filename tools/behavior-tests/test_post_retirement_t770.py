"""Asset-free source-boundary checks for the original T770 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t770_extract import (
    ACK, ACTION, CHANGES, EPIDEMIC, NAMED, OK, ORDER, VERIFIED, validate, validate_city_context,
    validate_research_point,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2871.json')


class PostRetirementT770Test(unittest.TestCase):
    def test_scoped_notice_and_only_observed_input(self):
        self.assertEqual(len(ORDER), 14)
        self.assertEqual(ORDER[-6:], ('MY2869', EPIDEMIC, ACK, 'MY2870', 'MY2871', VERIFIED))
        self.assertEqual([NAMED[s] for s in (EPIDEMIC, ACK, VERIFIED)], [(770, 1, 124), (770, 0, 121), (771, 0, 122)])
        self.assertEqual(ACTION, {'index': 2279, 'action': 'click', 'point': [511, 432], 'native_year': 2870})
        x, y = ACTION['point']
        self.assertTrue(OK[0] <= x < OK[2] and OK[1] <= y < OK[3])

    def test_city_context_requires_exact_before_and_during_and_no_duplicate(self):
        old = [{'runtime_id': slot, 'owner': 2, 'x': (slot % 20) * 2, 'y': (slot // 20) * 2, 'population': 5}
               for slot in range(46)]
        current = deepcopy(old)
        names = {}
        for slot, name, (x, y), before, during in CHANGES:
            old[slot].update(x=x, y=y, population=before)
            current[slot].update(x=x, y=y, population=during)
            names[slot] = name
        rows = [{'native_base': base, 'previous_settled_base': prior,
                 'original_name': names.get(base['runtime_id'], 'Synthetic'), 'installed_facility_ids': [3]}
                for base, prior in zip(current, old, strict=True)]
        validate_city_context(rows, {'bases': old}, {'bases': current})
        broken = deepcopy(rows)
        broken[29]['previous_settled_base']['population'] += 1
        with self.assertRaisesRegex(ValueError, 'native city comparison differs'):
            validate_city_context(broken, {'bases': old}, {'bases': current})
        with self.assertRaisesRegex(ValueError, 'native city comparison differs'):
            validate_city_context([*rows[:-1], rows[0]], {'bases': old}, {'bases': current})
        broken = deepcopy(rows)
        broken[29]['original_name'] = 'Unmeasured'
        with self.assertRaisesRegex(ValueError, 'population comparison differs'):
            validate_city_context(broken, {'bases': old}, {'bases': current})

    def test_research_receipt_checks_inactive_slots_and_checkpoint(self):
        source = 'a' * 64
        reads = [{'owner': i, 'alive': i <= 2, 'selected_target': i, 'accumulated': 2 * i,
                  'observed_acquisitions': []} for i in range(1, 8)]
        native = {'turn': 771, 'players': [
            {'id': r['owner'], 'alive': r['alive'], 'research_target': r['selected_target'],
             'research_accumulated': r['accumulated']} for r in reads]}
        stage = {'year': 2871, 'source': {'checkpoint_sha256': source},
                 'research_changes': {str(i): {'acquired': []} for i in range(1, 8)}}
        point = {'native_turn': 771, 'year': 2871, 'sha256': source, 'all_seven': reads}
        validate_research_point(point, stage, native)
        with self.assertRaisesRegex(ValueError, 'annual original research differs'):
            validate_research_point(point | {'all_seven': reads[:-1]}, stage, native)
        with self.assertRaisesRegex(ValueError, 'annual original research differs'):
            validate_research_point(point | {'sha256': 'b' * 64}, stage, native)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '69da61433b9c40872e08920a36977f4235544b4169465ad5235a395b9b39dacc')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)
        self.assertEqual(doc['original_inputs'], [ACTION])

    def test_locations_retain_all_named_cities_and_the_measured_epidemic_acknowledgment(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        named_cities = [row for row in indexed if '/city_context/' in row['pointer']]
        self.assertEqual(len(named_cities), 46)
        self.assertEqual({row['space'] for row in named_cities}, {MAP_TILE})
        self.assertEqual({row['checkpoint'] for row in named_cities}, {EPIDEMIC})
        warrens, = [row for row in named_cities if row['label'] == 'Manufacturing Warrens']
        self.assertEqual((warrens['point'], warrens['population_before'], warrens['population_after']), ([29, 13], 6, 3))
        self.assertEqual(warrens['actor'], {'kind': 'base', 'owner_slot': 2, 'native_slot': 29})
        clicked, = [row for row in indexed if row['pointer'] == '/original_inputs/0/point']
        self.assertEqual((clicked['point'], clicked['checkpoint'], clicked['space']), ([511, 432], EPIDEMIC, VIEWPORT_SPACE))
        self.assertEqual(clicked['viewport_size'], [1024, 768])
