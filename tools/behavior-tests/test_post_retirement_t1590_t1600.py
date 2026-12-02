"""Focused original typed archive checks with opt-in owner fixtures."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1590_t1600_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_GAIAN_GROWTH_SOURCES, VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PINS = {
    1590: (5176600, '6f65ee3c7b0fd8e64ae9cb81254c9a53cb7efb66fc0d8e74b6761f8d88a01cd3'),
    1600: (5190244, 'c4ac15c9c1f7872e1850f939c1805b603a43bdf67d9fd93cf519b55accdbcb61'),
}
FIXTURES = ('CROSSFIRE_T1590_T1600_TYPED_DIR', 'CROSSFIRE_T1590_T1600_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_census_and_archive_seam(self):
        self.assertEqual(trace.window_years(1590), tuple(range(3681, 3692)))
        self.assertEqual(trace.window_years(1600), tuple(range(3691, 3702)))
        self.assertEqual(trace.prior_hash(1600), PINS[1590][1])
        for turn, config in trace.WINDOWS.items():
            self.assertEqual([trace.actor_count(y) for y in trace.window_years(turn)],
                             config['proof']['original_actor_counts'])


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {}
        typed, initial_prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            prior = {scope: initial_prior for scope in ('live', 'mirror')}
            for turn, pin in PINS.items():
                results = {}
                for scope in prior:
                    output = trace.serialize(typed / f'{scope}-{turn}.json', prior[scope], turn)
                    stored = Path(work) / f'{scope}-{turn}.json'
                    stored.write_bytes(output)
                    results[scope] = stored.read_bytes()
                    if results[scope] != output or (len(output), sha256(output).hexdigest()) != pin:
                        raise AssertionError(f'T{turn} {scope} stored archive pin differs')
                    trace.validate(json.loads(results[scope]))
                    prior[scope] = stored
                if results['live'] != results['mirror']:
                    raise AssertionError(f'T{turn} independently chained outputs differ')
                cls.docs[turn] = json.loads(results['live'])

    def test_growth_markets_riot_receipts_and_seam(self):
        first, second = (self.docs[t] for t in PINS)
        self.assertEqual(first['route'][-1], second['route'][0])
        for doc, save, files, riots in ((first, 3355, 164, 7), (second, 3428, 165, 10)):
            audit = doc['audit']
            notices = audit['ui_measurements']
            self.assertEqual(len(doc['route']), 11)
            self.assertEqual(sum(r['action'] == 'turn-complete' for r in doc['original_journal']), 10)
            self.assertEqual(audit['save_game']['actual_original_confirm_action_index'], save)
            self.assertEqual(audit['save_game']['number_of_preexisting_native_saves'], files)
            self.assertEqual(sum(e['id'].endswith(':market') for e in notices), 10)
            paired = [e for e in notices if e['id'].endswith(':civil-disorder')]
            self.assertEqual(len(paired), riots)
            for event in paired:
                self.assertEqual([phase['acknowledgment']['point'] for phase in event['phases']],
                                 [[511, 452], [675, 482]])
        growth = first['audit']['growth_city_samples']
        oak = [growth[str(y)]['measurement']['original_gaian_cities'][1] for y in (3681, 3682)]
        self.assertEqual([c['native_city']['population'] for c in oak], [6, 7])
        self.assertEqual([c['native_city']['raw_nutrients'] for c in oak], [35, 2])

    def test_reset_endpoint_counts_and_pending_attestation(self):
        episodes = self.docs[1600]['audit']['episodes']
        reset = next(e for e in episodes if e['source_id'].endswith('fourth-stock-reset-no-observed-actor'))
        samples = reset['measurement']['native_original_samples']
        self.assertEqual([s['observed_gaian_queues'][1]['minerals'] for s in samples], [47, 47, 47, 47, 0])
        before, after = [e['counts_by_design'] for e in reset['strict_hive_design_counts']]
        self.assertEqual([sum(before.values()), sum(after.values())], [2026, 2034])
        self.assertEqual(after['131'] - before['131'], 5)
        self.assertEqual(reset['pending_design_change_basis'], 'owner-attested typed deltas and census totals')

    def test_rejects_mismatched_settled_growth_receipt(self):
        doc = self.docs[1600]
        audit = doc['audit']
        growth = audit['growth_city_samples']
        sample = growth['3695'] | {'measurement': growth['3695']['measurement'] | {'checkpoint_sha256': '0' * 64}}
        with self.assertRaisesRegex(ValueError, 'growth receipt'):
            trace.validate(doc | {'audit': audit | {'growth_city_samples': growth | {'3695': sample}}})


class ResetPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        sources = {int(source.stem.rsplit('my', 1)[-1]) - 2101: source for source in RECOVERED_GAIAN_GROWTH_SOURCES}
        cls.raw, cls.geometry, cls.rows = {}, {}, {}
        for turn in PINS:
            source = sources[turn]
            cls.raw[turn] = (root / source).read_bytes()
            cls.geometry[turn] = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.rows[turn] = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        sidecars = {
            1590: (54_807, 'eb578dde68485923fd8b59fe9f5c05cc47413d0c6c625f7ebbbcef8057538cb1'),
            1600: (89_986, '0e946df8a20027639ef97bf4d61f71c5172b81d09be2e85f73a25025424d440d'),
        }
        for turn, raw in self.raw.items():
            self.assertEqual((len(raw), sha256(raw).hexdigest()), PINS[turn])
            geometry = self.geometry[turn]
            self.assertEqual((len(geometry), sha256(geometry).hexdigest()), sidecars[turn])
            trace.validate(json.loads(raw))

    def test_market_riot_and_save_controls_resolve_the_original_points(self):
        for turn, rows in self.rows.items():
            doc = json.loads(self.raw[turn])
            clicks = {r['original_action_index']: r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE}
            rectangles = {(r['source'], r['pointer']): r for r in rows if r['kind'] == 'rectangle'}
            self.assertEqual(len(clicks), 35 if turn == 1590 else 41)
            market = [r for r in clicks.values() if 'related_native_market' in r]
            self.assertEqual(len(market), 10)
            self.assertEqual([r['original_action_index'] for r in market if 'control_region_rgb_sha256' in r],
                             [3306 if turn == 1590 else 3358])
            phases = [phase for notice in doc['audit']['ui_measurements'] for phase in notice.get('phases', ())]
            self.assertEqual(len(phases), 14 if turn == 1590 else 20)
            original_dialogs = [r for r in rows if r.get('role') == 'dialog-region']
            self.assertEqual(len(original_dialogs), len(phases))
            self.assertTrue(all(r['bounds'] == [175, 255, 843, 497] for r in original_dialogs))
            self.assertEqual({r['original_action_index'] for r in original_dialogs},
                             {p['acknowledgment']['index'] for p in phases})
            for phase in phases:
                ack = phase['acknowledgment']
                click = clicks[ack['index']]
                self.assertEqual((click['point'], click['viewport_sha256']), (ack['point'], ack['actual_frame']['sha256']))
                control = click['related_control']
                left, top, right, bottom = rectangles[control['source'], control['pointer']]['bounds']
                x, y = click['point']
                self.assertTrue(left <= x < right and top <= y < bottom)
            save = clicks[3355 if turn == 1590 else 3428]
            self.assertEqual(save['point'], [437, 512])

    def test_settled_growth_and_fourth_oak_reset_locations(self):
        for turn, rows in self.rows.items():
            city_samples = [r for r in rows if r['kind'] == 'point' and r['space'] == MAP_TILE and 'stored_intakes' in r]
            self.assertEqual(len(city_samples), 22)
            oak = [r for r in city_samples if r['point'] == [4, 38]]
            self.assertEqual([r['observed_city_population'] for r in oak], [6] + [7] * 10 if turn == 1590 else [7] * 11)
        reset = [r for r in self.rows[1600] if r.get('prototype_actor_count') == 0 and r['point'] == [4, 38]]
        self.assertEqual([(r['checkpoint'], r['production_minerals']) for r in reset],
                         [('prior_settled', 47), ('market_pending', 47), ('riot_pending', 47),
                          ('riot_proceed_focused', 47), ('next_settled', 0)])
        self.assertTrue(all(r['prototype_flags'] == 5 and r['production_project'] == 75 for r in reset))

    def test_selected_original_actor_slots_link_to_all_four_present_native_phases(self):
        rows = [r for r in self.rows[1600] if r['pointer'].startswith('/original_pending_actor_locations/')]
        self.assertEqual(len(rows), 32)
        phases = {name: [r for r in rows if r['checkpoint'] == name] for name in (
            'market_pending', 'riot_pending', 'riot_proceed_focused', 'next_settled')}
        self.assertEqual(sum(map(len, phases.values())), len(rows))
        for present in phases.values():
            self.assertEqual([r['actor']['native_slot'] for r in present], list(range(2040, 2048)))
            self.assertEqual({r['actor']['owner_slot'] for r in present}, {2})
        self.assertEqual([(r['native_design_id'], r['point']) for r in phases['market_pending']],
                         [(162, [1, 3]), (181, [32, 20]), (155, [9, 13]), (131, [14, 60]),
                          (131, [4, 76]), (131, [14, 24]), (131, [12, 48]), (131, [17, 1])])
