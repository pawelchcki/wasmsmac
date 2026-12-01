"""Verify the original zero-credit facility sale observation without game assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t970_oak_sale_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t970-oak-sale.json')


class Trace970OakSaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['source_seal'], self.fixture['source_seal'])
        self.assertEqual(self.points['MY3071']['native_counts'],
                         {'factions': 7, 'cities': 40, 'actors': 513, 'tiles': 1600})
        contract.validate(self.output, self.fixture)

    def test_single_site_offer_cancel_and_confirmation(self):
        p = self.points
        self.assertEqual(p['cancel-menu']['sale_focus'], 'never-mind')
        self.assertEqual(p['cancel-menu-scrap']['sale_focus'], 'scrap')
        self.assertEqual(p['cancel-quote']['quoted_energy'], 100)
        self.assertEqual(p['cancel-quote']['sale_focus'], 'never-mind')
        self.assertEqual(p['sale-quote']['quoted_energy'], 100)
        self.assertEqual(p['sale-focused']['sale_focus'], 'scrap')
        self.assertEqual(p['sale-canceled']['world_sha256'], p['oak-before']['world_sha256'])
        self.assertEqual(p['sale-canceled']['faction_credits'], p['oak-before']['faction_credits'])
        self.assertEqual(p['sale-canceled']['city'], p['oak-before']['city'])
        self.assertTrue(all(x['pointer_input'].get('control') != 'scrap-all' for x in p.values()
                            if 'pointer_input' in x))
        self.assertEqual(p['sale-confirmed']['faction_credits']['player:1'], 100)

    def test_sale_reduces_adjusted_minerals_without_reassigning_support(self):
        before, after = (self.points[key] for key in ('oak-before', 'sale-confirmed'))
        self.assertEqual(before['city']['facilities'], [3, 6, 11, 19, 24])
        self.assertEqual(after['city']['facilities'], [3, 6, 11, 24])
        self.assertEqual(before['painted_minerals'], {'intake': 3, 'used': 1, 'surplus': 2})
        self.assertEqual(after['painted_minerals'], {'intake': 2, 'used': 1, 'surplus': 1})
        self.assertEqual(after['city']['mineral_fields']['mineral_intake'], 2)
        self.assertEqual(after['city']['mineral_fields']['minerals_stored'], 1)
        self.assertEqual(before['city']['supported_units'], after['city']['supported_units'])
        self.assertEqual(before['capital'], after['capital'])
        self.assertEqual(before['nearby_actors'], after['nearby_actors'])
        self.assertEqual({row['tile_xy'][0] for row in after['nearby_actors']}, {2, 4, 6})

    def test_budget_cost_changes_before_the_native_maintenance_counter(self):
        p = self.points
        self.assertEqual(p['before-budget-oak']['painted_budget'],
                         {'reserves': 0, 'total-income': 9, 'total-maintenance': -16, 'city-cost': 10})
        self.assertEqual(p['after-budget-oak']['painted_budget'],
                         {'reserves': 100, 'total-income': 9, 'total-maintenance': -12, 'city-cost': 6})
        self.assertEqual([p[key]['facility_maintenance']['player:1'] for key in
                          ('before-budget-oak', 'sale-confirmed', 'after-budget-oak')], [16] * 3)
        self.assertEqual([p[key]['painted_budget']['city-cost'] for key in
                          ('before-budget', 'after-budget')], [6, 6])

    def test_one_ordinary_turn_settles_observed_maintenance(self):
        p = self.points
        self.assertEqual(len(p), 33)
        self.assertEqual(p['notice-972-3']['facility_maintenance']['player:1'], 0)
        self.assertEqual(p['notice-972-3']['pointer_input'],
                         {'control': 'proceed', 'click_viewport_point': [510, 452]})
        self.assertEqual(p['notice-972-3-proceed']['pointer_input'],
                         {'control': 'ok', 'click_viewport_point': [676, 482]})
        self.assertEqual(p['next-budget-oak']['painted_budget'],
                         {'reserves': 99, 'total-income': 11, 'total-maintenance': -12, 'city-cost': 6})
        self.assertEqual(p['MY3072']['facility_maintenance']['player:1'], 12)
        self.assertEqual(p['MY3072']['painted_gaian_credits'], 99)
        self.assertEqual(p['MY3072']['city']['facilities'], p['sale-confirmed']['city']['facilities'])

    def test_location_index_includes_quote_confirmation_and_native_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'sale-focused' and row.get('viewport_size') == [1024, 768] and
                            row.get('bounds') == [183, 479, 838, 499] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'sale-confirmed' and row.get('point') == [4, 38] and
                            row['space'] == 'original-map-tile' for row in index))

    def test_original_sale_inputs_and_actor_locations_resolve(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            rows = list(locations(directory, ('rectangle', 'point')))
        clicked = [row for row in rows if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(point['id'], point['pointer_input']['click_viewport_point'])
                    for point in self.output['trace'] if 'pointer_input' in point]
        self.assertEqual(len(expected), 31)
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicked], expected)
        linked = [row for row in clicked if 'control_pointer' in row]
        self.assertEqual(len(linked), 30)
        by_pointer = {row['pointer']: row for row in rows}
        for entry in linked:
            point = self.points[entry['checkpoint']]
            control = contract.elements(point)[point['pointer_input']['control']]
            source = by_pointer[entry['control_pointer']]
            self.assertEqual((entry['control_id'], source['checkpoint'], source['bounds']),
                             (control['id'], entry['checkpoint'], control['bounds']))
        (site,) = [row for row in clicked if 'control_pointer' not in row]
        self.assertEqual((site['checkpoint'], site['point']), ('oak-before-located', [576, 288]))
        (projection,) = [row for row in rows if row['checkpoint'] == site['checkpoint'] and
                         row['pointer'].endswith('/oak_center_xy')]
        self.assertEqual((projection['space'], projection['point']), ('viewport-pixels-top-left', site['point']))
        (target,) = [row for row in rows if row['checkpoint'] == site['checkpoint'] and
                     row['pointer'].endswith('/pointer_input/target_tile_xy')]
        self.assertEqual((target['space'], target['point']), ('original-map-tile', [4, 38]))

        cities = [row for row in rows if row['pointer'].endswith(('/city/tile_xy', '/capital/tile_xy'))]
        self.assertEqual(len(cities), 66)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot']) for row in cities},
                         {((0, 38), 38), ((4, 38), 39)})
        units = [row for row in rows if '/nearby_actors/' in row['pointer']]
        self.assertEqual(len(units), 132)
        self.assertEqual([(row['checkpoint'], row['point'], row['actor']) for row in units], [
            (point['id'], unit['tile_xy'], {'kind': 'unit', 'owner_slot': unit['owner_slot'],
                                          'native_slot': unit['native_slot']})
            for point in self.output['trace'] for unit in point['nearby_actors']
        ])

    def test_contract_rejects_gifting_more_than_the_painted_confirmation(self):
        output = deepcopy(self.output)
        next(p for p in output['trace'] if p['id'] == 'sale-confirmed')['faction_credits']['player:1'] += 1
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
