"""Extract the sealed original T540–T560 continuation from owner-private receipts."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require, verify
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured

SOURCES = {
    550: ('cdbe32340184689eb893626ad5e7046ec8da44a37923660d02f78668c35f78fa',
          'da09364be28da0a337b9cf1bfbd2fb0d112b4e5f2bfeee4ffa7f42968110d4f2'),
    560: ('8e8ddce82a1b6a98d8757b2d9d43429cda4207a7640491bafac00852b1fb2005',
          'ced31cbb876b6a92baf1446c5e0380d2a10c364657f9d356bc58cdc6b4bafe19'),
}
ARCHIVE_SHA = '69f1cb94eec9d136daef859a515752b74e4de339184bddb89d821bbc99330ca8'


def project(root):
    campaign, saves = root / 'campaign', root / 'saves'
    seals = {turn: root / f'retirement-continuation-{turn}-seal' for turn in SOURCES}
    for directory in (root, campaign, saves, *seals.values()):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    whole = verify(campaign, saves, 2661)
    session = read(campaign / 'session.private.json')
    require(all(session[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()), 'Original session provenance differs')
    worlds = {}
    settled = {}
    proofs = {}
    manifests = {}

    def sealed(turn, name, expected=None, binary=False):
        base = seals[turn]
        require(Path(name).name == name, 'Expected a direct seal entry')
        entry = manifests[turn]['files'][name]
        require((base / name).lstat().st_size == entry['bytes'], 'Seal entry size differs')
        if expected is not None:
            require(entry['sha256'] == expected, 'Seal entry digest differs')
        return read(base / name, entry['sha256'], binary=binary)

    def position(state, xy):
        return next(row for row in state['world_tiles']['tiles'] if row[1:3] == xy)

    intervals = {}
    for turn, (manifest_sha, proof_sha) in SOURCES.items():
        base = seals[turn]
        manifests[turn] = read(base / 'manifest.private.json', manifest_sha)
        proof = sealed(turn, f'post-retirement-follow-on-{turn}.private.json', proof_sha)
        proofs[turn] = proof
        years = [fact['calendar']['year'] for fact in proof['all_worlds']]
        require(len(years) == len(set(years)), 'Duplicate settlement within a seal')
        intervals[turn] = set(years)
        for fact, year in zip(proof['all_worlds'], years, strict=True):
            receipted, frame = fact['native_world'], fact['map_frame']
            sample = sealed(turn, receipted['source'], receipted['sha256'])
            sealed(turn, frame['source'], frame['sha256'], binary=True)
            require((sample['native_turn'], sample['year'], sample['completed_turns']) == (year - 2100, year, year - 2101), 'Settled calendar differs')
            require(sample['research_changes'] == fact['research_changes'], 'Settled research differs')
            state = sample['state']
            target = position(state, [23, 67])
            require(target == fact['measured_solar_target_native'], 'Solar target differs from sealed world')
            hud = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
            record = {'id': f'MY{year}', 'year': year,
                      'source': {'checkpoint_sha256': receipted['sha256'], 'frame_sha256': frame['sha256']},
                      'paint': hud, 'research_changes': sample['research_changes'],
                      'road_target': position(state, [21, 67]), 'solar_target': target, **state_reference(state, worlds)}
            require(settled.setdefault(year, record) == record, 'Overlapping seals disagree on settlement evidence')

    def manual(turn, stem, paint, geometry_source=None):
        files = manifests[turn]['files']
        native_name = stem + '.private.json'
        frame_name = stem + '.png'
        state = sealed(turn, native_name)
        sealed(turn, frame_name, binary=True)
        metadata = {'checkpoint_sha256': files[native_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        if geometry_source is not None:
            metadata['paint_source_sha256'] = files[geometry_source]['sha256']
        return {'id': stem, 'year': 2100 + state['native']['turn'], 'source': metadata, 'paint': paint,
                'solar_target': position(state, [23, 67]), **state_reference(state, worlds)}

    solar_menu = 'campaign-my2641-rover-solar-terraform-menu'
    solar_paint = sealed(550, solar_menu + '.elements.private.json')
    solar_rectangles = [measured('menu_bounds', 'Terraform menu', solar_paint['body'])]
    solar_rectangles += [measured(f'row-{index}', item['label'], item['bounds'])
                         for index, item in enumerate(solar_paint['rows'])]
    solar_stages = [
        manual(550, 'campaign-my2641-rover-solar-target-click', []),
        manual(550, 'campaign-my2641-rover-solar-east', []),
        manual(550, 'campaign-my2641-rover-solar-map-menu', []),
        manual(550, solar_menu, solar_rectangles, solar_menu + '.elements.private.json'),
        manual(550, 'campaign-my2641-rover-solar-order', []),
    ]

    award_file = 'pending-1645.elements.private.json'
    award = sealed(560, award_file)
    award_rectangles = [
        measured('headline', award['headline']['painted_label'], award['headline']['bounds']),
        measured('technology', award['title']['painted_label'], award['title']['bounds']),
        measured('ok', award['ok']['painted_label'], award['ok']['control_bounds']),
        measured('ok-glyph', award['ok']['painted_label'], award['ok']['bounds']),
    ]
    chooser_name = 'campaign-my2658-research-chooser'
    chooser_file = chooser_name + '.elements.private.json'
    chooser = sealed(560, chooser_file)
    chooser_rectangles = []
    for card in chooser['cards']:
        label = card['title']['painted_label']
        identity = f"card-{card['row']}-{card['column']}"
        chooser_rectangles.append(measured(identity, label, card['card_bounds']))
        chooser_rectangles.append(measured(identity + '-title', label, card['title']['bounds']))
    research_stages = [
        manual(560, 'campaign-my2658-superconductor-breakthrough', award_rectangles, award_file),
        manual(560, chooser_name, chooser_rectangles, chooser_file),
        manual(560, 'campaign-my2658-doctrine-loyalty-selected', []),
    ]

    def input_projection(row):
        return {key: row[key] for key in ('index', 'action', 'native_year', 'year', 'point', 'key') if key in row}

    wanted = {1605, 1606, 1607, 1608, 1609, 1646, 1647}
    actions = [input_projection(row) for proof in proofs.values()
               for row in proof['original_actions'] if row['index'] in wanted]
    require(len(actions) == len(wanted) and {row['index'] for row in actions} == wanted, 'Original input coverage differs')
    require(intervals[550] & intervals[560] == {2651}, 'Expected a shared T550 settlement')
    require(len(settled) == 21, 'Unexpected settled stage counts')
    route = [settled[2641]] + solar_stages + [settled[year] for year in range(2642, 2658)]
    route += research_stages + [settled[year] for year in range(2658, 2662)]
    last_three = whole['save_receipts'][-3:]
    require([entry['completed_turns'] for entry in last_three] == [540, 550, 560], 'T540, T550 and T560 Save Game receipts required')
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': {key: session[key] for key in CAMPAIGN_PROVENANCE} | {
            'intervals': {str(turn): {'seal_sha256': edge[0], 'follow_on_proof_sha256': edge[1]} for turn, edge in SOURCES.items()},
        },
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': last_three,
    }
    validate(doc)
    return doc


SOLAR_STAGES = tuple(f'campaign-my2641-rover-solar-{name}'
                     for name in ('target-click', 'east', 'map-menu', 'terraform-menu', 'order'))
RESEARCH_STAGES = tuple(f'campaign-my2658-{name}'
                        for name in ('superconductor-breakthrough', 'research-chooser', 'doctrine-loyalty-selected'))
PAINT_COUNTS = {SOLAR_STAGES[3]: 32, RESEARCH_STAGES[0]: 4, RESEARCH_STAGES[1]: 8}


def validate(doc):
    """Check normalized T560 evidence without opening private receipts."""
    intervals = {str(turn): {'seal_sha256': edge[0], 'follow_on_proof_sha256': edge[1]}
                 for turn, edge in SOURCES.items()}
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'intervals': intervals}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T560 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    order = ('MY2641', *SOLAR_STAGES, *(f'MY{y}' for y in range(2642, 2658)),
             *RESEARCH_STAGES, *(f'MY{y}' for y in range(2658, 2662)))
    require(tuple(s['id'] for s in route) == order and len(route) == 29
            and len({s['source']['frame_sha256'] for s in route}) == 29
            and len({s['source']['checkpoint_sha256'] for s in route}) == 27
            and len(worlds) == 25 and {s['world'] for s in route} == worlds.keys()
            and sum(len(s['paint']) for s in route) == 86, 'Unexpected stage, source or projection inventory')
    previous = None
    for stage in route:
        identity = stage['id']
        settled = identity.startswith('MY')
        year = int(identity[2:]) if settled else (2641 if identity in SOLAR_STAGES else 2658)
        world = worlds[stage['world']]
        native = world['native']
        modal = identity in PAINT_COUNTS
        source_keys = {'checkpoint_sha256', 'frame_sha256'}
        if modal:
            source_keys.add('paint_source_sha256')
        require(stage['source'].keys() == source_keys
                and all(SHA256.fullmatch(value) for value in stage['source'].values())
                and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and stage['year'] == year == native['turn'] + 2100, 'Invalid stage source or native boundary')
        paint = stage['paint']
        require(len(paint) == PAINT_COUNTS.get(identity, 2 if settled else 0)
                and len({item['id'] for item in paint}) == len(paint), 'Paint inventory differs')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        solar = stage['solar_target']
        require(len(solar) == 11 and solar[1:3] == [23, 67]
                and bool(solar[9] & 0x40) == (year >= 2644), 'Solar tile coordinate or installation differs')
        if settled:
            road = stage['road_target']
            require(len(road) == 11 and road[1:3] == [21, 67] and road[9] & 4, 'Settled road tile differs')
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
    require([(r['completed_turns'], r['native_turn'], r['year'], r['filename']) for r in doc['save_receipts']]
            == [(540, 541, 2641, 'TRACE540.SAV'), (550, 551, 2651, 'TRACE550.SAV'), (560, 561, 2661, 'TRACE560.SAV')]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T540, T550 or T560 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign bundle')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T560 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
