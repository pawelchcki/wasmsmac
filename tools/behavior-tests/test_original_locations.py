from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import CAMERA_PIXEL, HUD_LOCAL, LOCAL, MAP_TILE, NATIVE, ROOT, UNSPECIFIED, VIEWPORT_SPACE
from original_locations import actor_details, element_metadata, json_pointer, locations, main, walk_geometry, walk_rectangles


class OriginalLocationsTests(unittest.TestCase):
    def test_original_workshop_clicks_resolve_to_their_recorded_source_stage(self):
        expected = {}
        for name, count, fingerprint in (
            ('workshop-cityless', 9, 'b4d2df046ea210397a115f1a50c9a0fd60784bb58e5245e710d955d496b85fb9'),
            ('workshop-plasma-probe', 13, 'dab2442c5a07e1411593285d90dd59bbbf2d18b14f3e548208b935c671086053'),
            ('workshop-t850-silksteel-armor', 12, '60e1342ab6f805a895b464c11b9a268046f2fa95b8cced058350cd87e0543804'),
            ('workshop-t850-silksteel-production', 4, '2b3ba86a3d519869ea81bfb8b69cb187217bc5369061558c431f35ec81d24c25'),
            ('workshop-t880-photon-wall', 12, '25d2539d9548f80b95861fa758a37c7ac4558b72908b269e8ba92bcc4f7fd471'),
            ('workshop-t880-photon-funded-production', 7, '9772db38dc095d2ed577827ec7094307dab1e267b176aafc89f34e120e3ebde5'),
            ('workshop-t910-algorithmic-probe', 14, '8dc6ea0ae71344ee5e18aead8199de01ddce3ef171015d1b9b5599ab923aa221'),
            ('workshop-t910-algorithmic-funded-production', 7, 'a112f2c01e4653c7188379b0ab1bf4e91cd696ad5a1fbfb0f7f5f36749fe3e68'),
            ('workshop-t920-photon-hovertank', 12, '0b9d30831032374243ee444f46d5c27c8dd69cf5ba1bd083b29740e2b6c12884'),
        ):
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual(archive['reference']['adapter_sha256'], fingerprint)
            self.assertEqual(archive['repeat'], 2)
            self.assertEqual(archive['reference']['kind'], 'original-executable')
            self.assertEqual(sum('click_viewport_point' in stage.get('input', {}) for stage in output['trace']), count)
            for index, stage in enumerate(output['trace']):
                if 'click_viewport_point' in stage.get('input', {}):
                    expected[(source, f'/observations/0/output/trace/{index}/input/click_viewport_point')] = (
                        stage['id'], stage['input']['control'], stage['input']['click_viewport_point'],
                        archive['observations'][0]['id'],
                    )

        sources = {source for source, _ in expected}
        rows = [row for row in locations(ROOT, ('point',))
                if row['source'] in sources and '/input/' in row['pointer']]
        self.assertEqual(len(rows), 90)
        self.assertEqual({(row['source'], row['pointer']): (
            row['checkpoint'], row['label'], row['point'], row['case'],
        ) for row in rows}, expected)
        for row in rows:
            self.assertEqual(row['space'], VIEWPORT_SPACE)
            self.assertEqual(row['viewport_size'], [1024, 768])
            self.assertEqual(row['repeat'], 2)
            self.assertNotIn('actor', row)
        self.assertIn(('armor-picker', 'cell-0-2', [511, 216], 'workshop-cityless-gaian-stack'), expected.values())
        self.assertIn(('production-focused', 'ok', [561, 515], 'workshop-plasma-probe-production'),
                      expected.values())

    def test_t700_workshop_indexes_only_measured_input_points(self):
        expected = {}
        for suffix, input_indices, digest in (
            ('free-upgrade', (3, 4, 5, 6, 7),
             '89e325ab0d5797b135a5e473f9a48b945ee78d9fc6504bded1263f30a0789fba'),
            ('paid-upgrade', (0, 1, 2, 3),
             'ccb879cf2ea79d3eb2d90f3bd59d2bed5c07ee8061a087f2cf00a5b4e8636538'),
            ('needlejet-production', (0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12),
             '55c696755bdea5eb84e5f688769d9c15ee18019601090233e66ed9d16de33aa5'),
        ):
            name = f'workshop-t700-{suffix}'
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual(archive['reference']['adapter_sha256'], digest)
            self.assertEqual(archive['reference']['kind'], 'original-executable')
            self.assertEqual(archive['repeat'], 2)
            trace = output['trace']
            self.assertEqual(tuple(index for index, stage in enumerate(trace)
                                   if 'click_viewport_point' in stage.get('input', {})), input_indices)
            expected[source] = {
                f'/observations/0/output/trace/{index}/input/click_viewport_point': (
                    trace[index]['id'], trace[index]['input']['control'], trace[index]['input']['click_viewport_point'],
                ) for index in input_indices
            }
            if suffix == 'needlejet-production':
                self.assertEqual(trace[3]['input'], {'control': 'base-locator', 'key': 'ctrl+b'})

        rows = [row for row in locations(ROOT, ('point',)) if row['source'] in expected]
        self.assertEqual(len(rows), len({(row['source'], row['pointer']) for row in rows}))
        clicks = [row for row in rows if '/input/' in row['pointer']]
        self.assertEqual(len(clicks), 21)
        for source, pointers in expected.items():
            found = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                     for row in clicks if row['source'] == source}
            self.assertEqual(found, pointers)
        for row in clicks:
            self.assertEqual((row['space'], row['viewport_size'], row['repeat']), (VIEWPORT_SPACE, [1024, 768], 2))
            self.assertNotIn('actor', row)
        measured = [(row['source'].rsplit('/', 1)[1], row['checkpoint'], row['label'], row['point']) for row in clicks]
        self.assertIn(('smacx-gog-2.0-workshop-t700-free-upgrade.json', 'first-offer', 'no', [224, 372]), measured)
        self.assertIn(('smacx-gog-2.0-workshop-t700-paid-upgrade.json', 'paid-offer', 'field-yes', [405, 451]), measured)
        self.assertIn(('smacx-gog-2.0-workshop-t700-needlejet-production.json', 'catalogue-open',
                       'option-1', [377, 119]), measured)
        primary = next(row for row in rows if row['pointer'].endswith('/yes_to_all_viewport_point'))
        self.assertEqual((primary['space'], primary['point']), (VIEWPORT_SPACE, [224, 394]))
        self.assertTrue(any(row['space'] == MAP_TILE and row.get('actor') for row in rows))
        self.assertTrue(any(row['space'] == CAMERA_PIXEL for row in rows))

    def test_late_campaign_clicks_keep_stage_and_original_viewport(self):
        expected = {}
        for suffix, indices, digest in (
            ('recycling-tanks', (1, 2, 3, 4, 5, 6, 7, 8, 11),
             '1ba5ea98d0c59361844500350f4a36602621c44712c8dd1853c1f353722a3deb'),
            ('hab-complex', (1, 2, 3, 4, 5, 6, 7, 8, 11, 14),
             '5ca968be310f2634f66cbd142628605d3df2eef4b923c8b438fbdb3c67848c39'),
            ('rover-formers', (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 17, 18, 20, 21, 22),
             '7ec5083b49d00a9d755f89f35adf2b34e214df0ebe8ac50c44103dfb391afcd1'),
            ('rover-solar', (0, 2, 3, 4),
             '9c76c05c8fad412b3528bbf13b65da441e2ae65d2985d1b3bcbc13df70f155eb'),
        ):
            name = f'ai-late-{suffix}'
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual(archive['reference']['adapter_sha256'], digest)
            self.assertEqual(archive['reference']['kind'], 'original-executable')
            self.assertEqual(archive['repeat'], 2)
            trace = output['trace']
            self.assertEqual(tuple(index for index, stage in enumerate(trace)
                                   if 'click_viewport_point' in stage.get('input', {})), indices)
            if suffix == 'rover-solar':
                self.assertEqual(trace[0]['input'], {'click_viewport_point': [528, 311]})
                self.assertEqual(trace[1]['key'], 'KP_Right')
            expected[source] = {
                f'/observations/0/output/trace/{index}/input/click_viewport_point': (
                    trace[index]['id'], trace[index]['input'].get('control', 'Select Rover Formers'),
                    trace[index]['input']['click_viewport_point'],
                ) for index in indices
            }

        rows = [row for row in locations(ROOT, ('point',)) if row['source'] in expected]
        self.assertEqual(len(rows), len({(row['source'], row['pointer']) for row in rows}))
        clicks = [row for row in rows if '/input/' in row['pointer']]
        self.assertEqual(len(clicks), 40)
        for source, pointers in expected.items():
            found = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                     for row in clicks if row['source'] == source}
            self.assertEqual(found, pointers)
        for row in clicks:
            self.assertEqual((row['space'], row['viewport_size'], row['repeat']), (VIEWPORT_SPACE, [1024, 768], 2))
            self.assertNotIn('actor', row)
        self.assertEqual(
            [(row['pointer'], row['point'], row['checkpoint'], row['space']) for row in rows
             if row['source'].endswith('ai-late-rover-formers.json') and '/inputs/' in row['pointer']],
            [('/observations/0/output/trace/8/inputs/0/click_viewport_point', [206, 301], 'locator', VIEWPORT_SPACE),
             ('/observations/0/output/trace/8/inputs/1/click_viewport_point', [567, 354], 'locator', VIEWPORT_SPACE)],
        )

    def test_frontier_and_climate_clicks_resolve_without_duplicate_points(self):
        expected = {}
        for name, slots, digest in (
            ('children-of-earth-perimeter-defense', (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 18),
             '95a7330449a2c86aba433134459e84416e2a210b221e5dbf4c5f38f4a42bcbde'),
            ('children-of-earth-second-city', (0, 4, 5, 6, 12, 13),
             'a235faceb23e6c0d75a7f3ea9ae0db416c6d039013d6d01c1330e13f505a53bb'),
            ('thorny-vineyard-production', (1, 2, 3, 4, 5, 6, 9, 11, 12),
             '44abbd5e8565fc2c7b251e090baf92f2fe8af8d66e02f810f5a8e7ae26d2691e'),
            ('thorny-vineyard-funded-production', (0, 1, 3, 4),
             '08ce8a4ee94e9a48942e187b893fbf4469f72736b5ed8b1c1773818d546c6032'),
            ('ai-late-asteroid', (1,), '2207ee6ac981277b015c1011054a26bf03ab32b5907ad18d9f8912416e40fcd5'),
            ('ai-late-dust-expiry', (1,), '7aef49f4296fb224368a0a8e411349ea2f70814c32c5a78345b49636f3097ffb'),
            ('ai-late-solar-flares', (5,), 'fe006c13c7556f7d13da1ca467ab00363539804e7f576bd5a4ad906ee581c861'),
            ('ai-late-nexus-race', (1, 4, 9), '0abbbf071832744c1f55a6a8c7d2c2116f361032d06be43dd65b4db6e9376060'),
        ):
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual((archive['reference']['kind'], archive['reference']['adapter_sha256'], archive['repeat']),
                             ('original-executable', digest, 2))
            trace = output['trace']
            self.assertEqual(tuple(i for i, stage in enumerate(trace)
                                   if 'click_viewport_point' in stage.get('input', {})), slots)
            expected[source] = {
                f'/observations/0/output/trace/{i}/input/click_viewport_point': (
                    trace[i]['id'], trace[i]['input'].get('control', 'Select stack on map'),
                    trace[i]['input']['click_viewport_point'],
                ) for i in slots
            }

        rows = [row for row in locations(ROOT, ('point',)) if row['source'] in expected]
        self.assertEqual(len(rows), len({(row['source'], row['pointer']) for row in rows}))
        clicks = [row for row in rows if '/input/' in row['pointer']]
        self.assertEqual(len(clicks), 40)
        for source, pointers in expected.items():
            found = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                     for row in clicks if row['source'] == source}
            self.assertEqual(found, pointers)
        for row in clicks:
            self.assertEqual((row['space'], row['viewport_size'], row['repeat']), (VIEWPORT_SPACE, [1024, 768], 2))
            self.assertNotIn('actor', row)
        self.assertIn(('activate', 'Select stack on map', [240, 456]),
                      [(row['checkpoint'], row['label'], row['point']) for row in clicks])
        self.assertEqual(
            {row['pointer']: (row['checkpoint'], row['point'], row['space']) for row in rows
             if row['source'].endswith('children-of-earth-second-city.json') and row['space'] == VIEWPORT_SPACE
             and ('/map_input/' in row['pointer'] or '/turn_input/' in row['pointer'])},
            {'/observations/0/output/trace/1/map_input/click_viewport_point': ('located', [384, 288], VIEWPORT_SPACE),
             '/observations/0/output/trace/3/map_input/right_click_viewport_point': (
                 'recentered', [528, 312], VIEWPORT_SPACE),
             '/observations/0/output/trace/8/turn_input/click_viewport_point': ('first-east', [890, 584], VIEWPORT_SPACE),
             '/observations/0/output/trace/10/turn_input/click_viewport_point': ('second-east', [890, 584], VIEWPORT_SPACE)},
        )

    def test_labor_and_terrain_index_only_original_mouse_receipts(self):
        receipts = (
            ('ai-late-riot-remedy', '26d232b08b3b17c56bd4f68a7b9e8d4f987df4ae149bb7fef53e295675113ae0', (
                (0, 'before-worker', 'Open worker jobs', [289, 652]),
                (1, 'jobs', 'doctor', [260, 392]), (2, 'doctor-selected', 'ok', [360, 449]),
            )),
            ('chiron-preserve-founding', 'b7cabeb8583555c17a135521e217f840c16397394a76f25bdced701b8487f48b', (
                (1, 'naming', 'ok', [390, 344]), (2, 'founded-notice', 'ok', [511, 432]),
            )),
            ('chiron-preserve-turn-replay', '8aa8e5731e7ccd098a7ce7e5cc5214cc2e440d4360cb3e1ff7c24508a5c8207b', (
                (0, 'loaded', 'turn-complete-label', [890, 584]),
            )),
            ('thorny-vineyard-sensor', '6b617bb2d488fd5134eca1da0105584455d52e6baed6147acbf48d2d54d85850', (
                (1, 'moved-west', 'menu', [60, 539]), (2, 'game-menu', 'terraform', [27, 445]),
                (3, 'terraform-menu', 'terrain-8', [315, 171]),
                (4, 'sensor-issued', 'turn-complete', [890, 584]),
            )),
            ('recon-speeder-deployment', '15c08a18b52d13b298dde8c83fa86d57a08bcb0e4b08275d01b8e2c98bbe22a2', (
                (1, 'context', 'activate-unit-here', [620, 343]),
            )),
        )
        expected = {}
        for name, digest, entries in receipts:
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual((archive['reference']['kind'], archive['reference']['adapter_sha256'], archive['repeat']),
                             ('original-executable', digest, 2))
            trace = output['trace']
            self.assertEqual(tuple(i for i, stage in enumerate(trace)
                                   if 'click_viewport_point' in stage.get('input', {})),
                             tuple(i for i, _, _, _ in entries))
            expected[source] = {}
            for i, stage, label, point in entries:
                receipt = {'click_viewport_point': point}
                if label != 'Open worker jobs':
                    receipt['control'] = label
                self.assertEqual((trace[i]['id'], trace[i]['input']), (stage, receipt))
                expected[source][f'/observations/0/output/trace/{i}/input/click_viewport_point'] = (stage, label, point)

        rows = [row for row in locations(ROOT, ('point',)) if row['source'] in expected]
        self.assertEqual(len(rows), len({(row['source'], row['pointer']) for row in rows}))
        clicks = [row for row in rows if '/input/' in row['pointer']]
        self.assertEqual(len(clicks), 11)
        for source, pointers in expected.items():
            found = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                     for row in clicks if row['source'] == source}
            self.assertEqual(found, pointers)
        for row in clicks:
            self.assertEqual((row['space'], row['viewport_size'], row['repeat']), (VIEWPORT_SPACE, [1024, 768], 2))
            self.assertNotIn('actor', row)
        right_click, = [row for row in rows if row['source'].endswith('recon-speeder-deployment.json')
                        and row['pointer'].endswith('/right_click_viewport_point')]
        self.assertEqual((right_click['pointer'], right_click['checkpoint'], right_click['space'],
                          right_click['point'], right_click['viewport_size']), (
            '/observations/0/output/trace/0/map_input/right_click_viewport_point',
            'loaded', VIEWPORT_SPACE, [528, 312], [1024, 768],
        ))

    def test_milestone_clicks_resolve_original_receipts_and_stage(self):
        receipts = (
            ('ai-hive-tachyon-switch', 'df2c2fb80fd000b1b893d10b35d002b8d3bd6ded82d79864a132589c4c1fd831',
             ('capital_prefix',), 'input', (
                 (1, 'locator', 'gaia', [206, 301]), (2, 'locator-selected', 'zoom', [567, 354]),
                 (3, 'city-initial', 'change', [187, 724]), (4, 'picker', 'recycling-tanks', [242, 336]),
                 (5, 'tanks-highlighted', 'ok', [561, 515]), (6, 'tanks-queued', 'hurry', [187, 743]),
                 (7, 'hurry-quote', 'spend', [510, 408]), (8, 'hurry-selected', 'ok', [510, 460]),
                 (11, 'build-notice', 'ok', [676, 482]),
             )),
            ('ai-retirement-continuation-replay', 'd683f46472952e848f53d48db55a881f4d61b63a90b7a16d3129791d3e9193df',
             (), 'action', (
                 (0, 'replay-final', 'replay-close', [512, 671]), (1, 'game-over', 'wait', [350, 452]),
                 (2, 'wait-selected', 'ok', [511, 482]),
             )),
            ('hive-datalinks-morgan-replay', '70c8cfbe84c4245f688e61154e3830a55b0fff1551c0cfa70b5ac9216aa730cc',
             (), 'input', (
                 (0, 'MY2741', 'turn-complete-label', [890, 584]),
                 (1, 'MY2742', 'turn-complete-label', [890, 584]),
                 (2, 'MY2743', 'turn-complete-label', [890, 584]),
                 (4, 'MY2744', 'turn-complete-label', [890, 584]),
                 (5, 'MY2745', 'turn-complete-label', [890, 584]),
             )),
        )
        expected = {}
        for name, digest, prefix, key, entries in receipts:
            source = f'state_trace/observations/smacx-gog-2.0-{name}.json'
            archive = read_json(ROOT / source)
            case = read_json(ROOT / f'state_trace/cases/{name}.json')
            output, = validate_observations(archive, case).values()
            self.assertEqual((archive['reference']['kind'], archive['reference']['adapter_sha256'], archive['repeat']),
                             ('original-executable', digest, 2))
            container = output[prefix[0]] if prefix else output
            self.assertEqual((container['space'], container['size']), (VIEWPORT_SPACE, [1024, 768]))
            trace = container['trace']
            self.assertEqual(tuple(i for i, stage in enumerate(trace)
                                   if 'click_viewport_point' in stage.get(key, {})),
                             tuple(i for i, _, _, _ in entries))
            expected[source] = {}
            for i, stage, control, point in entries:
                self.assertEqual((trace[i]['id'], trace[i][key]),
                                 (stage, {'control': control, 'click_viewport_point': point}))
                path = ('observations', 0, 'output', *prefix, 'trace', i, key, 'click_viewport_point')
                expected[source][json_pointer(path)] = (stage, control, point)

        rows = [row for row in locations(ROOT, ('point',)) if row['source'] in expected]
        self.assertEqual(len(rows), len({(row['source'], row['pointer']) for row in rows}))
        clicks = [row for row in rows if row['pointer'].endswith(('/input/click_viewport_point',
                                                                 '/action/click_viewport_point'))]
        self.assertEqual(len(clicks), 17)
        for source, pointers in expected.items():
            found = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                     for row in clicks if row['source'] == source}
            self.assertEqual(found, pointers)
        for row in clicks:
            self.assertEqual((row['space'], row['viewport_size'], row['repeat']), (VIEWPORT_SPACE, [1024, 768], 2))
            self.assertNotIn('actor', row)

    def test_single_campaign_mouse_points_keep_original_journal_provenance(self):
        from state_trace.original_route_locations import AIR_SOURCE, SUNSPOT_SOURCE
        from original_locations import campaign_locations

        expected = {}
        for source, indices in (
            (AIR_SOURCE, (1197, 1198, 1199, 1200, 1201, 1202, 1204, 1205, 1206, 1207, 1208,
                          1209, 1210, 1211, 1215, 1216)),
            (SUNSPOT_SOURCE, (1072, 1079, 1080, 1081, 1082, 1117, 1133, 1134, 1135, 1136, 1137, 1138, 1139)),
        ):
            original = read_json(ROOT / source)
            self.assertEqual(original['mode'], 'one consecutive original campaign')
            self.assertEqual(original['coordinates']['viewport_size'], [1024, 768])
            self.assertEqual(tuple(row['index'] for row in original['original_inputs']
                                   if row['action'] == 'click'), indices)
            for i, row in enumerate(original['original_inputs']):
                if row['action'] == 'click':
                    expected[(source.as_posix(), f'/original_inputs/{i}/point')] = (
                        f"input-{row['index']}", f'/original_inputs/{i}', row['point'],
                        row['frame_sha256'], row['native_year'], original['provenance']['executable_sha256'],
                    )

        names = {source for source, _ in expected}
        rows = [row for row in campaign_locations(ROOT, ('point',))
                if row['source'] in names and row['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(rows), 29)
        self.assertEqual({(row['source'], row['pointer']): (
            row['checkpoint'], row['checkpoint_pointer'], row['point'], row['viewport_sha256'],
            row['native_year'], row['executable_sha256'],
        ) for row in rows}, expected)
        for row in rows:
            self.assertEqual((row['space'], row['viewport_size']), (VIEWPORT_SPACE, [1024, 768]))
            self.assertNotIn('actor', row)

    def test_native_local_tiles_worked_tiles_and_painted_readouts_are_locatable(self):
        case = 'workshop-armored-sea-former-height-refusal-and-lower'
        entries = [row for row in locations(ROOT, ('point',))
                   if row['case'] == case or row['source'].endswith(('ai-recreation-commons.json', 'copter-recovery.json'))]
        local = next(row for row in entries if row['case'] == case and row['pointer'].endswith('/local_tiles/0'))
        self.assertEqual((local['space'], local['point'], local['fields']), (MAP_TILE, [21, 65], ['x', 'y']))
        worker = next(row for row in entries if row['pointer'].endswith('/worked_tiles/0'))
        self.assertEqual((worker['space'], worker['point'], worker['fields']), (MAP_TILE, [12, 8], ['x', 'y']))
        visible = next(row for row in entries if row['pointer'].endswith('/readouts/painted_tile'))
        self.assertEqual((visible['space'], visible['point']), (MAP_TILE, [21, 67]))
        self.assertNotIn('viewport_size', visible)

    def test_named_geometry_keeps_local_and_native_spaces_and_excludes_world_arrays(self):
        data = {'space': VIEWPORT_SPACE, 'action': {'id': 'open'}, 'locations': {
            'panel/part~ink': {'label': 'OK', 'bounds': [1, 2, 4, 6], 'glyph_bounds': [2, 3, 4, 5],
                               'local_bounds': [0, 0, 3, 4], 'native_bounds': [1, 0, 4, 4]},
            'battle_rectangles': {'attacker-panel': [0, 0, 100, 100]},
            'panes': {'year': [5, 6, 37, 36]},
            'detail_bounds': [[7, 8, 10, 12], [7, 20, 10, 24]],
            'world': {'owned_tech_ids': [1, 2, 4, 5], 'camera': [2, 3, 4, 5]},
            'context': {'coordinate_space': 'context-menu-origin-top-left',
                        'rows': [{'viewport_bounds': [7, 8, 9, 10], 'bounds': [1, 1, 3, 3]}]},
        }}
        found = {json_pointer(path): (label, point, space, bounds)
                 for path, label, point, space, bounds in walk_rectangles(data)}
        start = '/locations/panel~1part~0ink/'
        self.assertEqual(found[start + 'bounds'], ('OK', 'open', VIEWPORT_SPACE, [1, 2, 4, 6]))
        self.assertEqual(found[start + 'local_bounds'][2], LOCAL)
        self.assertEqual(found[start + 'native_bounds'][2], NATIVE)
        self.assertEqual(found['/locations/battle_rectangles/attacker-panel'][2], HUD_LOCAL)
        self.assertEqual(found['/locations/context/rows/0/bounds'][2], 'context-menu-origin-top-left')
        self.assertEqual(found['/locations/context/rows/0/viewport_bounds'][2], VIEWPORT_SPACE)
        self.assertEqual(found['/locations/panes/year'][2], VIEWPORT_SPACE)
        self.assertEqual(found['/locations/detail_bounds/1'][3], [7, 20, 10, 24])
        self.assertEqual(len(found), 10)
        self.assertEqual(list(walk_rectangles({'bounds': [0, 0, 10, 10]}))[0][3], UNSPECIFIED)
        self.assertEqual(list(walk_rectangles({'bounds': [0, 0, True, 10]})), [])

    def test_original_case_includes_source_pointer_back_to_measured_rectangle(self):
        entry = next(row for row in locations(ROOT) if row['edition'] == 'classic'
                     and row['checkpoint'] == 'enable' and row['label'] == 'SCENARIO EDITOR ACTIVATED.')
        self.assertEqual(entry['case'], 'classic-scenario-editor-brush-and-map-topology')
        self.assertEqual(entry['space'], VIEWPORT_SPACE)
        self.assertEqual(entry['repeat'], 2)
        with (ROOT / Path(entry['source'])).open() as source:
            data = json.load(source)
        for part in entry['pointer'].split('/')[1:]:
            data = data[int(part)] if isinstance(data, list) else data[part.replace('~1', '/').replace('~0', '~')]
        self.assertEqual(data, entry['bounds'])

    def test_cli_filters_case_space_and_original_edition(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(['--edition', 'classic', '--space', 'context-menu-origin-top-left',
                                   '--match', 'Zoom to Base', '--summary']), 0)
        result = json.loads(output.getvalue())
        self.assertGreater(result['rectangles'], 0)
        self.assertEqual(result['spaces'], {'context-menu-origin-top-left': result['rectangles']})

    def test_viewport_size_uses_explicit_ancestor_frame_dimensions(self):
        output = {
            'space': VIEWPORT_SPACE, 'size': [1024, 768],
            'trace': [{'locations': {
                'viewport_size': [800, 600],
                'controls': [{'size': [20, 15], 'selected': True,
                              'bounds': [1, 2, 21, 17], 'local_bounds': [0, 0, 20, 15]}],
            }}],
        }
        path = ('trace', 0, 'locations', 'controls', 0)
        state = {'element_state': {'selected': True}}
        self.assertEqual(element_metadata(output, (*path, 'bounds'), VIEWPORT_SPACE),
                         dict(state, viewport_size=[800, 600]))
        self.assertEqual(element_metadata(output, (*path, 'local_bounds'), LOCAL), state)
        self.assertEqual(element_metadata({'size': [20, 15], 'bounds': [1, 2, 21, 17]},
                                          ('bounds',), VIEWPORT_SPACE), {})

    def test_original_corpus_has_coordinate_spaces_and_physical_viewport_sizes(self):
        unspecified = []
        missing_size = []
        for row in locations(ROOT, ('rectangle', 'point')):
            location = (row['source'], row['pointer'])
            if row['space'] == UNSPECIFIED:
                unspecified.append(location)
            elif row['space'] == VIEWPORT_SPACE and 'viewport_size' not in row:
                missing_size.append(location)
        self.assertFalse(unspecified, unspecified[:10])
        self.assertFalse(missing_size, missing_size[:10])

    def test_hunter_seeker_editor_picklist_uses_captured_viewport_size(self):
        case = 'original-hunter-seeker-capital-rival-probe-route'
        rows = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == case]
        picker = next(row for row in rows if row['pointer'].endswith('/6/state/presentation/rows/0/bounds'))
        self.assertEqual(picker['bounds'], [201, 270, 801, 286])
        self.assertEqual(picker['space'], VIEWPORT_SPACE)
        self.assertEqual(picker['viewport_size'], [1024, 768])
        self.assertFalse(any(row['space'] == UNSPECIFIED for row in rows if row['kind'] == 'rectangle'))
        native_tile = next(row for row in rows if row['space'] == MAP_TILE)
        self.assertNotIn('viewport_size', native_tile)

    def test_existing_editor_controls_and_original_exchange_tiles_are_searchable(self):
        targets = {
            'original-hunter-seeker-capital-rival-probe-route',
            'gaian-original-hive-gift-pact-and-map-share',
            'gaian-original-hive-battle-plans-map-exchange-and-round',
        }
        rows = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] in targets]
        controls = [row for row in rows if row['pointer'].endswith(('/presentation/ok', '/presentation/edit_base'))]
        self.assertEqual({(row['checkpoint'], tuple(row['bounds'])) for row in controls}, {
            ('editor-warning', (212, 392, 809, 412)), ('editor-consent', (212, 392, 809, 412)),
            ('editor-city', (718, 296, 842, 316)), ('project-installed', (718, 296, 842, 316)),
        })
        self.assertTrue(all((row['space'], row['viewport_size']) == (VIEWPORT_SPACE, [1024, 768])
                            for row in controls))
        for path in ('shared_tiles', 'maps_shared'):
            for faction, first in (('gaia', [0, 0]), ('hive', [18, 64])):
                points = [row for row in rows if f'/{path}/{faction}/' in row['pointer']]
                self.assertEqual(len(points), 21)
                self.assertEqual((points[0]['point'], points[0]['space']), (first, MAP_TILE))
                self.assertTrue(all('viewport_size' not in row for row in points))

    def test_original_fixed_display_menu_and_projection_retain_viewport_dimensions(self):
        expected = {
            ('smacx-gog-2.0-design-workshop-fungicide-tanks.json', '/trace/4/menu/headers/0/bounds'),
            ('smacx-gog-2.0-design-workshop-super-former.json', '/trace/4/menu/headers/0/bounds'),
            ('smacx-gog-2.0-design-workshop-deep-radar.json', '/newly_visible/0/projected_center'),
            ('smac-gog-classic-dogpile-home-slots.json', '/painted_home_match/painted_home/bounds'),
            ('smac-gog-classic-hq-reports.json', '/map_reserves_before/bounds'),
            ('smac-gog-classic-workshop-laser-obsolete.json', '/obsolete_banner/visible_bounds'),
            ('smac-gog-classic-workshop-laser-production.json', '/initial_mineral_income/bounds'),
        }
        found = set()
        for row in locations(ROOT, ('rectangle', 'point')):
            _, _, pointer = row['pointer'].partition('/output')
            key = Path(row['source']).name, pointer
            if key in expected:
                self.assertEqual((row['space'], row['viewport_size']), (VIEWPORT_SPACE, [1024, 768]))
                found.add(key)
        self.assertEqual(found, expected)

    def test_lookup_preserves_original_lock_availability_and_clipping(self):
        output = {
            'space': VIEWPORT_SPACE, 'size': [800, 600],
            'control': {'bounds': [4, 5, 10, 20], 'locked': True, 'enabled': False, 'clipped': True,
                        'opacity': 0, 'disabled': 'automatic'},
        }
        state = element_metadata(output, ('control', 'bounds'), VIEWPORT_SPACE)
        self.assertEqual(state['element_state'], {'locked': True, 'enabled': False, 'clipped': True})
        self.assertEqual(state['viewport_size'], [800, 600])

    def test_paint_and_state_checkpoints_keep_their_own_coordinate_spaces(self):
        data = {'trace': [{'id': 'original-frame', 'paint': {
            'pixel_space': VIEWPORT_SPACE,
            'panel': [12, 24, 48, 52],
            'resource_panel': [10, 20, 50, 55],
            'garrison_sprite': [23, 30, 43, 50],
            'checkbox': [15, 28, 25, 38],
            'painted_button_bounds': {'confirm': [15, 40, 45, 50]},
            'button_local_bounds': {'confirm': [3, 16, 33, 26]},
            'asset_origin': [12, 24],
            'samples': [{'xy': [35, 42], 'gray': 128}],
            'camera': {'target_tile_xy': [19, 67], 'pixel_origin_xy': [-48, 0]},
            'input': {'tile_xy': [20, 68]},
            'native_encounter_xy': [-1, -1],
            'pairs': [19, 67],
        }}]}
        found = {path[-2:]: (kind, phase, space, value)
                 for kind, path, _, phase, space, value in walk_geometry(data, ('rectangle', 'point'))}
        self.assertEqual(found[('paint', 'checkbox')], ('rectangle', 'original-frame', VIEWPORT_SPACE, [15, 28, 25, 38]))
        self.assertEqual(found[('paint', 'resource_panel')][2], VIEWPORT_SPACE)
        self.assertEqual(found[('paint', 'garrison_sprite')][2], VIEWPORT_SPACE)
        self.assertEqual(found[('painted_button_bounds', 'confirm')][2], VIEWPORT_SPACE)
        self.assertEqual(found[('button_local_bounds', 'confirm')][2], LOCAL)
        self.assertEqual(found[('paint', 'asset_origin')][2], VIEWPORT_SPACE)
        self.assertEqual(found[(0, 'xy')][2], VIEWPORT_SPACE)
        self.assertEqual(found[('camera', 'target_tile_xy')][2], MAP_TILE)
        self.assertEqual(found[('camera', 'pixel_origin_xy')][2], CAMERA_PIXEL)
        self.assertEqual(len(found), 10)

    def test_cli_points_report_original_coordinates_and_source_pointer(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(['--kind', 'point', '--space', MAP_TILE, '--match', 'bloom_tile']), 0)
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([row['point'] for row in rows], [[20, 62]])
        self.assertEqual(rows[0]['kind'], 'point')
        self.assertTrue(rows[0]['pointer'].endswith('/ecology_trace/bloom_tile'))

    def test_index_includes_measured_groups_and_direct_native_tile_pairs(self):
        expected = {
            ('smac-gog-classic-social-locations.json', '/trace/1/locations/lower_panel/effect_lines/0'):
                ('rectangle', VIEWPORT_SPACE, [795, 605, 915, 615]),
            ('smac-gog-classic-home-transfer.json', '/trace/27/paint/stock_grid/cells/0'):
                ('rectangle', VIEWPORT_SPACE, [18, 659, 27, 689]),
            ('smac-gog-classic-coastal-elevation.json', '/trace/1/locations/tile/coordinates'):
                ('point', MAP_TILE, [24, 14]),
            ('smacx-gog-2.0-cargo-post-sea-fall.json', '/checkpoints/0/state/cargo_sea_fall_trace/events/0/tiles/0'):
                ('point', MAP_TILE, [72, 50]),
            ('smacx-gog-2.0-first-contact.json', '/checkpoints/5/state/contact_ui/council'):
                ('rectangle', VIEWPORT_SPACE, [896, 474, 1017, 492]),
            ('smacx-gog-2.0-planetary-incoming-governor.json', '/trace/3/paint/vote'):
                ('rectangle', VIEWPORT_SPACE, [269, 656, 756, 676]),
            ('smacx-gog-2.0-planetary-council-elapsed.json', '/calendar/16/prompts/1/paint/second_row'):
                ('rectangle', VIEWPORT_SPACE, [182, 362, 839, 382]),
            ('smacx-gog-2.0-ai-city-growth.json', '/checkpoints/0/state/initial_tile_census/mineral_sites_xy/0'):
                ('point', MAP_TILE, [1, 3]),
            ('smacx-gog-2.0-cargo-post-sea-fall.json', '/checkpoints/1/state/cargo_post_sea_fall_trace/scout_start'):
                ('point', MAP_TILE, [21, 67]),
            ('smac-gog-classic-dogpile-home-slots.json', '/painted_home_match/painted_home/bounds'):
                ('rectangle', VIEWPORT_SPACE, [14, 698, 125, 707]),
            ('smac-gog-classic-dogpile-home-slots.json', '/painted_home_match/world_tile'):
                ('point', MAP_TILE, [8, 48]),
        }
        for entry in locations(ROOT, ('rectangle', 'point')):
            _, _, suffix = entry['pointer'].partition('/output')
            key = (Path(entry['source']).name, suffix)
            if key in expected:
                kind, space, coordinates = expected.pop(key)
                self.assertEqual((entry['kind'], entry['space']), (kind, space))
                self.assertEqual(entry['bounds' if kind == 'rectangle' else 'point'], coordinates)
        self.assertEqual(expected, {})

    def test_original_palette_and_native_window_use_verified_older_spaces(self):
        sources = {
            'map_reserves_before': ('smac-gog-classic-hq-reports', 'bounds', VIEWPORT_SPACE),
            'initial_mineral_income': ('smac-gog-classic-workshop-laser-production', 'bounds', VIEWPORT_SPACE),
            'obsolete_banner': ('smac-gog-classic-workshop-laser-obsolete', 'visible_bounds', VIEWPORT_SPACE),
            'commlink_window': ('smacx-gog-2.0-first-contact', 'bounds', NATIVE),
        }
        rows = [row for row in locations(ROOT)
                if any(Path(row['source']).name.startswith(source) and row['pointer'].endswith(f'/{key}/{field}')
                       for key, (source, field, _) in sources.items())]
        self.assertEqual({row['pointer'].split('/')[-2] for row in rows}, set(sources))
        for row in rows:
            self.assertEqual(row['space'], sources[row['pointer'].split('/')[-2]][2])

    def test_recovered_sunspot_dialog_keeps_viewport_and_local_bounds(self):
        source = 'smacx-gog-2.0-original-sunspot-reload-t400.json'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            observations = root / 'state_trace' / 'observations'
            observations.mkdir(parents=True)
            (observations / source).symlink_to(ROOT / 'state_trace' / 'observations' / source)
            indexed = {row['pointer']: row for row in locations(root, ('rectangle', 'point'))}
        prefix = '/observations/0/output'
        local = indexed[f'{prefix}/after/0/portrait_widgets/2/local_bounds']
        viewport = indexed[f'{prefix}/after/0/portrait_widgets/2/viewport_bounds']
        painted = indexed[f'{prefix}/first_dialog_paint/controls/0/bounds']
        self.assertEqual((local['space'], local['bounds']), (LOCAL, [33, 400, 633, 420]))
        self.assertNotIn('viewport_size', local)
        for row in (viewport, painted):
            self.assertEqual((row['space'], row['bounds'], row['checkpoint'], row['viewport_size']),
                             (VIEWPORT_SPACE, [211, 505, 811, 525], 'after-lal-0', [1024, 768]))
        opened = indexed[f'{prefix}/open_input/point']
        selected = indexed[f'{prefix}/click/point']
        self.assertEqual((opened['space'], opened['point'], opened['checkpoint']),
                         (VIEWPORT_SPACE, [961, 540], 'open-commlink'))
        self.assertEqual((selected['space'], selected['point'], selected['checkpoint']),
                         (VIEWPORT_SPACE, [909, 444], 'select-lal'))

    def test_painted_label_applies_to_control_plate_and_checkpoint_filter(self):
        observed = {'controls': {'turn': {'bounds': [1, 3, 20, 30],
                                            'label': {'label': 'TURN COMPLETE', 'bounds': [3, 5, 15, 22]}}}}
        self.assertEqual([label for _, label, _, _, _ in walk_rectangles(observed)],
                         ['TURN COMPLETE', 'TURN COMPLETE'])
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(['--case', 'classic-hotseat-dogpile-scenario-hive-start',
                                   '--checkpoint', 'custom-name-draft', '--match', 'name insertion caret']), 0)
        entry, = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(entry['bounds'], [481, 552, 482, 570])
        self.assertEqual(entry['space'], VIEWPORT_SPACE)

    def test_original_tile_table_point_has_the_recorded_column_indices(self):
        entry = next(row for row in locations(ROOT, ('point',))
                     if row['label'] == 'Tile (1,3)' and row['source'].endswith('world-locations.json'))
        self.assertEqual(entry['space'], MAP_TILE)
        self.assertEqual(entry['point'], [1, 3])
        self.assertEqual(entry['fields'], [1, 2])
        table_row = json.loads((ROOT / entry['source']).read_text())
        for part in entry['pointer'].split('/')[1:]:
            table_row = table_row[int(part)] if isinstance(table_row, list) else table_row[part]
        self.assertEqual([table_row[index] for index in entry['fields']], [1, 3])

    def test_packed_native_tile_points_reference_original_archive_rows(self):
        cases = {
            'ai-crawler-energy.json': ('held', '/terrain/route_tiles/2', [5, 3]),
            'ai-university-research-variant.json': ('held', '/university_locations/city_tile', [12, 8]),
            'ai-peacekeeper-sensor.json': ('year-2118', '/sensor_native/target_tile_record', [14, 56]),
        }
        entries = list(locations(ROOT, ('point',)))
        for suffix, (checkpoint, tail, point) in cases.items():
            with self.subTest(source=suffix):
                entry = next(row for row in entries if row['source'].endswith(suffix)
                             and row['checkpoint'] == checkpoint and row['pointer'].endswith(tail))
                self.assertEqual((entry['space'], entry['point'], entry['fields']), (MAP_TILE, point, [1, 2]))
                source_row = json.loads((ROOT / entry['source']).read_text())
                for part in entry['pointer'].split('/')[1:]:
                    source_row = source_row[int(part)] if isinstance(source_row, list) else source_row[part]
                self.assertEqual([source_row[index] for index in entry['fields']], point)
        self.assertFalse(any(row['source'].endswith('ai-pirate-delivery-return.json')
                             and '/route_tiles/' in row['pointer'] for row in entries))

    def test_packed_convoy_rows_require_known_profile_and_consistent_native_layout(self):
        row = [2640, 1, 3, 96, 64, 1, 4, 2, 2, 1217537, 4194304]
        terrain = {'route_tiles': [row, [0, *row[1:]], row[:3], [2640, True, *row[2:]]]}
        output = {'checkpoints': [{'state': {'terrain': terrain}}]}
        self.assertEqual(list(walk_geometry(output, ('point',))), [])
        options = {'packed_profile': 'ai-crawler-energy-v1'}
        entry, = walk_geometry(output, ('point',), **options)
        self.assertEqual(entry[1], ('checkpoints', 0, 'state', 'terrain', 'route_tiles', 0))
        terrain['tile_columns'] = ['x', 'y']
        self.assertEqual(list(walk_geometry(output, ('point',), **options)), [])

    def test_original_actor_points_follow_slotted_coordinates_for_every_owner(self):
        rows = [row for row in locations(ROOT, ('point',))
                if row['case'] == 'gaian-citizen-two-opponent-rounds' and row['checkpoint'] == 'first-city'
                and row['source'].endswith('ai-opening-turns.json') and row.get('fields') == ['x', 'y']]
        self.assertEqual(len(rows), 14)
        self.assertEqual(len({row['pointer'] for row in rows}), 14)
        self.assertTrue(all(row['space'] == MAP_TILE for row in rows))
        self.assertEqual({row['label'].split(':')[2] for row in rows if '/bases/' in row['pointer']},
                         {str(player) for player in range(1, 8)})
        self.assertEqual({(row['actor']['kind'], row['actor']['owner_slot']) for row in rows},
                         {(kind, owner) for kind in ('base', 'unit') for owner in range(1, 8)})
        self.assertTrue(all(row['actor']['id'] == row['label'] for row in rows if '/units/' in row['pointer']))

    def test_index_contains_native_withdrawal_slots_and_viewport_projection(self):
        rows = list(locations(ROOT, ('point',)))
        scout = next(row for row in rows if row['source'].endswith('ai-hive-pact-withdrawal.json')
                     and row['checkpoint'] == 'operations-notice' and row['pointer'].endswith('/units/1/position'))
        self.assertEqual((scout['point'], scout['space']), ([1, 3], MAP_TILE))
        self.assertEqual(scout['actor']['kind'], 'unit')
        self.assertEqual(scout['actor']['native_slot'], 1)
        exposed = next(row for row in rows if row['source'] == scout['source']
                       and row['checkpoint'] == 'operations-notice' and row['pointer'].endswith('/tiles/exposed'))
        self.assertEqual((exposed['point'], exposed['space'], exposed['fields']), ([18, 66], MAP_TILE, ['x', 'y']))
        radar = [row for row in rows if row['source'].endswith('design-workshop-deep-radar.json')
                 and row['pointer'].endswith('/projected_center')]
        self.assertEqual([row['space'] for row in radar], [VIEWPORT_SPACE] * 7)

    def test_original_named_paint_and_grouped_borders_are_indexed(self):
        observed = {'space': VIEWPORT_SPACE, 'trace': [{'id': 'notice', 'paint': {
            'ok': [120, 54, 155, 63],
            'frames': {'caption': [112, 17, 191, 42], 'top-frame-stroke': [112, 17, 191, 18]},
            'rows': [{'separator': [116, 44, 164, 45]}],
            'world': {'costs': [112, 17, 191, 18]},
        }}]}
        found = {path[-1]: bounds for path, _, _, _, bounds in walk_rectangles(observed)}
        self.assertEqual(found, {'ok': [120, 54, 155, 63], 'caption': [112, 17, 191, 42],
                                 'top-frame-stroke': [112, 17, 191, 18], 'separator': [116, 44, 164, 45]})

    def test_original_terraform_menu_subtree_uses_the_observed_viewport(self):
        entries = [row for row in locations(ROOT) if row['source'].endswith('design-workshop-fungicide-tanks.json')]
        rows = [row for row in entries if '/menu/child/rows/' in row['pointer']]
        target = [row for row in entries if '/remove_fungus/' in row['pointer']]
        self.assertEqual((len(rows), len(target)), (108, 6))
        self.assertTrue(all(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == 'terraform-menu'
                            for row in rows + target))
        self.assertTrue(all(row['label'].startswith('REMOVE FUNGUS') for row in target))

    def test_location_cli_filters_original_actor_kind_and_owner(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(['--case', 'original-energy-market-approve', '--checkpoint', 'opening',
                                   '--actor-kind', 'unit', '--owner-slot', '1']), 0)
        entry, = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(entry['actor'], {'kind': 'unit', 'native_slot': 0, 'owner_slot': 1,
                                          'prototype_name': 'Scout Patrol'})
        self.assertEqual((entry['point'], entry['fields']), ([19, 67], ['x', 'y']))
        self.assertTrue(entry['pointer'].endswith('/units/0'))

    def test_original_actor_details_follow_native_xy_arrays(self):
        observed = {'bases': [{'owner': 5, 'slot': 2, 'xy': [28, 12]}]}
        (kind, path, _, _, space, point), = walk_geometry(observed, ('point',))
        self.assertEqual((kind, space, point), ('point', MAP_TILE, [28, 12]))
        self.assertEqual(path, ('bases', 0, 'xy'))
        self.assertEqual(actor_details(observed, path), {'kind': 'base', 'native_slot': 2, 'owner_slot': 5})

    def test_original_location_includes_visibility_and_selection_of_its_widget(self):
        source = 'original-datalinks-content-and-hud-registry'
        rows = [row for row in locations(ROOT) if row['case'] == source
                and '/lower_hud_widgets/' in row['pointer'] and row['pointer'].endswith('/viewport_bounds')]
        hidden = next(row for row in rows if row['checkpoint'] == 'first-city-map' and row['label'] == 'category-0-2')
        selected = next(row for row in rows if row['checkpoint'] == 'datalinks-open' and row['label'] == 'ALL CATEGORIES')
        self.assertFalse(hidden['element_state']['subtree_visible'])
        self.assertEqual(selected['element_state'], {'local_visible': True, 'subtree_visible': True, 'selected': True})
        self.assertEqual(hidden['bounds'], selected['bounds'])


    def test_locations_have_council_boundary_and_calendar_checkpoints(self):
        case = 'original-council-trade-retry-nineteen-versus-twenty-years'
        checks = (
            ('2121-ballot', '/boundary/8/council_window/viewport_bounds'),
            ('MY2120', '/calendar/17/turn_button'),
        )
        for checkpoint, suffix in checks:
            with self.subTest(checkpoint=checkpoint):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(['--case', case, '--checkpoint', checkpoint]), 0)
                entries = [json.loads(row) for row in output.getvalue().splitlines()]
                self.assertTrue(all(row['checkpoint'] == checkpoint for row in entries))
                self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['pointer'].endswith(suffix)
                                    for row in entries))


if __name__ == '__main__':
    unittest.main()
