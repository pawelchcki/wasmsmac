"""Project the sealed original T660–T670 solar intake and perihelion observations."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured


ARCHIVE_SHA = '32ff360da32ff0aeab69cbd07aca221be28f97c06ee86ad08533de19f1010fc2'
MANIFEST_SHA = '5a26812fd7c1dcd0df1d2fd4f972af79e458281c0e7d4f46d0a3b1987735f7ea'
FOLLOW_ON_SHA = 'cef26c352bece6c606f6541372b2b24e254b5fe26f0e5ee3653cf3c7a0ea5f39'
SOLAR = 'campaign-my2761-third-solar-flare-announcement'
PERIHELION = 'campaign-my2770-second-hercules-perihelion-receded'
ACKNOWLEDGED = 'campaign-my2770-second-hercules-perihelion-acknowledged'
FINAL_NATIVE = 'campaign-my2771-t670-verified-map'


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T670 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        source = root / name
        require(source.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(source, entry['sha256'], binary=binary)

    follow_on_file = 'post-retirement-follow-on-670.private.json'
    require(files[follow_on_file]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T670 follow-on receipt')
    proof = sealed(follow_on_file)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, settled = {}, {}

    def solar(stem, source, state):
        filename = stem + '.solar-flare.private.json'
        witness = sealed(filename)
        require(witness['frame_sha256'] == source['frame_sha256']
                and witness['checkpoint_sha256'] == source['checkpoint_sha256'], 'Original solar source differs')
        require(witness['native_treasuries'] == {key: value['energy'] for key, value in
                                                state['all_faction_diplomacy']['relationships'].items()},
                'Original solar treasuries differ')
        source['solar_source_sha256'] = files[filename]['sha256']
        return {key: witness[key] for key in ('stored_flare_word', 'native_treasuries', 'city_stored_intakes')}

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
        payload = record['state']
        paint = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        source = {'checkpoint_sha256': state['sha256'], 'frame_sha256': frame['sha256'], 'paint_source_sha256': FOLLOW_ON_SHA}
        stage = {'id': f'MY{year}', 'year': year, 'source': source, 'paint': paint,
                 'research_changes': fact['research_changes'], **state_reference(payload, worlds)}
        if year in (2762, 2763):
            stage['solar_witness'] = solar(f'my{year}', source, payload)
        settled[year] = stage

    def special(stem, year, use_paint):
        state_name, frame_name = stem + '.private.json', stem + '.png'
        state = sealed(state_name)
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        paint = []
        if use_paint:
            witness = stem + '.planetologist-elements.private.json'
            sample = sealed(witness)
            require(sample['frame_sha256'] == source['frame_sha256'], 'Measured original notice frame differs')
            paint = sample['elements']
            source['paint_source_sha256'] = files[witness]['sha256']
        stage = {'id': stem, 'year': year, 'source': source, 'paint': paint, **state_reference(state, worlds)}
        if stem == SOLAR:
            stage['solar_witness'] = solar(stem, source, state)
        return stage

    route = [special(SOLAR, 2761, True)] + [settled[year] for year in range(2761, 2770)]
    route.extend([special(PERIHELION, 2770, True), special(ACKNOWLEDGED, 2770, False), settled[2770], settled[2771]])
    saved_witness_file = FINAL_NATIVE + '.late-gaian-city.private.json'
    saved_witness = sealed(saved_witness_file)
    settled_state = sealed('my2771.private.json')['state']
    native_observation = sealed(FINAL_NATIVE + '.private.json')
    sealed(FINAL_NATIVE + '.png', binary=True)
    require(saved_witness['checkpoint_sha256'] == files[FINAL_NATIVE + '.private.json']['sha256']
            and saved_witness['frame_sha256'] == files[FINAL_NATIVE + '.png']['sha256']
            and saved_witness['base'] in settled_state['native']['bases']
            and saved_witness['base'] in native_observation['native']['bases'], 'Original defended city witness differs')
    route[-1]['source']['defense_witness_sha256'] = files[saved_witness_file]['sha256']
    route[-1]['fortified_city'] = {key: saved_witness[key] for key in ('base', 'installed_facility_ids', 'labels')}
    action, = [entry for entry in proof['original_actions'] if entry['index'] == 2000]
    original_inputs = [{key: action[key] for key in ('index', 'action', 'native_year', 'point')}]
    saves = []
    for turn in (660, 670):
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
        'route': route, 'worlds': worlds, 'original_inputs': original_inputs, 'save_receipts': saves,
    }
    validate(doc)
    return doc


SOLAR_EDGES = {
    SOLAR: (1, {1: 3, 2: 118, 7: 41}),
    'MY2762': (2, {1: 9, 2: 118, 7: 41}),
    'MY2763': (0, {1: 3, 2: 369, 7: 132}),
}
ACK = {'index': 2000, 'action': 'click', 'native_year': 2770, 'point': [511, 432]}
OK_BOUNDS = [182, 422, 840, 442]


def validate(doc):
    """Check normalized T670 evidence without opening private receipts."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'T670 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    order = (SOLAR, *(f'MY{y}' for y in range(2761, 2770)), PERIHELION, ACKNOWLEDGED, 'MY2770', 'MY2771')
    require(tuple(s['id'] for s in route) == order and len(route) == 14
            and all(len({s['source'][key] for s in route}) == 14 for key in ('checkpoint_sha256', 'frame_sha256'))
            and len(worlds) == 13 and {s['world'] for s in route} == worlds.keys()
            and sum(len(s['paint']) for s in route) == 30, 'Unexpected T670 stage or evidence inventory')
    require(route[11]['world'] == route[12]['world'] and doc['original_inputs'] == [ACK],
            'Original perihelion acknowledgment or return differs')
    previous = None
    solar_sites = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        year = int(identity[2:]) if settled else (2761 if identity == SOLAR else 2770)
        modal = identity in (SOLAR, PERIHELION)
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if settled or modal:
            keys.add('paint_source_sha256')
        if identity in SOLAR_EDGES:
            keys.add('solar_source_sha256')
        if identity == 'MY2771':
            keys.add('defense_witness_sha256')
        require(stage['year'] == year == native['turn'] + 2100
                and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T670 stage, source or native boundary')
        paint = stage['paint']
        require(len(paint) == (4 if modal else 2 if settled else 0)
                and len({p['id'] for p in paint}) == len(paint), 'Paint inventory differs')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if modal:
            require(paint[-1] == {'id': 'ok', 'label': 'OK', 'bounds': OK_BOUNDS,
                                  'measurement': 'painted-control'}, 'Original notice control differs')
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
        if identity in SOLAR_EDGES:
            witness = stage['solar_witness']
            intakes = witness['city_stored_intakes']
            refs = {(r['slot'], r['owner'], *r['tile']) for r in intakes}
            sites = {(r['owner'], *r['tile']) for r in intakes}
            totals = Counter()
            for item in intakes:
                intake = item['intake']
                require(intake.keys() == {'nutrients', 'minerals', 'energy'}
                        and all(type(value) is int for value in intake.values()), 'Invalid native city intake')
                totals[item['owner']] += intake['energy']
            word, energy = SOLAR_EDGES[identity]
            require(len(intakes) == len(refs) == len(sites) == 46
                    and refs == {(b['runtime_id'], b['owner'], b['x'], b['y']) for b in native['bases']}
                    and (solar_sites is None or sites == solar_sites)
                    and witness['stored_flare_word'] == word and totals == energy
                    and witness['native_treasuries']
                    == {key: value['energy'] for key, value in world['relationships'].items()},
                    'Direct Solar Flares word, city identity or energy differs')
            solar_sites = sites
        else:
            require('solar_witness' not in stage, 'Unmeasured Solar Flares witness')
    defense = route[-1]['fortified_city']
    city = defense['base']
    require(city in worlds[route[-1]['world']]['native']['bases']
            and (city['runtime_id'], city['owner'], city['x'], city['y'], city['population']) == (45, 1, 0, 38, 6)
            and defense['installed_facility_ids'] == [1, 3, 4, 6, 7]
            and defense['labels']['4'] == 'Perimeter Defense', 'Original T670 city witness differs')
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
            == [(660, 661, 2761), (670, 671, 2771)]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T660 or T670 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T670 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T670 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
