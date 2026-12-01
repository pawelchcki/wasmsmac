"""Verify original Probability Mechanics and the alternate research choice without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t970_probability_research_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t970-probability-research.json')


class Trace970ProbabilityResearchTests(unittest.TestCase):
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
        self.assertEqual(reference['uninterrupted_witness'], self.fixture['uninterrupted_witness'])
        self.assertEqual(self.points['MY3071']['native_counts'],
                         {'factions': 7, 'cities': 40, 'actors': 513, 'tiles': 1600})
        contract.validate(self.output, self.fixture)

    def test_original_award_occurs_before_the_chooser(self):
        p = self.points
        old, award, offer = (p[k] for k in ('MY3074', 'probability-mechanics-award', 'research-chooser'))
        self.assertLess(self.output['events'].index(award['id']), self.output['events'].index(offer['id']))
        self.assertEqual(old['research'][0]['accumulated'], 220)
        self.assertEqual((award['research'][0]['target_id'], award['research'][0]['accumulated']), (-1, 224))
        self.assertEqual(set(award['research'][0]['owned_tech_ids']) - set(old['research'][0]['owned_tech_ids']), {29})
        self.assertEqual(contract.elements(award)['title']['bounds'], [346, 136, 679, 175])
        self.assertEqual(contract.elements(award)['ok']['bounds'], [252, 649, 772, 669])
        self.assertEqual(contract.elements(award)['tachyon-field']['bounds'], [256, 372, 340, 386])
        self.assertEqual(contract.elements(award)['probability-sheath']['bounds'], [256, 474, 386, 488])
        self.assertEqual(contract.elements(award)['nanometallurgy-unlock']['bounds'], [517, 372, 610, 386])

    def test_painted_four_cards_and_actual_alternate_selection(self):
        offer = self.points['research-chooser']
        widgets = contract.elements(offer)
        self.assertEqual([(r['technology_id'], r['name']) for r in offer['offers']], contract.OFFERS)
        self.assertEqual([r['id'] for r in widgets.values() if r.get('highlighted')], ['card-0-0'])
        self.assertEqual(widgets['card-0-1']['bounds'], [275, 206, 508, 587])
        self.assertEqual(offer['pointer_input'], {'control': 'card-0-1', 'click_viewport_point': [391, 312]})
        self.assertEqual(self.output['uninterrupted']['choice']['id'], 15)
        self.assertEqual(self.points['probability-mechanics-award']['native_counts']['actors'], 558)
        self.assertEqual(self.output['uninterrupted']['award_actor_count'], 560)

    def test_first_ordinary_credit_and_preserved_facilities(self):
        points = self.points
        new, nxt = (points[k]['research'][0] for k in ('MY3075', 'MY3076'))
        self.assertEqual((new['target_id'], new['accumulated']), (61, 5))
        self.assertEqual((nxt['target_id'], nxt['accumulated']), (61, 14))
        self.assertNotIn(61, nxt['owned_tech_ids'])
        for year in range(3071, 3077):
            point = points[f'MY{year}']
            oak, = (c for c in point['gaian_cities'] if c['tile_xy'] == [4, 38])
            self.assertIn(19, oak['facilities'])
            self.assertEqual(len(point['research']), 7)
            self.assertEqual(len(point['market_slots']), 7)

    def test_all_seven_original_slots_remain_independently_observed(self):
        points = [self.points[f'MY{year}'] for year in range(3071, 3077)]
        self.assertEqual(len(self.points), 28)
        self.assertEqual(len(self.output['events']), 17)
        hive = [point['research'][1] for point in points]
        self.assertEqual([row['target_id'] for row in hive], [88] * 6)
        self.assertEqual([row['accumulated'] for row in hive], [4695, 2579, 625, 5000, 3273, 1741])
        self.assertTrue(all(row['owned_tech_ids'] == hive[0]['owned_tech_ids'] for row in hive))
        self.assertTrue(all(point['research'][2:] == points[0]['research'][2:] for point in points))
        self.assertEqual([point['market_slots']['player:2']['deadline_turn'] for point in points],
                         [990, 990, 992, 993, 994, 995])

    def test_real_market_year_agrees_with_native_and_is_spatially_indexed(self):
        notice = self.points['notice-976-2']
        self.assertEqual(notice['native_turn'], 975)
        self.assertEqual(notice['market_slots']['player:2'], {'deadline_turn': 995, 'stake': 1000})
        self.assertEqual(notice['painted_deadline_year'], 3095)
        self.assertEqual(notice['pointer_input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(r['checkpoint'] == 'notice-976-2' and r.get('viewport_size') == [1024, 768] and
                            r.get('bounds') == [475, 333, 506, 345] for r in index))
        self.assertTrue(any(r['checkpoint'] == 'research-chooser' and r.get('bounds') == [275, 206, 508, 587]
                            for r in index))

    def test_contract_rejects_replacing_actual_choice_with_the_primary_choice(self):
        output = deepcopy(self.output)
        next(p for p in output['trace'] if p['id'] == 'MY3075')['research'][0]['target_id'] = 15
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


    def test_index_resolves_each_original_control_and_four_research_titles(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            rows = list(locations(directory, ('rectangle', 'point')))
        clicked = [row for row in rows if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(point['id'], point['pointer_input']['control'], point['pointer_input']['click_viewport_point'])
                    for point in self.output['trace'] if 'pointer_input' in point]
        self.assertEqual(len(expected), 27)
        self.assertEqual([(row['checkpoint'], row['control_id'], row['point']) for row in clicked], expected)
        by_pointer = {row['pointer']: row for row in rows}
        for entry in clicked:
            choice = self.points[entry['checkpoint']]
            control = contract.elements(choice)[entry['control_id']]
            source = by_pointer[entry['control_pointer']]
            self.assertEqual((source['checkpoint'], source['bounds']), (entry['checkpoint'], control['bounds']))
        cards = contract.elements(self.points['research-chooser'])
        self.assertEqual([cards[f'card-0-{i}-label']['label'].upper() for i in range(4)],
                         ['NANOMETALLURGY', 'PLANETARY ECONOMICS', 'UNIFIED FIELD THEORY', 'FIELD MODULATION'])
        (choice,) = [row for row in clicked if row['checkpoint'] == 'research-chooser']
        self.assertEqual((choice['control_id'], choice['point']), ('card-0-1', [391, 312]))


if __name__ == '__main__':
    unittest.main()
