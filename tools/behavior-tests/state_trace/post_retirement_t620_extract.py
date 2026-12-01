"""Project the ten-year original campaign around the Intellectual Integrity award."""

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


ARCHIVE_SHA = '07e6423e7310e69b4b242897b996158f7b16e6bd246e88e6f3eb98746e76dd71'
MANIFEST_SHA = '6bd9092e19d1ea66f736a5471fbd383645c4da253e299f5d4bfc53366dbe31e0'
FOLLOW_ON_SHA = '1119c0a945f3ae2728505773e3cf1797adfef42004619805f7811e495a914d61'
AWARD = 'campaign-my2717-intellectual-integrity-breakthrough'
CHOOSER = 'campaign-my2717-research-chooser'
SELECTED = 'campaign-my2717-cyberethics-selected'


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T620 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        source = root / name
        require(source.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(source, entry['sha256'], binary=binary)

    follow_on_file = 'post-retirement-follow-on-620.private.json'
    require(files[follow_on_file]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T620 follow-on receipt')
    proof = sealed(follow_on_file)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds = {}
    settled = {}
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
        paint = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
        settled[year] = {
            'id': f'MY{year}', 'year': year,
            'source': {'checkpoint_sha256': state['sha256'], 'frame_sha256': frame['sha256'],
                       'paint_source_sha256': FOLLOW_ON_SHA},
            'paint': paint, 'research_changes': fact['research_changes'], **state_reference(record['state'], worlds),
        }

    require(set(settled) == set(range(2711, 2722)), 'Unexpected T620 settled receipt range')

    def special(stem, paint, witness_file=None):
        state_name, frame_name = stem + '.private.json', stem + '.png'
        record = sealed(state_name)
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        if witness_file is not None:
            require(sealed(witness_file)['frame_sha256'] == source['frame_sha256'], 'Paint and original frame differ')
            source['paint_source_sha256'] = files[witness_file]['sha256']
        return {'id': stem, 'year': 2717, 'source': source, 'paint': paint, **state_reference(record, worlds)}

    award_source = 'pending-1796.elements.private.json'
    award = sealed(award_source)
    award_paint = [
        measured('headline', award['headline']['painted_label'], award['headline']['bounds']),
        measured('technology', award['title']['painted_label'], award['title']['bounds']),
        measured('ok', award['ok']['painted_label'], award['ok']['control_bounds']),
        measured('ok-glyph', award['ok']['painted_label'], award['ok']['bounds']),
    ]
    chooser_source = CHOOSER + '.tall-cards.private.json'
    chooser = sealed(chooser_source)
    require(chooser['native_sha256'] == files[CHOOSER + '.private.json']['sha256'], 'Original research card checkpoint differs')
    chooser_paint = [measured('title', chooser['title']['painted_label'], chooser['title']['bounds'])]
    for index, card in enumerate(chooser['cards']):
        label = card['title']['painted_label']
        chooser_paint.append(measured(f'card-{index}', label, card['card_bounds']))
        chooser_paint.append(measured(f'card-{index}-title', label, card['title']['bounds']))

    route = [settled[year] for year in range(2711, 2717)]
    route.extend([special(AWARD, award_paint, award_source), special(CHOOSER, chooser_paint, chooser_source),
                  special(SELECTED, [])])
    route.extend(settled[year] for year in range(2717, 2722))
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in (1797, 1798)]
    save_receipts = []
    for turn in (610, 620):
        entry = proof['sources_saves'][str(turn)]
        digest, byte_count = entry['save']['sha256'], entry['save']['bytes']
        actual = sha256(sealed(entry['save']['source'], binary=True)).hexdigest()
        receipt = sealed(entry['receipt']['source'])
        require(digest == actual == receipt['sha256'] and byte_count == receipt['byte_count']
                and files[entry['save']['source']]['bytes'] == byte_count,
                'Sealed original Save Game differs')
        save_receipts.append({field: receipt[field] for field in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': save_receipts,
    }
    validate(doc)
    return doc


ACTIONS = [
    {'index': 1797, 'action': 'click', 'native_year': 2717, 'point': [512, 658]},
    {'index': 1798, 'action': 'click', 'native_year': 2717, 'point': [671, 210]},
]


def validate(doc):
    """Check normalized T620 evidence without opening any private receipts."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T620 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    order = (*(f'MY{y}' for y in range(2711, 2717)), AWARD, CHOOSER, SELECTED,
             *(f'MY{y}' for y in range(2717, 2722)))
    require(tuple(s['id'] for s in route) == order and len(route) == 14
            and len({s['source']['frame_sha256'] for s in route}) == 14
            and len({s['source']['checkpoint_sha256'] for s in route}) == 13
            and len(worlds) == 12 and {s['world'] for s in route} == worlds.keys()
            and sum(len(s['paint']) for s in route) == 31, 'Unexpected T620 stage or evidence inventory')
    require(doc['original_inputs'] == ACTIONS, 'Original acknowledgment or card click differs')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        year = int(identity[2:]) if settled else 2717
        modal = identity in (AWARD, CHOOSER)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if identity != SELECTED:
            keys.add('paint_source_sha256')
        require(stage['year'] == year == native['turn'] + 2100
                and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T620 stage, source or native boundary')
        paint = stage['paint']
        require(len(paint) == {AWARD: 4, CHOOSER: 5, SELECTED: 0}.get(identity, 2)
                and len({item['id'] for item in paint}) == len(paint), 'Paint inventory differs')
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
            == [(610, 611, 2711), (620, 621, 2721)]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T610 or T620 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T620 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T620 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
