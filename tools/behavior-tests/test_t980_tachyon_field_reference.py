"""Verify the repeated original TRACE980 catalogue comparison and draft-only armour."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t980_tachyon_field_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t980-tachyon-field.json')


class Trace980TachyonTests(unittest.TestCase):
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
        self.assertEqual(reference['source_world'], self.fixture['source_world'])
        contract.validate(self.output, self.fixture)

    def test_original_catalogue_comparison_has_all_painted_entries_and_paired_bits(self):
        p = self.points
        self.assertNotIn(4, p['oak-before']['city']['facilities'])
        self.assertIn(4, p['capital-before']['capital']['facilities'])
        self.assertIn(29, p['MY3081']['research'][0]['owned_tech_ids'])
        self.assertEqual(contract.elements(p['capital-before'])['capital-perimeter-defense']['bounds'],
                         [720, 154, 822, 163])
        oak = p['city-picker-home']['catalogue']
        capital = p['capital-picker-home']['catalogue']
        self.assertIn('Perimeter Defense', [row['label'] for row in oak['options']])
        self.assertNotIn('Tachyon Field', [row['label'] for row in oak['options']])
        self.assertEqual(capital['options'][10],
                         {'label': 'Tachyon Field', 'native_id': 5, 'details': ['-No Minerals-', 'All Defense +100%']})
        for label, count in (('city', 24), ('capital', 25)):
            self.assertEqual(len(p[label + '-picker']['catalogue']['options']), count)
            painted = {card['id'] for key in ('-picker', '-picker-home')
                       for card in contract.elements(p[label + key]).values() if card['role'] == 'option'}
            self.assertEqual(painted, {f'option-{i}' for i in range(count)})

    def test_real_capital_card_moves_then_focuses_and_cancels(self):
        p = self.points
        self.assertEqual(contract.elements(p['capital-picker'])['option-10']['bounds'], [176, 177, 308, 282])
        home = p['capital-picker-home']
        self.assertEqual(contract.elements(home)['option-10']['bounds'], [176, 285, 308, 390])
        self.assertEqual(home['pointer_input'], {'control': 'option-10', 'click_viewport_point': [242, 337]})
        selected = p['capital-tachyon-focused']
        self.assertEqual(contract.elements(selected)['option-10-focus']['bounds'], [177, 286, 307, 389])
        self.assertEqual(contract.elements(selected)['option-10-detail-1']['bounds'], [212, 369, 274, 376])
        self.assertEqual(selected['pointer_input'], {'control': 'cancel', 'click_viewport_point': [665, 515]})
        self.assertEqual(p['capital-before']['capital'], p['capital-returned']['capital'])
        self.assertEqual(p['oak-before']['city'], p['city-returned']['city'])

    def test_workshop_real_shielding_choice_changes_only_draft_and_quote(self):
        p = self.points
        opened, picker, draft = (p[k] for k in ('workshop-open', 'workshop-armor-picker', 'workshop-armor-draft'))
        self.assertEqual(contract.elements(opened)['armor']['bounds'], [243, 360, 348, 451])
        self.assertEqual(contract.elements(picker)['cell-1-0']['bounds'], [243, 266, 348, 357])
        self.assertEqual(contract.elements(picker)['cell-1-0-name']['bounds'], [261, 270, 328, 288])
        self.assertEqual(picker['pointer_input'], {'control': 'cell-1-0', 'click_viewport_point': [295, 311]})
        self.assertEqual(draft['workshop_draft'], {**opened['workshop_draft'], 'armor_id': 5})
        self.assertEqual((opened['draft_armor']['rating'], draft['draft_armor']['rating']), (2, 6))
        self.assertEqual([row['workshop_preview']['cost_minerals'] for row in (opened, draft)], [72, 120])
        self.assertEqual(contract.elements(draft)['material-quote']['bounds'], [477, 229, 544, 238])
        self.assertEqual(draft['key_input'], {'key': 'Escape'})
        self.assertEqual(p['workshop-returned-map']['world_sha256'], p['workshop-scope-start']['world_sha256'])

    def test_all_seven_original_slots_and_city_support_hold_in_same_year(self):
        points = self.output['trace']
        baseline = points[0]
        self.assertEqual(len(points), 18)
        for point in points:
            self.assertEqual(point['native_turn'], 981)
            for key in ('research', 'market_slots', 'faction_credits', 'nearby_actors'):
                self.assertEqual(point[key], baseline[key])
            for city in ('city', 'capital'):
                self.assertEqual(point[city]['mineral_fields'], baseline[city]['mineral_fields'])
                self.assertEqual(point[city]['supported_units'], baseline[city]['supported_units'])

    def test_measured_capital_card_and_armour_are_spatially_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(r['checkpoint'] == 'capital-tachyon-focused' and r.get('viewport_size') == [1024, 768] and
                            r.get('bounds') == [176, 285, 308, 390] for r in index))
        self.assertTrue(any(r['checkpoint'] == 'workshop-armor-picker' and r.get('bounds') == [243, 266, 348, 357]
                            for r in index))
        self.assertTrue(any(r['checkpoint'] == 'capital-before' and r.get('point') == [0, 38] and
                            r['space'] == 'original-map-tile' for r in index))

    def test_original_site_input_and_control_locations(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            rows = list(locations(directory, ('rectangle', 'point')))
        clicks = [row for row in rows if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(p['id'], p['pointer_input']['click_viewport_point']) for p in self.output['trace']
                    if 'click_viewport_point' in p.get('pointer_input', {})]
        self.assertEqual(len(expected), 11)
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicks], expected)
        by_pointer = {row['pointer']: row for row in rows}
        bound = [row for row in clicks if 'control_pointer' in row]
        self.assertEqual(len(bound), 9)
        for entry in bound:
            point = self.points[entry['checkpoint']]
            control = contract.elements(point)[entry['control_id']]
            source = by_pointer[entry['control_pointer']]
            self.assertEqual((source['checkpoint'], source['bounds']), (entry['checkpoint'], control['bounds']))
        sites = [row for row in clicks if 'control_pointer' not in row]
        self.assertEqual([(row['checkpoint'], row['point']) for row in sites], [
            ('oak-before-located', [576, 288]), ('capital-located', [384, 288]),
        ])
        for entry, name, tile in zip(sites, ('oak', 'capital'), ([4, 38], [0, 38]), strict=True):
            checkpoint = entry['checkpoint']
            projection, = [row for row in rows if row['checkpoint'] == checkpoint and
                           row['pointer'].endswith(f'/{name}_center_xy')]
            native, = [row for row in rows if row['checkpoint'] == checkpoint and
                       row['pointer'].endswith('/pointer_input/target_tile_xy')]
            self.assertEqual((projection['space'], projection['point']), ('viewport-pixels-top-left', entry['point']))
            self.assertEqual((native['space'], native['point']), ('original-map-tile', tile))

    def test_contract_rejects_claiming_the_oak_catalogue_offers_tachyon(self):
        output = deepcopy(self.output)
        next(p for p in output['trace'] if p['id'] == 'city-picker')['target_indices'] = [10]
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
