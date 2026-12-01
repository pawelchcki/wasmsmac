"""Project the original T650 stack activation, founding and Perimeter Defense."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from original_locations import LOCAL, VIEWPORT_SPACE
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured


ARCHIVE_SHA = '0c88dff6e576a9b5e873068b720d5b77d9ee642080e2622e11f7bc7e3b2736c4'
SESSION_SHA = '9640403d1475ff82f1a76a35454953b23857ed83894a7e723ea33addc8c48090'
SOURCE_SAVE_SHA = '3633b7c17377b185496065d40092fc04666f1632b6933d35333c87133044746d'
MANIFEST_SHA = '39e297209e4b230160864104762422e318c682bb13746989a4f612118e698f31'
STAGES = (('campaign-my2751-t650-verified-map',
  '153ff6d5509ddcda99e5ad9e477ce5d503d326a5279728bbd0d48244df48e4ba',
  'e3b4010e1b71d8fd7eab4cea7e67848a9a72508f432b1bc29d72973e789e9e4d'),
 ('campaign-my2751-relocated-stack-activation',
  '153ff6d5509ddcda99e5ad9e477ce5d503d326a5279728bbd0d48244df48e4ba',
  '4b47903661b416b439ae25682ddcdcfc23b8636014153848de97aa7dcb22072d'),
 ('campaign-my2751-relocated-stack-click',
  'b3ebcb8f961a9b490907f60b14346ed9d1f9608d1e6eaf684def1129a04f12a3',
  'cef0dfac1333f3c0dff67f60d99650741d300cd16484198a884ddb7822b054d0'),
 ('campaign-my2751-relocated-pod-highlighted',
  'b3ebcb8f961a9b490907f60b14346ed9d1f9608d1e6eaf684def1129a04f12a3',
  '5807957b5b9e805a84821d647b0085ef6f5909c72659ba21c4f04a577cd099a2'),
 ('campaign-my2751-relocated-pod-activated',
  '0bb71174ed70f707433ceb1f121d79888191a5aff3a2206a3d6e6474f3a6a150',
  '072a40fcbae2b6558cbca4d41c06a183f39eb4d50662fbe76af612631e632ae9'),
 ('campaign-my2751-defensive-resettlement-base-name',
  '8a96b993b182e6a7427cf2ce796c734849421bc5c68556da011927a888f00b3c',
  'a7ccab3ef45429b979d6e90a017b807775021331859986ddfb4ad2ef24610fd4'),
 ('campaign-my2751-children-of-earth-founded',
  '898a1209c547c510f9fa986ca1ca463b2b4372df3bcc3e33ee0d415d972909ae',
  '36f9c691ee5632416bc7d3e58e88c62230bed6af7aa0c9832b95780f07596e54'),
 ('campaign-my2751-frontier-defense-picker',
  '898a1209c547c510f9fa986ca1ca463b2b4372df3bcc3e33ee0d415d972909ae',
  '2d1fd4bb769dc78434fdc77aa355bb33e052da7adc75a5594aef9d1f15a805c2'),
 ('campaign-my2751-frontier-defense-highlighted',
  '898a1209c547c510f9fa986ca1ca463b2b4372df3bcc3e33ee0d415d972909ae',
  '4d5bfdd09727b589d1b7cd0ff55668da896aec08751d66a89dfd3c2c8d7f5f48'),
 ('campaign-my2751-frontier-defense-project',
  'e33934b7fbf85679d6337a4b3dcf7fca8b9f95bdd9082ede1bba57ff366c6a92',
  '672927144769a732f483fb962cc079a399d584682acf0289c54163d8ad31f433'),
 ('campaign-my2751-frontier-defense-hurry-quote',
  '1013893582ff0e885957e4473614c9dd48dfe0763c9c9b160ab0ad2e57ffbc3a',
  'c4219fd52980729585ec8d1da205ffd88c94e29166b6d8e1c78c0e9f0159322f'),
 ('campaign-my2751-frontier-defense-spend-highlighted',
  '1013893582ff0e885957e4473614c9dd48dfe0763c9c9b160ab0ad2e57ffbc3a',
  '9a3aa2280d6087b23b0e18dfa4f4f7948d9e6e78d5cb0bff5a4efe1938d48cfc'),
 ('campaign-my2751-frontier-defense-paid',
  '10820a02ca93ed09cd8a69187b77ae98aea63f7419171103a6ea3d1664d0e27c',
  '93f5356a4d0503ce923252dda93942ecc33c76ee3c345bb48acdac0835896afd'),
 ('campaign-my2751-frontier-defense-before-turn',
  '4d19922617a2204c2068aa790e49e333c16dc251e535c662da9222ddbbf4c1ba',
  '6c033ab336349f46367629fa4d5ac2da391373258a00fc94e3ef56fcc41b4283'),
 ('campaign-my2752-frontier-defense-completion',
  '4ac1dd97cfb4686c2bd6357298afa7dcf0926ac6280c29bad107dfe2bf9969b9',
  '5f83a6abab8c10111852f460f9467ab9c89036f1f7e6a87dc838de155a24db2e'),
 ('campaign-my2752-frontier-defense-city-open',
  '52a5ec368e6047fd37de16869829314a0894e159fd28bf99f864287c41487f20',
  'c3ccd540379c76b7321d754544554d514e2f249dff354b5efe30ba8d8339c6f8'))
AUXILIARY = {'campaign-my2751-t650-verified-map': (('widget-tree',
                                        'campaign-my2751-t650-verified-map.elements.private.json',
                                        '703891a1f1e216d45e9335fac4d6bf8369a8f1e9cc3050a744764f2560a4d656'),),
 'campaign-my2751-relocated-stack-click': (('activation',
                                            'campaign-my2751-relocated-stack-click.activation-elements.private.json',
                                            'eaccc1894af4999a14b0889cc0ef7b455577a3d3d26acd157b485ac9bf51c97d'),),
 'campaign-my2751-defensive-resettlement-base-name': (('name',
                                                       'campaign-my2751-defensive-resettlement-base-name.name-elements.private.json',
                                                       '48f8b76eaad7ca73e616483964e3f94a176c89137fa507618d80b6d396873269'),),
 'campaign-my2751-children-of-earth-founded': (('city',
                                                'campaign-my2751-children-of-earth-founded.late-gaian-city.private.json',
                                                'bcc58bb35aa363937ad857e29e9828be013153db2408af132e745fdf4c04c9ff'),
                                               ('confirmation',
                                                'campaign-my2751-children-of-earth-founded.ocr.private.json',
                                                '9d1d25137caa825fc3d07d1eebe0033516e800e1ff442645f506bbfae4a83989')),
 'campaign-my2751-frontier-defense-picker': (('picker',
                                              'campaign-my2751-frontier-defense-picker.defense-picker.private.json',
                                              'c466ae25558ec453cf5c767e2781f9599598c4ca4d2a7449d4062c7a07852d00'),),
 'campaign-my2751-frontier-defense-highlighted': (('picker',
                                                   'campaign-my2751-frontier-defense-highlighted.defense-picker.private.json',
                                                   'a8e7b4884034724df568fa397af362389fa54d4a5fd2694095fd13f2ca51a48f'),),
 'campaign-my2751-frontier-defense-hurry-quote': (('city',
                                                   'campaign-my2751-frontier-defense-hurry-quote.late-gaian-city.private.json',
                                                   'b9885a43e7ac748425e0ea0fd1d45a01825615c1c82840db7efe1bb8ecbca5b5'),
                                                  ('hurry',
                                                   'campaign-my2751-frontier-defense-hurry-quote.hurry-elements.private.json',
                                                   'cc389fa50e24079f12fa7e3df22d36fb3193e9742315134d8caecba1510d7571')),
 'campaign-my2751-frontier-defense-paid': (('city',
                                            'campaign-my2751-frontier-defense-paid.late-gaian-city.private.json',
                                            'f8b55f2e4032de221d86b15288cb4bd45cacd9254ebc56ff08c084ee60ed447d'),),
 'campaign-my2752-frontier-defense-completion': (('city',
                                                  'campaign-my2752-frontier-defense-completion.late-gaian-city.private.json',
                                                  '6634ef82af41bb9a0e8049454ca29f64b6fbd02ed711eb5c2faf1dcba01fd6ee'),
                                                 ('confirmation',
                                                  'my2752-advance.ocr.private.json',
                                                  'c76c4cb97d80c1c9ec5e56fd3e9368d52ae891160fd9a5b586e39c33e471f32e')),
 'campaign-my2752-frontier-defense-city-open': (('installed',
                                                 'campaign-my2752-frontier-defense-city-open.installed-glyph.private.json',
                                                 '07c812d019270c536c12d2081bb84e487c0f61843bc6f4f42c5349aec24f0529'),)}


def project(root):
    campaign = root / 'campaign'
    seal = root / 'retirement-continuation-650-seal'
    for directory in (root, campaign, seal):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    session = read(campaign / 'session.private.json', SESSION_SHA)
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    journal = [json.loads(line) for line in read(campaign / 'actions.private.jsonl', binary=True).splitlines()]
    wanted = set(range(1934, 1949)) | {1950, 1951}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'year', 'point', 'key') if key in entry}
               for entry in journal if entry['index'] in wanted]
    require(len(actions) == len(wanted), 'Original input journal is incomplete')
    manifest = read(seal / 'manifest.private.json', MANIFEST_SHA)['files']
    receipt = read(seal / 'save-650.private.json', manifest['save-650.private.json']['sha256'])
    save_bytes = read(seal / 'TRACE650.SAV', SOURCE_SAVE_SHA, binary=True)
    require(receipt['sha256'] == SOURCE_SAVE_SHA and receipt['byte_count'] == len(save_bytes), 'Original T650 Save differs')
    save = {key: receipt[key] for key in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')}
    worlds, route = {}, []
    for stem, checkpoint_sha, frame_sha in STAGES:
        state = read(campaign / (stem + '.private.json'), checkpoint_sha)
        read(campaign / (stem + '.png'), frame_sha, binary=True)
        paint, widgets, witness, picker, camera = [], [], None, None, None
        evidence = {}
        for kind, file, digest in AUXILIARY.get(stem, ()):
            data = read(campaign / file, digest)
            require(data['frame_sha256'] == frame_sha
                    and data.get('checkpoint_sha256', checkpoint_sha) == checkpoint_sha, 'Original measured source differs')
            evidence[kind] = digest
            if kind == 'widget-tree':
                camera = data['camera']
                for tree in ('map_gui_tree', 'hud_gui_tree'):
                    for widget in data[tree]:
                        for space, key in ((LOCAL, 'local_bounds'), (VIEWPORT_SPACE, 'viewport_bounds')):
                            bounds = widget[key]
                            if bounds[0] < bounds[2] and bounds[1] < bounds[3]:
                                widgets.append({'id': f"{widget['id']}/{key}", 'label': widget['id'],
                                                'bounds': bounds, 'coordinate_space': space,
                                                'local_visible': widget['local_visible'], 'subtree_visible': widget['subtree_visible'],
                                                'source_receipt_sha256': digest})
            elif kind == 'activation':
                for row in data['rows']:
                    paint.append(measured(f"actor-{row['index']}", row['label'], row['glyph_bounds']))
                    if row['painted_icon_focus_bounds']:
                        paint.append(measured(f"actor-{row['index']}-icon-focus", row['label'], row['painted_icon_focus_bounds'])
                                     | {'focused': True})
                for identity, button in data['confirmation'].items():
                    paint.append(measured(identity, button['label'], button['bounds']))
            elif kind == 'name':
                fields = (('edit_selected', data['values']['value']), ('ok', 'OK'), ('cancel', 'CANCEL'))
                paint += [measured(identity, label, data['bounds'][identity]) for identity, label in fields]
            elif kind == 'picker':
                facility = data['perimeter']
                picker = {key: data[key] for key in ('first_item', 'selected_index', 'registered_options', 'native_option_total')}
                paint += [measured('perimeter-card', facility['painted_label'], facility['bounds'])
                          | {'selected': data['selected_index'] == facility['card_index']},
                          measured('perimeter-glyph', facility['painted_label'], facility['label_bounds']),
                          measured('production-ok', 'OK', data['ok'])]
            elif kind == 'confirmation':
                paint += [measured(f"modal-control-{index}", label, bounds)
                          for index, (bounds, label) in enumerate(data['measured_controls'])]
            elif kind == 'hurry':
                paint += data['elements']
            elif kind == 'installed':
                facility = data['installed_facility']
                paint.append(measured('installed-facility', facility['label'], facility['bounds']))
            elif kind == 'city':
                require(data['base'] in state['native']['bases'], 'Original native city witness differs')
                witness = {key: data[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}
        route.append({
            'id': stem, 'year': 2100 + state['native']['turn'],
            'source': {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha, 'auxiliary': evidence},
            'paint': paint, 'native_widget_projections': widgets, 'native_camera': camera, 'chooser': picker,
            'city_witness': witness, 'active_selection': state['active_selection'],
            **state_reference(state, worlds),
        })
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': VIEWPORT_SPACE, 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'original_session_sha256': SESSION_SHA, 't650_seal_sha256': MANIFEST_SHA},
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': [save],
    }
    validate(doc)
    return doc


def validate(doc):
    """Check normalized frontier-defense evidence without private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'original_session_sha256': SESSION_SHA, 't650_seal_sha256': MANIFEST_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': VIEWPORT_SPACE, 'viewport_size': [1024, 768]},
            'Frontier defense provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(len(route) == 16 and len(worlds) == 7 and {s['world'] for s in route} == worlds.keys(),
            'Unexpected frontier defense stage or world inventory')
    require([a['index'] for a in doc['original_inputs']] == [*range(1934, 1949), 1950, 1951],
            'Original journal input sequence differs')
    for i, (stage, (stem, checkpoint_sha, frame_sha)) in enumerate(zip(route, STAGES, strict=True)):
        auxiliary = {kind: digest for kind, _, digest in AUXILIARY.get(stem, ())}
        world = worlds[stage['world']]
        native = world['native']
        modal = int(i in (2, 3, 5, 6, 7, 8, 10, 11, 14))
        turn = 651 if i < 14 else 652
        require(stage['id'] == stem and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['source'] == {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha,
                                        'auxiliary': auxiliary}
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': len(native['bases']),
                                        'unit_count': len(native['units'])}, 'Original frontier stage differs')
        paint = stage['paint']
        require(len(paint) == {2: 12, 5: 3, 6: 1, 7: 3, 8: 3, 10: 3, 14: 3, 15: 1}.get(i, 0)
                and len({item['id'] for item in paint}) == len(paint), 'Measured paint inventory differs')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        witness = stage['city_witness']
        if 'city' in auxiliary:
            require(witness['base'] in native['bases']
                    and witness['faction_energy'] == {key: value['energy'] for key, value in world['relationships'].items()}
                    and witness['installed_facility_ids'] == ([1, 3, 4, 6, 7] if i == 14 else [1, 3, 6, 7]),
                    'Original facility witness differs')
        else:
            require(witness is None, 'Unmeasured frontier city witness')
        require(i == 0 or (stage['native_camera'] is None and not stage['native_widget_projections']),
                'Unmeasured frontier camera or widget projection')
    widgets = route[0]['native_widget_projections']
    require(route[0]['native_camera']['target_tile'] == [0, 38] and len(widgets) == 426
            and len({widget['id'] for widget in widgets}) == 426, 'Native frontier camera or widget inventory differs')
    pairs = {}
    for widget in widgets:
        key, field = widget['id'].rsplit('/', 1)
        spaces = {'local_bounds': LOCAL, 'viewport_bounds': VIEWPORT_SPACE}
        x0, y0, x1, y1 = widget['bounds']
        require(widget['label'] == key and widget['coordinate_space'] == spaces.get(field)
                and widget['source_receipt_sha256'] == route[0]['source']['auxiliary']['widget-tree']
                and all(type(value) is int for value in widget['bounds']) and x0 < x1 and y0 < y1
                and type(widget['local_visible']) is bool and type(widget['subtree_visible']) is bool,
                'Invalid native widget projection')
        pairs.setdefault(key, set()).add(field)
    require(len(pairs) == 213 and all(fields == {'local_bounds', 'viewport_bounds'} for fields in pairs.values()),
            'Missing native local or viewport widget projection')
    require(doc['save_receipts'] == [{'completed_turns': 650, 'native_turn': 651, 'year': 2751,
                                      'byte_count': 237092, 'sha256': SOURCE_SAVE_SHA}],
            'Invalid T650 save receipt')
    for identity, world in worlds.items():
        native = world['native']
        require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and [p['id'] for p in native['players']] == list(range(1, 8))
                and [p['id'] for p in native['players'] if p['is_human']] == [1]
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Invalid native world, grid digest or faction roster')
        registry = {entry['slot'] for entry in world['prototype_registry']}
        require(len(registry) == len(world['prototype_registry'])
                and all(unit['prototype_id'] in registry for unit in native['units']), 'Invalid prototype references')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                    f'Invalid native {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y, owner = actor['x'], actor['y'], actor['owner']
                require(native_tile(x, y) and owner in range(8)
                        and (actor['runtime_id'], owner, [x, y])
                        == (location['native_slot'], location['owner'], location['tile'])
                        and 0 <= location['tile_visibility_mask'] <= 255, 'Native actor location differs')
        require(len(world['queues']) == len(native['bases']), 'Incomplete native city queues')
        for queue, city in zip(world['queues'], native['bases'], strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'],
                        city['raw_minerals']) and isinstance(queue['waiting'], list), 'Native city queue differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign root')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected frontier defense normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
