"""Check original TRACE950 Terraform Up acknowledgement at zero reserves."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-land-raise-shortfall'
SOIL = 'workshop-t950-soil-enricher'
PHASES = ('terraform-menu', 'raise-without-reserve', 'returned-without-raise')
VIEWPORT, SITE = [1024, 768], [5, 37]


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950LandRaiseShortfallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = reference(SLUG)
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_prior_branch_to_terraform_menu(self):
        _, accepted, earlier, digest = reference(SOIL)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], accepted['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['soil_archive_sha256'])
        self.assertEqual(self.output['load'], earlier['load'])
        self.assertEqual(self.output['replayed_birth_checkpoints'], earlier['replayed_birth_checkpoints'])
        self.assertEqual(self.output['replayed_field_checkpoints'], [point['id'] for point in earlier['trace'][:8]])
        self.assertEqual(tuple(self.phases), PHASES)
        menu = self.phases['terraform-menu']
        self.assertEqual({key: value for key, value in menu.items() if key not in ('input', 'terrain_area')},
                         {key: value for key, value in earlier['trace'][7].items() if key != 'input'})

    def test_original_enabled_raise_quotes_four_credits_and_only_acknowledgement(self):
        menu, offer, after = (self.phases[name] for name in PHASES)
        option = elements(menu)['terrain-18']
        self.assertEqual((option['label'], option['bounds'], option['enabled']),
                         ('TERRAFORM UP (6 TURNS)', [140, 361, 491, 381], True))
        self.assertEqual(menu['input'], {'control': 'terrain-18', 'click_viewport_point': [254, 371]})
        quote = elements(offer)
        self.assertEqual(offer['quote'], {'cost': 4, 'reserve': 0, 'observed_controls': ['ok']})
        self.assertEqual((quote['raise-quote']['bounds'], quote['raise-quote']['clipped']), ([261, 255, 763, 546], True))
        self.assertEqual(quote['quote-title']['label'], 'PLANETARY ECOLOGIST')
        self.assertEqual((quote['raise-emphasis']['label'], quote['raise-emphasis']['bounds']), ('RAISE', [430, 293, 462, 305]))
        self.assertEqual([(row['id'], row['bounds']) for row in quote.values() if row['role'] in ('option', 'button')],
                         [('ok', [271, 342, 751, 362])])
        self.assertEqual(offer['input'], {'control': 'ok', 'click_viewport_point': [511, 351]})
        for point in (offer, after):
            hud = elements(point)
            self.assertEqual([hud[key]['label'] for key in ('unit-name', 'unit-moves', 'unit-orders', 'tile-elevation', 'tile-improvement')],
                             ['SUPER FORMERS', 'MOVES: 1', 'NO ORDERS', 'ELEV: 244M', 'FARM'])

    def test_original_quote_and_ok_preserve_all_factions_actor_and_terrain(self):
        before, offer, after = (self.phases[name] for name in PHASES)
        world = before['world']
        self.assertEqual(offer['world'], world)
        self.assertEqual(after['world'], {**world, 'diplomacy': {**world['diplomacy'], 'modal': 0}})
        self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
        self.assertEqual(world['selection'], {'mode': 1, 'selected_native_slot': 395})
        for point in (before, offer, after):
            self.assertEqual(point['worker'], self.output['outcome']['retained_worker'])
            self.assertEqual((point['worker']['home_base_id'], point['worker']['order_code'],
                              point['worker']['movement_spent'], point['worker']['work']), (39, 0, 0, 0))
            self.assertEqual(point['all_faction_energy'], before['all_faction_energy'])
            self.assertEqual(point['all_faction_energy']['player:1'], 0)
            self.assertEqual((point['oak'], point['oak_native_minerals']), (before['oak'], before['oak_native_minerals']))
            self.assertEqual(point['terrain_area'], before['terrain_area'])
            self.assertEqual(len(point['terrain_area']), 9)
            self.assertEqual((point['terrain_area'][0]['tile_xy'], point['terrain_area'][0]['native_row'][4]), (SITE, 64))

    def test_viewport_and_native_site_bindings(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'returned-without-raise' and space == MAP_TILE and value == SITE
                            for kind, _, _, phase, space, value in geometry))
        self.assertEqual(self.phases['returned-without-raise']['work_site_viewport_point'], [576, 288])
        for point in self.phases.values():
            click = point.get('input')
            if click:
                x, y = click['click_viewport_point']
                left, top, right, bottom = elements(point)[click['control']]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom, point['id'])


if __name__ == '__main__':
    unittest.main()
