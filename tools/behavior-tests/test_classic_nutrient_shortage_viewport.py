"""Asset-free checks of the original Classic Bunker nutrient outcomes."""

from hashlib import sha256
import unittest

from compare import read_json, validate_observations
from ui import classic_nutrient_shortage_viewport_original as recorder


CASES = read_json(recorder.CASES)
ARCHIVE = recorder.UI / 'observations/smac-gog-classic-nutrient-shortage-viewport.json'


class ClassicNutrientShortageViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(ARCHIVE)
        cls.observations = validate_observations(cls.archive, CASES)
        empty, stored = (cls.observations[case['id']] for case in CASES['cases'])
        cls.empty = {frame['id']: frame for frame in empty['trace']}
        cls.stored = {frame['id']: frame for frame in stored['trace']}

    def test_exact_record_reuses_the_original_conquer_source(self):
        reference = self.archive['reference']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(reference['adapter_sha256'], recorder.fingerprint())
        self.assertEqual(reference['executable_sha256'],
                         read_json(recorder.prior.PREFIX)['reference']['executable_sha256'])
        for observed in self.observations.values():
            self.assertEqual((observed['space'], observed['size']), ('viewport-pixels-top-left', [800, 600]))
            self.assertEqual(observed['source_sha256'], sha256(recorder.prior.PREFIX.read_bytes()).hexdigest())
            self.assertEqual(observed['rng_fixture'], {'crt': 2, 'game': 2})

    def test_editor_population_changes_retain_original_signed_reserves(self):
        for trace in (self.empty, self.stored):
            site = trace['loaded-map']['world']['bases'][3]
            self.assertEqual((site['x'], site['y'], site['population'], site['owner']), (30, 20, 1, 5))
            for population, nutrition in zip(range(2, 7), (0, -1, -1, -1, -1), strict=True):
                menu = trace[f'increase-{population}-menu']['locations']['elements']
                row, = [item for item in menu if item['label'] == 'INCREASE BASE POPULATION']
                frame = trace[f'population-{population}']
                x, y = frame['input_viewport_point']
                left, top, right, bottom = row['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom)
                self.assertEqual(frame['stock'], {'population': population, 'nutrients': nutrition, 'minerals': 0})

    def test_original_starvation_pauses_before_population_loss(self):
        paused = self.empty['nutrient-notice']
        zoomed = self.empty['notice-zooms-to-bunker']
        self.assertEqual(paused['locations']['notice'], 'starvation')
        self.assertEqual(paused['stock'], {'population': 6, 'nutrients': -1, 'minerals': 0})
        self.assertEqual(zoomed['stock'], {'population': 5, 'nutrients': -4, 'minerals': 0})
        self.assertEqual(zoomed['locations']['nutrients'], {'intake': 7, 'demand': 10, 'balance': -3})
        original = paused['world']
        resolved = zoomed['world']
        self.assertEqual({key: value for key, value in original.items() if key != 'bases'},
                         {key: value for key, value in resolved.items() if key != 'bases'})
        self.assertEqual([changed['slot'] for before, changed in zip(original['bases'], resolved['bases'], strict=True)
                          if before != changed], [3])

    def test_original_eight_reserves_produce_the_low_nutrient_notice_and_minerals(self):
        pending = self.stored['draft-nutrient-field']
        applied = self.stored['nutrient-stock-applied']
        paused = self.stored['nutrient-notice']
        zoomed = self.stored['notice-zooms-to-bunker']
        self.assertEqual(pending['stock'], self.stored['population-6']['stock'])
        self.assertEqual(applied['stock'], {'population': 6, 'nutrients': 8, 'minerals': 0})
        self.assertEqual(paused['locations']['notice'], 'low-nutrients')
        self.assertEqual(paused['stock'], {'population': 6, 'nutrients': 4, 'minerals': 6})
        self.assertEqual(zoomed['stock'], paused['stock'])
        self.assertEqual(zoomed['locations']['nutrients'], {'intake': 8, 'demand': 12, 'balance': -4})

    def test_both_original_notices_offer_the_measured_zoom_and_restore_map(self):
        for trace in (self.empty, self.stored):
            notice = {item['id']: item for item in trace['nutrient-notice']['locations']['elements']}
            self.assertEqual(notice['zoom']['bounds'], [153, 250, 644, 269])
            self.assertTrue(notice['zoom']['selected'])
            self.assertFalse(notice['proceed']['selected'])
            self.assertEqual(notice['suppress']['bounds'], [154, 300, 397, 320])
            self.assertEqual(notice['ok']['bounds'], [401, 300, 644, 320])
            zoom = trace['notice-zooms-to-bunker']
            self.assertEqual(zoom['input_viewport_point'], [522, 310])
            self.assertEqual(zoom['locations']['selected_tab'], 'PSYCH')
            self.assertEqual(len(zoom['world']['players']), 7)
            self.assertEqual(trace['return-to-map']['world'], zoom['world'])
            self.assertEqual(trace['return-to-map']['stock'], zoom['stock'])


if __name__ == '__main__':
    unittest.main()
