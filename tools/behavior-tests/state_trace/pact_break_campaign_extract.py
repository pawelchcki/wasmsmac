"""Project the original Hive Pact termination and following Cyberethics award."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured


ARCHIVE_SHA = '625667dc1c98ae8e8bf345137fafa08dfdb6ba8ba48e062e20f869947a1faf54'
SESSION_SHA = '9640403d1475ff82f1a76a35454953b23857ed83894a7e723ea33addc8c48090'
STAGES = (
    ('my2737-map-return', 'campaign-my2737-resettlement-map-return', None,
     'edb1b2273f18649d3f9beb362d240df75deb06d6ed6647e236335627befb3a00',
     '58e0a5efddda175674e2235f6d6181a87327f0e3450664265faaf7a037f39789'),
    ('hive-pact-break', 'campaign-my2738-yang-pact-termination', 1873,
     'd50a2734060850757cbbf5bddc42e4980ac691bc7007eddc417b7747ceeeb6d1',
     '41a0b3d563e959d117aece9539395ac1be92f1f7fea696c53093f04f297f590d'),
    ('territory-removal-notice', 'campaign-my2738-yang-pact-termination-acknowledged', 1874,
     '84ce6fdf4547bdb35f78a8ffb68f5c3e2f8e071983fdec906668f3bfd64cf67f',
     'ba50ed16ce540f2c313296ed118b6b00a1604707d9fb5736a53dd56a00320593'),
    ('cyberethics-award', 'campaign-my2738-yang-pact-termination-return', 1876,
     '16218adfed7c1a92ca36da6f9bd0bbb0b859176016c0c18cfe6943483643f551',
     'fe1f31fdb60343076d34f3983badd29924501d805b6368465be208ef67864243'),
    ('post-cyberethics-chooser', 'campaign-my2738-cyberethics-next-research', 1877,
     '16218adfed7c1a92ca36da6f9bd0bbb0b859176016c0c18cfe6943483643f551',
     'cc6e806728fa44068f07867332819fd081d982e1e89924b75f753c5697d8782f'),
    ('superstring-theory-selected', 'campaign-my2738-superstring-theory-selected', None,
     '0143cb8a1216a0486f4ba0126ed4430d27f555a2c5760aab2a266afbb26dba77',
     '3e4561181d29b904367b657e600f9679f6653f7aff2bd6cf234066a06c3c1ea9'),
    ('MY2738', 'my2738', None,
     '409e329b131d3c893450dc545dc14776d2717a6b291a9368e09ff0725f163034',
     '32a8850f2a5aa2ad4394ca5eff9d62beec234280fe43daf697a057f876f26789'),
)
PAINT = {
    'hive-pact-break': ('hive-elements', '1e93868e4372a10fda76a7c9d2b73d814ed53b1d1cb4d837a56d15177abcb61f'),
    'territory-removal-notice': ('hive-full-elements', '7c1a6b3d11b99ce64ca89295d5e7fa93012571a7cc633debae6409e4b7930e8e'),
    'cyberethics-award': ('elements', 'd861df39e24386e3b95e0791f4acabf6eed142d2720a33462498cc9b37309531'),
    'post-cyberethics-chooser': ('elements', 'f8dca630f45bc352aee00b617da9ce47e02684e930fba81f067d3891a8dd2120'),
}
PACT_TILES = ([6, 28], [12, 32], [14, 24])


def project(root):
    campaign = root / 'campaign'
    for directory in (root, campaign):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    session = read(campaign / 'session.private.json', SESSION_SHA)
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    journal = [json.loads(line) for line in read(campaign / 'actions.private.jsonl', binary=True).splitlines()]
    actions = {entry['index']: entry for entry in journal}
    require(len(actions) == len(journal), 'Duplicate original journal entry')
    worlds, route = {}, []
    for identity, stem, action_index, checkpoint_sha, frame_sha in STAGES:
        frame = stem + ('-map.png' if stem == 'my2738' else '.png')
        document = read(campaign / (stem + '.private.json'), checkpoint_sha)
        read(campaign / frame, frame_sha, binary=True)
        state = document['state'] if stem == 'my2738' else document
        ui = state['all_faction_diplomacy']
        source = {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha}
        paint, action = [], None
        if identity in PAINT:
            suffix, paint_sha = PAINT[identity]
            receipt = read(campaign / f'{stem}.{suffix}.private.json', paint_sha)
            require(receipt['frame_sha256'] == frame_sha
                    and receipt.get('checkpoint_sha256', checkpoint_sha) == checkpoint_sha, 'Original measured source differs')
            source['paint_source_sha256'] = paint_sha
            if 'elements' in receipt:
                paint = receipt['elements']
            elif identity == 'cyberethics-award':
                paint = [measured('headline', receipt['headline']['painted_label'], receipt['headline']['bounds']),
                         measured('technology', receipt['title']['painted_label'], receipt['title']['bounds']),
                         measured('ok', receipt['ok']['painted_label'], receipt['ok']['control_bounds']),
                         measured('ok-glyph', receipt['ok']['painted_label'], receipt['ok']['bounds'])]
            else:
                paint = [measured('caption', receipt['caption']['painted_label'], receipt['caption']['bounds'])]
                for card in receipt['cards']:
                    label = card['title']['painted_label']
                    name = f"card-{card['column']}"
                    paint += [measured(name, label, card['card_bounds']),
                              measured(name + '-title', label, card['title']['bounds'])]
        if stem == 'my2738':
            paint = document['hud']['elements']
        if action_index is not None:
            action = {key: actions[action_index][key] for key in ('index', 'action', 'native_year', 'point')}
        tiles = [next(row for row in state['world_tiles']['tiles'] if row[1:3] == xy) for xy in PACT_TILES]
        stage = {
            'id': identity, 'year': 2737 if identity == STAGES[0][0] else 2738,
            'source': source, 'paint': paint, 'original_input': action,
            'original_ui': {key: ui[key] for key in ('modal', 'session', 'peer_slot')},
            'bilateral_status': [ui['relationships']['player:1']['status'][2],
                                 ui['relationships']['player:2']['status'][1]],
            'scoped_tiles': tiles, **state_reference(state, worlds),
        }
        route.append(stage)
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'original_session_sha256': SESSION_SHA},
        'tile_columns': state['world_tiles']['tile_columns'], 'route': route, 'worlds': worlds,
    }
    validate(doc)
    return doc


ACTIONS = {
    'hive-pact-break': (2737, [511, 469], 'ok', [182, 459, 840, 479]),
    'territory-removal-notice': (2738, [511, 332], 'ok', [161, 322, 861, 342]),
    'cyberethics-award': (2738, [512, 658], 'ok', [252, 649, 772, 669]),
    'post-cyberethics-chooser': (2738, [879, 268], 'card-4', [791, 206, 970, 587]),
}
UI_STATES = ((0, 0, 7), (1, 1, 2), (1, 1, 1), (1, 0, 7), (1, 0, 7), (0, 0, 7), (0, 0, 7))


def validate(doc):
    """Check normalized Pact and Cyberethics evidence without private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'original_session_sha256': SESSION_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
            and doc['tile_columns'] == TILE_COLUMNS, 'Pact provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(len(route) == 7 and len(worlds) == 5 and {stage['world'] for stage in route} == worlds.keys()
            and route[3]['world'] == route[4]['world'] and route[5]['world'] == route[6]['world'],
            'Unexpected Pact stage or world inventory')
    for i, (stage, spec, ui) in enumerate(zip(route, STAGES, UI_STATES, strict=True)):
        identity, _, action_index, checkpoint_sha, frame_sha = spec
        source = {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha}
        if identity in PAINT:
            source['paint_source_sha256'] = PAINT[identity][1]
        world = worlds[stage['world']]
        native = world['native']
        modal, session, peer = ui
        turn = 637 if i < 3 else 638
        require(stage['id'] == identity and stage['year'] == (2737 if i == 0 else 2738)
                and stage['source'] == source and native['turn'] == turn
                and stage['original_ui'] == {'modal': modal, 'session': session, 'peer_slot': peer}
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': len(native['bases']),
                                        'unit_count': len(native['units'])}, 'Original Pact stage or UI differs')
        relationship = world['relationships']
        require(stage['bilateral_status'] == [relationship['player:1']['status'][2],
                                              relationship['player:2']['status'][1]],
                'Bilateral state differs from native readback')
        paint = stage['paint']
        require(len(paint) == (0, 4, 3, 4, 11, 0, 1)[i]
                and len({item['id'] for item in paint}) == len(paint), 'Measured paint inventory differs')
        for element in paint:
            row(element['id'], element['label'], element['bounds'])
        if action_index is None:
            require(stage['original_input'] is None, 'Unrecorded Pact input')
        else:
            native_year, point, element_id, bounds = ACTIONS[identity]
            require(stage['original_input'] == {
                'index': action_index, 'action': 'click', 'native_year': native_year, 'point': point}
                and [item['bounds'] for item in paint if item['id'] == element_id] == [bounds],
                'Measured Pact or research control differs')
        tiles = stage['scoped_tiles']
        require(tuple(tile[1:3] for tile in tiles) == PACT_TILES
                and all(len(tile) == len(TILE_COLUMNS) for tile in tiles)
                and [tile[7] for tile in tiles] == [1, 1, 2], 'Scoped Pact terrain differs')
    require([status & ~1 for status in route[1]['bilateral_status']] == route[2]['bilateral_status']
            and all(status & 1 for status in route[1]['bilateral_status']), 'Pact flag transition differs')
    before, after = [worlds[stage['world']]['native']['units'] for stage in route[1:3]]
    require(len(before) == len(after) == 145, 'Pact modal roster length differs')
    changed = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
    expected = [(20, 'Tachyon Artillery', 6, 28, 3), (109, 'Tachyon Squad Mk2', 12, 32, 0)]
    require(len(changed) == len(expected), 'Unexpected changed actors in Pact modal')
    for (a, b), identity in zip(changed, expected, strict=True):
        require((a['runtime_id'], a['prototype_name'], a['x'], a['y'], a['movement_spent']) == identity
                and (a['owner'], a['order_code']) == (2, 24)
                and b == a | {'x': 14, 'y': 24, 'order_code': 0}, 'Pact actor transition differs')
    players = [worlds[stage['world']]['native']['players'][0] for stage in route]
    require([(p['research_target'], p['research_accumulated'], 53 in p['owned_tech_ids']) for p in players]
            == [(53, 87, False)] * 3 + [(-1, 89, True)] * 2 + [(16, 0, True)] * 2,
            'Cyberethics or Superstring Theory native readback differs')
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
    require(digest == ARCHIVE_SHA, 'Projected Pact break normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
