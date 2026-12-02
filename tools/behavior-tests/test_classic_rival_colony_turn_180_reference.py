"""Verify ten-turn slices of the original Classic Rover Formers campaign."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PREFIX = 'classic-rival-colony-cadence-continue-turn-'
VIEWPORT = [1024,768]
TURN_COMPLETE = [783,572,1016,595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


class CadenceSlice:
    @classmethod
    def setUpClass(cls):
        cls.case = f'{PREFIX}{cls.end_turn}'
        cls.parent = read_json(RECORDS / f'{PREFIX}{cls.end_turn-10}.json')
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_and_same_live_process(self):
        origin = self.record['first_year']
        prior = self.parent['settled_turns'][-1]
        current = self.turns[origin]
        for field in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(prior[field],current[field])
        source = self.record['provenance']
        self.assertEqual(source['executable_sha256'],CLASSIC_SHA256)
        self.assertEqual(source['viewport'],VIEWPORT)
        self.assertEqual(source['map_dimensions'],[80,80])
        for key in ('assets_sha256','adapter_sha256','projector_sha256','raw_capture_sha256',
                    'predeclared_scope_sha256','parent_observation_sha256','live_observer_change_receipt_sha256'):
            self.assertTrue(digest(source[key]),key)
        start = self.record['same_process_trace_handoff']
        self.assertEqual(start['input'],'none')
        self.assertEqual(start['native_world_sha256'], self.parent['original_save_receipts'][-1]['before_native_sha256'])
        self.assertEqual(start['native_world_sha256'], current['provenance']['native_world_sha256'])

    def test_original_turn_controls_and_all_native_faction_records(self):
        self.assertEqual(self.record['settled_ordinary_turns'],self.end_turn)
        self.assertEqual(self.record['outcome'],'cadence-milestone')
        self.assertEqual(self.record['observation_mode'],'one-consecutive-original-campaign')
        origin = 2101+self.end_turn-10
        self.assertEqual(list(self.turns),list(range(origin,origin+11)))
        for year, turn in self.turns.items():
            with self.subTest(year=year):
                self.assertEqual(turn['completed_ordinary_turns'],year-2101)
                self.assertEqual([row['slot'] for row in turn['all_factions']],list(range(1,8)))
                self.assertTrue(digest(turn['tile_sample_sha256']))
                for faction in turn['all_factions']+[{'slot':0,'units':turn['neutral_units'],'cities':[]}]:
                    for row in faction['cities']+faction['units']:
                        x,y=row['tile']
                        self.assertEqual(row['owner'],faction['slot'])
                        self.assertTrue(0<=x<80 and 0<=y<80 and (x+y)%2==0)
                        self.assertEqual(row['tile_offset_bytes'],44*(40*y+x//2))
                matched=self.checkpoints[turn['checkpoint']]
                self.assertEqual(matched['observed_elements']['turn_complete']['bounds'],TURN_COMPLETE)
                self.assertEqual(matched['native_world_sha256'],turn['provenance']['native_world_sha256'])
        ended=[self.checkpoints[a['from']]['year'] for a in self.actions.values() if a['label']=='TURN COMPLETE']
        self.assertEqual(ended,list(range(origin,origin+10)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'],VIEWPORT))
                self.assertTrue(contains(action['bounds'],action['input_viewport_point']))

    def test_protected_cadence_save_uses_original_selector_and_return(self):
        self.assertEqual(self.record['save_failures'],[])
        prior=self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in prior],list(range(10,self.end_turn,10)))
        self.assertEqual(prior[-1],self.parent['original_save_receipts'][-1])
        save,=self.record['original_save_receipts']
        year=2101+self.end_turn
        self.assertEqual((save['turns'],save['year'],save['file']), (self.end_turn,year,self.file))
        self.assertGreater(save['size'],4096)
        self.assertEqual(save['sha256'],self.file_sha256)
        self.assertEqual(save['prior_saves_preserved'],{row['file']:row['sha256'] for row in prior})
        self.assertEqual(save['observed_game_relative_path'].casefold(),f'saves/{self.file.casefold()}')
        stage=self.turns[year]['checkpoint']
        selector,typed,returned=(f'my{year}-{end}' for end in ('save-selector','save-typed','after-save'))
        self.assertEqual((self.actions[stage]['key'],self.actions[stage]['to']),('ctrl+s',selector))
        self.assertEqual((self.actions[selector]['key'],self.actions[selector]['to']),(self.file,typed))
        self.assertEqual((self.actions[typed]['label'],self.actions[typed]['to']),('OK',returned))
        self.assertEqual(self.actions[typed]['bounds'],[364,502,510,522])
        self.assertEqual(save['save_input_from'],typed)
        for boundary in (stage,selector,typed,returned):
            self.assertEqual(self.checkpoints[boundary]['native_world_sha256'],save['before_native_sha256'])
        paint=self.checkpoints[selector]['observed_elements']
        self.assertEqual(paint['filename']['bounds'],[362,476,662,496])
        self.assertEqual([row['label'] for row in paint['entries'] if row['selected']],[prior[-1]['file']])

    def test_factory_native_states_match_census(self):
        rows=self.record['rover_formers_native_samples']
        self.assertEqual([row['year'] for row in rows],list(self.turns))
        for row in rows:
            t=self.turns[row['year']]
            self.assertEqual(cities(t)[(67,57)],row['city'])
            self.assertEqual([unit for unit in t['all_factions'][0]['units'] if unit['prototype']==68],
                             row['gaian_rover_formers'])
        self.assertEqual([row['city']['minerals'] for row in rows],self.expected_minerals)
        if self.first_actor is None:
            self.assertIsNone(self.record['first_sampled_gaian_design68'])
            self.assertTrue(all(not row['gaian_rover_formers'] and row['city']['project']==68 for row in rows))
        for row in rows:
            self.assertEqual(row['city']['waiting'],[])


class ClassicRivalColonyTurn180Tests(CadenceSlice,unittest.TestCase):
    end_turn=180
    file='RIVALFIN.SAV'
    file_sha256='cb710e2b68e880013fcf4b31bb8b40eb4206c79ea057e84e388b7c9581891668'
    expected_minerals=list(range(10,21))
    first_actor=None

    def test_first_native_rival_sites_and_save_confirmation_location(self):
        initial=cities(self.turns[2271]); first=cities(self.turns[2272])
        expected=[('Zarya-Sunrise',(45,9),3,192,0),('The Holy Fire',(24,44),6,391,10)]
        for name,tile,owner,project,stock in expected:
            self.assertNotIn(tile,initial)
            city=first[tile]
            self.assertEqual((city['name'],city['owner'],city['project'],city['minerals']), (name,owner,project,stock))
        self.assertEqual([row['site']['name'] for row in self.record['new_rival_sites']],
                         [entry[0] for entry in expected])
        indexed=[row for row in campaign_locations(ROOT,('point','rectangle')) if row['case']==self.case]
        self.assertTrue(any(row['space']==MAP_TILE and row['checkpoint']=='MY2272' and
                            row['point']==[45,9] and row['actor']['owner_slot']==3 for row in indexed))
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']=='my2281-save-typed' and
                            row['bounds']==[364,502,510,522] for row in indexed))
