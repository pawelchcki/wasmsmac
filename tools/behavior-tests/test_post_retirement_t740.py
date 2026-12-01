"""Asset-free source-boundary checks for the original T740 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t740_extract import (
    ACK, ACTIONS, AWARD, CHOOSER, CITY, MARKET_FIELDS, NAMED, ORDER, RETURN, SECRETS, VERIFIED,
    validate, validate_city_loss, validate_market,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2841.json')


class PostRetirementT740Test(unittest.TestCase):
    def test_native_boundaries_and_action_years(self):
        self.assertEqual(len(ORDER), 19)
        self.assertEqual(ORDER[1:5], ('MY2832', SECRETS, ACK, 'MY2833'))
        self.assertEqual(NAMED[SECRETS], (732, 1, 47, 116))
        self.assertEqual(NAMED[ACK], (733, 0, 47, 106))
        self.assertEqual(ACTIONS[0][:3], (2186, 2833, [511, 352]))
        self.assertEqual(ACTIONS[1][3:], (AWARD, 'ok', [252, 649, 772, 669]))
        self.assertEqual(ACTIONS[2][3:], (CHOOSER, 'card-0', [173, 143, 507, 651]))
        self.assertEqual(ORDER[-3:], (VERIFIED, CITY, RETURN))
        self.assertFalse(any(action[3] in (CITY, RETURN) for action in ACTIONS))

    def test_city_loss_is_matched_by_tile_across_slot_compaction(self):
        before = [{'runtime_id': slot, 'owner': 2, 'population': 1, 'x': (slot % 20) * 2,
                   'y': (slot // 20) * 2} for slot in range(47)]
        for slot, owner, population, x, y in ((1, 2, 1, 37, 53), (45, 1, 7, 0, 38), (46, 1, 6, 4, 38)):
            before[slot].update(owner=owner, population=population, x=x, y=y)
        after = [b | {'runtime_id': i} for i, b in enumerate(b for b in before if b['runtime_id'] != 1)]
        validate_city_loss(before, after)
        broken = deepcopy(after)
        broken[-1]['x'] += 2
        with self.assertRaisesRegex(ValueError, 'Observed city loss differs'):
            validate_city_loss(before, broken)
        broken = deepcopy(after)
        broken[-1]['runtime_id'] += 1
        with self.assertRaisesRegex(ValueError, 'Gaian city slot or site continuity differs'):
            validate_city_loss(before, broken)

    def test_market_headquarters_uses_actual_stage_slot(self):
        energy = {f'player:{i}': 3 * i for i in range(1, 8)}
        for children_slot in (45, 44):
            hqs = [
                {'name': name, 'owner': owner, 'native_base_slot': slot, 'tile': [x, y],
                 'native_base': {'runtime_id': slot, 'owner': owner, 'x': x, 'y': y}}
                for name, owner, slot, x, y in (
                    ('The Hive', 2, 0, 1, 3), ('Children of Earth', 1, children_slot, 0, 38))
            ]
            world = {'native': {'bases': [r['native_base'] for r in hqs]},
                     'relationships': {key: {'energy': value} for key, value in energy.items()}}
            witness = {'faction_market_native_fields': MARKET_FIELDS, 'faction_energy': energy,
                       'original_installed_headquarters': hqs}
            validate_market(witness, world)
            broken = deepcopy(witness)
            broken['original_installed_headquarters'][1]['native_base_slot'] += 1
            with self.assertRaisesRegex(ValueError, 'Market headquarters city differs'):
                validate_market(broken, world)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '1cc814fef541f8d2bf9af6fcf3600ef203c7b3ecec3ddbac60545d8aaa8f9d41')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual([s['id'] for s in doc['route'][-3:]], [VERIFIED, CITY, RETURN])

    def test_measured_facility_and_original_research_click_locations(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        tanks, = [r for r in rows if r['label'] == 'RECYCLING TANKS' and r['case'] == ARCHIVE.stem]
        self.assertEqual((tanks['space'], tanks['bounds']), (VIEWPORT_SPACE, [720, 126, 808, 137]))
        choice, = [r for r in rows if r['label'] == 'Progenitor Psych' and r['kind'] == 'point']
        self.assertEqual((choice['space'], choice['point']), (VIEWPORT_SPACE, [340, 226]))

    def test_saved_and_opened_city_specialist_rows_remain_distinct(self):
        doc = json.loads(ARCHIVE.read_bytes())
        stages = {s['id']: s for s in doc['route']}
        saved = stages['MY2841']
        opened = stages['campaign-my2841-resplendent-oak-installed-recycling']
        closed = stages['campaign-my2841-resplendent-oak-installed-recycling-returned-map']
        for stage, codes in ((saved, [3, 3, 1]), (opened, [3, 1, 1]), (closed, [3, 1, 1])):
            world = doc['worlds'][stage['world']]['native']
            oak, = [b for b in world['bases'] if (b['owner'], b['x'], b['y']) == (1, 4, 38)]
            self.assertEqual(oak['doctor_codes'], codes)
        self.assertEqual(opened['world'], closed['world'])
