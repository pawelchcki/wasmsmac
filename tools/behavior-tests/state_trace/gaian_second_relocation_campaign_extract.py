"""Project the original MY2742 Gaian relocation and measured founding route."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, row


from state_trace.gaian_relocation_campaign_extract import TILE_COLUMNS, project_relocation

ARCHIVE_SHA = 'a656c9c1ad98def0e8ff1c36e221c18f7471756026b9f33a70ca6d6e92ad8c5b'
SEALS = {
    'gaian-relocation-641-pre-input-seal': '2c1b1835da8f456186680e631de5eba4cac050f4b8f96e1192bb83648762dce8',
    'gaian-relocation-641-save-seal': '842c5635eecd68fcaf5ef135eacabdef08af98651441d79728968d1384febc6d',
}
NAME = 'campaign-my2742-second-resettlement-base-name'
FOUNDED = 'campaign-my2742-thorny-vineyard-founded'
LOCAL = {
    NAME: ('8eb051ecd9914c174ae132e65d0c9564d506a66ae0b05699d0d65f75eefa4362',
           '33e4eb359ea14804c9a20ec068cee6db1199a0aa426de52a4016ae92dc247598'),
    FOUNDED: ('1499f040698714f18a177390359613a6f63d87ea5ecc14c11683b909154df6ff',
              '0e5d6f5afc3fc64961203734f10d8e8636c7bb880ecc8b52a8ea21adbd202037'),
    'campaign-my2742-thorny-vineyard-base-control': (
        '76517e7a0827ee89c8c2617170992eed64876a24879c4b25d6642e2f7e3f4a44',
        '10b334d66911f3a35cb9d2b4b6cd57682b39af8ade8c3523a17c730bbda66695'),
    'campaign-my2742-thorny-vineyard-map-return': (
        '66bbd851ac6982e3fd591a92a11f9422cb9d996ed164ecbdff26e0468b9bfa04',
        '9e0fae908422c3d1716cdaa0322c72ee6f977d81f59dfa179eb6605751911fa3'),
}
NAME_PAINT_SHA = 'b8cd97a9ce4dbbc107a120c9679779c3a2eae956cec4f707d24d2027eab5ddd5'
FOUNDING_PAINT_SHA = '015a43cec1546fb465201694f96c3c9db3a549099541b0bcb7327115166085d0'
FOUNDING_WITNESS_SHA = '26733a9200fec626c44d2e958dfd5177b4e940fe675cfa55643570521d76b966'
POSITIONS = ([5, 29], [39, 37])



def project(root):
    doc = project_relocation(
        root, seals=SEALS, local=LOCAL, paint_hashes=(NAME_PAINT_SHA, FOUNDING_PAINT_SHA, FOUNDING_WITNESS_SHA),
        positions=POSITIONS, year=2742, previous_stage='last-chiron-preserve-map',
        ready_stem='campaign-my2742-second-relocation-boundary', wanted={entry['index'] for entry in INPUTS},
    )
    validate(doc)
    return doc


ORDER = ('last-chiron-preserve-map', 'first-new-stack', 'new-stack-ready', 'recovery-save-confirmed',
         'original-name-dialog', 'original-founding-notice', 'original-base-control', 'original-map-return')
INPUTS = [
    {'index': 1888, 'action': 'turn-complete', 'year': 2741, 'point': [890, 584]},
    {'index': 1890, 'action': 'key', 'native_year': 2742, 'key': 'ctrl+s'},
    {'index': 1891, 'action': 'click', 'native_year': 2742, 'point': [437, 512]},
    {'index': 1892, 'action': 'key', 'native_year': 2742, 'key': 'b'},
    {'index': 1893, 'action': 'click', 'native_year': 2742, 'point': [390, 344]},
    {'index': 1894, 'action': 'click', 'native_year': 2742, 'point': [511, 432]},
    {'index': 1895, 'action': 'key', 'native_year': 2742, 'key': 'Escape'},
]


def validate(doc):
    """Check normalized relocation evidence without opening any private receipts."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seals': SEALS, 'founding_native_witness_sha256': FOUNDING_WITNESS_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
            and doc['tile_columns'] == TILE_COLUMNS, 'Relocation provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and len(route) == 8
            and len(worlds) == 4 and {s['world'] for s in route} == worlds.keys()
            and len({s['source']['checkpoint_sha256'] for s in route}) == 7
            and len({s['source']['frame_sha256'] for s in route}) == 8
            and route[2]['source']['checkpoint_sha256'] == route[3]['source']['checkpoint_sha256'],
            'Unexpected relocation stage or source inventory')
    require(route[2]['world'] == route[3]['world'] == route[4]['world']
            and route[5]['world'] == route[6]['world'] == route[7]['world']
            and route[2]['scoped_tiles'] == route[3]['scoped_tiles'] == route[4]['scoped_tiles']
            and route[5]['scoped_tiles'] == route[6]['scoped_tiles'] == route[7]['scoped_tiles'],
            'Recovery save or dialog boundaries differ from their shared world')
    require(doc['original_inputs'] == INPUTS, 'Original relocation journal inputs differ')
    local_sources = dict(zip(ORDER[4:], LOCAL.values(), strict=True))
    for index, stage in enumerate(route):
        identity, source = stage['id'], stage['source']
        native = worlds[stage['world']]['native']
        year = 2741 if index == 0 else 2742
        paint_sha = {4: NAME_PAINT_SHA, 5: FOUNDING_PAINT_SHA}.get(index)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if paint_sha is not None:
            keys.add('paint_source_sha256')
        slots = (-1, 136, 144, 144, 144, -1, -1, -1)
        require(stage['year'] == year == native['turn'] + 2100
                and stage['native'] == {'turn': native['turn'], 'modal': int(index in (4, 5)),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and stage['active_selection'] == {'mode': int(index not in (0, 7)),
                                                   'selected_native_slot': slots[index]}
                and source.keys() == keys and all(SHA256.fullmatch(digest) for digest in source.values())
                and source.get('paint_source_sha256') == paint_sha
                and (identity not in local_sources
                     or (source['checkpoint_sha256'], source['frame_sha256']) == local_sources[identity]),
                'Original relocation stage, selection or source differs')
        paint = stage['paint']
        require(len(paint) == (1, 1, 0, 0, 3, 1, 0, 0)[index]
                and len({element['id'] for element in paint}) == len(paint), 'Paint inventory differs')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        tiles = stage['scoped_tiles']
        owners = (1, 1) if index == 0 or index >= 5 else (-1, -1)
        require(tuple(tile[1:3] for tile in tiles) == POSITIONS
                and all(len(tile) == len(TILE_COLUMNS) for tile in tiles)
                and tuple(tile[7] for tile in tiles) == owners, 'Scoped map tile or territory differs')
    before = worlds[route[0]['world']]['native']
    require({(city['x'], city['y']) for city in before['bases'] if city['owner'] == 1}
            == {(5, 29)}, 'Old Gaian city sites differ')
    for stage in route[1:5]:
        native = worlds[stage['world']]['native']
        require(not any(city['owner'] == 1 or [city['x'], city['y']] in POSITIONS for city in native['bases']),
                'Unexpected city at a pre-founding boundary')
        stack = [actor for actor in native['units'] if actor['owner'] == 1]
        require([actor['runtime_id'] for actor in stack] == list(range(136, 145))
                and all([actor['x'], actor['y']] == [39, 37] for actor in stack)
                and stack[-1]['prototype_id'] == 0, 'Pre-founding Gaian stack differs')
    founded = worlds[route[5]['world']]['native']
    witness = doc['original_founding_witness']
    city = witness['city']
    require((city['runtime_id'], city['owner'], city['x'], city['y'], city['population'], city['workers'],
             city['specialists'], city['doctor_codes'], city['project_id'])
            == (45, 1, 39, 37, 5, 3, 2, [1, 1], 65), 'Thorny Vineyard native city differs')
    actors = witness['same_owner_locations_and_homes']
    require(witness['native_turn'] == 642 and witness['original_city_name'] == 'Thorny Vineyard'
            and witness['original_rules_word'] == 6158 and witness['city'] in founded['bases']
            and [a['runtime_id'] for a in actors] == list(range(136, 144))
            and all(a['home_base_id'] == -1 for a in actors)
            and [{k: v for k, v in actor.items() if k != 'home_base_id'} for actor in actors]
            == [a for a in founded['units'] if a['owner'] == 1], 'Original founding witness differs')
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
    save = doc['recovery_save']
    require((save['completed_turns'], save['native_turn'], save['year']) == (641, 642, 2742)
            and save['byte_count'] > 0 and SHA256.fullmatch(save['sha256']), 'Invalid BR641 save receipt')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only campaign root with both relocation seals')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected second Gaian relocation normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
