"""Extract the sealed original T520 continuation from owner-private receipts."""

import argparse
import os
from hashlib import sha256
import json
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require, verify
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference

PROOF_SHA = 'eda6948f107f6052eb8a67779158cac32c5f56c4a86a97f12e859f810a2a43c8'
PAINT_SHA = 'e8d32f6c5fd1a2f3dcced041ce4babe7884f50b1e6bf744088cf2eb48b9e4ef2'
ARCHIVE_SHA = '5426527a27c38ecb9dd58da6749b58b4c10589fb875c269e98e81490b83efa71'


def measured(identity, label, bounds, **extra):
    return row(identity, label, bounds) | extra


MODAL_STAGES = {
    'campaign-my2616-post-retirement-gaia-industrial-collapse': 'gaia-industrial-collapse',
    'campaign-my2616-post-retirement-gaia-colony-pod-support': 'gaia-colony-pod-support',
    'campaign-my2616-post-retirement-gaia-laser-penatrator-support': 'gaia-laser-penatrator-support',
}


def project(root):
    campaign, saves = root / 'campaign', root / 'saves'
    for directory in (root, campaign, saves):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    proof = read(root / 'post-retirement-follow-on-520.private.json', PROOF_SHA)
    whole = verify(campaign, saves, 2621)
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
        require(sample['research_changes'] == fact['research_changes'], 'Settled research differs')
        require(next(obj for obj in sample['state']['prototype_registry'] if obj['slot'] == 140) == fact['tracked_prototype'], 'Tracked prototype differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 26) == fact['tracked_city_queue'], 'Tracked queue differs')
        require([obj for obj in sample['state']['native']['units'] if obj['owner'] == 1] == fact['human_actor_tracks'], 'Tracked Gaian actor roster differs')
        hud = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
        route.append({'id': f'MY{year}', 'year': year, 'source': {'checkpoint_sha256': receipt_hash, 'frame_sha256': frame_hash},
                      'paint': hud, 'research_changes': sample['research_changes'], **state_reference(sample['state'], worlds)})

    paint_bundle = read(campaign / 'my2616-post-retirement-industrial-collapse.elements.private.json', PAINT_SHA)
    require(proof['industrial_collapse_and_support_geometry_sha256'] == PAINT_SHA, 'Paint digest differs')
    require(paint_bundle == proof['industrial_collapse_and_support_sources'], 'Paint bundle differs')
    for stem, identity in MODAL_STAGES.items():
        source = paint_bundle[stem]
        native_sha, frame_sha = source['checkpoint_sha256'], source['frame_sha256']
        payload = read(campaign / f'{stem}.private.json', native_sha)
        read(campaign / f'{stem}.png', frame_sha, binary=True)
        paint = [measured(f'glyph-{slot}', label, bounds, role='text')
                 for slot, (bounds, label) in enumerate(source['glyphs'])]
        paint.extend(measured(f'control-{slot}', label, bounds, role='button')
                     for slot, (bounds, label) in enumerate(source['controls']))
        route.append({'id': identity, 'year': 2100 + payload['native']['turn'],
                      'source': {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha, 'paint_bundle_sha256': PAINT_SHA},
                      'paint': paint, **state_reference(payload, worlds)})

    order = [f'MY{year}' for year in range(2611, 2622)]
    order[5:5] = list(MODAL_STAGES.values())
    indexed = {entry['id']: entry for entry in route}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['action'] == 'click' and entry.get('native_year') == 2616]
    require([(entry['index'], entry['point']) for entry in actions] == [
        (1492, [511, 432]), (1494, [510, 452]), (1495, [795, 481]), (1497, [510, 452]), (1498, [795, 481]),
    ], 'Original clicks differ')
    receipt = whole['save_receipts']
    last_two = receipt[-2:]
    require([entry['completed_turns'] for entry in last_two] == [510, 520], 'T510 and T520 Save Game receipts required')
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': {key: session[key] for key in CAMPAIGN_PROVENANCE} | {'follow_on_proof_sha256': PROOF_SHA},
        'route': [indexed[key] for key in order], 'worlds': worlds, 'original_inputs': actions,
        'save_receipts': last_two,
    }
    validate(doc)
    return doc


CLICKS = [(1492, [511, 432]), (1494, [510, 452]), (1495, [795, 481]),
          (1497, [510, 452]), (1498, [795, 481])]
COLLAPSE_CONTROLS = [('OK', [182, 422, 840, 442])]
SUPPORT_CONTROLS = [
    ('ZOOM TO BASE CONTROL', [183, 420, 838, 440]),
    ('PROCEED', [183, 442, 838, 462]),
    ("DON'T SHOW AS POPUP", [184, 472, 508, 492]),
    ('OK', [514, 472, 838, 492]),
]


def validate(doc):
    """Check normalized T520 evidence without opening private source files."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'follow_on_proof_sha256': PROOF_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T520 trace scope or provenance differs')
    route, worlds = doc['route'], doc['worlds']
    order = [f'MY{year}' for year in range(2611, 2622)]
    order[5:5] = list(MODAL_STAGES.values())
    require([stage['id'] for stage in route] == order
            and len(worlds) == len(route) == 14 and {stage['world'] for stage in route} == worlds.keys(),
            'Unexpected T520 route, duplicate stage or duplicate world')
    for key in ('checkpoint_sha256', 'frame_sha256'):
        require(len({stage['source'][key] for stage in route}) == len(route), 'Duplicate stage source digest')
    previous = None
    for stage in route:
        identity = stage['id']
        world = worlds[stage['world']]
        native = world['native']
        modal = identity in MODAL_STAGES.values()
        year = 2616 if modal else int(identity[2:])
        source_keys = {'checkpoint_sha256', 'frame_sha256'}
        if modal:
            source_keys.add('paint_bundle_sha256')
        require(stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                    'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and stage['year'] == year == native['turn'] + 2100
                and stage['source'].keys() == source_keys
                and all(SHA256.fullmatch(value) for value in stage['source'].values())
                and (not modal or stage['source']['paint_bundle_sha256'] == PAINT_SHA), f'Invalid stage {identity}')
        paint = stage['paint']
        require(len({item['id'] for item in paint}) == len(paint), 'Duplicate paint element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if modal:
            controls = COLLAPSE_CONTROLS if identity == 'gaia-industrial-collapse' else SUPPORT_CONTROLS
            require([(item['label'], item['bounds']) for item in paint if item.get('role') == 'button'] == controls
                    and sum(item.get('role') == 'text' for item in paint) == 3
                    and len(paint) == len(controls) + 3, 'Unexpected measured modal geometry')
        else:
            require(len(paint) == 2, 'Expected two settled HUD elements')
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
    require([(a['index'], a['action'], a['native_year'], a['point']) for a in doc['original_inputs']]
            == [(index, 'click', 2616, point) for index, point in CLICKS], 'Original clicks differ')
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
            == [(510, 511, 2611, 'TRACE510.SAV'), (520, 521, 2621, 'TRACE520.SAV')]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T510 or T520 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign bundle')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T520 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
