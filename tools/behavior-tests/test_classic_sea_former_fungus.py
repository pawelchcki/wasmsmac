"""Check the repeat-backed original Classic Sea Former and fungus trajectory."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = UI / 'cases/classic-sea-former-fungus.json'
RECORD = UI / 'observations/smac-gog-classic-sea-former-fungus.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
HOME, SITE = (23, 29), (25, 29)


class ClassicSeaFormerFungusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(RECORD)
        cls.output, = validate_observations(cls.archive, read_json(CASE)).values()
        cls.trace = {stage['id']: stage for stage in cls.output['trace']}

    def elements(self, stage):
        return {row['id']: row for row in self.trace[stage]['locations']['elements']}

    def tile(self, stage, xy=SITE):
        row, = (row for row in self.trace[stage]['local_tiles'] if (row['x'], row['y']) == xy)
        return row

    def test_pinned_engine_stock_rule_rows_and_enabled_classic_controls(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], CLASSIC)
        self.assertEqual(self.output['stock_rule_rows_equal'], 20)
        wanted = [
            ('CULTIVATE KELP FARM', 'None', 4, 110), ('CONSTRUCT MINING PLATFORM', 'None', 8, 130),
            ('CONSTRUCT TIDAL HARNESS', 'None', 4, 150), ('REMOVE SEA FUNGUS', 'None', 6, 190),
            ('PLANT SEA FUNGUS', 'EcoEng', 6, 210), ('TERRAFORM UP', 'EnvEcon', 12, 250),
            ('TERRAFORM DOWN', 'EnvEcon', 12, 270),
        ]
        rows = list(self.elements('seven-sea-orders').values())
        self.assertEqual(len(self.output['rule_rows']), 7)
        for rule, (label, tech, turns, top) in zip(self.output['rule_rows'], wanted, strict=True):
            self.assertEqual((rule['action'], rule['sea_technology'], rule['turns']), (label, tech, turns))
            option, = (row for row in rows if row['role'] == 'option' and row['label'] == f'{label} ({turns} TURNS)')
            self.assertTrue(option['enabled'])
            self.assertEqual(option['bounds'], [140, top, 450, top + 20])

    def test_classic_workshop_original_cost_and_actual_native_birth(self):
        self.assertEqual(self.elements('equipment')['component-3-0']['label'], 'TERRAFORMING UNIT')
        self.assertFalse(self.elements('equipment')['component-3-3']['enabled'])
        self.assertEqual(self.elements('armor')['component-0-1']['label'], 'SYNTHMETAL ARMOR')
        for phase, cost in (('unarmored', 32), ('armored', 40)):
            self.assertEqual(self.elements(phase)['draft-cost']['label'], f'COST: {cost}')
        self.assertEqual(self.trace['armored-applied']['design_names'], {**self.trace['armored']['design_names'], '68': 'Sea Formers'})
        self.assertEqual(self.trace['coastal-production']['world']['bases'][0]['project'], 1)
        self.assertEqual(self.trace['confirm-sea-former']['world']['bases'][0]['project'], 68)
        candidate = self.elements('focus-sea-former')
        self.assertEqual((candidate['production-7-stats']['label'], candidate['production-8-stats']['label']), ('0-2-4', '0-1-4'))
        before, paid, birth = (self.trace[n] for n in ('confirm-sea-former', 'paid-sea-production', 'sea-former-born'))
        self.assertEqual((before['energy']['1'], paid['energy']['1']), (361, 141))
        self.assertEqual([x['world']['bases'][0]['minerals'] for x in (before, paid, birth)], [9, 40, 1])
        self.assertEqual([birth['former'][key] for key in ('slot', 'owner', 'prototype_id', 'home_slot', 'x', 'y')],
                         [7, 1, 68, 0, *HOME])
        boat = self.trace['sea-former-launched']['former']
        self.assertEqual((boat['x'], boat['y'], boat['spent']), (*SITE, 3))

    def test_only_declared_single_square_elevation_before_original_editor_off(self):
        self.assertEqual(self.output['launch_seed'], {'crt': 1, 'game': 1})
        self.assertEqual(self.output['editor_seed'], {'crt': 1, 'game': 1})
        prior = self.trace['remove-elevation-command']
        after = self.trace['coast-lowered']
        self.assertEqual((prior['world'], prior['energy']), (after['world'], after['energy']))
        self.assertEqual((self.tile('remove-elevation-command')['contour'], self.tile('coast-lowered')['contour']), (64, 41))
        self.assertTrue(self.elements('scenario-active')['row-1']['enabled'])
        self.assertFalse(self.elements('verify-editor-disabled')['row-1']['enabled'])
        others = [row for row in self.output['editor_tiles_changed'] if tuple(row['xy']) != SITE]
        self.assertTrue(others)
        self.assertTrue(all(set(row['fields']) == {'region'} for row in others))

    def test_actual_raise_refusal_and_lower_cancellation_keep_original_state(self):
        world = self.trace['seven-sea-orders']
        for phase in ('shallow-raise-refusal', 'lower-quote', 'lower-canceled'):
            stage = self.trace[phase]
            self.assertEqual([stage[key] for key in ('world', 'energy', 'local_tiles', 'selection')],
                             [world[key] for key in ('world', 'energy', 'local_tiles', 'selection')])
        self.assertTrue(self.elements('shallow-raise-refusal')['raise-notice']['clipped'])
        self.assertEqual(self.elements('lower-quote')['expend']['label'], 'EXPEND 36 CREDITS.')
        self.assertTrue(self.elements('lower-quote')['cancel']['selected'])
        self.assertFalse(self.elements('lower-quote')['expend']['selected'])

    def test_original_fungus_progress_and_technology_interruptions(self):
        for phase, order, work, spent, items in (
            ('plant-start', 15, 2, 12, 0x101002), ('plant-MY2103', 15, 4, 12, 0x101002),
            ('plant-MY2105-priorities', 15, 6, 0, 0x101002), ('plant-MY2105', 15, 8, 12, 0x101002),
            ('plant-MY2107', 0, 0, 12, 0x101022), ('movement-restored-MY2108', 0, 0, 0, 0x101022),
            ('remove-start', 14, 2, 12, 0x101022), ('remove-MY2111-breakthrough', 14, 6, 0, 0x101022),
            ('remove-MY2111', 14, 8, 12, 0x101022), ('remove-MY2113', 0, 0, 12, 0x101002),
        ):
            with self.subTest(phase=phase):
                actor = self.trace[phase]['former']
                self.assertEqual([actor[key] for key in ('order', 'work', 'spent')], [order, work, spent])
                self.assertEqual((actor['x'], actor['y']), SITE)
                self.assertEqual(self.tile(phase)['items'], items)
        self.assertEqual(self.elements('remove-MY2111-breakthrough')['breakthrough-caption']['label'],
                         'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!')
        self.assertEqual(self.elements('plant-MY2107')['fungus-label']['label'], 'SEA FUNGUS')
        self.assertNotIn('fungus-label', self.elements('remove-MY2113'))

    def test_original_locations_and_ui_inputs_come_from_the_same_states(self):
        for phase, point in self.trace.items():
            self.assertEqual([row['slot'] for row in point['world']['players']], list(range(1, 8)))
            self.assertEqual(sorted(point['energy']), list('1234567'))
            action = point.get('input', {})
            if 'click_viewport_point' in action:
                left, top, right, bottom = self.elements(phase)[action['control']]['bounds']
                x, y = action['click_viewport_point']
                self.assertTrue(left <= x < right and top <= y < bottom)
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertTrue(any(row[0] == 'rectangle' and row[3] == 'seven-sea-orders' and row[4] == VIEWPORT_SPACE
                            and row[5] == [140, 210, 450, 230] for row in geometry))
        self.assertTrue(any(row[0] == 'point' and row[3] == 'remove-MY2113' and row[4] == MAP_TILE and row[5] == list(SITE)
                            for row in geometry))


if __name__ == '__main__':
    unittest.main()
