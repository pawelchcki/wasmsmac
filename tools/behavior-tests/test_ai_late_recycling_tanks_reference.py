"""Asset-free checks for the original MY2621 Recycling Tanks purchase."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_recycling_tanks_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-recycling-tanks.json')


class LateRecyclingTanksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_pinned_original_two_fresh_trace520_replays(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(list(self.trace), list(contract.STAGES))
        contract.validate(self.output, self.fixture)

    def test_actual_catalogue_selects_recycling_tanks(self):
        opened, selected, queued = (self.trace[key] for key in ('picker', 'tanks-highlighted', 'tanks-queued'))
        self.assertEqual(opened['catalogue'], {'count': 22, 'visible_count': 20, 'selected': 1})
        self.assertEqual(selected['catalogue'], {'count': 22, 'visible_count': 20, 'selected': 10})
        for paint in (opened, selected):
            cards = [element for element in paint['locations']['elements'] if element['role'] == 'option']
            self.assertEqual(len(cards), 20)
            current, = [card for card in cards if card['selected']]
            self.assertEqual(current, cards[paint['catalogue']['selected']])
        tanks = cards[10]
        self.assertEqual((tanks['id'], tanks['native_id'], tanks['bounds']),
                         ('recycling-tanks', 3, [176, 285, 308, 390]))
        self.assertEqual(queued['city']['project'], -3)

    def test_full_hurry_changes_treasury_and_stock_before_build(self):
        quote, selected, paid = (self.trace[key] for key in ('hurry-quote', 'hurry-selected', 'hurry-paid'))
        self.assertEqual(quote['quote'], {'cost': 128, 'reserve': 569})
        for point, focus in ((quote, 'never-mind'), (selected, 'spend')):
            options = {element['id']: element.get('selected') for element in point['locations']['elements']}
            self.assertEqual({name for name, value in options.items() if value}, {focus})
        self.assertEqual((quote['gaian_credits'] - paid['gaian_credits'], paid['city']['minerals']), (128, 32))
        self.assertEqual((paid['native_turn'], paid['city']['project'], paid['installed_facilities']), (521, -3, [1]))

    def test_next_turn_notice_and_acknowledgment_are_distinct(self):
        notice, installed = (self.trace[key] for key in ('build-notice', 'installed'))
        self.assertEqual((notice['native_turn'], notice['modal'], notice['city']['project']), (522, 1, -3))
        self.assertEqual((installed['native_turn'], installed['modal'], installed['city']['project']), (522, 0, -69))
        self.assertEqual(notice['installed_facilities'], installed['installed_facilities'])
        self.assertEqual(installed['installed_facilities'], [1, 3])
        self.assertEqual(installed['mineral_yields'], {'intake': 1, 'adjusted_intake': 1, 'surplus': 1})
        self.assertTrue(all(point['city']['tile_xy'] == [19, 67] for point in self.trace.values()))

    def test_contract_rejects_an_early_installation_or_wrong_quote(self):
        for index, key, value in ((9, 'installed_facilities', [1, 3]), (7, 'quote', {'cost': 64, 'reserve': 569})):
            with self.subTest(stage=index, field=key):
                changed = deepcopy(self.output)
                changed['trace'][index][key] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(changed, self.fixture)

    def test_original_project_dialog_and_native_city_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        card, = [entry for entry in index if entry['checkpoint'] == 'tanks-highlighted'
                 and entry.get('bounds') == [176, 285, 308, 390] and entry['label'] == 'Recycling Tanks']
        self.assertEqual(card['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'installed' and row.get('point') == [19, 67] and
                            row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
