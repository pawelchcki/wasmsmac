"""Asset-free source-boundary checks for the original T790 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.post_retirement_t790_extract import (
    BORN, CLOSED, EPIDEMIC, EPIDEMIC_TEXT, INPUTS, MAIN_MENU, ORDER, PREBIRTH, TERRAFORM, VERIFIED,
    action_links, validate, validate_survey,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2891.json')


class PostRetirementT790Test(unittest.TestCase):
    def test_scoped_stage_order_preserves_natural_birth_and_distinct_epidemic(self):
        self.assertEqual(len(ORDER), 18)
        self.assertEqual(ORDER[4:13], ('MY2885', PREBIRTH, 'MY2886', BORN, MAIN_MENU, TERRAFORM, CLOSED,
                                      EPIDEMIC, 'MY2887'))
        self.assertIn('GREAT CLUSTERING', EPIDEMIC_TEXT)
        self.assertIn('WITHIN 2 SQUARES', EPIDEMIC_TEXT)
        self.assertNotIn('MANUFACTURING WARRENS', EPIDEMIC_TEXT)

    def test_menu_links_record_no_terraform_order(self):
        stages = {
            BORN: {'paint': [{'id': 'map-menu', 'bounds': [44, 533, 84, 543]}]},
            MAIN_MENU: {'paint': [{'id': 'header-5', 'bounds': [5, 439, 133, 456]}]},
            EPIDEMIC: {'paint': [{'id': 'ok', 'bounds': [182, 422, 840, 442]}]},
        }
        self.assertEqual([link['index'] for link in action_links(stages, INPUTS)], [2336, 2337, 2341])
        self.assertEqual(INPUTS[2], {'index': 2338, 'action': 'key', 'key': 'Escape', 'native_year': 2886})
        stages[MAIN_MENU]['paint'][0]['bounds'] = [5, 448, 133, 456]
        with self.assertRaisesRegex(ValueError, 'misses measured control'):
            action_links(stages, INPUTS)

    def test_fungus_survey_checks_counts_and_wrapped_nearest_tile(self):
        tiles = [[0, x, y, 0, 0, 0, 0, 2, 0, 0, 0]
                 for y in range(80) for x in range(y % 2, 40, 2)]
        indexed = {(t[1], t[2]): t for t in tiles}
        for tile in tiles[:148] + [indexed[0, 38]]:
            tile[7] = 1
        for tile in tiles[-86:] + [indexed[38, 48]]:
            tile[9] = 32
        survey = {'fungus_mask': 32, 'untouched_native_world': True, 'gaian_cities': [[0, 38], [4, 38]],
                  'all_terrain_tiles': 1600, 'all_fungus_tiles': 87, 'gaian_owned_tiles': 149, 'gaian_owned_fungus': [],
                  'birth_site': dict(zip(TILE_COLUMNS, indexed[0, 38], strict=True)),
                  'nearest_fungus': [[12, dict(zip(TILE_COLUMNS, indexed[38, 48], strict=True))]]}
        validate_survey(survey, tiles)
        broken = deepcopy(survey)
        broken['nearest_fungus'][0][0] = 48
        with self.assertRaisesRegex(ValueError, 'nearest fungus terrain differs'):
            validate_survey(broken, tiles)
        indexed[0, 38][9] = 32
        tiles[-1][9] = 0
        with self.assertRaisesRegex(ValueError, 'fungus counts differ'):
            validate_survey(survey, tiles)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), 'c98da61ea43d774c5d90f18043bbf85c71111a61fa963c068350796243a76ecc')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_follow_original_former_home_fungus_survey_and_terrain_menu(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        actor_rows = [row for row in indexed if row['pointer'].endswith('/fungicidal_former')]
        self.assertEqual([(row['checkpoint'], row['actor']['native_slot']) for row in actor_rows],
                         [(BORN, 141), (VERIFIED, 140)])
        self.assertEqual([(row['space'], row['point'], row['home_base_id']) for row in actor_rows],
                         [(MAP_TILE, [0, 38], 44)] * 2)
        fungus, = [row for row in indexed if row['label'] == 'Nearest surveyed fungus']
        self.assertEqual((fungus['checkpoint'], fungus['space'], fungus['point'],
                          fungus['territory_owner_slot'], fungus['distance']), (TERRAFORM, MAP_TILE, [38, 48], 2, 12))
        clicks = [(row['checkpoint'], row['point']) for row in indexed
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(BORN, [60, 539]), (MAIN_MENU, [27, 447]), (EPIDEMIC, [511, 432])])
