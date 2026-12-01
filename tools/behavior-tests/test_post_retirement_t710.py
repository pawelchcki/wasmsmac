"""Asset-free source-boundary checks for the original T710 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE
from state_trace.post_retirement_t710_extract import (
    ACTIONS, CHOOSER, FOCUS, FREE, MARKET, MARKET_ACK, MARKET_FIELDS, MARKET_LINES, ORDER, SESSION_SHA,
    focus_paint, measured_lines, validate, verify_market,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2811.json')


class PostRetirementT710Test(unittest.TestCase):
    def test_choice_and_pending_market_stages_stay_in_order(self):
        self.assertEqual(len(ORDER), 21)
        self.assertEqual(ORDER[ORDER.index(CHOOSER) + 1], 'MY2805')
        self.assertEqual(ORDER[ORDER.index(MARKET):ORDER.index(MARKET) + 3], (MARKET, MARKET_ACK, 'MY2807'))
        self.assertEqual(ACTIONS[-1][:3], (2113, 2807, [511, 432]))

    def test_visible_focus_links_two_frames_and_original_state(self):
        source = {'frame_sha256': 'a' * 64, 'checkpoint_sha256': 'b' * 64}
        selected = {'frame_sha256': 'c' * 64, 'checkpoint_sha256': 'b' * 64}
        paint = [
            {'id': 'no', 'bounds': [182, 362, 839, 382]},
            {'id': 'yes-to-all', 'bounds': [182, 384, 839, 404]},
            {'id': 'ok', 'bounds': [182, 414, 839, 434]},
        ]
        receipt = {'prior_frame_sha256': source['frame_sha256'], 'frame_sha256': selected['frame_sha256'],
                   'state_source_sha256': source['checkpoint_sha256'], 'selection_input': [224, 394],
                   'painted_change_in_choice_row_coordinates': [
                       p | {'changed_pixels': [0, 0, 657, 20] if p['id'] == 'yes-to-all' else None}
                       for p in paint]}
        self.assertEqual(focus_paint(receipt, paint, source, selected), [
            {'id': 'yes-to-all', 'label': 'YES TO ALL.', 'bounds': [182, 384, 839, 404], 'focused': True}])
        with self.assertRaisesRegex(ValueError, 'focus source differs'):
            focus_paint(receipt | {'frame_sha256': 'd' * 64}, paint, source, selected)
        changed = deepcopy(receipt)
        changed['painted_change_in_choice_row_coordinates'][0]['changed_pixels'] = [0, 0, 1, 1]
        with self.assertRaisesRegex(ValueError, 'Yes To All focus differs'):
            focus_paint(changed, paint, source, selected)

    def test_market_lines_do_not_promote_ocr_noise(self):
        receipt = {'lines': [{'label': label, 'bounds': bounds} for label, bounds in MARKET_LINES]
                              + [{'label': '== ECONOMIST', 'bounds': [449, 249, 577, 282]}]}
        self.assertEqual([(p['label'], p['bounds']) for p in measured_lines(receipt, MARKET_LINES)], list(MARKET_LINES))
        with self.assertRaisesRegex(ValueError, 'notice lines differ'):
            measured_lines({'lines': receipt['lines'][1:]}, MARKET_LINES)

    def test_market_witness_matches_city_rows_and_seven_slots(self):
        energy = {f'player:{i}': 11 * i for i in range(1, 8)}
        hq = [
            {'name': name, 'owner': owner, 'native_base_slot': slot, 'tile': [x, y],
             'native_base': {'runtime_id': slot, 'owner': owner, 'x': x, 'y': y, 'population': 4}}
            for name, owner, slot, x, y in (('The Hive', 2, 0, 1, 3), ('Children of Earth', 1, 45, 0, 38))
        ]
        source = {'checkpoint_sha256': 'a' * 64, 'frame_sha256': 'b' * 64}
        stage = {'source': source, 'native': {'turn': 706}, 'year': 2806}
        witness = source | {'native_turn': 706, 'year': 2806, 'session_sha256': SESSION_SHA,
                            'original_executable_sha256': CAMPAIGN_PROVENANCE['executable_sha256'],
                            'faction_market_native_fields': MARKET_FIELDS, 'faction_energy': energy,
                            'original_installed_headquarters': hq}
        world = {'native': {'bases': [r['native_base'] for r in hq]},
                 'relationships': {key: {'energy': value} for key, value in energy.items()}}
        self.assertEqual(verify_market(witness, stage, world)['faction_market_native_fields']['player:2'],
                         {'deadline_turn': 726, 'stake': 1000})
        broken = deepcopy(witness)
        broken['original_installed_headquarters'][0]['native_base']['population'] += 1
        with self.assertRaisesRegex(ValueError, 'headquarters city differs'):
            verify_market(broken, stage, world)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '6ff058ddd74fc280e0d41356a311ecb8747725238a2e1398c7717ad7675c8e00')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        stages = {s['id']: s for s in doc['route']}
        self.assertEqual(stages[FREE]['world'], stages[FOCUS]['world'])
        self.assertEqual(stages[MARKET]['native']['turn'], 706)

    def test_locations_index_observed_upgrade_controls_and_hive_headquarters(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        upgrade, = [r for r in rows if r['checkpoint'] == FREE and r['label'] == 'Yes To All' and r['kind'] == 'point']
        self.assertEqual((upgrade['space'], upgrade['point']), (VIEWPORT_SPACE, [224, 394]))
        head, = [r for r in rows if r['checkpoint'] == MARKET and r['label'] == 'The Hive Headquarters']
        self.assertEqual((head['space'], head['point'], head['actor']['native_slot']), (MAP_TILE, [1, 3], 0))
        vehicle, = [r for r in rows if r.get('home_base_id') == 46 and r['label'] == 'Recon Speeder']
        self.assertEqual((vehicle['space'], vehicle['point'], vehicle['actor']['native_slot']), (MAP_TILE, [4, 38], 94))
