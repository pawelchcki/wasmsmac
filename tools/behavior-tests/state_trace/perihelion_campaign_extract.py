"""Project the two original Hercules perihelion notices from verified receipts."""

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


ARCHIVE_SHA = '7bfea1d8bbdfbab9574b3ad152385bc957dd2c023f0edd260b85ea59344574ac'
SEAMS = (
    (570, 2670, 1677, 'approaching-perihelion', 'campaign-my2670-hercules-perihelion-alert',
     'f3029b5748e72b8c03fb9e6f4a0c0272aa9f01d87176c263f9814ae1cd501190',
     'c7cc384e0b076a5f3e40d85f456f714ac97586085464ed2f1cacde61b6b4cd10',
     'eee9ca31380e10a76cf3ecb59dcc7c635684a57acd23c0c70b2110d8ec5fe7fc'),
    (590, 2690, 1730, 'receded-from-perihelion', 'campaign-my2690-hercules-receded-alert',
     'c748b991a82b74e8f7fd680dd0ea359b6107539f1830754fe83f97c3139d0730',
     '81b8fedd75e7668925fe689908485fe16ce9f2b6461ed50c8aa70dc476353511',
     '963b2506631eec4ed3aaf9cf79645fb464645e616d592e4951e19cdd8288663c'),
)


def project(root):
    for directory in (root, root / 'campaign',
                      *(root / f'retirement-continuation-{edge[0]}-seal' for edge in SEAMS)):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    worlds, route, provenance, source_saves = {}, [], {}, []
    for (turn, year, choice, identity, stem, manifest_sha, proof_sha, paint_sha) in SEAMS:
        seal = root / f'retirement-continuation-{turn}-seal'
        files = read(seal / 'manifest.private.json', manifest_sha)['files']

        def sealed(name, binary=False):
            require(Path(name).name == name, 'Expected one sealed file name')
            entry = files[name]
            source = seal / name
            require(source.lstat().st_size == entry['bytes'], 'Seal entry size differs')
            return read(source, entry['sha256'], binary=binary)

        follow_on_file = f'post-retirement-follow-on-{turn}.private.json'
        require(files[follow_on_file]['sha256'] == proof_sha, 'Unexpected follow-on receipt')
        proof = sealed(follow_on_file)
        session = sealed('session.private.json')
        require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
        provenance[str(turn)] = {'seal_sha256': manifest_sha, 'follow_on_proof_sha256': proof_sha}

        def settled(row):
            calendar = row['calendar']['year']
            state, frame = row['native_world'], row['map_frame']
            require(state['sha256'] == files[state['source']]['sha256'] and frame['sha256'] == files[frame['source']]['sha256'],
                    'Sealed settled stage references differ')
            sealed(frame['source'], binary=True)
            payload = sealed(state['source'])['state']
            return {
                'id': f'MY{calendar}', 'year': calendar,
                'source': {'checkpoint_sha256': state['sha256'], 'frame_sha256': frame['sha256'],
                           'paint_source_sha256': proof_sha},
                'paint': [measured(p['id'], p['painted_label'], p['bounds']) for p in row['original_hud']],
                'original_acknowledgment': None, **state_reference(payload, worlds),
            }

        rows = {point['calendar']['year']: point for point in proof['all_worlds']}
        require(len(rows) == len(proof['all_worlds']), 'Duplicate settled year in original seal')
        route.append(settled(rows[year - 1]))
        checkpoint, frame = stem + '.private.json', stem + '.png'
        payload = sealed(checkpoint)
        sealed(frame, binary=True)
        paint_file = stem + '.planetologist-elements.private.json'
        if turn == 590:
            require(files[paint_file]['sha256'] == paint_sha, 'Unexpected sealed notice measurements')
            notice = sealed(paint_file)
        else:
            require(paint_file not in files, 'Expected independent MY2670 paint receipt')
            notice = read(root / 'campaign' / paint_file, paint_sha)
        require(notice['frame_sha256'] == files[frame]['sha256'], 'Paint and original frame differ')
        action, = [entry for entry in proof['original_actions'] if entry['index'] == choice]
        action = {key: action[key] for key in ('index', 'action', 'native_year', 'point')}
        route.append({
            'id': identity, 'year': year,
            'source': {'checkpoint_sha256': files[checkpoint]['sha256'], 'frame_sha256': files[frame]['sha256'],
                       'paint_source_sha256': paint_sha},
            'paint': notice['elements'], 'original_acknowledgment': action, **state_reference(payload, worlds),
        })
        route.append(settled(rows[year]))
        entry = proof['sources_saves'][str(turn)]
        digest, byte_count = entry['save']['sha256'], entry['save']['bytes']
        actual = sha256(sealed(entry['save']['source'], binary=True)).hexdigest()
        receipt = sealed(entry['receipt']['source'])
        require(digest == actual == receipt['sha256'] and byte_count == receipt['byte_count']
                and files[entry['save']['source']]['bytes'] == byte_count,
                'Sealed original Save Game differs')
        source_saves.append({field: receipt[field] for field in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'intervals': provenance},
        'route': route, 'worlds': worlds, 'save_receipts': source_saves,
    }
    validate(doc)
    return doc


