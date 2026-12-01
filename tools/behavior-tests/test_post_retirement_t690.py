"""Asset-free checks for the original T680–T690 second-city route."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t690_extract import ARRIVAL, CHOOSER, FOUNDED, PRE, VERIFIED_START, validate


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2791.json')


class PostRetirementT690Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.data)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}

    def test_exact_archive_and_order(self):
        self.assertEqual(sha256(self.data).hexdigest(), '0ae9d673fe6fc854800bf7dd15d5a3dab76009d5a9cd12d1963919d88caeac37')
        self.assertEqual(self.data, (json.dumps(self.document, indent=2) + '\n').encode())
        validate(self.document)
        self.assertEqual([stage['id'] for stage in self.document['route'] if stage['id'].startswith('MY')],
                         [f'MY{year}' for year in range(2781, 2792)])
        self.assertEqual(self.stages['MY2783']['world'], self.stages[ARRIVAL]['world'])
        self.assertEqual(self.stages['MY2783']['source']['frame_sha256'], self.stages[ARRIVAL]['source']['frame_sha256'])

    def test_distinct_actors_and_founding_reject_invalid_tile_or_research(self):
        for identity, field, change, error in (
            (ARRIVAL, 'native_selection', {'mode': 1, 'selected_native_slot': 82}, 'Pod movement or selection'),
            ('MY2784', 'research_changes', {'1': {'acquired': [30], 'target_before': 30, 'target_after': 73}},
             'human research selection'),
        ):
            with self.subTest(identity=identity):
                altered = deepcopy(self.document)
                next(s for s in altered['route'] if s['id'] == identity)[field] = change
                with self.assertRaisesRegex(ValueError, error):
                    validate(altered)

    def test_colony_route_camera_terrain_and_actual_actions_are_queryable(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, label, expected in (
            (VERIFIED_START, 'World Map', [800, 657]),
            (PRE + 'map-return', 'Map context menu', [528, 312]),
            (PRE + 'activation', 'First Colony Pod', [348, 242]),
            (FOUNDED, 'OK', [511, 432]),
            (CHOOSER, 'Fusion Power', [510, 239]),
        ):
            hit, = [r for r in rows if r['checkpoint'] == stage and r['label'] == label and r['kind'] == 'point']
            self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, expected))
        plot, = [r for r in rows if r['checkpoint'] == ARRIVAL and r['label'] == 'Colony route tile'
                 and r['point'] == [4, 38]]
        self.assertEqual((plot['space'], plot['occupant_slot'], plot['territory_owner_slot']), (MAP_TILE, 1, 1))
        focus, = [r for r in rows if r['checkpoint'] == PRE + 'activation' and r.get('element_state', {}).get('focused')]
        self.assertEqual(focus['bounds'], [211, 224, 261, 262])
