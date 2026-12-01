"""Extract the sealed original T530 continuation from owner-private receipts."""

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

MANIFEST_SHA = '7b7e3cfafa2157a95a54763c66295075fbbbc280e2c4824984e472f918fb6447'
PROOF_SHA = '0b284bf57ccaba95e5c4cd1387d48701552642abefda378fca7b30cb804f0f5f'
PRODUCTION_SHA = '21db341fdd14c799726fb970b31c4bf93f3ca1f42cec02b1d21bb878685c87be'
ARCHIVE_SHA = 'a4a2dfb7f207e6c665af1b26aa70a509a75c1f29f6350e6dc05ddc0cc2272028'


def project(root):
    campaign, saves = root / 'campaign', root / 'saves'
    seal = root / 'retirement-continuation-530-seal'
    for directory in (root, campaign, saves, seal):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    manifest = read(seal / 'manifest.private.json', MANIFEST_SHA)
    proof = read(seal / 'post-retirement-follow-on-530.private.json', PROOF_SHA)
    production = read(seal / 'post-retirement-capital-recycling-tanks-520-to-521.private.json', PRODUCTION_SHA)
    require(proof['production_separate_scope_sha256'] == PRODUCTION_SHA, 'Production proof digest differs')
    session = read(campaign / 'session.private.json')
    require(all(session[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()), 'Original session provenance differs')
    whole = verify(campaign, saves, 2631)

    def sealed(name, expected, binary=False):
        require(Path(name).name == name, 'Expected a direct seal entry')
        entry = manifest['files'][name]
        require(entry['sha256'] == expected and (seal / name).lstat().st_size == entry['bytes'], 'Seal entry digest or size differs')
        return read(seal / name, expected, binary=binary)

    worlds = {}
    settled = []
    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        receipt_hash, frame_hash = fact['checkpoint_sha256'], fact['frame_sha256']
        sample = sealed(f'my{year}.private.json', receipt_hash)
        sealed(f'my{year}-map.png', frame_hash, binary=True)
        require((sample['native_turn'], sample['year'], sample['completed_turns']) == (year - 2100, year, year - 2101), 'Settled calendar differs')
        require(sample['research_changes'] == fact['research_changes'], 'Settled research differs')
        require(next(obj for obj in sample['state']['prototype_registry'] if obj['slot'] == 140) == fact['tracked_prototype'], 'Tracked prototype differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 26) == fact['tracked_city_queue'], 'Tracked city queue differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 0) == fact['capital_queue'], 'Capital queue differs')
        hud = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
        settled.append({'id': f'MY{year}', 'year': year, 'source': {'checkpoint_sha256': receipt_hash, 'frame_sha256': frame_hash},
                        'paint': hud, 'research_changes': sample['research_changes'], **state_reference(sample['state'], worlds)})

    paint_files = {name: sealed(name, digest) for name, digest in production['geometry_and_resource_proofs'].items()}
    paint_by_stage = paint_files['campaign-520-collapse-tanks-production.elements.private.json']
    resource_paint = paint_files['campaign-520-collapse-tanks-after-resource.elements.private.json']
    before = 'campaign-520-collapse-capital-before'
    after = 'campaign-my2622-tanks-installed-capital'
    build = 'campaign-my2622-tanks-build-notice'

    def rendered(stage, frame):
        paint = []
        evidence = paint_by_stage.get(stage)
        if evidence is not None:
            require(evidence['frame_sha256'] == frame, 'Capital paint frame differs')
            labels = {'capital_title': 'Gaia’s Landing', 'change': 'CHANGE', 'hurry': 'HURRY',
                      'catalogue_card': 'Recycling Tanks', 'highlight': 'Recycling Tanks highlight'}
            for key, label in labels.items():
                if key in evidence:
                    extra = {'selected': evidence['selected']} if key == 'catalogue_card' else {}
                    paint.append(measured(key, label, evidence[key], **extra))
        if stage.endswith('hurry-quote') or stage.endswith('hurry-selected'):
            choices = paint_files[stage + '.elements.private.json']
            require(choices['frame_sha256'] == frame, 'Hurry paint frame differs')
            for index, choice in enumerate(choices['choices']):
                paint.append(measured(f'hurry-option-{index}', choice['observed_label'], choice['bounds'],
                                      selected=choice['focused']))
        if stage == build:
            notice = paint_files[stage + '.elements.private.json']
            require(notice['frame_sha256'] == frame, 'Build notice frame differs')
            paint.extend((measured('heading', 'OPERATIONS DIRECTOR', notice['heading_bounds']),
                          measured('notice', 'GAIA’S LANDING BUILDS RECYCLING TANKS', notice['build_notice_bounds'])))
            paint.extend(measured(f'notice-option-{index}', option['observed_label'], option['bounds'],
                                  selected=option['selected']) for index, option in enumerate(notice['controls']))
        if stage in (before, after):
            resources = resource_paint['before' if stage == before else 'installed']
            require(resources['frame_sha256'] == frame, 'Capital resource paint frame differs')
            for name, element in resources['elements'].items():
                if element is not None:
                    paint.append(measured(name, element['label'], element['bounds']))
        return paint

    primary_cash = production['native_resource_and_facility_sources']
    capital_route = []
    for step in production['checkpoints']:
        stem = step['source']
        native_sha, frame_sha = step['checkpoint_sha256'], step['frame_sha256']
        payload = sealed(f'{stem}.private.json', native_sha)
        sealed(f'{stem}.png', frame_sha, binary=True)
        require(payload['native']['turn'] == step['native_turn'], 'Capital native turn differs')
        require(payload['all_faction_diplomacy']['modal'] == step['native_modal'], 'Capital native modal differs')
        require(next(city for city in payload['native']['bases'] if city['runtime_id'] == 0) == step['capital'], 'Capital native base differs')
        native_proofs = {}
        if stem in primary_cash:
            digest = primary_cash[stem]
            name, = [name for name, entry in manifest['files'].items()
                     if name.endswith('.json') and entry['sha256'] == digest]
            native_proofs[name] = sealed(name, digest)
        capital_route.append({'id': stem, 'year': 2100 + payload['native']['turn'],
                              'source': {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha},
                              'paint': rendered(stem, frame_sha), 'native_capital_proofs': native_proofs,
                              **state_reference(payload, worlds)})

    riot_paint_sha = proof['creche_protest_and_riot_geometry_sha256']
    riot_paint = sealed('my2627-capital-protest-and-riot.elements.private.json', riot_paint_sha)
    require(riot_paint == proof['creche_protest_and_riot_sources'], 'Unrest paint source differs')
    riots = []
    for stem, source in riot_paint.items():
        native_sha, frame_sha = source['checkpoint_sha256'], source['frame_sha256']
        payload = sealed(f'{stem}.private.json', native_sha)
        sealed(f'{stem}.png', frame_sha, binary=True)
        paint = [measured(f'glyph-{index}', label, bounds, role='text')
                 for index, (bounds, label) in enumerate(source['glyphs'])]
        paint.extend(measured(f'control-{index}', label, bounds, role='button')
                     for index, (bounds, label) in enumerate(source['controls']))
        riots.append({'id': stem, 'year': 2100 + payload['native']['turn'],
                      'source': {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha, 'paint_bundle_sha256': riot_paint_sha},
                      'paint': paint, **state_reference(payload, worlds)})
    require(len(settled) == len(capital_route) == 11 and len(riots) == 2, 'Unexpected original stage counts')

    def input_projection(row):
        return {key: row[key] for key in ('index', 'action', 'native_year', 'year', 'point', 'key') if key in row}

    actions = [input_projection(row) for row in production['original_control_actions']
               if row['action'] in ('click', 'key', 'turn-complete')]
    actions += [input_projection(row) for row in proof['original_actions']
                if row['action'] == 'click' and row.get('native_year') == 2627]
    receipt = whole['save_receipts']
    last_two = receipt[-2:]
    require([entry['completed_turns'] for entry in last_two] == [520, 530], 'T520 and T530 Save Game receipts required')
    route = settled[:1] + capital_route + settled[1:6] + riots + settled[6:]
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': {key: session[key] for key in CAMPAIGN_PROVENANCE} | {
            'follow_on_proof_sha256': PROOF_SHA, 'production_proof_sha256': PRODUCTION_SHA, 'seal_sha256': MANIFEST_SHA,
        },
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': last_two,
    }
    validate(doc)
    return doc