def validate(doc):
    """Check normalized Hercules perihelion evidence without opening private receipts."""
    intervals = {str(turn): {'seal_sha256': manifest_sha, 'follow_on_proof_sha256': proof_sha}
                 for turn, _, _, _, _, manifest_sha, proof_sha, _ in SEAMS}
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'intervals': intervals}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'Perihelion provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(len(route) == len(worlds) == 6 and {stage['world'] for stage in route} == worlds.keys()
            and all(len({stage['source'][key] for stage in route}) == 6
                    for key in ('checkpoint_sha256', 'frame_sha256')),
            'Unexpected perihelion stage or source inventory')
    for index, (_, year, choice, identity, _, _, proof_sha, paint_sha) in enumerate(SEAMS):
        for offset, stage in enumerate(route[3 * index:3 * index + 3]):
            modal = offset == 1
            stage_year = year - (offset == 0)
            native = worlds[stage['world']]['native']
            source = stage['source']
            require(stage['id'] == (identity if modal else f'MY{stage_year}')
                    and stage['year'] == stage_year == native['turn'] + 2100
                    and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                            'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                    and source.keys() == {'checkpoint_sha256', 'frame_sha256', 'paint_source_sha256'}
                    and all(SHA256.fullmatch(digest) for digest in source.values())
                    and source['paint_source_sha256'] == (paint_sha if modal else proof_sha),
                    'Invalid perihelion source or native clock')
            paint = stage['paint']
            for item in paint:
                row(item['id'], item['label'], item['bounds'])
            if modal:
                lines = ['heading', 'line-1', 'line-2', 'line-3', 'ok'] if index == 0 else [
                    'heading', 'line-1', 'line-2', 'ok']
                require([p['id'] for p in paint] == lines
                        and all(p['measurement'] == 'glyph-pixels' for p in paint[:-1])
                        and paint[0]['label'] == 'CHIEF PLANETOLOGIST'
                        and paint[-1] == {'id': 'ok', 'label': 'OK', 'bounds': [182, 422, 840, 442],
                                          'measurement': 'painted-control'}
                        and stage['original_acknowledgment'] == {
                            'index': choice, 'action': 'click', 'native_year': year, 'point': [511, 432]},
                        'Perihelion modal or acknowledgment differs')
            else:
                require([p['id'] for p in paint] == ['mission-year', 'turn-complete']
                        and stage['original_acknowledgment'] is None, 'Unexpected settled paint or acknowledgment')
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
            == [(570, 571, 2671), (590, 591, 2691)]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T570 or T590 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only campaign root with T570 and T590 seals')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected perihelion normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
