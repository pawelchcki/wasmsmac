"""Check the original zero-reserve Dome amount request and Cancel."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import ROOT, VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-hurry-partial-cancel'
DEFAULT = 'workshop-t1070-dome-hurry-shortfall'
ROVER = ROOT / 'observations/smacx-gog-2.0-t980-probability-rover-apply.json'
PHASES = ('partial-dome-before', 'partial-dome-quote', 'partial-dome-focused', 'partial-dome-amount', 'partial-dome-cancelled')


class WorkshopT1070DomeHurryPartialCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.before, cls.quote, cls.focus, cls.amount, cls.cancelled = cls.trace
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_default_quote_match(self):
        _, prior_archive, prior, digest = load(DEFAULT)
        case = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '67f2f64f9dfd9becbac64e34a07ef4ea816620f0250cff1245460e55287e1f9b')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], case['source_save_sha256'])
        self.assertEqual(digest, case['default_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints', 'worlds'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        for original, earlier in zip((self.before, self.quote, self.cancelled), prior['trace'], strict=True):
            self.assertEqual({key: value for key, value in original.items() if key not in ('id', 'input')},
                             {key: value for key, value in earlier.items() if key not in ('id', 'input')})

    def test_actual_focus_and_original_numeric_cancel_order(self):
        self.assertEqual(self.quote['quote'], {'cost': 512, 'reserve': 0, 'default': 'never-mind',
                                              'visible_choices': ['never-mind', 'partial-payment']})
        self.assertEqual(self.focus['focus'], 'partial-payment')
        self.assertEqual(self.amount['payment'], {'range': [0, 0], 'default_value': 0, 'selected': True})
        self.assertTrue(elements(self.quote)['never-mind']['selected'])
        self.assertFalse(elements(self.quote)['partial-payment']['selected'])
        self.assertFalse(elements(self.focus)['never-mind']['selected'])
        self.assertTrue(elements(self.focus)['partial-payment']['selected'])
        self.assertNotIn('tooltip', elements(self.focus))
        actions = (('hurry', [187, 747]), ('partial-payment', [320, 419]), ('ok', [511, 449]), ('cancel', [665, 420]))
        for row, (control, point) in zip(self.trace[:-1], actions, strict=True):
            self.assertEqual(row['input'], {'control': control, 'click_viewport_point': point, 'messages': [512, 513, 514],
                                            'window_title': "Sid Meier's Alpha Centauri"})
            left, top, right, bottom = elements(row)[control]['bounds']
            self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
        self.assertNotIn('input', self.cancelled)
        indexed = list(trace_input_clicks(self.output))
        self.assertEqual([(label, point) for _, _, label, _, _, point in indexed], list(actions))
        for _, path, _, _, space, _ in indexed:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)

    def test_amount_layout_matches_prior_rover_but_dome_state_is_its_own(self):
        rover = read_json(ROVER)
        self.assertEqual(rover['repeat'], 2)
        prior = {row['id']: row for row in rover['observations'][0]['output']['trace']}
        funds = prior['oak-hurry-partial-result']
        self.assertEqual((funds['payment_range'], funds['payment_value']), ([0, 0], 0))
        self.assertEqual(self.amount['locations']['elements'], funds['locations']['elements'])
        self.assertEqual(prior['oak-hurry-prompt']['quote']['cost'], 1892)
        current = elements(self.amount)
        self.assertEqual(current['dialog']['bounds'], [199, 329, 825, 440])
        self.assertEqual(current['input-selection']['bounds'], [284, 370, 292, 390])
        self.assertTrue(current['input-selection']['selected'])
        self.assertEqual(current['payment-value']['bounds'], [285, 374, 291, 386])
        self.assertEqual(current['ok']['bounds'], [211, 410, 508, 430])
        self.assertEqual(current['cancel']['bounds'], [514, 410, 811, 430])
        for _, path, _, _, space, _ in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)

    def test_full_typed_world_only_modal_and_no_payment(self):
        baseline, pending = (self.worlds[row['world']] for row in (self.before, self.quote))
        self.assertEqual(set(self.worlds), {fingerprint(baseline), fingerprint(pending)})
        self.assertEqual(pending, {**baseline, 'all_faction_diplomacy': {**baseline['all_faction_diplomacy'], 'modal': 1}})
        self.assertEqual(self.before['world'], self.cancelled['world'])
        self.assertEqual([self.quote['world']] * 3, [row['world'] for row in (self.quote, self.focus, self.amount)])
        self.assertEqual([row['id'] for row in baseline['native']['players']], list(range(1, 8)))
        self.assertEqual(len(baseline['native']['units']), 1661)
        for row, modal in zip(self.trace, (0, 1, 1, 1, 0), strict=True):
            self.assertEqual((row['native_turn'], row['modal']), (1071, modal))
            self.assertEqual(row['queue'], {'base_slot': 38, 'owner': 1, 'tile': [0, 38], 'project': -25, 'waiting': [], 'minerals': 0})
            self.assertEqual(row['native_resources'], self.before['native_resources'])
            self.assertEqual(row['all_faction_energy'], self.before['all_faction_energy'])
            self.assertEqual(row['all_faction_energy']['player:1'], 0)
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile_xy': [0, 38], 'native_project': -25,
                                                  'quoted_full_cost': 512, 'available_energy': 0, 'amount_range': [0, 0],
                                                  'selected_default_amount': 0, 'result': 'cancelled', 'paid_energy': 0,
                                                  'mineral_stock': 0, 'mineral_surplus': 0, 'observed_turn': 1071,
                                                  'ordinary_turn_advances': 0})


    def test_location_index_binds_all_four_original_city_actions(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / relative
            output.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, output)
            records = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point' and 'control_pointer' in entry]
        self.assertEqual(len(inputs), 7)
        city_inputs = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual([entry['point'] for entry in city_inputs],
                         [[187, 747], [320, 419], [511, 449], [665, 420]])
        for entry in city_inputs:
            control = by_pointer[entry['control_pointer']]
            target = by_pointer[entry['target_tile_pointer']]
            self.assertEqual(target['point'], [0, 38])
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            self.assertEqual(target['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)


if __name__ == '__main__':
    unittest.main()
