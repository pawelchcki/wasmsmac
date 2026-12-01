"""Project a bounded original Command Nexus episode from the owner-only T600 seal."""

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


ARCHIVE_SHA = '50adebcdaa3632f16935ec0b85a8711eafb16a1808a346780e82bbf39aac0b12'
MANIFEST_SHA = '0e3fd5d895b694f4b653a00fcbcdac3c2485a5c3cab9e0e65d8c0a91576fad37'
FOLLOW_ON_SHA = 'e2e36d24b2e17e998074d604dc43c5f40656a746f659c0625a0dc541cbfda3df'
MANUAL = {
    'peacekeeper-authorization': ('campaign-my2694-lal-command-nexus-authorization', 1743, 1744),
    'hive-completion': ('campaign-my2698-hive-command-nexus-completion', 1753, 1754),
}
WITNESSES = {
    'hive-completion': MANUAL['hive-completion'][0],
    'MY2698': 'campaign-my2698-command-nexus-settled-map',
    'MY2701': 'campaign-my2701-t600-verified-map',
}
ORDER = ('MY2693', 'peacekeeper-authorization', 'MY2694', 'MY2697', 'hive-completion', 'MY2698', 'MY2701')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T600 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(source, binary=False):
        require(Path(source).name == source, 'Expected one sealed file name')
        entry = files[source]
        path = root / source
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    follow_on_file = 'post-retirement-follow-on-600.private.json'
    require(files[follow_on_file]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T600 follow-on receipt')
    proof = sealed(follow_on_file)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    settled = {f"MY{row['calendar']['year']}": row for row in proof['all_worlds']}
    actions = {action['index']: action for action in proof['original_actions']}
    require(len(settled) == len(proof['all_worlds']) and len(actions) == len(proof['original_actions']),
            'Duplicate original settlement or journal entry')
    route, worlds = [], {}
    for identity in ORDER:
        action, registry = None, None
        if identity in MANUAL:
            stem, pending, accepted = MANUAL[identity]
            state_name, frame_name = stem + '.private.json', stem + '.png'
            payload = sealed(state_name)
            observation = sealed(f'pending-{pending}.ocr.private.json')
            require(observation['frame_sha256'] == files[frame_name]['sha256'], 'Paint and original frame differ')
            paint = [measured('notice', observed, bounds) for bounds, observed in observation['blocks']]
            paint += [measured('ok', observed, bounds) for bounds, observed in observation['measured_controls']]
            action = {key: actions[accepted][key] for key in ('index', 'action', 'native_year', 'point')}
            year = action['native_year']
        else:
            fact = settled[identity]
            state_name, frame_name = fact['native_world']['source'], fact['map_frame']['source']
            require(fact['native_world']['sha256'] == files[state_name]['sha256']
                    and fact['map_frame']['sha256'] == files[frame_name]['sha256'], 'Settled seal references differ')
            payload = sealed(state_name)['state']
            paint = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
            year = fact['calendar']['year']
        sealed(frame_name, binary=True)
        provenance = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        if identity in MANUAL:
            provenance['paint_source_sha256'] = files[f'pending-{pending}.ocr.private.json']['sha256']
        else:
            provenance['paint_source_sha256'] = FOLLOW_ON_SHA
        if identity in WITNESSES:
            stem = WITNESSES[identity]
            witness = stem + '.command-nexus.private.json'
            observed = sealed(witness)
            require(observed['checkpoint_sha256'] == files[stem + '.private.json']['sha256']
                    and observed['frame_sha256'] == files[stem + '.png']['sha256'], 'Native project witness source differs')
            require(observed['native_turn'] == payload['native']['turn'], 'Native project witness clock differs')
            require(all(queue in payload['queues'] for queue in observed['project_city_queues']), 'Native project witness queue differs')
            provenance['registry_source_sha256'] = files[witness]['sha256']
            registry = {key: observed[key] for key in ('project_name', 'project_location_slot', 'raw_location_slots')}
        route.append({
            'id': identity, 'year': year, 'source': provenance, 'paint': paint, 'original_acknowledgment': action,
            'project_registry': registry, **state_reference(payload, worlds),
        })

    save_receipts = []
    for turn in (590, 600):
        entry = proof['sources_saves'][str(turn)]
        digest, byte_count = entry['save']['sha256'], entry['save']['bytes']
        digest_verified = sha256(sealed(entry['save']['source'], binary=True)).hexdigest()
        receipt = sealed(entry['receipt']['source'])
        require(digest == digest_verified == receipt['sha256'] and byte_count == receipt['byte_count']
                and files[entry['save']['source']]['bytes'] == byte_count,
                'Sealed original Save Game differs')
        save_receipts.append({field: receipt[field] for field in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
        'route': route, 'worlds': worlds, 'save_receipts': save_receipts,
    }
    validate(doc)
    return doc


YEARS = (2693, 2694, 2694, 2697, 2698, 2698, 2701)
CLOCKS = (593, 593, 594, 597, 597, 598, 601)
ACKS = {
    'peacekeeper-authorization': (1744, [511, 432], [182, 422, 840, 442]),
    'hive-completion': (1754, [511, 498], [182, 488, 840, 508]),
}


def validate(doc):
    """Check normalized Command Nexus evidence without opening private receipts."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'Command Nexus provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(stage['id'] for stage in route) == ORDER
            and len(worlds) == len(route) == 7 and {stage['world'] for stage in route} == worlds.keys(),
            'Unexpected Command Nexus stage or native world inventory')
    for key in ('checkpoint_sha256', 'frame_sha256'):
        require(len({stage['source'][key] for stage in route}) == len(route), 'Duplicate stage source digest')
    for stage, year, clock in zip(route, YEARS, CLOCKS, strict=True):
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        modal = identity in MANUAL
        witness = identity in WITNESSES
        source_keys = {'checkpoint_sha256', 'frame_sha256', 'paint_source_sha256'}
        if witness:
            source_keys.add('registry_source_sha256')
        require(stage['year'] == year and native['turn'] == clock
                and stage['native'] == {'turn': clock, 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and source.keys() == source_keys
                and all(SHA256.fullmatch(value) for value in source.values())
                and (modal or source['paint_source_sha256'] == FOLLOW_ON_SHA), 'Invalid original stage boundary')
        paint = stage['paint']
        require([p['id'] for p in paint] == (['notice', 'ok'] if modal else ['mission-year', 'turn-complete']),
                'Unexpected measured paint inventory')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if modal:
            index, point, bounds = ACKS[identity]
            require(paint[-1] == {'id': 'ok', 'label': 'OK', 'bounds': bounds}
                    and stage['original_acknowledgment'] == {
                        'index': index, 'action': 'click', 'native_year': year, 'point': point},
                    'Original acknowledgment or control differs')
        else:
            require(stage['original_acknowledgment'] is None, 'Unrecorded settled acknowledgment')
        registry = stage['project_registry']
        if witness:
            require(registry['project_name'] == 'The Command Nexus' and registry['project_location_slot'] == 4
                    and len(registry['raw_location_slots']) == 64 and registry['raw_location_slots'][1] == 4
                    and any((q['base_slot'], q['owner'], q['tile']) == (4, 2, [9, 13]) for q in world['queues']),
                    'Registry witness differs from the native project site')
        else:
            require(registry is None, 'Unmeasured registry witness')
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
            == [(590, 591, 2691), (600, 601, 2701)]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T590 or T600 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T600 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected Command Nexus normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
