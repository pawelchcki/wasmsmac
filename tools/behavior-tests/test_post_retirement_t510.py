"""Asset-free integrity checks for the original post-retirement continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import world_hash
from state_trace.post_retirement_t510_extract import ARCHIVE_SHA, validate


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2611.json')


class PostRetirementT510Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.stages = {stage['id']: stage for stage in cls.doc['route']}

    def world(self, stage):
        return self.doc['worlds'][self.stages[stage]['world']]

    def test_painted_research_and_native_city_locations_use_measured_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'state_trace' / ARCHIVE.parent.name
            source.mkdir(parents=True)
            (source / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        choice, = [item for item in indexed if item['pointer'] == '/original_inputs/1/point']
        self.assertEqual((choice['checkpoint'], choice['space'], choice['point'], choice['viewport_size']),
                         ('research-picker', VIEWPORT_SPACE, [865, 389], [1024, 768]))
        card, = [item for item in indexed if item['checkpoint'] == 'research-picker'
                 and item.get('bounds') == [750, 206, 981, 587]]
        self.assertEqual(card['space'], VIEWPORT_SPACE)
        city, = [item for item in indexed if item['checkpoint'] == 'MY2611'
                 and item.get('actor') == {'kind': 'base', 'owner_slot': 2, 'native_slot': 26}]
        self.assertEqual((city['space'], city['point']), (MAP_TILE, [23, 5]))

    def test_exact_archive_and_native_geometry(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        final = self.world('MY2611')['native']
        self.assertEqual((final['turn'], len(final['units']), len(final['bases'])), (511, 72, 32))

    def test_validator_rejects_queue_and_actor_coordinates_even_when_rehashed(self):
        for domain, message in [('entity_locations', 'actor location'), ('queues', 'city queue')]:
            with self.subTest(domain=domain):
                doc = deepcopy(self.doc)
                stage = doc['route'][-1]
                world = doc['worlds'].pop(stage['world'])
                rows = world[domain]
                row = rows['units'][0] if domain == 'entity_locations' else rows[0]
                row['tile'][0] ^= 2
                stage['world'] = world_hash(world)
                doc['worlds'][stage['world']] = world
                with self.assertRaisesRegex(ValueError, message):
                    validate(doc)

    def test_human_optical_computers_and_measured_research_choice(self):
        phases = ('MY2602', 'optical-computers-award', 'research-picker',
                  'advanced-military-algorithms-selected', 'MY2603')
        players = [self.world(phase)['native']['players'][0] for phase in phases]
        self.assertEqual([p['research_target'] for p in players], [72, -1, -1, 17, 17])
        self.assertEqual([72 in p['owned_tech_ids'] for p in players], [False, True, True, True, True])
        self.assertNotIn(17, players[-1]['owned_tech_ids'])
        self.assertEqual(self.stages[phases[-1]]['research_changes']['1'],
                         {'acquired': [72], 'target_before': 72, 'target_after': 17})
        award = {p['id']: p for p in self.stages[phases[1]]['paint']}
        picker = {p['id']: p for p in self.stages[phases[2]]['paint']}
        self.assertEqual(award['awarded-technology']['label'], 'OPTICAL COMPUTERS')
        self.assertEqual(picker['card-0-3-title']['label'], 'ADVANCED MILITARY ALNNRITHME')
        self.assertEqual(picker['card-0-1-line-0']['label'], 'ADVANCED SUBATOMIC')
        self.assertIsNone(picker['card-0-1-line-1']['label'])
        for action, bounds in zip(self.doc['original_inputs'],
                                  (award['breakthrough-ok']['bounds'], picker['card-0-3']['bounds']), strict=True):
            x, y = action['point']
            self.assertEqual((action['action'], action['native_year']), ('click', 2603))
            self.assertTrue(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3])

    def test_hive_slot_and_drone_mound_queue(self):
        years = ('MY2608', 'MY2609', 'MY2610', 'MY2611')
        worlds = [self.world(year) for year in years]
        self.assertTrue(all(w['native']['players'][1]['faction_filename'] == 'HIVE' for w in worlds))
        designs = [next(d for d in world['prototype_registry'] if d['slot'] == 140) for world in worlds]
        self.assertEqual([d['name'] for d in designs], ['Tachyon Rover'] + ['Trained Tachyon Speeder'] * 3)
        components = ('chassis', 'weapon', 'armor', 'reactor', 'capacity')
        self.assertEqual([tuple(d[k] for k in components) for d in designs], [(1, 7, 0, 1, 0)] * 4)
        self.assertEqual([d['abilities'] for d in designs], [0, 16384, 16384, 16384])
        queues = [next(q for q in world['queues'] if q['base_slot'] == 26) for world in worlds]
        self.assertEqual([(q['owner'], q['tile'], q['project'], q['waiting'], q['minerals']) for q in queues],
                         [(2, [23, 5], -3, [], 16), (2, [23, 5], 140, [], 18),
                          (2, [23, 5], 140, [], 20), (2, [23, 5], 140, [], 22)])
        changes = self.stages['MY2609']['research_changes']
        self.assertEqual((changes['2']['acquired'], changes['7']['acquired']), ([37], [81]))

    def test_two_save_receipts_and_unmeasured_paint(self):
        self.assertEqual([(r['filename'], r['byte_count'], r['sha256']) for r in self.doc['save_receipts']], [
            ('TRACE500.SAV', 228840, 'f425a3e85360be58a4a847c244639d6dd70c343925287d4ce16a66e7f15bf0bc'),
            ('TRACE510.SAV', 228900, 'a974ed0b7bb2b5f8f17a7b2e8ba90892cc59d90ff46635a61972e31e5145c3a2'),
        ])
        for name in ('advanced-military-algorithms-selected', 'post-retirement-perihelion-receded'):
            stage = self.stages[name]
            self.assertEqual(stage['paint'], [])
            self.assertIn('frame_sha256', stage['source'])
            self.assertNotIn('paint_sha256', stage['source'])
