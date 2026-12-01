"""Asset-free checks for the original T540–T560 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t560_extract import ARCHIVE_SHA, RESEARCH_STAGES, SOLAR_STAGES, validate

ARCHIVES = Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'


class PostRetirementT560Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ARCHIVES / 'citizen-gaian-my2661.json').read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']
        cls.stages = {stage['id']: stage for stage in cls.route}

    def world(self, identity):
        return self.doc['worlds'][self.stages[identity]['world']]

    def test_solar_and_research_controls_preserve_bounds_and_input_points(self):
        source = ARCHIVES / 'citizen-gaian-my2661.json'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVES.name
            directory.mkdir(parents=True)
            (directory / source.name).symlink_to(source.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        menu = [entry for entry in indexed if entry['checkpoint'] == SOLAR_STAGES[3]]
        caption, = [entry for entry in menu if entry['kind'] == 'rectangle'
                    and 'SOLAR COLLECTOR (4 TURNS)' in entry['label']]
        click, = [entry for entry in menu if entry['label'] == 'Construct Solar Collector']
        target, = [entry for entry in menu if entry['label'] == 'Solar Collector target']
        self.assertEqual((caption['space'], caption['bounds'], click['space'], click['point']),
                         (VIEWPORT_SPACE, [140, 41, 491, 61], VIEWPORT_SPACE, [230, 51]))
        self.assertEqual((target['space'], target['point']), (MAP_TILE, [23, 67]))
        chooser = [entry for entry in indexed if entry['checkpoint'] == RESEARCH_STAGES[1]]
        card, = [entry for entry in chooser if entry['label'] == 'DOCTRINE: LOYALTY'
                 and entry.get('bounds') == [750, 206, 981, 587]]
        selection, = [entry for entry in chooser if entry['label'] == 'Doctrine: Loyalty']
        self.assertEqual((card['space'], selection['space'], selection['point']),
                         (VIEWPORT_SPACE, VIEWPORT_SPACE, [866, 267]))

    def test_exact_archive_and_save_seams(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        prior = json.loads((ARCHIVES / 'citizen-gaian-my2641.json').read_bytes())
        self.assertEqual({k: v for k, v in self.route[0].items() if k != 'solar_target'}, prior['route'][-1])
        self.assertEqual(self.world('MY2641'), prior['worlds'][prior['route'][-1]['world']])
        self.assertEqual(self.doc['save_receipts'][0], prior['save_receipts'][-1])
        for receipt, year, size, digest in zip(self.doc['save_receipts'][1:], (2651, 2661), (233140, 234344), (
            'd0401c3fd0fb1b30c86ffd79c779f867308c79b9e6c0d4910dacc6c702ad9f85',
            '779dc908379d2efb798792f0803f14cdc1c4c8341dcff299666f02e37b593d1d',
        ), strict=True):
            self.assertEqual(receipt, {
                'native_turn': year - 2100, 'year': year, 'completed_turns': year - 2101,
                'filename': f'TRACE{year - 2101}.SAV', 'byte_count': size, 'sha256': digest,
            })
            self.assertEqual(self.stages[f'MY{year}']['native']['turn'], receipt['native_turn'])
        seam = self.stages['MY2651']
        self.assertEqual(seam['source'], {
            'checkpoint_sha256': '27d8435fec01a68b490b87f325289f36d9b9f97e71eb50d7a89ccecabb24eb8b',
            'frame_sha256': '7bae7b080fe828a955a16c1de86fb57ecb92b458487d228913af965772f8c632',
        })
        self.assertEqual(seam['native'], {'turn': 551, 'modal': 0, 'base_count': 39, 'unit_count': 111})
        self.assertEqual(self.route[-1]['native'], {'turn': 561, 'modal': 0, 'base_count': 41, 'unit_count': 122})

    def test_solar_input_native_work_and_later_installation(self):
        phases = (SOLAR_STAGES[0], SOLAR_STAGES[1], SOLAR_STAGES[4], 'MY2642', 'MY2643', 'MY2644')
        actors = [next(a for a in self.world(s)['native']['units'] if a['prototype_id'] == 67) for s in phases]
        self.assertTrue(all((a['owner'], a['prototype_name']) == (1, 'Rover Formers') for a in actors))
        self.assertEqual([(a['runtime_id'], a['x'], a['y'], a['order_code'], a['work']) for a in actors], [
            (81, 21, 67, 0, 0), (81, 23, 67, 0, 0), (81, 23, 67, 7, 2),
            (80, 23, 67, 7, 4), (80, 23, 67, 7, 6), (79, 23, 67, 0, 0),
        ])
        self.assertEqual([a['movement_spent'] for a in actors], [0, 3, 6, 6, 6, 6])
        prior, installed = [self.stages[year]['solar_target'] for year in ('MY2643', 'MY2644')]
        self.assertEqual(prior[:9] + prior[10:], installed[:9] + installed[10:])
        self.assertEqual(prior[9] ^ installed[9], 0x40)
        solar, = [p for p in self.stages[SOLAR_STAGES[3]]['paint'] if p['bounds'] == [140, 41, 491, 61]]
        self.assertEqual(solar['label'], 'YONSTRUCT SOLAR COLLECTOR (4 TURNS)')
        click, = [a for a in self.doc['original_inputs'] if a['index'] == 1609]
        self.assertEqual(click, {'index': 1609, 'action': 'click', 'native_year': 2641, 'point': [230, 51]})
        for year in range(2644, 2662):
            self.assertEqual(self.stages[f'MY{year}']['solar_target'], installed)

    def test_previous_road_persists(self):
        rows = [self.stages[f'MY{year}']['road_target'] for year in range(2641, 2662)]
        self.assertEqual(rows[0][9] ^ rows[1][9], 2)
        self.assertTrue(all(row[1:3] == [21, 67] and row[9] & 4 for row in rows))
        self.assertTrue(all(row == rows[1] for row in rows[1:]))

    def test_superconductor_award_and_doctrine_loyalty_choice(self):
        stages = ('MY2657', *RESEARCH_STAGES, 'MY2658')
        players = [self.world(s)['native']['players'][0] for s in stages]
        self.assertEqual([p['research_target'] for p in players], [7, -1, -1, 43, 43])
        self.assertEqual([7 in p['owned_tech_ids'] for p in players], [False, True, True, True, True])
        self.assertEqual(self.stages['MY2658']['research_changes']['1'],
                         {'acquired': [7], 'target_before': 7, 'target_after': 43})
        self.assertEqual(self.stages[RESEARCH_STAGES[0]]['paint'][1], {
            'id': 'technology', 'label': 'SUPERCONDUCTOR', 'bounds': [392, 136, 634, 174],
        })
        choice, = [p for p in self.stages[RESEARCH_STAGES[1]]['paint'] if p['id'] == 'card-0-3']
        self.assertEqual((choice['label'], choice['bounds']), ('DOCTRINE: LOYALTY', [750, 206, 981, 587]))
        self.assertEqual(self.doc['original_inputs'][-2:], [
            {'index': 1646, 'action': 'click', 'native_year': 2658, 'point': [512, 658]},
            {'index': 1647, 'action': 'click', 'native_year': 2658, 'point': [866, 267]},
        ])

    def test_premature_installation_and_duplicate_frame_fail(self):
        doc = deepcopy(self.doc)
        doc['route'][5]['solar_target'][9] |= 0x40
        with self.assertRaisesRegex(ValueError, 'Solar tile coordinate or installation differs'):
            validate(doc)
        doc = deepcopy(self.doc)
        doc['route'][1]['source']['frame_sha256'] = doc['route'][0]['source']['frame_sha256']
        with self.assertRaisesRegex(ValueError, 'projection inventory'):
            validate(doc)
