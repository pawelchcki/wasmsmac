"""Verify the repeated original TRACE980 Apply, production, and zero-reserve Hurry."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t980_probability_rover_apply_contract as contract


OBSERVATIONS = Path(__file__).with_name('state_trace') / 'observations'
OBSERVATION = OBSERVATIONS / 'smacx-gog-2.0-t980-probability-rover-apply.json'
DRAFT = OBSERVATIONS / 'smacx-gog-2.0-t980-tachyon-field.json'


class Trace980RoverApplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['source_world'], self.fixture['source_world'])
        contract.validate(self.output, self.fixture)

    def test_frozen_original_draft_prefix(self):
        digest = sha256(DRAFT.read_bytes()).hexdigest()
        self.assertEqual(self.record['reference']['draft_reference_sha256'], digest)
        row, = read_json(DRAFT)['observations']
        prior = {point['id']: point for point in row['output']['trace']}
        for key in ('workshop-open', 'workshop-armor-picker', 'workshop-armor-draft'):
            for field in ('workshop_draft', 'draft_armor', 'workshop_preview', 'locations', 'world_sha256'):
                self.assertEqual(self.points[key][field], prior[key][field])

    def test_registered_original_design_and_both_red_quotes(self):
        p = self.points
        before, after = p['workshop-armor-draft'], p['workshop-after-apply']
        self.assertEqual(before['pointer_input'], {'control': 'apply', 'click_viewport_point': [295, 499]})
        self.assertEqual(contract.elements(before)['apply']['bounds'], [243, 489, 348, 509])
        self.assertEqual(after['registry_delta'], {'added': [contract.NEW_DESIGN], 'removed': [], 'changed': []})
        self.assertEqual(contract.elements(after)['prototype-quote']['bounds'], [440, 244, 582, 253])
        self.assertEqual(after['workshop_preview']['cost_minerals'], 120)
        self.assertEqual(after['prototype_quote_minerals'], 120)
        self.assertEqual(after['registry_delta']['added'][0]['cost'], 15)
        self.assertFalse(after['registry_delta']['added'][0]['prototyped'])

    def test_original_oak_card_and_active_native_queue(self):
        p = self.points
        home = p['oak-picker-home']
        self.assertEqual(home['catalogue']['options'][0],
                         {'label': 'Shard Rover', 'native_id': 72, 'details': ['60 turns', '13-6-2*2']})
        self.assertEqual(contract.elements(home)['option-0']['bounds'], [176, 69, 308, 174])
        self.assertEqual(contract.elements(home)['option-0-label']['bounds'], [206, 76, 276, 85])
        focused = p['oak-applied-design-focused']
        self.assertEqual(contract.elements(focused)['option-0-focus']['bounds'], [177, 70, 307, 173])
        self.assertEqual(focused['pointer_input'], {'control': 'ok', 'click_viewport_point': [562, 515]})
        before, queued = (p[k]['city'] for k in ('oak-before-change', 'oak-applied-design-queued'))
        self.assertEqual((before['project'], queued['project'], queued['waiting'], queued['minerals']), (-69, 72, [], 1))
        self.assertEqual(before['supported_units'], queued['supported_units'])
        stages = ('oak-before-change', 'oak-applied-design-queued', 'oak-hurry-canceled')
        observed = [next(c for c in p[key]['gaian_cities'] if c['native_slot'] == 39) for key in stages]
        self.assertEqual([row['economy_total'] for row in observed], [6, 5, 5])
        self.assertEqual(observed[1], {**observed[0], 'economy_total': 5})

    def test_original_partial_path_has_zero_only_and_cancel_keeps_world(self):
        p = self.points
        quote, focused, payment, canceled = (p[key] for key in ('oak-hurry-prompt', 'oak-hurry-partial-focus',
                                                                'oak-hurry-partial-result', 'oak-hurry-canceled'))
        self.assertEqual(quote['quote'], {'cost': 1892, 'reserve': 0})
        self.assertEqual(quote['quote_options'], ['never-mind', 'partial'])
        self.assertEqual(quote['pointer_input'], {'control': 'partial', 'click_viewport_point': [510, 419]})
        self.assertEqual(focused['quote_focus'], 'partial')
        self.assertEqual(payment['payment_range'], [0, 0])
        self.assertEqual(payment['payment_value'], 0)
        self.assertEqual(contract.elements(payment)['payment-value']['bounds'], [285, 374, 291, 386])
        self.assertEqual(payment['pointer_input'], {'control': 'cancel', 'click_viewport_point': [662, 420]})
        self.assertEqual(canceled['world_sha256'], p['oak-applied-design-queued']['world_sha256'])
        self.assertEqual(canceled['faction_credits']['player:1'], 0)
        self.assertEqual(canceled['native_counts']['actors'], 571)

    def test_locations_index_includes_prototype_and_payment_geometry(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(r['checkpoint'] == 'workshop-after-apply' and r.get('viewport_size') == [1024, 768] and
                            r.get('bounds') == [440, 244, 582, 253] for r in index))
        self.assertTrue(any(r['checkpoint'] == 'oak-hurry-partial-result' and r.get('bounds') == [514, 410, 811, 430]
                            for r in index))
        self.assertTrue(any(r['checkpoint'] == 'oak-applied-design-queued' and r.get('point') == [4, 38] and
                            r['space'] == 'original-map-tile' for r in index))

    def test_contract_rejects_replacing_zero_payment_with_an_impossible_credit(self):
        output = deepcopy(self.output)
        next(p for p in output['trace'] if p['id'] == 'oak-hurry-partial-result')['payment_value'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


    def test_exact_workshop_and_nested_hurry_input_locations(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            rows = list(locations(directory, ('rectangle', 'point')))
        clicked = [row for row in rows if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(p['id'], p['pointer_input']['click_viewport_point']) for p in self.output['trace']
                    if 'click_viewport_point' in p.get('pointer_input', {})]
        self.assertEqual(len(expected), 13)
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicked], expected)
        linked = [row for row in clicked if 'control_pointer' in row]
        self.assertEqual(len(linked), 12)
        by_pointer = {row['pointer']: row for row in rows}
        for entry in linked:
            stage = self.points[entry['checkpoint']]
            control = contract.elements(stage)[entry['control_id']]
            source = by_pointer[entry['control_pointer']]
            self.assertEqual((source['checkpoint'], source['bounds']), (entry['checkpoint'], control['bounds']))
        (site,) = [row for row in clicked if not row.get('control_pointer')]
        self.assertEqual((site['checkpoint'], site['point']), ('oak-before-change-located', [576, 288]))
        (projection,) = [row for row in rows if row['checkpoint'] == site['checkpoint'] and
                         row['pointer'].endswith('/oak_center_xy')]
        (target,) = [row for row in rows if row['checkpoint'] == site['checkpoint'] and
                     row['pointer'].endswith('/pointer_input/target_tile_xy')]
        self.assertEqual(projection['point'], site['point'])
        self.assertEqual((target['space'], target['point']), ('original-map-tile', [4, 38]))
        (cancel,) = [row for row in linked if row['checkpoint'] == 'oak-hurry-partial-result']
        self.assertEqual((cancel['point'], by_pointer[cancel['control_pointer']]['bounds']),
                         ([662, 420], [514, 410, 811, 430]))


if __name__ == '__main__':
    unittest.main()
