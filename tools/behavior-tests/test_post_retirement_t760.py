"""Asset-free source-boundary checks for the original T760 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t760_extract import (
    ACTIONS, AWARD, CHOOSER, HIVE_LABS, NAMED, ORDER, SELECTED, VERIFIED, chooser_paint, validate, validate_recon,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2861.json')


class PostRetirementT760Test(unittest.TestCase):
    def test_scoped_stage_order_and_actual_inputs(self):
        self.assertEqual(len(ORDER), 15)
        self.assertEqual(ORDER[6:11], ('MY2857', AWARD, CHOOSER, SELECTED, 'MY2858'))
        self.assertEqual([NAMED[s] for s in (AWARD, CHOOSER, SELECTED)], [(758, 1, 100)] * 2 + [(758, 0, 100)])
        self.assertEqual(ACTIONS, (
            (2251, 2858, [512, 658], AWARD, 'ok', [252, 649, 772, 669]),
            (2252, 2858, [879, 278], CHOOSER, 'card-4', [791, 206, 970, 587]),
        ))
        self.assertEqual((HIVE_LABS[0], HIVE_LABS[-1], len(HIVE_LABS)), (1332, 1120, 11))

    def test_five_card_projection_preserves_title_lines(self):
        cards = [{'column': i, 'card_bounds': [3 + 20 * i, 54, 21 + 20 * i, 395],
                  'title_rows': [{'painted_label': str(i), 'bounds': [5 + 20 * i, 60, 16 + 20 * i, 70]}]}
                 for i in range(5)]
        cards[4]['title_rows'].append({'painted_label': '.', 'bounds': [90, 90, 92, 93]})
        receipt = {'viewport': [1024, 768], 'caption': {'painted_label': 'goal', 'bounds': [408, 183, 616, 197]},
                   'first_card_row': cards}
        self.assertEqual(chooser_paint(receipt)[-1]['label'], '.')
        with self.assertRaisesRegex(ValueError, 'five-card chooser'):
            chooser_paint(receipt | {'first_card_row': cards[:-1]})

    def test_two_recon_speeders_require_original_home_and_native_locations(self):
        actors = [
            {'runtime_id': slot, 'owner': 1, 'x': x, 'y': 38, 'prototype_id': 64,
             'prototype_name': 'Recon Speeder', 'order_code': 2, 'home_base_id': 45}
            for slot, x in ((55, 6), (83, 4))
        ]
        stage = {'native_selection': {'mode': 0, 'selected_native_slot': -1}, 'recon_speeders': actors}
        world = {'native': {'units': [{k: v for k, v in a.items() if k != 'home_base_id'} for a in actors]}}
        validate_recon(stage, world)
        broken = deepcopy(stage)
        broken['recon_speeders'][1]['home_base_id'] = 46
        with self.assertRaisesRegex(ValueError, 'Recon Speeder identity, home or selection differs'):
            validate_recon(broken, world)
        broken = deepcopy(world)
        broken['native']['units'][0]['x'] = 4
        with self.assertRaisesRegex(ValueError, 'Recon Speeder identity, home or selection differs'):
            validate_recon(stage, broken)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), 'd8911b23e594497a99efbe61390f51a320a28ca131fbdd1fd893af0958f74089')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_retain_original_fifth_research_card_and_click(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        choice, = [r for r in rows if r['label'] == 'Organic Superlubricant' and r['kind'] == 'point']
        self.assertEqual((choice['space'], choice['point']), (VIEWPORT_SPACE, [879, 278]))
        card, = [r for r in rows if r.get('bounds') == [791, 206, 970, 587] and r['label'].startswith('ORGANIC')]
        self.assertEqual(card['space'], VIEWPORT_SPACE)
