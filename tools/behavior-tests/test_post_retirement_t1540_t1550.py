"""Focused tests using only the two owner-projected typed fixtures and public prior."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1540_t1550_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_EPIDEMIC_SOURCE, RECOVERED_LATE_MARKET_SOURCE, VIEWPORT_SPACE,
    recovered_save_campaign_locations,
)

PRIOR = (Path(__file__).parent / 'state_trace/recovered-campaign-observations/citizen-gaian-my3631.json')
PINS = {
    1540: (5166600, trace.T1540_ARCHIVE_SHA),
    1550: (5197747, 'cea562f83cc4eeb9a4e08b1131b933110989124b8e3c3868b8b3d42c22072a33'),
}


class OriginalTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        private_fixtures = [f'T{turn}_{scope}_FACTS' for turn in PINS for scope in ('TYPED', 'RECOVERY')]
        if any(not os.environ.get(key) for key in private_fixtures):
            raise unittest.SkipTest('Set typed original and recovery fixtures for T1540 and T1550')
        cls.docs = {}
        with TemporaryDirectory() as work:
            prior = PRIOR
            for turn in PINS:
                original, recovery = (
                    trace.serialize(Path(os.environ[f'T{turn}_{scope}_FACTS']), prior, turn)
                    for scope in ('TYPED', 'RECOVERY')
                )
                if original != recovery:
                    raise AssertionError(f'T{turn} normalized copies differ')
                stored = Path(work) / f't{turn}.json'
                stored.write_bytes(original)
                reread = stored.read_bytes()
                if reread != original or (len(reread), sha256(reread).hexdigest()) != PINS[turn]:
                    raise AssertionError(f'T{turn} stored archive pin differs')
                cls.docs[turn] = json.loads(reread)
                trace.validate(cls.docs[turn])
                prior = stored

    def test_route_and_save_seams(self):
        first, second = (self.docs[t] for t in PINS)
        self.assertEqual(first['route'][-1], second['route'][0])
        for doc, save, files in ((first, 3086, 159), (second, 3151, 160)):
            self.assertEqual(len(doc['route']), 11)
            self.assertEqual(sum(r['action'] == 'turn-complete' for r in doc['original_journal']), 10)
            self.assertEqual(doc['original_journal'][-1]['index'], save)
            self.assertEqual(doc['audit']['save_game']['number_of_preexisting_native_saves'], files)

    def test_riot_inventory_and_market_bracket(self):
        for turn, count in ((1540, 10), (1550, 2)):
            notices = self.docs[turn]['audit']['ui_measurements']
            self.assertEqual(sum(e['id'].endswith(':market') for e in notices), 10)
            self.assertEqual(sum(e['id'].endswith(':civil-disorder') for e in notices), count)
        audit = self.docs[1550]['audit']
        notice = next(e for e in audit['ui_measurements'] if e['id'].endswith('3643:market'))
        pending = notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:2']
        settled = audit['settled_market'][2]['measurement']['faction_energy']['player:2']
        self.assertEqual((pending, settled), (128076, 32019))

    def test_paint_source_and_focus(self):
        episodes = self.docs[1550]['audit']['episodes']
        epidemic = next(e for e in episodes if e['source_id'].endswith('epidemic-oak-notice.measured-control'))
        self.assertIsNone(epidemic['input'])
        self.assertEqual(epidemic['acknowledgment']['index'], 3105)
        award = next(e for e in episodes if e['source_id'].endswith('award.native-and-unlock'))
        self.assertEqual(award['input']['index'], 3132)
        focus = [e['measurement'] for e in episodes if e['source_id'].endswith(('golden-age', 'golden-age-selected'))]
        self.assertEqual(len(focus), 2)
        self.assertEqual(focus[0], focus[1])
        self.assertNotIn('world_tiles', focus[0])

    def test_rejects_replaced_save_click(self):
        altered = self.docs[1550] | {'original_journal': self.docs[1550]['original_journal'][:]}
        altered['original_journal'][-1] = altered['original_journal'][-1] | {'point': [438, 512]}
        with self.assertRaises((ValueError, AssertionError)):
            trace.validate(altered)


class EpidemicPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.raw, cls.geometry, cls.rows = {}, {}, {}
        for turn, source in ((1540, RECOVERED_LATE_MARKET_SOURCE), (1550, RECOVERED_EPIDEMIC_SOURCE)):
            cls.raw[turn] = (root / source).read_bytes()
            cls.geometry[turn] = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.rows[turn] = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        sidecars = {
            1540: (76_716, 'ef350084eb183be6fbafb23085d0c58c22508a9c7480764997ab1a69b1366505'),
            1550: (33_984, '54f35caea636c138f3d6f693c8e3a91d2f0f90065c6692d57cd1aec7c1b83014'),
        }
        for turn, raw in self.raw.items():
            self.assertEqual((len(raw), sha256(raw).hexdigest()), PINS[turn])
            geometry = self.geometry[turn]
            self.assertEqual((len(geometry), sha256(geometry).hexdigest()), sidecars[turn])
            trace.validate(json.loads(raw))

    def test_original_epidemic_starvation_and_research_controls(self):
        rows = self.rows[1550]
        clicks = {r['original_action_index']: r for r in rows if r['space'] == VIEWPORT_SPACE and r['kind'] == 'point'}
        rectangles = {(r['source'], r['pointer']): r for r in rows if r['kind'] == 'rectangle'}
        def control(ix):
            related = clicks[ix]['related_control']
            return rectangles[related['source'], related['pointer']]
        self.assertTrue(clicks[3105]['control_region_rgb_sha256'])
        self.assertTrue(clicks[3143]['control_region_rgb_sha256'])
        self.assertEqual(control(3105)['bounds'], [182, 422, 840, 442])
        self.assertEqual(control(3118)['bounds'], control(3111)['bounds'])
        self.assertEqual(control(3119)['bounds'], control(3112)['bounds'])
        self.assertEqual((control(3118)['earlier_original_action'], control(3119)['earlier_original_action']), (3111, 3112))
        self.assertEqual([control(ix)['bounds'] for ix in (3121, 3122)], [[183, 442, 838, 462], [514, 472, 838, 492]])
        self.assertEqual(control(3133)['native_id'], 74)
        self.assertEqual([control(ix)['bounds'] for ix in (3132, 3133)], [[252, 649, 772, 669], [173, 143, 507, 651]])

    def test_native_city_effects_and_market_phases(self):
        rows = self.rows[1550]
        native = [r for r in rows if r['space'] == MAP_TILE]
        outbreak = [r for r in native if r.get('original_action_index') == 3105]
        self.assertEqual([(r['point'], r['observed_city_population']) for r in outbreak], [([0, 38], 7), ([4, 38], 7)])
        oak = [r for r in native if 'stored_nutrients' in r and r['point'] == [4, 38]]
        self.assertEqual([(r['observed_city_population'], r['stored_nutrients']) for r in oak[:4]],
                         [(7, 61), (8, -4), (7, -3), (6, 0)])
        reset = [r for r in native if 'prototype_actor_count' in r and r['point'] == [4, 38]]
        self.assertEqual([(r['production_minerals'], r['prototype_flags'], r['prototype_actor_count']) for r in reset],
                         [(47, 5, 0), (47, 5, 0), (0, 5, 0)])
        for turn, local in self.rows.items():
            market = [r for r in local if 'related_native_market' in r]
            self.assertEqual(len(market), 10)
            self.assertEqual(sum('control_region_rgb_sha256' in r for r in market), 4 if turn == 1550 else 0)
        self.assertEqual([len(json.loads(self.geometry[t])['original_notice_phases']) for t in (1540, 1550)], [20, 4])
