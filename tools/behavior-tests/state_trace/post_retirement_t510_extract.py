"""Project the sealed original T510 continuation from owner-private receipts."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.lal_barter_campaign_record import append_world
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require, verify

PROOF_SHA = '05f87f0cbb9c3e98f300555426507c667a9e8f3ea1ab369d76ab2ffc4a2f16e9'
ARCHIVE_SHA = 'a7aec88bd0c6c8ba18ce61f8cb9c9e5fc1da6e9e45cc102ae4150afdd3bd3d2e'
STAGE_ORDER = (
    'MY2601', 'MY2602', 'optical-computers-award', 'research-picker',
    'advanced-military-algorithms-selected', *(f'MY{year}' for year in range(2603, 2610)),
    'post-retirement-perihelion-receded', 'MY2610', 'MY2611',
)


def read(path, expected=None, binary=False):
    mode = path.lstat()
    require(stat.S_ISREG(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077, path.name)
    data = path.read_bytes()
    if expected is not None:
        require(sha256(data).hexdigest() == expected, path.name)
    return data if binary else json.loads(data)


def row(identity, label, bounds):
    require(len(bounds) == 4 and 0 <= bounds[0] < bounds[2] <= 1024 and 0 <= bounds[1] < bounds[3] <= 768,
            'Invalid measured viewport rectangle')
    return {'id': identity, 'label': label, 'bounds': bounds}


def state_reference(payload, worlds):
    native = payload['native']
    require([faction['id'] for faction in native['players']] == list(range(1, 8)), 'Native faction roster differs')
    tiles = {tuple(tile[1:3]): tile for tile in payload['world_tiles']['tiles']}
    require(len(payload['world_tiles']['tiles']) == len(tiles) == 1600
            and all(native_tile(x, y) for x, y in tiles), 'Native tile grid is incomplete')
    for domain in ('bases', 'units'):
        for loc in payload['entity_locations'][domain]:
            require(tiles[tuple(loc['tile'])][6] == loc['tile_visibility_mask'],
                    'Original actor visibility differs from the native tile row')
    return {
        'world': append_world(worlds, payload),
        'native': {'turn': native['turn'], 'modal': payload['all_faction_diplomacy']['modal'],
                   'base_count': len(native['bases']), 'unit_count': len(native['units'])},
    }


def project(root):
    campaign = root / 'campaign'
    saves = root / 'saves'
    for directory in (root, campaign, saves):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    proof = read(root / 'post-retirement-follow-on-510.private.json', PROOF_SHA)
    whole = verify(campaign, saves, 2611)
    session = read(campaign / 'session.private.json')
    require(all(session[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()), 'Original session provenance differs')
    worlds = {}
    route = []
    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        receipt_hash, frame_hash = fact['checkpoint_sha256'], fact['frame_sha256']
        sample = read(campaign / f'my{year}.private.json', receipt_hash)
        read(campaign / f'my{year}-map.png', frame_hash, binary=True)
        require((sample['native_turn'], sample['year'], sample['completed_turns']) == (year - 2100, year, year - 2101), 'Settled calendar differs')
        require(sample['research_changes'] == fact['rival_tech_changes'], 'Settled research differs')
        require(next(obj for obj in sample['state']['prototype_registry'] if obj['slot'] == 140) == fact['tracked_prototype'], 'Tracked prototype differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 26) == fact['tracked_city_queue'], 'Tracked queue differs')
        require([obj for obj in sample['state']['native']['units'] if obj['prototype_id'] == 140] == fact['actors_of_tracked_design'], 'Tracked unit roster differs')
        hud = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
        route.append({'id': f'MY{year}', 'year': year, 'source': {'checkpoint_sha256': receipt_hash, 'frame_sha256': frame_hash},
                      'paint': hud, 'research_changes': sample['research_changes'], **state_reference(sample['state'], worlds)})

    award_stem = 'campaign-my2603-optical-computers-breakthrough'
    picker_stem = 'campaign-my2603-research-picker'
    selected_stem = 'campaign-my2603-advanced-military-algorithms-selected'
    perihelion_stem = 'campaign-my2610-post-retirement-perihelion-receded'
    award_paint_sha = '710457456454b8ee4f4787be7882231e1f6f3871e211d4c8689f0a7f4ec9112b'
    picker_paint_sha = '1c97e164590e7eb4b7427f6ac6d55065a0abec52d1d3a180c98d4ecdc03d5df8'
    award = read(campaign / f'{award_stem}.elements.private.json', award_paint_sha)
    picker = read(campaign / f'{picker_stem}.elements.private.json', picker_paint_sha)
    award_paint = [
        row('breakthrough-headline', award['headline']['painted_label'], award['headline']['bounds']),
        row('awarded-technology', award['title']['painted_label'], award['title']['bounds']),
        row('breakthrough-ok', award['ok']['label'], award['ok']['bounds']),
        row('breakthrough-ok-glyph', award['ok']['glyph']['painted_label'], award['ok']['glyph']['bounds']),
    ]
    cards = []
    for card in picker['cards']:
        path = f"card-{card['row']}-{card['column']}"
        title = card['title']
        cards.append(row(path, title['painted_label'], card['card_bounds']))
        cards.append(row(path + '-title', title['painted_label'], title['bounds']))
        cards.extend(row(path + f'-line-{index}', line['painted_label'], line['bounds'])
                     for index, line in enumerate(title.get('lines', ())))

    steps = (
        (award_stem, 'optical-computers-award', award_paint, award_paint_sha),
        (picker_stem, 'research-picker', cards, picker_paint_sha),
        (selected_stem, 'advanced-military-algorithms-selected', [], None),
        (perihelion_stem, 'post-retirement-perihelion-receded', [], None),
    )
    for stem, identity, paint, paint_sha in steps:
        sources = proof['awards_and_branch_sources'][stem]
        native_sha = sources[f'{stem}.private.json']
        frame_sha = sources[f'{stem}.png']
        payload = read(campaign / f'{stem}.private.json', native_sha)
        read(campaign / f'{stem}.png', frame_sha, binary=True)
        if paint_sha is not None:
            require((award if stem == award_stem else picker)['frame_sha256'] == frame_sha, 'Paint receipt refers to a different frame')
        references = {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha}
        if paint_sha is not None:
            references['paint_sha256'] = paint_sha
        route.append({'id': identity, 'year': 2100 + payload['native']['turn'], 'source': references,
                      'paint': paint, **state_reference(payload, worlds)})

    indexed = {entry['id']: entry for entry in route}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in (1459, 1460)]
    require([(obj['index'], obj['native_year'], obj['point']) for obj in actions] == [
        (1459, 2603, [512, 658]), (1460, 2603, [865, 389]),
    ], 'Original input sequence differs')
    receipt = whole['save_receipts']
    last_two = receipt[-2:]
    require([entry['completed_turns'] for entry in last_two] == [500, 510], 'T500 and T510 save receipts required')
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': {key: session[key] for key in CAMPAIGN_PROVENANCE} | {'follow_on_proof_sha256': PROOF_SHA},
        'route': [indexed[key] for key in STAGE_ORDER], 'worlds': worlds, 'original_inputs': actions,
        'save_receipts': last_two,
    }
    validate(doc)
    return doc


def native_tile(x, y):
    return type(x) is int and type(y) is int and 0 <= x < 40 and 0 <= y < 80 and x % 2 == y % 2


def validate(doc):
    """Check normalized projections without opening any private source files."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'follow_on_proof_sha256': PROOF_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T510 trace scope or provenance differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(stage['id'] for stage in route) == STAGE_ORDER
            and len(worlds) == 13 and {stage['world'] for stage in route} == worlds.keys(),
            'Unexpected T510 route or world references')
    for stage in route:
        identity = stage['id']
        world = worlds[stage['world']]
        native = world['native']
        modal = identity in ('optical-computers-award', 'research-picker', 'post-retirement-perihelion-receded')
        paint_count = 2 if identity.startswith('MY') else {
            'optical-computers-award': 4, 'research-picker': 14}.get(identity, 0)
        source_keys = {'checkpoint_sha256', 'frame_sha256'}
        if paint_count > 2:
            source_keys.add('paint_sha256')
        require(stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                    'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and stage['year'] == native['turn'] + 2100 and len(stage['paint']) == paint_count
                and stage['source'].keys() == source_keys
                and all(SHA256.fullmatch(value) for value in stage['source'].values()), f'Invalid stage {identity}')
        for paint in stage['paint']:
            row(paint['id'], paint['label'], paint['bounds'])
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
    require([(r['completed_turns'], r['native_turn'], r['year'], r['filename']) for r in doc['save_receipts']]
            == [(500, 501, 2601, 'TRACE500.SAV'), (510, 511, 2611, 'TRACE510.SAV')]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T500 or T510 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign bundle')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T510 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
