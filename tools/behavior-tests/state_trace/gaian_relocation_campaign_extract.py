"""Project the original MY2737 Gaian relocation and measured founding route."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured


ARCHIVE_SHA = '2e772912cadbf9dd54047d1f746bfd255a2588ea061178610f4222dc4f501224'
SEALS = {
    'gaian-relocation-636-pre-input-seal': 'de9fc160b35c37e3669cf774863aa3f453a258535e36c1c6a1c3c6b378cedf39',
    'gaian-relocation-636-save-seal': '53d2311cd356e0baa2b9d457ec890a645b7ec751b4ed1b137da421739a7665af',
}
PRE_INPUT, SAVE = SEALS
NAME = 'campaign-my2737-resettlement-base-name'
FOUNDED = 'campaign-my2737-resettlement-chiron-preserve-founded'
LOCAL = {
    NAME: ('f587d1244d67c987b99ab8d7f6cefac5334e2ea0f17b3a8c107a8c8497099f45',
           '24c1c83eeffa7a058f06ba6b2a95d42b59353b010e7a5b9debe4d28ddc665d2b'),
    FOUNDED: ('1703cd22207f09ee35fde93baf7abdeaa9522e91fcef43b9f88dad3e4ffc6400',
              '4d30bb1527ba56a42fd98ff7ebd0f73710d0bb09f6b40ccbe2d548cd9d941c9d'),
    'campaign-my2737-resettlement-map': (
        'e2c02a6d8b531a43ee622030d69fce176fdfe361e61506dad5cfc3f9587aa490',
        '942cd4044b4cf876e24208c933a790d24e12a010873103c46beabdbfc09c373a'),
    'campaign-my2737-resettlement-map-return': (
        'edb1b2273f18649d3f9beb362d240df75deb06d6ed6647e236335627befb3a00',
        '58e0a5efddda175674e2235f6d6181a87327f0e3450664265faaf7a037f39789'),
}
NAME_PAINT_SHA = '8becd6c5afdd2c9decfaf93c2f1fd22f49f74cddd52036751b627994547f890e'
FOUNDING_PAINT_SHA = 'cdf7c643ba117abb4e2c5d05ab4c7525a477a69d0217a18e53af2dc6394d1764'
FOUNDING_WITNESS_SHA = '1cf5dae8111199eea6388971a275d6fa58935113fc3ecf3f0f7eed6da72613ec'
POSITIONS = ([19, 67], [13, 67], [5, 29])


def project(root):
    doc = project_relocation(
        root, seals=SEALS, local=LOCAL, paint_hashes=(NAME_PAINT_SHA, FOUNDING_PAINT_SHA, FOUNDING_WITNESS_SHA),
        positions=POSITIONS, year=2737, previous_stage='last-two-gaian-cities',
        ready_stem='campaign-my2737-pre-next-turn-modal', wanted={entry['index'] for entry in INPUTS},
    )
    validate(doc)
    return doc


def project_relocation(root, *, seals, local, paint_hashes, positions, year, previous_stage, ready_stem, wanted):
    """Project the receipt layout shared by the two original relocations."""
    pre_input, save = seals
    name_stem, founded_stem, *_ = local
    name_sha, founding_sha, witness_sha = paint_hashes
    completed = year - 2101
    campaign = root / 'campaign'
    for directory in (root, campaign, *(root / slug for slug in seals)):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    manifests = {slug: read(root / slug / 'manifest.private.json', digest) for slug, digest in seals.items()}

    def sealed(seal, name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        return read(root / seal / name, manifests[seal][name], binary=binary)

    session = sealed(pre_input, 'session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, route = {}, []

    def stage(identity, state, checkpoint_sha, frame_sha, paint, artifact_sha=None):
        source = {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha}
        if artifact_sha is not None:
            source['paint_source_sha256'] = artifact_sha
        rows = state['world_tiles']['tiles']
        tiles = [next(row for row in rows if row[1:3] == xy) for xy in positions]
        route.append({
            'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
            'active_selection': state['active_selection'], 'scoped_tiles': tiles,
            **state_reference(state, worlds),
        })

    def sealed_stage(seal, identity, stem, settled=False):
        checkpoint = stem + '.private.json'
        frame = stem + ('-map.png' if settled else '.png')
        record = sealed(seal, checkpoint)
        sealed(seal, frame, binary=True)
        state = record['state'] if settled else record
        stage(identity, state, manifests[seal][checkpoint], manifests[seal][frame],
              record['hud']['elements'] if settled else [])
        return state

    sealed_stage(pre_input, previous_stage, f'my{year - 1}', settled=True)
    sealed_stage(pre_input, 'first-new-stack', f'my{year}', settled=True)
    ready = sealed_stage(pre_input, 'new-stack-ready', ready_stem)
    direct = sealed(pre_input, ready_stem + '.terminal.private.json')
    require(direct['native_checkpoint_sha256'] == route[-1]['source']['checkpoint_sha256']
            and direct['frame_sha256'] == route[-1]['source']['frame_sha256'], 'Original ready terminal receipt differs')
    saved = sealed_stage(save, 'recovery-save-confirmed', f'resettlement-{completed}-save-confirmed')
    require(ready == saved, 'Original recovery Save changed its whole native checkpoint')

    name = read(campaign / f'{name_stem}.name-elements.private.json', name_sha)
    require((name['checkpoint_sha256'], name['frame_sha256']) == local[name_stem], 'Original name exact frame differs')
    name_paint = [
        measured('selected-name', name['values']['value'], name['bounds']['edit_selected']),
        measured('name-ok', 'OK', name['bounds']['ok']),
        measured('name-cancel', 'CANCEL', name['bounds']['cancel']),
    ]
    founding = read(campaign / f'{founded_stem}.ocr.private.json', founding_sha)
    require(founding['frame_sha256'] == local[founded_stem][1], 'Original founding exact frame differs')
    founding_paint = [measured('founding-ok', observed, bounds) for bounds, observed in founding['measured_controls']]
    witness = read(campaign / f'{founded_stem}.native-city.private.json', witness_sha)
    require((witness['checkpoint_sha256'], witness['frame_sha256']) == local[founded_stem], 'Original founding direct witness differs')
    for (stem, (checkpoint_sha, frame_sha)), identity, paint, artifact in zip(
        local.items(), ('original-name-dialog', 'original-founding-notice', 'original-base-control', 'original-map-return'),
        (name_paint, founding_paint, [], []), (name_sha, founding_sha, None, None), strict=True,
    ):
        state = read(campaign / (stem + '.private.json'), checkpoint_sha)
        read(campaign / (stem + '.png'), frame_sha, binary=True)
        if stem == founded_stem:
            witness_units = [{key: value for key, value in unit.items() if key != 'home_base_id'}
                             for unit in witness['same_owner_locations_and_homes']]
            require(witness['city'] in state['native']['bases']
                    and witness_units == [u for u in state['native']['units'] if u['owner'] == 1],
                    'Original founding city or actor witness differs')
        stage(identity, state, checkpoint_sha, frame_sha, paint, artifact)

    receipt = sealed(save, f'resettlement-{completed}-save.private.json')
    save_bytes = sealed(save, f'BR{completed}.SAV', binary=True)
    require(sha256(save_bytes).hexdigest() == receipt['sha256'] and len(save_bytes) == receipt['byte_count'],
            'Original recovery Save differs')
    journal = read(campaign / 'actions.private.jsonl', binary=True)
    require(journal.startswith(sealed(pre_input, 'actions.private.jsonl', binary=True)), 'Original pre-input journal differs')
    actions = [json.loads(line) for line in journal.splitlines()]
    inputs = [{key: entry[key] for key in ('index', 'action', 'year', 'native_year', 'key', 'point') if key in entry}
              for entry in actions if entry['index'] in wanted]
    return {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'seals': seals, 'founding_native_witness_sha256': witness_sha},
        'route': route, 'worlds': worlds, 'original_inputs': inputs,
        'recovery_save': {field: receipt[field] for field in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')},
        'tile_columns': ready['world_tiles']['tile_columns'],
        'original_founding_witness': {key: witness[key] for key in ('native_turn', 'original_city_name', 'original_rules_word',
                                                                    'city', 'same_owner_locations_and_homes')},
    }


ORDER = ('last-two-gaian-cities', 'first-new-stack', 'new-stack-ready', 'recovery-save-confirmed',
         'original-name-dialog', 'original-founding-notice', 'original-base-control', 'original-map-return')
TILE_COLUMNS = [
    'address_offset_bytes', 'x', 'y', 'climate', 'contour', 'region', 'visibility_mask',
    'territory_owner_slot', 'occupant_slot', 'items', 'landmarks',
]
INPUTS = [
    {'index': 1862, 'action': 'turn-complete', 'year': 2736, 'point': [890, 584]},
    {'index': 1864, 'action': 'key', 'native_year': 2737, 'key': 'ctrl+s'},
    {'index': 1865, 'action': 'click', 'native_year': 2737, 'point': [437, 512]},
    {'index': 1866, 'action': 'key', 'native_year': 2737, 'key': 'b'},
    {'index': 1867, 'action': 'click', 'native_year': 2737, 'point': [390, 344]},
    {'index': 1868, 'action': 'click', 'native_year': 2737, 'point': [511, 432]},
    {'index': 1869, 'action': 'key', 'native_year': 2737, 'key': 'Escape'},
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
        year = 2736 if index == 0 else 2737
        paint_sha = {4: NAME_PAINT_SHA, 5: FOUNDING_PAINT_SHA}.get(index)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if paint_sha is not None:
            keys.add('paint_source_sha256')
        slots = (-1, 131, 139, 139, 139, -1, -1, -1)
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
        owners = (1, 1, -1) if index == 0 else (7, 7, -1 if index < 5 else 1)
        require(tuple(tile[1:3] for tile in tiles) == POSITIONS
                and all(len(tile) == len(TILE_COLUMNS) for tile in tiles)
                and tuple(tile[7] for tile in tiles) == owners, 'Scoped map tile or territory differs')
    before = worlds[route[0]['world']]['native']
    require({(city['x'], city['y']) for city in before['bases'] if city['owner'] == 1}
            == {(19, 67), (13, 67)}, 'Old Gaian city sites differ')
    for stage in route[1:5]:
        native = worlds[stage['world']]['native']
        require(not any(city['owner'] == 1 or [city['x'], city['y']] in POSITIONS for city in native['bases']),
                'Unexpected city at a pre-founding boundary')
        stack = [actor for actor in native['units'] if actor['owner'] == 1]
        require([actor['runtime_id'] for actor in stack] == list(range(131, 140))
                and all([actor['x'], actor['y']] == [5, 29] for actor in stack)
                and stack[-1]['prototype_id'] == 0, 'Pre-founding Gaian stack differs')
    founded = worlds[route[5]['world']]['native']
    witness = doc['original_founding_witness']
    city = witness['city']
    require((city['runtime_id'], city['owner'], city['x'], city['y'], city['population'], city['workers'],
             city['specialists'], city['doctor_codes'], city['project_id'])
            == (45, 1, 5, 29, 5, 3, 2, [1, 1], 65), 'Chiron Preserve native city differs')
    actors = witness['same_owner_locations_and_homes']
    require(witness['native_turn'] == 637 and witness['original_city_name'] == 'Chiron Preserve'
            and witness['original_rules_word'] == 6158 and witness['city'] in founded['bases']
            and [a['runtime_id'] for a in actors] == list(range(131, 139))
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
    require((save['completed_turns'], save['native_turn'], save['year']) == (636, 637, 2737)
            and save['byte_count'] > 0 and SHA256.fullmatch(save['sha256']), 'Invalid BR636 save receipt')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only campaign root with both relocation seals')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected Gaian relocation normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
