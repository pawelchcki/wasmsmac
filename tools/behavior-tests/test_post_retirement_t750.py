"""Asset-free source-boundary checks for the original T750 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t750_extract import (
    ACTIONS, COMPLETE, NAMED, ORDER, PROJECTS, RECEDED, SECRETS, VERIFIED,
    validate, validate_project, validate_recon,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2851.json')


class PostRetirementT750Test(unittest.TestCase):
    def test_scoped_stage_order_preserves_native_and_journal_clocks(self):
        self.assertEqual(len(ORDER), 18)
        self.assertEqual(ORDER[1:8], ('MY2842', SECRETS, SECRETS + '-acknowledged', 'MY2843',
                                     COMPLETE, COMPLETE + '-acknowledged', 'MY2844'))
        self.assertEqual(NAMED[SECRETS], (742, 1, 84))
        self.assertEqual(NAMED[COMPLETE], (743, 1, 81))
        self.assertEqual(NAMED[RECEDED], (750, 1, 91))
        self.assertEqual(NAMED[RECEDED + '-acknowledged'], (750, 0, 89))
        self.assertEqual([a[:3] for a in ACTIONS], [
            (2214, 2843, [511, 352]), (2218, 2844, [511, 452]), (2232, 2850, [511, 432])])

    def test_completed_registry_can_precede_queue_switch(self):
        for identity in ('MY2843', COMPLETE, 'MY2844', 'MY2851'):
            installed, project, stock = PROJECTS[identity]
            queue = {'base_slot': 8, 'owner': 2, 'tile': [31, 1], 'project': project, 'minerals': stock}
            registry = [-1] * 64
            registry[12] = installed
            witness = {'project_name': 'The Supercollider', 'project_location_slot': installed,
                       'raw_location_slots': registry, 'project_city_queues': [queue]}
            validate_project(witness, {'queues': [queue]}, PROJECTS[identity])
            broken = deepcopy(witness)
            broken['raw_location_slots'][12] = 9
            with self.assertRaisesRegex(ValueError, 'queue or registry differs'):
                validate_project(broken, {'queues': [queue]}, PROJECTS[identity])

    def test_recon_home_and_native_position_are_independent_readbacks(self):
        actors = [
            {'runtime_id': slot, 'owner': 1, 'x': x, 'y': 38, 'prototype_id': 64,
             'prototype_name': 'Recon Speeder', 'order_code': order, 'home_base_id': 45}
            for slot, x, order in ((57, 6, 2), (91, 4, 0))
        ]
        stage = {'native_selection': {'mode': 1, 'selected_native_slot': 91}, 'recon_speeders': actors}
        world = {'native': {'units': [{k: v for k, v in a.items() if k != 'home_base_id'} for a in actors]}}
        validate_recon(stage, world)
        broken = deepcopy(stage)
        broken['recon_speeders'][1]['home_base_id'] = 46
        with self.assertRaisesRegex(ValueError, 'Recon Speeder identity, home or selection differs'):
            validate_recon(broken, world)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '40a740be87c8c2b7d9f009d4024cea2e8c9b9d76efe647d41cb91b77b3bacdf1')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_retain_actual_completion_controls_and_both_original_speeders(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        completion = [r for r in rows if r['checkpoint'] == COMPLETE]
        placement, = [r for r in completion if r['label'] == 'The Supercollider']
        self.assertEqual((placement['space'], placement['point'], placement['project_location_slot']),
                         (MAP_TILE, [31, 1], 8))
        hit, = [r for r in completion if r['label'] == 'OK' and r['kind'] == 'point']
        self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, [511, 452]))
        both = [r for r in rows if r['checkpoint'] == VERIFIED and r.get('home_base_id') == 45]
        self.assertEqual({(r['actor']['native_slot'], tuple(r['point'])) for r in both},
                         {(57, (6, 38)), (91, (4, 38))})
