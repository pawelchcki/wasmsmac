"""Check the TRACE930 original Workshop preset and Shard Battery evidence."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t930-paradrop-artillery-presets'
PHASES = ('load-settled', 'workshop', 'infantry-preset', 'infantry-abilities', 'infantry-abilities-cancel',
          'paradrop-refused', 'paradrop-ack', 'artillery-preset', 'artillery-applied', 'workshop-done',
          'base-locator', 'locator-oak-selected', 'oak-city', 'oak-picker', 'oak-shard-focused', 'oak-shard-queued',
          'oak-hurry-quoted', 'oak-hurry-full-focused', 'oak-hurry-paid', 'map-paid', 'hive-nessus-notice',
          'hive-sky-notice', 'birth', 'battery-map-menu', 'battery-action')


def controls(point):
    return {row['id']: row for row in point['locations']['elements']}


def units(point, design):
    return [row for row in point['world']['native']['units'] if row['prototype_id'] == design]


class WorkshopT930ParadropArtilleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        cls.case, = suite['cases']
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.trace = {row['id']: row for row in cls.output['trace']}

    def test_exact_load_research_gates_and_scope(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(tuple(self.trace), PHASES)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE930.SAV')
        self.assertTrue(all(self.output['primary_comparison']['matched_scopes'].values()))
        self.assertEqual(self.output['primary_comparison']['tile_field_differences'], [
            {'tile': [3, 1], 'field': 'occupant_slot', 'sealed': 2, 'reloaded': 0}])
        award = self.output['research_award']
        self.assertEqual((award['native_turn'], award['technology'], award['owner']), (929, 73, 1))
        for point in self.trace.values():
            players = point['world']['native']['players']
            self.assertEqual([r['id'] for r in players], list(range(1, 8)))
            self.assertIn(73, players[0]['owned_tech_ids'])
            self.assertNotIn(41, players[0]['owned_tech_ids'])
            self.assertIn(41, players[1]['owned_tech_ids'])

    def test_complete_infantry_picker_and_actual_paradrop_refusal_preserve_draft(self):
        infantry_draft = {'slot': 72, 'chassis_id': 0, 'weapon_id': 8, 'armor_id': 4, 'reactor_id': 2,
                          'ability_flags': 16384, 'custom_name': ''}
        infantry, picker, cancelled, refused, returned = (self.trace[n] for n in PHASES[2:7])
        available = picker['ability_picker']
        self.assertEqual((len(available['offered']), available['selected']), (11, 0))
        self.assertFalse(any('DROP PODS' in label for label in available['offered']))
        self.assertEqual(available['offered'][0], 'NO SPECIAL ABILITY')
        self.assertIn('HEAVY ARTILLERY: BOMBARDS', available['offered'])
        self.assertEqual(infantry['preview']['cost_minerals'], 72)
        self.assertEqual([point['draft'] for point in (infantry, picker, cancelled, refused, returned)], [infantry_draft] * 5)
        self.assertEqual([point['modal'] for point in (infantry, picker, cancelled, refused, returned)], [1, 2, 1, 2, 1])
        self.assertEqual(cancelled['input'], {'control': 'preset-paradrop', 'click_viewport_point': [957, 724]})
        self.assertEqual(controls(refused)['notice-label']['label'],
                         'WE CANNOT DESIGN THAT KIND OF UNIT WITH OUR CURRENT TECHNOLOGY.')
        self.assertEqual(refused['input'], {'control': 'ok', 'click_viewport_point': [511, 464]})
        for point in (picker, cancelled, refused, returned):
            self.assertEqual(point['native_design_registry'], infantry['native_design_registry'])
            self.assertEqual(point['all_faction_energy'], infantry['all_faction_energy'])
            self.assertEqual(point['world'], {**infantry['world'], 'diplomacy': {
                **infantry['world']['diplomacy'], 'modal': point['modal']}})

    def test_artillery_preset_apply_and_original_city_offer(self):
        draft, apply = (self.trace[phase] for phase in ('artillery-preset', 'artillery-applied'))
        self.assertEqual(draft['draft'], {'slot': 72, 'chassis_id': 1, 'weapon_id': 8, 'armor_id': 0, 'reactor_id': 2,
                                          'ability_flags': 32768, 'custom_name': ''})
        self.assertEqual(draft['preview'], {'name': 'SHARD BATTERY', 'cost_minerals': 48, 'prototype_status': 'PROTOTYPE COST: 48'})
        self.assertEqual(apply['draft'], draft['draft'])
        new = self.output['outcome']['artillery_design_after_apply']
        self.assertEqual(new, {'slot': 72, 'name': 'Shard Battery', 'chassis': 1, 'weapon': 8, 'armor': 0, 'reactor': 2,
                               'capacity': 0, 'cost': 6, 'abilities': 32768, 'obsolete': 0, 'flags': 1, 'prototyped': False})
        self.assertEqual([row for row in apply['native_design_registry'] if row['slot'] != 72], draft['native_design_registry'])
        focused = self.trace['oak-shard-focused']['production_picker']
        self.assertEqual((focused['city_slot'], focused['selected'], len(focused['options'])), (40, 0, 27))
        self.assertEqual(focused['options'][0], {'native_id': 72, 'label': 'Shard Battery', 'details': ['44 turns', '(13)-1-2*2']})
        self.assertEqual(self.trace['oak-picker']['production_picker'], {**focused, 'selected': 12})
        origin, queued = (self.trace[phase]['oak'] for phase in ('oak-picker', 'oak-shard-queued'))
        self.assertEqual(origin, {'base_slot': 40, 'owner': 1, 'tile': [4, 38], 'project': -4, 'waiting': [], 'minerals': 4})
        self.assertEqual(queued, {**origin, 'project': 72})

    def test_full_hurry_is_committed_only_on_ok_and_survives_two_pending_notices(self):
        quote, focused, paid = (self.trace[n] for n in ('oak-hurry-quoted', 'oak-hurry-full-focused', 'oak-hurry-paid'))
        self.assertEqual(quote['quote'], {'cost': 368, 'reserve': 673, 'selected': 'never-mind'})
        self.assertEqual(focused['quote'], {**quote['quote'], 'selected': 'spend'})
        self.assertEqual(focused['world'], quote['world'])
        self.assertEqual(focused['all_faction_energy'], quote['all_faction_energy'])
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [511, 460]})
        self.assertEqual(paid['all_faction_energy'], {**focused['all_faction_energy'], 'player:1': 305})
        self.assertEqual(paid['oak'], {**focused['oak'], 'minerals': 48})
        for name, kind, energy in (('hive-nessus-notice', 'nessus', 477), ('hive-sky-notice', 'sky', 440)):
            point = self.trace[name]
            self.assertEqual((point['native_turn'], point['modal'], point['notice']), (931, 1, kind))
            self.assertEqual(point['all_faction_energy'], {**paid['all_faction_energy'], 'player:2': energy})
            self.assertEqual(point['oak'], paid['oak'])
            self.assertEqual(point['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
            self.assertEqual(units(point, 72), [])

    def test_original_birth_and_enabled_long_range_fire_while_actor_stays_selected(self):
        born, menu, action = (self.trace[name] for name in PHASES[-3:])
        actor = {'runtime_id': 313, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': 72, 'prototype_name': 'Shard Battery',
                 'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': 40}
        self.assertEqual(self.output['outcome']['first_field_actor'], actor)
        self.assertEqual(self.output['outcome']['artillery_design_after_birth'], {
            **self.output['outcome']['artillery_design_after_apply'], 'flags': 5, 'prototyped': True})
        self.assertEqual(self.output['outcome']['ordinary_turns_after_payment'], 1)
        self.assertEqual(self.output['outcome']['long_range_fire_enabled'], True)
        for point in (born, menu, action):
            self.assertEqual((point['native_turn'], point['oak']['minerals']), (932, 1))
            self.assertEqual(point['world']['selection'], {'mode': 1, 'selected_native_slot': 313})
            self.assertEqual(units(point, 72), [actor])
            self.assertEqual(units(point, 71), [{**units(self.trace['load-settled'], 71)[0], 'runtime_id': 251}])
        self.assertEqual(controls(action)['action-row-1']['label'], 'LONG RANGE FIRE')
        self.assertTrue(controls(action)['action-row-1']['enabled'])
        self.assertEqual(controls(action)['action-row-1-shortcut']['label'], 'F')
        self.assertEqual(controls(born)['tutorial-close']['label'], 'CLOSE')

    def test_measured_workshop_notice_city_and_order_locations(self):
        records = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in records:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        self.assertEqual(controls(self.trace['workshop'])['preset-paradrop']['bounds'], [901, 713, 1013, 734])
        self.assertEqual(controls(self.trace['infantry-abilities'])['abilities']['bounds'], [199, 239, 825, 530])
        self.assertEqual(controls(self.trace['paradrop-refused'])['notice']['bounds'], [170, 285, 854, 484])
        self.assertEqual(self.trace['birth']['oak_viewport_point'], [528, 312])
        self.assertTrue(any(kind == 'point' and point == 'birth' and space == MAP_TILE and value == [4, 38]
                            for kind, _, _, point, space, value in records))
        self.assertEqual(controls(self.trace['battery-action'])['action-row-1']['bounds'], [140, 21, 418, 41])

    def test_all_pointer_inputs_resolve_to_their_measured_controls(self):
        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state_trace' / 'observations' / source.name
            path.parent.mkdir(parents=True)
            path.symlink_to(source)
            clicks = [row for row in locations(Path(tmp), ('point',)) if row['pointer'].endswith('/click_viewport_point')]

        self.assertEqual(len(clicks), 22)
        expected = []
        for stage in self.output['trace']:
            action = stage.get('input', {})
            if 'click_viewport_point' not in action:
                continue
            control, point = action['control'], action['click_viewport_point']
            left, top, right, bottom = controls(stage)[control]['bounds']
            self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
            expected.append((stage['id'], control, point, VIEWPORT_SPACE))
        self.assertEqual([(row['checkpoint'], row['label'], row['point'], row['space']) for row in clicks], expected)


if __name__ == '__main__':
    unittest.main()
