"""Check the original TRACE950 Soil Enricher cancellation through the Nexus."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-terraform-cancel'
SOIL = 'workshop-t950-soil-enricher'
PHASES = ('soil-enricher-issued', 'nexus-shortcut-observed', 'nexus-root-menu', 'hq-menu', 'nexus-report', 'nexus-former-selected',
          'orders-cleared', 'returned-after-cancel', '956-uhq-power', 'next-year-after-cancel')
VIEWPORT, SITE = [1024, 768], [5, 37]


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950TerraformCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = reference(SLUG)
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_prior_branch_through_work_assignment(self):
        _, soil_archive, soil, digest = reference(SOIL)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], soil_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['soil_archive_sha256'])
        self.assertEqual(self.output['load'], soil['load'])
        self.assertEqual(self.output['replayed_birth_checkpoints'], soil['replayed_birth_checkpoints'])
        self.assertEqual(self.output['replayed_field_checkpoints'], [point['id'] for point in soil['trace'][:9]])
        self.assertEqual(tuple(self.phases), PHASES)
        initial = self.phases['soil-enricher-issued']
        self.assertEqual({key: value for key, value in initial.items() if key != 'input'},
                         {key: value for key, value in soil['trace'][8].items() if key != 'input'})
        self.assertEqual(elements(initial)['turns-to-go']['label'], 'TURNS TO GO: 4')
        self.assertEqual(initial['input'], {'control': 'military-command-nexus-shortcut', 'key': 'F7'})
        shortcut = self.phases['nexus-shortcut-observed']
        self.assertEqual((shortcut['world'], shortcut['locations']), (initial['world'], initial['locations']))

    def test_original_hq_and_nexus_report_select_one_original_design(self):
        with_hq, opened, chosen = (self.phases[name] for name in ('hq-menu', 'nexus-report', 'nexus-former-selected'))
        command = elements(with_hq)['military-command-nexus']
        self.assertEqual((command['label'], command['bounds'], command['enabled']),
                         ('MILITARY COMMAND NEXUS...', [140, 620, 423, 640], True))
        self.assertEqual(with_hq['input'], {'control': 'military-command-nexus', 'click_viewport_point': [260, 630]})
        for point in (opened, chosen):
            roster = point['visible_nexus_roster']
            self.assertEqual([row['design'] for row in roster], [0, 1, 64, 65, 67, 70, 71, 72])
            self.assertEqual(Counter(unit['prototype_id'] for unit in point['world']['native']['units'] if unit['owner'] == 1),
                             {row['design']: row['active'] for row in roster})
            self.assertEqual(roster[-1], {'design': 72, 'name': 'SUPER FORMERS', 'active': 1, 'production': 1, 'lost': 0,
                                         'selected': point == chosen})
        self.assertEqual(opened['input'], {'control': 'design-72', 'click_viewport_point': [425, 351]})
        self.assertEqual(elements(chosen)['design-72']['bounds'], [193, 332, 831, 373])
        self.assertEqual(elements(chosen)['cancel-orders']['bounds'], [788, 643, 1011, 663])
        self.assertEqual(elements(chosen)['all-filter-tally']['label'], '14-1-0')
        self.assertEqual(chosen['input'], {'control': 'cancel-orders', 'click_viewport_point': [898, 653]})

    def test_native_cancel_changes_only_the_order_in_the_same_world(self):
        before, after, returned = (self.phases[name] for name in ('nexus-former-selected', 'orders-cleared', 'returned-after-cancel'))
        original = before['worker']
        changed = {**original, 'order_code': 0}
        self.assertEqual((original['runtime_id'], original['order_code'], original['work'], original['movement_spent']), (395, 5, 4, 3))
        self.assertEqual(after['worker'], changed)
        units = [changed if unit == original else unit for unit in before['world']['native']['units']]
        expected = {**before['world'], 'native': {**before['world']['native'], 'units': units}}
        self.assertEqual(after['world'], expected)
        self.assertEqual(after['locations'], before['locations'])
        self.assertEqual(after['visible_nexus_roster'], before['visible_nexus_roster'])
        self.assertEqual(returned['world'], {**expected, 'diplomacy': {**expected['diplomacy'], 'modal': 0}})
        self.assertEqual(elements(returned)['unit-orders']['label'], 'NO ORDERS')
        self.assertEqual(elements(returned)['unit-moves']['label'], 'ALREADY MOVED')
        self.assertEqual(elements(returned)['tile-improvement']['label'], 'FARM')

    def test_next_original_turn_keeps_work_without_an_order_or_improvement(self):
        outcome = self.output['outcome']
        final = self.phases['next-year-after-cancel']
        unchanged_work = {**outcome['after_cancel'], 'runtime_id': 384, 'movement_spent': 0}
        self.assertEqual((final['worker'], outcome['next_turn'], final['native_turn']), (unchanged_work, unchanged_work, 957))
        self.assertEqual(final['world']['selection'], {'mode': 1, 'selected_native_slot': 384})
        self.assertEqual(outcome['same_original_turn_without_cancellation'],
                         {**unchanged_work, 'work': 8, 'movement_spent': 3, 'order_code': 5})
        for point in self.phases.values():
            self.assertEqual([row['id'] for row in point['world']['native']['players']], list(range(1, 8)))
            self.assertEqual(point['work_tile'], final['work_tile'])
            self.assertEqual(point['work_tile']['items'], 537957378)
            self.assertEqual((point['all_faction_energy']['player:1'], point['oak_native_minerals']['mineral_surplus'],
                              point['oak']['project'], point['oak']['waiting']), (0, 1, 72, []))
        self.assertEqual(final['oak']['minerals'], 4)

    def test_viewport_and_native_site_bindings(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'orders-cleared' and space == MAP_TILE and value == SITE
                            for kind, _, _, phase, space, value in geometry))
        self.assertEqual(self.phases['orders-cleared']['work_site_viewport_point'], [576, 288])
        for point in self.phases.values():
            click = point.get('input')
            if click and 'click_viewport_point' in click:
                x, y = click['click_viewport_point']
                left, top, right, bottom = elements(point)[click['control']]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom, point['id'])


if __name__ == '__main__':
    unittest.main()
