from collections import Counter
import copy
from pathlib import Path
import unittest

from state_trace import workshop_probe_campaign_record as record
from state_trace.original_route_locations import workshop_probe_campaign_locations


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'workshop-probe-campaign-observations'
               / 'citizen-gaian-workshop-probe.json')


class WorkshopProbeCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def point(self, name):
        return next(point for point in self.observation['route'] if point['id'] == name)

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_original_save_provenance(self):
        self.observation['source_save']['sha256'] = 'a' * 64
        self.reject('source save')

    def test_missing_stage(self):
        self.observation['route'].pop()
        self.reject('route census')

    def test_falsified_native_clock(self):
        self.point('completed-production')['native_turn'] = 251
        self.reject('stage calendar')

    def test_missing_faction(self):
        world = self.observation['worlds'][self.point('hurry-paid')['world']]
        world['native']['players'].pop()
        self.reject('seven faction census')

    def test_falsified_full_actor_location(self):
        world = self.observation['worlds'][self.point('first-movement')['world']]
        world['entity_locations']['units'][48]['tile'] = [19, 67]
        self.reject('actor tile or ownership')

    def test_wrong_committed_armor(self):
        self.point('armored-draft')['draft']['armor_id'] = 0
        self.reject('draft component transition')

    def test_wrong_catalogue_id(self):
        self.observation['production_catalogue']['native_design']['native_id'] = 6
        self.reject('native production catalogue')

    def test_missing_production_card_focus(self):
        card = self.point('production-highlight')['paint'][0]
        card['selected'] = False
        self.reject('Probe card choice or focus')

    def test_wrong_hurry_selection(self):
        choices = self.point('hurry-selected')['paint']
        choices[0]['selected'], choices[1]['selected'] = True, False
        self.reject('Hurry quote or selected option differs')

    def test_falsified_native_energy_debit(self):
        original = self.point('hurry-paid')['world']
        worlds = self.observation['worlds']
        world = worlds.pop(original)
        world['relationships']['player:1']['energy'] = 508
        modified = record.world_hash(world)
        worlds[modified] = world
        for row in self.observation['route']:
            if row['world'] == original:
                row['world'] = modified
        self.reject('capital project, funding or payment differs')

    def test_overlapping_birth_and_move(self):
        self.observation['movement']['native_actor_before_after'][1]['x'] = 19
        self.reject('deployed Probe home or selected identity')

    def test_wrong_painted_destination_unit(self):
        self.point('first-movement')['paint'][0]['label'] = 'PROBE TEAM'
        self.reject('deployed Probe HUD name differs')

    def test_native_home_readback(self):
        self.observation['movement']['native_actor_before_after'][1]['home_base_id'] = 7
        self.reject('deployed Probe home or selected identity')

    def test_original_move_action(self):
        self.observation['actions'][-1]['key'] = 'KP_Right'
        self.reject('Workshop route input location')


class WorkshopProbeLocationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.document = record.read(OBSERVATION)
        cls.rows = list(workshop_probe_campaign_locations(root, ('point', 'rectangle')))

    def resolve(self, pointer):
        value = self.document
        for token in pointer[1:].split('/'):
            value = value[int(token)] if isinstance(value, list) else value[token]
        return value

    def test_locations_resolve_to_the_original_checkpoint(self):
        self.assertEqual(Counter(row['kind'] for row in self.rows), {'point': 798, 'rectangle': 32})
        self.assertEqual(len({(r['checkpoint_pointer'], r['pointer']) for r in self.rows}), 830)
        for row in self.rows:
            stage = self.resolve(row['checkpoint_pointer'])
            value = self.resolve(row['pointer'])
            self.assertEqual((row['checkpoint'], row['viewport_sha256']), (stage['id'], stage['source']['frame_sha256']))
            self.assertNotIn('repeat', row)
            if row['kind'] == 'rectangle':
                self.assertEqual((row['bounds'], row['viewport_size']), (value, [1024, 768]))
            else:
                self.assertEqual(row['point'], value)
                self.assertNotIn('viewport_size', row)

    def test_rover_slot_ownership_and_selection_change_follow_original_observation(self):
        tracked = {r['checkpoint']: r for r in self.rows if r.get('actor', {}).get('kind') == 'unit'
                   and r['actor']['native_slot'] == 48}
        self.assertEqual(tracked['return-to-map']['actor']['owner_slot'], 0)
        self.assertEqual(tracked['completed-production']['actor']['owner_slot'], 1)
        self.assertEqual(tracked['completed-production']['point'], [19, 67])
        self.assertEqual(tracked['first-movement']['point'], [17, 67])
        self.assertEqual(tracked['first-movement']['label'], 'Rover Probe Team')
        cards = [r for r in self.rows if r['label'] == 'ROVER PROBE TEAM' and 'element_state' in r]
        self.assertEqual([(r['checkpoint'], r['bounds'], r['element_state']['selected']) for r in cards],
                         [('production-picker', [311, 177, 443, 282], False),
                          ('production-highlight', [311, 177, 443, 282], True)])


if __name__ == '__main__':
    unittest.main()
