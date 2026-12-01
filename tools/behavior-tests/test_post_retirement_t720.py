"""Asset-free source-boundary checks for the original T720 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE
from state_trace.post_retirement_t720_extract import (
    ACTIVE, AWARD, CHOOSER, CONTEXT, EAST, HEAT, HEAT_ACK, JOURNAL, ORDER, PREVIOUS, SELECTED, VERIFIED,
    chooser_paint, secondary_input, validate, validate_intake,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2821.json')


class PostRetirementT720Test(unittest.TestCase):
    def test_scoped_stage_order_and_journal(self):
        self.assertEqual(len(ORDER), 20)
        self.assertEqual(ORDER[:4], ('MY2811', CONTEXT, ACTIVE, EAST))
        start = ORDER.index(HEAT)
        self.assertEqual(ORDER[start:start + 7], (HEAT, HEAT_ACK, 'MY2816', AWARD, CHOOSER, SELECTED, 'MY2817'))
        self.assertEqual(JOURNAL[1], {'index': 2125, 'action': 'key', 'key': 'KP_Right', 'native_year': 2811})
        self.assertEqual(JOURNAL[-1]['point'], [391, 124])

    def test_secondary_input_binds_all_three_prior_t710_hashes(self):
        receipt = PREVIOUS | {'original_executable_sha256': CAMPAIGN_PROVENANCE['executable_sha256'],
                              'native_turn': 711, 'tile': [4, 38], 'input': 'original secondary mouse button',
                              'viewport_point': [200, 300]}
        self.assertEqual(secondary_input(receipt),
                         {'index': '2123-secondary', 'action': 'secondary-click',
                          'native_year': 2811, 'point': [200, 300], 'native_tile': [4, 38]})
        for key in PREVIOUS:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'secondary input source differs'):
                secondary_input(receipt | {key: '0' * 64})

    def test_chooser_retains_two_separately_measured_title_lines(self):
        cards = [{'column': i, 'card_bounds': [3 + 20 * i, 54, 21 + 20 * i, 395],
                  'title_rows': [{'painted_label': str(i), 'bounds': [5 + 20 * i, 60, 16 + 20 * i, 70]}]}
                 for i in range(4)]
        cards[2]['title_rows'].append({'painted_label': 'second line', 'bounds': [45, 80, 56, 90]})
        receipt = {'viewport': [1024, 768], 'caption': {'painted_label': 'goal', 'bounds': [407, 31, 615, 45]},
                   'first_card_row': cards}
        paint = {p['id']: p for p in chooser_paint(receipt)}
        self.assertEqual(paint['card-2-title-1']['label'], 'second line')
        with self.assertRaisesRegex(ValueError, 'four-card chooser differs'):
            chooser_paint(receipt | {'first_card_row': cards[:3]})

    def test_direct_intake_matches_47_native_city_identities_and_treasuries(self):
        bases = [{'runtime_id': slot, 'owner': 2 if slot < 45 else 1, 'x': (slot % 20) * 2, 'y': 0}
                 for slot in range(47)]
        rows = [{'slot': b['runtime_id'], 'owner': b['owner'], 'tile': [b['x'], b['y']],
                 'intake': {'nutrients': 1, 'minerals': 1, 'energy': 1}} for b in bases]
        rows[45]['intake'] = {'nutrients': 20, 'minerals': 2, 'energy': 9}
        rows[46]['intake'] = {'nutrients': 13, 'minerals': 1, 'energy': 1}
        energy = {f'player:{i}': 3 * i for i in range(1, 8)}
        world = {'native': {'bases': bases}, 'relationships': {key: {'energy': value} for key, value in energy.items()}}
        witness = {'stored_flare_word': 0, 'native_treasuries': energy, 'city_stored_intakes': rows}
        validate_intake(witness, world, 9)
        broken = deepcopy(witness)
        broken['city_stored_intakes'][0]['tile'][0] += 2
        with self.assertRaisesRegex(ValueError, 'roster, word or treasury differs'):
            validate_intake(broken, world, 9)
        with self.assertRaisesRegex(ValueError, 'Gaian stored intake differs'):
            validate_intake(witness, world, 3)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '33b94170424a9800216bf05d299a1de0cf3f81859444f4759a07a14d2ae620b6')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_retain_original_source_click_and_stored_city_intake(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        right_click, = [r for r in rows if r['label'] == 'Resplendent Oak context menu']
        self.assertEqual((right_click['space'], right_click['point'], right_click['viewport_sha256']),
                         (VIEWPORT_SPACE, [528, 312], PREVIOUS['source_frame_sha256']))
        actor, = [r for r in rows if r['checkpoint'] == EAST and r.get('home_base_id') == 46]
        self.assertEqual((actor['space'], actor['point'], actor['actor']['native_slot']), (MAP_TILE, [6, 38], 94))
        for stage, energy in ((HEAT, 3), ('MY2816', 9)):
            intake, = [r for r in rows if r['checkpoint'] == stage and r['label'] == 'Stored city intake'
                       and r.get('actor', {}).get('native_slot') == 45]
            self.assertEqual((intake['space'], intake['point'], intake['intake']['energy']), (MAP_TILE, [0, 38], energy))
        choice, = [r for r in rows if r['checkpoint'] == CHOOSER and r['kind'] == 'point'
                   and r['label'] == 'Applied Relativity']
        self.assertEqual((choice['space'], choice['point']), (VIEWPORT_SPACE, [391, 124]))
