"""Verify original Classic reversible Technician selection and allocation."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT


class CitizenCadenceSlice(CadenceSlice):
    first_actor = 2307

    def test_strict_native_city_allocations_and_active_field_orders(self):
        samples = {r['checkpoint']:r for r in self.record['ordinary_capital_allocation_samples']}
        for turn in self.turns.values():
            record = samples[turn['checkpoint']]
            self.assertEqual(record['native_world_sha256'],turn['provenance']['native_world_sha256'])
            self.assertEqual(record['all_faction_city_allocation_counts'],[len(f['cities']) for f in turn['all_factions']])
            self.assertTrue(digest(record['all_city_allocation_sha256']))
            city = record['capital']
            self.assertEqual((city['worked_tile_mask'],city['specialist_count'],city['nutrients_intake'],city['nutrients_surplus'],
                              city['minerals_intake'],city['minerals_surplus']),(16477,0,11,1,5,0))
        farm = self.record['farm_target_native_samples']
        solar = self.record['new_improvement_native_samples']
        for a,b in zip(farm,solar,strict=True):
            self.assertEqual((a['checkpoint'],a['native_world_sha256']),(b['checkpoint'],b['native_world_sha256']))
            self.assertEqual((a['target']['tile'],a['target']['items'],a['target']['road'],a['target']['farm']),
                             ([67,59],1052678,True,False))
            self.assertEqual((b['target']['tile'],b['target']['items'],b['target']['solar']),([68,58],1052674,False))
            older, = [u for u in a['gaian_rover_formers'] if u['tile']==[67,59]]
            newer, = b['rover_on_target']
            self.assertEqual([(u['owner'],u['prototype'],u['home'],u['order'],u['spent']) for u in (older,newer)],
                             [(1,68,0,4,0),(1,68,0,7,0)])


class ClassicRivalColonyTurn350Tests(CitizenCadenceSlice, unittest.TestCase):
    end_turn = 350
    file = 'RIVALGLN.SAV'
    file_sha256 = '5f052258bccf812eb8a51f6b5336f240a99af1c138eed0f0b6078488e401f1e3'
    expected_minerals = [19]*11

    def test_original_job_chooser_focus_cancel_and_reversible_commit(self):
        survey = self.record['pre_advance_citizen_assignment']
        self.assertTrue(survey['opening_and_final_camera_equal'])
        self.assertEqual(survey['native_world_sha256'],self.parent['original_save_receipts'][0]['before_native_sha256'])
        phases = {r['checkpoint']:r for r in survey['capital_allocation_phases']}
        names = ('map','city-resource','technician-draft-cancel','technician-canceled','technician-draft-ok',
                 'technician-applied','worker-draft','worker-restored','map-camera-restored')
        prefix = 'my2441-citizen-assignment-'
        points = [prefix+x for x in names]
        native = [phases[x]['city'] for x in points]
        self.assertEqual([r['worked_tile_mask'] for r in native],[16477,82005,82005,82005,82005,16469,16469,16477,16477])
        self.assertEqual([r['specialist_count'] for r in native],[0,0,0,0,0,1,1,0,0])
        self.assertEqual(native[0],native[-1])
        self.assertEqual(phases[points[0]]['all_city_allocation_sha256'],phases[points[-1]]['all_city_allocation_sha256'])
        self.assertEqual(survey['worked_bits_cleared_on_technician'],[16])
        self.assertEqual(survey['protected_saves'],self.record['original_save_receipts'][0]['prior_saves_preserved'])
        history = self.checkpoints
        self.assertEqual({history[p]['native_world_sha256'] for p in points},{survey['native_world_sha256']})
        self.assertEqual(len({history[p]['native_tiles_sha256'] for p in points}),1)
        default = history[prefix+'job-default']['observed_elements']
        self.assertEqual([r['label'] for r in default['options']],['WORKER','TECHNICIAN','DOCTOR','LIBRARIAN'])
        self.assertEqual([r['effect']['label'] for r in default['options'][1:]],['+3 ECON','+2 PSYCH','+3 LABS'])
        self.assertEqual(default['focused_job'],'WORKER')
        self.assertEqual(history[points[2]]['observed_elements']['focused_job'],'TECHNICIAN')
        self.assertEqual(self.actions[points[2]]['bounds'],[514,441,809,461])
        self.assertEqual(self.actions[points[4]]['bounds'],[213,441,508,461])
        self.assertEqual(self.actions[points[6]]['bounds'],[213,441,508,461])
        committed = history[points[5]]['observed_elements']
        self.assertEqual([(r['intake'],r['consumption'],r['surplus']) for r in committed['resources']],[(10,10,0),(4,5,-1),(4,0,4)])
        self.assertEqual((committed['economy']['bonus']['label'],committed['economy']['net']['label']),('3','5'))
        self.assertEqual(committed['citizen_portraits'][-1]['label'],'Technician')
        self.assertEqual(history[points[7]]['observed_elements']['citizen_portraits'][-1]['label'],'Worker')
        self.assertEqual((native[5]['nutrients_intake'],native[5]['nutrients_surplus'],native[5]['minerals_intake'],
                          native[5]['minerals_surplus']),(10,0,4,-1))
        index = [p for p in campaign_locations(ROOT,('rectangle',)) if p['case']==self.case]
        self.assertTrue(any(p['space']==VIEWPORT_SPACE and p['checkpoint']==points[4] and p['bounds']==[213,441,508,461] for p in index))

    def test_genuine_perihelion_notice_with_measured_acknowledgment(self):
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year'],notice['painted_mission_year']['label']),
                         ('planetologist-perihelion-ended',2450,'MISSION YEAR 2450'))
        view = self.checkpoints[notice['checkpoint']]['observed_elements']
        self.assertTrue(any('HAS RECEDED FROM PERIHELION' in line['label'] for line in view['message']))
        self.assertEqual(self.actions[notice['checkpoint']]['bounds'],[182,422,840,442])


    def test_public_citizen_inputs_and_allocation_states(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = [r for r in rows if r['space'] == VIEWPORT_SPACE and r['label'] == 'OPEN FIFTH CITIZEN JOB']
        self.assertEqual(len(clicks), 3)
        for click in clicks:
            control = rectangles[click['control_pointer']]
            self.assertEqual((click['point'], control['bounds']), ([479, 652], [461, 628, 499, 676]))
            self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
        allocations = [r for r in rows if r['space'] == MAP_TILE and '/capital_allocation_phases/' in r['pointer']]
        self.assertEqual(len(allocations), 14)
        self.assertEqual({tuple(r['point']) for r in allocations}, {(67, 57)})
        before, after = allocations[0], allocations[-1]
        self.assertEqual(before['native_allocation_sha256'], after['native_allocation_sha256'])
        applied = next(r for r in allocations if r['checkpoint'].endswith('-technician-applied'))
        self.assertNotEqual(applied['native_allocation_sha256'], before['native_allocation_sha256'])
        self.assertEqual((applied['specialist_count'], applied['nutrients_intake'], applied['minerals_intake']), (1, 10, 4))