RIOT_PAINT_SHA = '35e12ebd64ba78fac4bde219350dc13fbbf800223cf60c4a648872068deb0252'


def validate(doc):
    """Check normalized T530 evidence without reading any private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'follow_on_proof_sha256': PROOF_SHA, 'production_proof_sha256': PRODUCTION_SHA,
                'seal_sha256': MANIFEST_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T530 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(len(route) == len({s['id'] for s in route}) == 24
            and len({s['source']['frame_sha256'] for s in route}) == 24
            and len({s['source']['checkpoint_sha256'] for s in route}) == 20
            and len(worlds) == 17 and {s['world'] for s in route} == worlds.keys(),
            'Unexpected stage, source or projection inventory')
    require([s['id'] for s in route if 'research_changes' in s] == [f'MY{y}' for y in range(2621, 2632)]
            and [s['year'] for s in route] == [2621] * 10 + [2622] * 3 + list(range(2623, 2627))
            + [2627] * 3 + list(range(2628, 2632))
            and [s['id'] for s in route[17:19]] ==
            ['campaign-my2627-gaia-creche-protest', 'campaign-my2627-gaia-drone-riots'], 'Unexpected stage order')
    previous = None
    for index, stage in enumerate(route):
        world = worlds[stage['world']]
        native = world['native']
        modal = index in (1, 3, 4, 6, 7, 10, 17, 18)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if index in (17, 18):
            keys.add('paint_bundle_sha256')
            require(stage['source'].get('paint_bundle_sha256') == RIOT_PAINT_SHA, 'Unrest paint source differs')
        require(stage['source'].keys() == keys
                and all(SHA256.fullmatch(value) for value in stage['source'].values())
                and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and stage['year'] == 2100 + native['turn'], 'Invalid stage source or native boundary')
        paint = stage['paint']
        require(len({element['id'] for element in paint}) == len(paint), 'Duplicate paint element')
        for element in paint:
            row(element['id'], element['label'], element['bounds'])
            require('selected' not in element or type(element['selected']) is bool, 'Invalid measured selection')
        for proof in stage.get('native_capital_proofs', {}).values():
            capital, = [b for b in native['bases'] if b['runtime_id'] == 0]
            require((proof['checkpoint_sha256'], proof['frame_sha256'], proof['native_turn'], proof['year'])
                    == (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'],
                        native['turn'], stage['year'])
                    and proof['base'] == capital
                    and proof['faction_energy'] == {p: rel['energy'] for p, rel in world['relationships'].items()},
                    'Capital proof differs from stage readback')
        if 'research_changes' in stage:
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
            == [(520, 521, 2621, 'TRACE520.SAV'), (530, 531, 2631, 'TRACE530.SAV')]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T520 or T530 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign bundle')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T530 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
