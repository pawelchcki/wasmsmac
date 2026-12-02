"""Verify repeated original Classic Rover Formers authoring and active production."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-continue-turn-130'
CASE = 'classic-rival-colony-turn-130-rover-formers-authoring'
VIEWPORT = [1024, 768]


class ClassicRivalColonyRoverFormersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.geometry = {row['checkpoint']: row['observed_elements'] for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_fresh_original_loads_with_explicit_selection_paint_variation(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['provenance']['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(self.record['provenance']['viewport'], VIEWPORT)
        source = self.record['source_save_receipt']
        self.assertEqual(source, self.parent['original_save_receipts'][-1])
        self.assertEqual((source['turns'], source['year'], source['file']), (130, 2231, 'RIVALTIG.SAV'))
        proof = self.record['source_overlap']
        self.assertEqual(proof['source_save_sha256'], source['sha256'])
        self.assertEqual(proof['source_world_sha256'], source['before_native_sha256'])
        for field in ('embedded_dest_absent_before_shadow', 'embedded_parent_resolves_to_new_private_game',
                      'owner_private_directory', 'different_source_destination_inode'):
            self.assertTrue(proof[field])
        title, selector, confirmed = [row['geometry'] for row in self.record['load_checkpoints']]
        self.assertEqual(title['view'], 'title')
        self.assertEqual([row['label'] for row in selector['rows'] if row['selected']], [source['file']])
        self.assertEqual(selector['filename_field']['glyph_bounds'], [376, 491, 452, 500])
        self.assertEqual(confirmed['mission_year']['label'], 'MISSION YEAR 2231')
        first, second = self.record['fresh_original_receipts']
        self.assertEqual(first['load_selected_filename_bounds'], [375, 488, 457, 503])
        self.assertEqual(second['load_selected_filename_bounds'], [375, 488, 456, 502])
        self.assertNotEqual(first['load_frame_sha256s'][1], second['load_frame_sha256s'][1])
        keys = ('native_world_sha256', 'prototype_receipt_sha256')
        left, right = ([{key: point[key] for key in keys} for point in receipt['trace']] for receipt in (first, second))
        self.assertEqual(len(left), 12)
        self.assertEqual(left, right)
        self.assertTrue(all(digest(point[key]) for point in left for key in keys))

    def test_preview_uses_temporary_slot_and_apply_registers_one_new_design(self):
        deltas = self.record['registry_delta_by_checkpoint']
        self.assertEqual([deltas[stage] for stage in ('map', 'workshop-entry', 'weapon-picker')], [[], [], []])
        (temporary,) = deltas['rover-former-draft']
        self.assertEqual((temporary['before']['id'], temporary['after']['id']), (63, 63))
        self.assertNotEqual(temporary['before']['sha256'], temporary['after']['sha256'])
        draw, register = deltas['rover-former-applied']
        self.assertEqual(draw, temporary)
        self.assertEqual((register['before']['id'],register['before']['name']), (65, ''))
        self.assertEqual((register['after']['id'],register['after']['name']), (65, 'Rover Formers'))
        self.assertEqual(deltas['map-queued'], [draw,register])
        picker = [row for row in self.geometry['weapon-picker']['elements'] if row['role'] == 'option'
                  and row['id'].startswith('weapon-') and row['visible_label']]
        self.assertEqual([row['label'] for row in picker], ['HAND WEAPONS', 'COLONY MODULE', 'TERRAFORMING UNIT'])
        for stage, status in (('rover-former-draft','DESIGNING NEW UNIT (SLOT #2)'),
                              ('rover-former-applied','EXAMINING PREVIOUS DESIGN')):
            labels = {row['id']: row['label'] for row in self.geometry[stage]['elements']}
            self.assertEqual([labels[key] for key in ('design','cost','prototype','stats','status')],
                             ['ROVER FORMERS','COST: 50','PROTOTYPE COMPLETE','0-1-2',status])

    def test_only_active_city_project_changes_after_real_picker_ok(self):
        loaded, queued = (self.record['workshop_world_states'][kind] for kind in ('loaded','queued'))
        native_baseline = self.parent['settled_turns'][-1]
        for key in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(loaded[key], native_baseline[key])
        expected = [*loaded['all_factions']]
        (capital,) = expected[0]['cities']
        self.assertEqual((capital['runtime_id'],capital['tile'],capital['project'],capital['minerals'],capital['waiting']),
                         (0,[67,57],-38,0,[]))
        expected[0] = expected[0] | {'cities':[capital | {'project':65,'project_design':'Rover Formers'}]}
        self.assertEqual(queued, loaded | {'all_factions':expected})
        release = self.record['fresh_original_receipts'][0]['trace']
        self.assertEqual({row['native_world_sha256'] for row in release[:10]}, {self.record['source_save_receipt']['before_native_sha256']})
        self.assertEqual(release[10]['native_world_sha256'], release[11]['native_world_sha256'])
        self.assertNotEqual(release[9]['native_world_sha256'], release[10]['native_world_sha256'])
        self.assertEqual(self.geometry['city-chooser']['selected_index'], 6)
        self.assertEqual(self.geometry['city-chooser-rover-focus']['selected_index'], 3)
        self.assertEqual(self.geometry['city-chooser']['cards'][3]['option']['turn_estimate'], 50)
        self.assertEqual(self.geometry['map-queued']['city_map_project']['label'], 'ROVER FORMERS')

    def test_measured_action_rectangles_and_native_base_point_are_indexed(self):
        self.assertEqual(self.actions['map']['key'], 'u')
        expected = {'workshop-entry':[243,266,348,357], 'weapon-picker':[243,454,348,545],
                    'rover-former-draft':[243,489,348,509], 'rover-former-applied':[243,515,348,535],
                    'map-registered':[488,328,569,339], 'city-entry':[327,725,624,745],
                    'city-stockpile':[139,714,237,734], 'city-chooser':[581,69,713,174],
                    'city-chooser-rover-focus':[512,505,612,525], 'city-rover':[530,514,768,534]}
        indexed = [row for row in campaign_locations(ROOT, ('rectangle','point')) if row['case'] == CASE]
        for stage, bounds in expected.items():
            action = self.actions[stage]
            self.assertEqual(action['bounds'], bounds)
            self.assertTrue(physical_bounds(bounds, VIEWPORT))
            self.assertTrue(contains(bounds, action['input_viewport_point']))
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in indexed), stage)
        self.assertTrue(any(row['space'] == MAP_TILE and row['point'] == [67,57] and row['actor']['kind'] == 'base'
                            and row['actor']['native_slot'] == 0 for row in indexed))

    def test_scoped_original_location_index_keeps_load_and_authored_queue(self):
        relative = RECORDS.relative_to(ROOT) / f'{CASE}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT / relative, destination)
            indexed = list(campaign_locations(root, ('point', 'rectangle')))
        self.assertEqual(sum(r.get('actor') is not None for r in indexed), 282)
        regions = {r['pointer']: r for r in indexed if r['kind'] == 'rectangle'}
        self.assertEqual(len(regions), 704)
        clicks = [r for r in indexed if r['pointer'].startswith(('/actual_inputs/', '/load_inputs/'))]
        self.assertEqual(len(clicks), 13)
        self.assertEqual(sum(r['pointer'].startswith('/load_inputs/') for r in clicks), 3)
        for click in clicks:
            rectangle = regions[click['control_pointer']]
            self.assertEqual(rectangle['viewport_sha256'], click['viewport_sha256'])
            self.assertTrue(contains(rectangle['bounds'], click['point']))
        focus = [r for r in regions.values() if r['pointer'].startswith('/fresh_original_receipts/')]
        self.assertEqual([r['bounds'] for r in focus], [[375, 488, 457, 503], [375, 488, 456, 502]])
        self.assertNotEqual(focus[0]['viewport_sha256'], focus[1]['viewport_sha256'])
        maps = [r for r in indexed if r['pointer'].startswith('/workshop_world_states/')]
        self.assertEqual({r['checkpoint'] for r in maps}, {'map', 'map-queued'})
        self.assertEqual(len(maps), 188)
