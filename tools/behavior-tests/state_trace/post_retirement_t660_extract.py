"""Project the sealed original T650–T660 episode with Pact and research notices."""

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


ARCHIVE_SHA = '3a17215a62fe9d079fee225b54cf477323a6e27248cabb3c34fd4826d081fe9f'
MANIFEST_SHA = 'f86ec2a4d28a507e11cfe128daae84db52fde7dfd0f77c2b990a31d153f99c4a'
FOLLOW_ON_SHA = 'c016d7c6e3a767af8ff2c6d80656ac6a6fd5462db8125d5a8468f2947b1b47d3'
PACT = 'campaign-my2755-yang-second-pact-termination'
OPERATIONS = 'campaign-my2755-yang-second-pact-acknowledged'
RETURN = 'campaign-my2755-yang-second-pact-after-operations'
SOLAR = 'campaign-my2761-third-solar-flare-announcement'
AWARD = 'campaign-my2761-superstring-theory-breakthrough'
CHOOSER = 'campaign-my2761-superstring-theory-research-chooser'
SELECTED = 'campaign-my2761-pre-sentient-algorithms-selected'
PACT_TILES = ([10, 38], [39, 37], [12, 48], [32, 28])


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T660 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        source = root / name
        require(source.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(source, entry['sha256'], binary=binary)

    follow_on_file = 'post-retirement-follow-on-660.private.json'
    require(files[follow_on_file]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T660 follow-on receipt')
    proof = sealed(follow_on_file)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, settled = {}, {}

    def payload(state):
        ui = state['all_faction_diplomacy']
        treasury = {key: value['energy'] for key, value in ui['relationships'].items()}
        return {
            'original_ui': {key: ui[key] for key in ('modal', 'session', 'peer_slot')},
            'bilateral_status': [ui['relationships']['player:1']['status'][2],
                                 ui['relationships']['player:2']['status'][1]],
            'native_treasuries': treasury, **state_reference(state, worlds),
        }

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        state, frame = fact['native_world'], fact['map_frame']
        require(state['sha256'] == files[state['source']]['sha256'] and frame['sha256'] == files[frame['source']]['sha256'],
                'Sealed settled stage references differ')
        sealed(frame['source'], binary=True)
        record = sealed(state['source'])
        require(year not in settled and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        settled[year] = {
            'id': f'MY{year}', 'year': year,
            'source': {'checkpoint_sha256': state['sha256'], 'frame_sha256': frame['sha256'],
                       'paint_source_sha256': FOLLOW_ON_SHA},
            'paint': paint, 'research_changes': fact['research_changes'], **payload(record['state']),
        }

    def special(stem, year, witness_file=None):
        state_name, frame_name = stem + '.private.json', stem + '.png'
        state = sealed(state_name)
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        paint = []
        if witness_file is not None:
            data = sealed(witness_file)
            require(data['frame_sha256'] == source['frame_sha256']
                    and data.get('checkpoint_sha256', source['checkpoint_sha256']) == source['checkpoint_sha256'],
                    'Paint and original frame differ')
            source['paint_source_sha256'] = files[witness_file]['sha256']
            if 'elements' in data:
                paint = data['elements']
            elif stem == AWARD:
                paint = [
                    measured('headline', data['headline']['painted_label'], data['headline']['bounds']),
                    measured('technology', data['title']['painted_label'], data['title']['bounds']),
                    measured('ok', data['ok']['painted_label'], data['ok']['control_bounds']),
                    measured('ok-glyph', data['ok']['painted_label'], data['ok']['bounds']),
                ]
            else:
                paint = [measured('title', data['caption']['painted_label'], data['caption']['bounds'])]
                for card in data['cards']:
                    label = card['title']['painted_label']
                    identity = f"card-{card['column']}"
                    paint += [measured(identity, label, card['card_bounds']),
                              measured(identity + '-title', label, card['title']['bounds'])]
        result = {'id': stem, 'year': year, 'source': source, 'paint': paint, **payload(state)}
        if stem in (PACT, OPERATIONS):
            tiles = state['world_tiles']['tiles']
            result['pact_tiles'] = [next(row for row in tiles if row[1:3] == xy) for xy in PACT_TILES]
        if stem == SOLAR:
            witness = stem + '.solar-flare.private.json'
            measured_solar = sealed(witness)
            require(measured_solar['frame_sha256'] == source['frame_sha256']
                    and measured_solar['checkpoint_sha256'] == source['checkpoint_sha256']
                    and measured_solar['native_treasuries'] == result['native_treasuries'], 'Original solar witness differs')
            source['solar_source_sha256'] = files[witness]['sha256']
            result['solar_witness'] = {key: measured_solar[key] for key in ('stored_flare_word', 'city_stored_intakes')}
        return result

    route = [settled[year] for year in range(2751, 2755)]
    route.extend([special(PACT, 2755, PACT + '.hive-elements.private.json'),
                  special(OPERATIONS, 2755, OPERATIONS + '.hive-elements.private.json'),
                  special(RETURN, 2755)])
    route.extend(settled[year] for year in range(2755, 2761))
    route.extend([special(SOLAR, 2761, SOLAR + '.planetologist-elements.private.json'),
                  special(AWARD, 2761, 'pending-1977.elements.private.json'),
                  special(CHOOSER, 2761, CHOOSER + '.elements.private.json'),
                  special(SELECTED, 2761), settled[2761]])
    wanted = {1961, 1962, 1976, 1978, 1979}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in wanted]
    require(len(actions) == len(wanted), 'Original input journal is incomplete')
    saves = []
    for turn in (650, 660):
        entry = proof['sources_saves'][str(turn)]
        saved = sealed(entry['save']['source'], binary=True)
        receipt = sealed(entry['receipt']['source'])
        require(sha256(saved).hexdigest() == receipt['sha256'] == entry['save']['sha256']
                and len(saved) == receipt['byte_count'] == entry['save']['bytes'], 'Sealed original Save Game differs')
        saves.append({field: receipt[field] for field in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': saves,
    }
    validate(doc)
    return doc


ACTIONS = [
    (1961, 2754, [511, 469], PACT, 'ok', [182, 459, 840, 479]),
    (1962, 2755, [511, 332], OPERATIONS, 'ok', [161, 322, 861, 342]),
    (1976, 2761, [511, 432], SOLAR, 'ok', [182, 422, 840, 442]),
    (1978, 2761, [512, 658], AWARD, 'ok', [252, 649, 772, 669]),
    (1979, 2761, [628, 270], CHOOSER, 'card-2', [513, 206, 744, 587]),
]
PAINT_COUNTS = {PACT: 4, OPERATIONS: 3, SOLAR: 4, AWARD: 4, CHOOSER: 9}


def validate(doc):
    """Check normalized T660 evidence without opening private receipts."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T660 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    order = (*(f'MY{y}' for y in range(2751, 2755)), PACT, OPERATIONS, RETURN,
             *(f'MY{y}' for y in range(2755, 2761)), SOLAR, AWARD, CHOOSER, SELECTED, 'MY2761')
    require(tuple(s['id'] for s in route) == order and len(route) == 18
            and len({s['source']['frame_sha256'] for s in route}) == 18
            and len(worlds) == 15 and {s['world'] for s in route} == worlds.keys()
            and sum(len(s['paint']) for s in route) == 46, 'Unexpected T660 stage or evidence inventory')
    stages = {s['id']: s for s in route}
    require(stages[RETURN]['world'] == stages['MY2755']['world']
            and stages[AWARD]['world'] == stages[CHOOSER]['world']
            and stages[SELECTED]['world'] == stages['MY2761']['world'], 'Expected shared native boundaries differ')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, _, _, _ in ACTIONS], 'Original T660 journal inputs differ')
    for _, _, _, identity, element, bounds in ACTIONS:
        require([p['bounds'] for p in stages[identity]['paint'] if p['id'] == element] == [bounds],
                'Measured T660 control differs')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        year = int(identity[2:]) if settled else (2755 if identity in (PACT, OPERATIONS, RETURN) else 2761)
        turn = year - 2100 - (identity in (PACT, OPERATIONS))
        modal = int(identity in PAINT_COUNTS)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if settled or modal:
            keys.add('paint_source_sha256')
        if identity == SOLAR:
            keys.add('solar_source_sha256')
        relationships = world['relationships']
        require(stage['year'] == year and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': len(native['bases']),
                                        'unit_count': len(native['units'])}
                and stage['original_ui']['modal'] == modal
                and stage['bilateral_status'] == [relationships['player:1']['status'][2],
                                                  relationships['player:2']['status'][1]]
                and stage['native_treasuries'] == {key: value['energy'] for key, value in relationships.items()}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T660 stage, source or native boundary')
        paint = stage['paint']
        require(len(paint) == PAINT_COUNTS.get(identity, 2 if settled else 0)
                and len({p['id'] for p in paint}) == len(paint), 'Paint inventory differs')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if settled:
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(player['id']) for player in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(player['id']): {
                    'acquired': sorted(set(player['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': player['research_target'],
                } for player, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players

    pact, operations, returned = (stages[identity] for identity in (PACT, OPERATIONS, RETURN))
    require([s['original_ui'] for s in (pact, operations, returned)] == [
        {'modal': 1, 'session': 1, 'peer_slot': 2}, {'modal': 1, 'session': 1, 'peer_slot': 1},
        {'modal': 0, 'session': 0, 'peer_slot': 7}], 'Second Pact UI state differs')
    require(all(word & 1 for word in pact['bilateral_status'])
            and [word & ~1 for word in pact['bilateral_status']] == operations['bilateral_status'],
            'Second Pact low-bit transition differs')
    for stage in (pact, operations):
        tiles = stage['pact_tiles']
        require(tuple(tile[1:3] for tile in tiles) == PACT_TILES and all(len(tile) == 11 for tile in tiles)
                and [tile[7] for tile in tiles] == [1, 1, 2, 2], 'Second Pact terrain differs')
    before, after = [worlds[s['world']]['native']['units'] for s in (pact, operations)]
    changed = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
    require(len(before) == len(after) == 156 and len(changed) == 2, 'Second Pact roster delta differs')
    for (a, b), (slot, origin, destination, spent) in zip(changed, (
        (72, [10, 38], [12, 48], 0), (101, [39, 37], [32, 28], 3),
    ), strict=True):
        require((a['runtime_id'], a['owner'], a['prototype_name'], [a['x'], a['y']],
                 a['order_code'], a['movement_spent']) == (slot, 2, 'Tachyon Squad Mk2', origin, 24, spent)
                and b == a | {'x': destination[0], 'y': destination[1], 'order_code': 0},
                'Second Pact actor transition differs')
    solar = stages[SOLAR]
    cities = worlds[solar['world']]['native']['bases']
    intakes = solar['solar_witness']['city_stored_intakes']
    require(solar['solar_witness']['stored_flare_word'] == 1 and len(cities) == len(intakes) == 46
            and {(b['runtime_id'], b['owner'], b['x'], b['y']) for b in cities}
            == {(r['slot'], r['owner'], *r['tile']) for r in intakes}
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(value) is int for value in r['intake'].values()) for r in intakes),
            'Direct Solar Flares witness differs')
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
    require([(r['completed_turns'], r['native_turn'], r['year']) for r in doc['save_receipts']]
            == [(650, 651, 2751), (660, 661, 2761)]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T650 or T660 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T660 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T660 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
