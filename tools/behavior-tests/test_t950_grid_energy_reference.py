"""Check the recorded original Grid completion energy samples and Datalinks entry without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t950_grid_energy_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t950-grid-energy.json')


class Trace950GridEnergyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        for field in ('source_seal', 'grid_reference_sha256'):
            self.assertEqual(reference[field], self.fixture[field])
        contract.validate(self.output, self.fixture)

    def test_article_selection_and_description_are_actual_original_paint(self):
        category, article, returned = (self.points[k] for k in ('secret-projects', 'planetary-energy-grid', 'datalinks-return'))
        ui = contract.grid.elements(article)
        self.assertEqual(contract.grid.elements(category)['grid-row']['bounds'], [147, 449, 285, 462])
        self.assertEqual(category['pointer_input'], {'control': 'grid-row', 'click_viewport_point': [216, 455]})
        self.assertEqual(ui['article-heading']['bounds'], [475, 45, 758, 57])
        self.assertEqual(ui['grid-selected-row']['bounds'], [145, 446, 319, 462])
        self.assertTrue(ui['grid-selected-row']['selected'])
        self.assertEqual(ui['exit']['bounds'], [514, 502, 760, 522])
        self.assertEqual(article['datalinks']['history'], [34, 110102, 110106])
        self.assertEqual(article['project_description'], contract.DESCRIPTION)
        self.assertEqual(returned['world_sha256'], self.points['MY3056']['world_sha256'])

    def test_direct_flags_and_counter_readbacks_identify_the_actual_cities(self):
        before, pending, settled, followup = [contract.by_tile(self.points[k]) for k in
                                              ('MY3054', 'notice-955-1', 'MY3055', 'MY3056')]
        self.assertEqual({tile: row['facilities'] for tile, row in before.items()},
                         {tile: row['facilities'] for tile, row in pending.items()})
        observed = [(tile, pending[tile]['name'], before[tile]['energy_intake'], pending[tile]['energy_intake'])
                    for tile in before if before[tile]['energy_intake'] != pending[tile]['energy_intake']]
        self.assertEqual(observed, [((1, 3), 'The Hive', 34, 33), ((32, 20), 'Sparta Command', 9, 10)])
        for rows in (pending, settled, followup):
            self.assertEqual(rows[32, 20]['economy_total'], 32)
            self.assertFalse(rows[4, 38]['energy_bank_flag'])
            self.assertTrue(rows[0, 38]['energy_bank_flag'])
        self.assertIn(26, followup[32, 20]['facilities'])
        self.assertNotIn(26, settled[32, 20]['facilities'])

    def test_followup_notices_and_stock_stay_in_the_measured_year(self):
        notices = [self.points[k] for k in ('notice-956-1', 'notice-956-2')]
        self.assertEqual([(p['notice_city']['tile_xy'], p['native_turn'], p['toward_native_turn']) for p in notices],
                         [([14, 60], 955, 956), ([17, 13], 955, 956)])
        self.assertTrue(all(p['pointer_input']['click_viewport_point'] == [511, 432] for p in notices))
        terminal = self.points['MY3056']
        self.assertEqual(terminal['native_counts'], {'factions': 7, 'cities': 40, 'actors': 403, 'tiles': 1600})
        self.assertEqual((terminal['city']['project_label'], terminal['city']['minerals']), ('tree-farm', 20))
        self.assertEqual(terminal['project']['location_slot'], 1)

    def test_location_index_includes_project_row_description_and_native_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'planetary-energy-grid' and row.get('bounds') == [145, 446, 319, 462]
                            and row.get('element_state', {}).get('selected') for row in index))
        self.assertTrue(any(row['checkpoint'] == 'planetary-energy-grid' and row.get('bounds') == [355, 285, 845, 298]
                            and row.get('viewport_size') == [1024, 768] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY3056' and row.get('point') == [32, 20]
                            and row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 19)
        self.assertEqual({row['checkpoint']: row['point'] for row in clicks}, {
            stage['id']: stage['pointer_input']['click_viewport_point']
            for stage in self.points.values() if 'pointer_input' in stage
        })
        energy_sites = [row for row in index if '/city_energy/' in row['pointer'] and row['pointer'].endswith('/tile_xy')]
        self.assertEqual(len(energy_sites), 240)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['label'], row['point']) for row in energy_sites}, {
            f'/observations/0/output/trace/{phase}/city_energy/{slot}/tile_xy':
                (stage['id'], city['name'], city['tile_xy'])
            for phase, stage in enumerate(self.output['trace'])
            for slot, city in enumerate(stage.get('city_energy', ()))
        })

    def test_fabricated_bank_flag_or_authored_number_is_rejected(self):
        for key, update in (
                ('notice-955-1', lambda p: p['city_energy'][1]['facilities'].remove(7)),
                ('planetary-energy-grid', lambda p: p['project_description'].update(stockpile_energy_higher_returns_percent=50)),
                ('MY3056', lambda p: p['faction_credits'].update({'player:2': 3056}))):
            with self.subTest(stage=key):
                output = deepcopy(self.output)
                update(next(p for p in output['trace'] if p['id'] == key))
                with self.assertRaises(ProtocolError):
                    contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
