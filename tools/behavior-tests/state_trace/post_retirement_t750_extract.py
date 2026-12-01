"""Extract the sealed original T740–T750 campaign episode."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t730_extract import source_matches
from state_trace.post_retirement_t740_extract import market_witness, validate_market

MANIFEST_SHA = '068a1a93df05e971d518677c5b4c6484604bf30f52aa651cb13562de0a245522'
FOLLOW_ON_SHA = '23ffcfb644c692305bcddad9170da663236784c20f3bbb4dbf3073a6263136a3'
START = 'campaign-my2841-t740-verified-map'
SECRETS = 'campaign-my2843-hive-secrets-of-the-manifolds'
COMPLETE = 'campaign-my2844-hive-supercollider-completion'
RECEDED = 'campaign-my2850-third-hercules-perihelion-receded'
VERIFIED = 'campaign-my2851-t750-verified-map'
NAMED = {
    SECRETS: (742, 1, 84), SECRETS + '-acknowledged': (743, 0, 81),
    COMPLETE: (743, 1, 81), COMPLETE + '-acknowledged': (744, 0, 81),
    RECEDED: (750, 1, 91), RECEDED + '-acknowledged': (750, 0, 89), VERIFIED: (751, 0, 92),
}
ORDER = ('MY2841', 'MY2842', SECRETS, SECRETS + '-acknowledged', 'MY2843', COMPLETE,
         COMPLETE + '-acknowledged', *(f'MY{y}' for y in range(2844, 2850)),
         RECEDED, RECEDED + '-acknowledged', 'MY2850', 'MY2851', VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (740, 741, 2841, 234276, 'c007cde168f11ed16a9684ab3a6f238ada720210478d75811796531e008de1a9'),
    (750, 751, 2851, 234588, '3723abee7f04628b9fc939eca685f591e680226b4af739b8ddd90eee0300f12b'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTIONS = (
    (2214, 2843, [511, 352], SECRETS, [181, 342, 841, 362]),
    (2218, 2844, [511, 452], COMPLETE, [182, 442, 840, 462]),
    (2232, 2850, [511, 432], RECEDED, [182, 422, 840, 442]),
)
LINES = {
    SECRETS: (
        ('SECRETS OF THE MANIFOLDS', [407, 266, 612, 276]),
        ('Hive researchers have discovered the Secrets of the Manifolds! The discovery has stimulated a',
         [182, 293, 842, 308]),
        ('burst of Hive research', [182, 313, 333, 325]),
    ),
    COMPLETE: (
        ('OPERATIONS DIRECTOR', [428, 252, 592, 276]), ('God does not play dice.', [399, 293, 565, 308]),
        ('— Albert Einstein, Datalinks', [428, 333, 615, 347]),
        ('Proletarian Knot (Hive} builds The Supercollider.', [389, 413, 722, 428]),
    ),
}
MARKET = (SECRETS, 'MY2843', COMPLETE, 'MY2844', RECEDED, VERIFIED)
PROJECTS = {
    SECRETS: (-1, -82, 192), 'MY2843': (-1, -82, 192), COMPLETE: (8, -82, 1),
    'MY2844': (8, 162, 1), RECEDED: (8, 162, 17), 'MY2851': (8, 147, 36),
}


def validate_project(witness, world, expected):
    installed, project, stock = expected
    q, = witness['project_city_queues']
    require(witness['project_name'] == 'The Supercollider'
            and len(witness['raw_location_slots']) == 64
            and witness['raw_location_slots'][12] == witness['project_location_slot'] == installed
            and q in world['queues']
            and (q['base_slot'], q['owner'], q['tile'], q['project'], q['minerals']) == (8, 2, [31, 1], project, stock),
            'Observed Supercollider queue or registry differs')


def validate_recon(stage, world):
    actors = stage['recon_speeders']
    require(stage['native_selection'] == {'mode': 1, 'selected_native_slot': 91}
            and [(a['runtime_id'], a['owner'], a['prototype_id'], a['home_base_id'], a['x'], a['y']) for a in actors]
            == [(57, 1, 64, 45, 6, 38), (91, 1, 64, 45, 4, 38)]
            and actors[0]['order_code'] == 2
            and all(a['prototype_name'] == 'Recon Speeder'
                    and {k: v for k, v in a.items() if k != 'home_base_id'} in world['native']['units'] for a in actors),
            'Direct Recon Speeder identity, home or selection differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T750 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-750.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T750 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, checkpoint=True):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data['frame_sha256'] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        if checkpoint:
            source_matches(data, current)
        current['source'][f'{suffix}_sha256'] = files[name]['sha256']
        return data

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{y}' for y in range(2841, 2852)}, 'Unexpected T750 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    for identity, suffix, action in ((SECRETS, 'secrets-notice-elements', ACTIONS[0]),
                                      (COMPLETE, 'completion-control', ACTIONS[1])):
        data = witness(identity, 'ocr-lines', checkpoint=False)
        observed = [(item['label'], item['bounds']) for item in data['lines']]
        require(data['size'] == [1024, 768] and all(line in observed for line in LINES[identity]),
                'Original measured notice OCR differs')
        control = witness(identity, suffix)
        require(control['observed_ok_bounds'] == action[-1] and control['input_point'] == action[2]
                and control['size'] == [1024, 768], 'Measured original notice OK differs')
        stages[identity]['paint'] = [row(f'line-{i}', text, bounds) for i, (text, bounds) in enumerate(LINES[identity])]
        stages[identity]['paint'].append(row('ok', 'OK', action[-1]))
    planet = witness(RECEDED, 'planetologist-elements', checkpoint=False)
    require(planet['size'] == [1024, 768], 'Original Hercules viewport differs')
    stages[RECEDED]['paint'] = planet['elements']
    for identity in MARKET:
        current = stages[identity]
        data = witness(identity, 'market-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        current['market_witness'] = market_witness(data, current, worlds[current['world']])
    for identity, expected in PROJECTS.items():
        current = stages[identity]
        data = witness(identity, 'supercollider-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        require((data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original Supercollider clock differs')
        project_readback = {key: data[key] for key in ('project_name', 'project_location_slot', 'raw_location_slots',
                                                       'project_city_queues')}
        validate_project(project_readback, worlds[current['world']], expected)
        current['project_registry'] = project_readback

    current = stages[VERIFIED]
    state = raw[VERIFIED]
    colony = witness(VERIFIED, 'colony-route')
    require((colony['native_turn'], colony['year']) == (751, 2851) and colony['viewport_size'] == [1024, 768]
            and colony['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and colony['session_sha256'] == SESSION_SHA and colony['selection'] == state['active_selection'],
            'Verified T750 colony route differs')
    grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
    require(all(t == grid[t['x'], t['y']] for t in colony['native_tiles']), 'Scoped native map tile differs')
    current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                  for key, value in colony['camera'].items()},
                   native_selection=colony['selection'], scoped_tiles=colony['native_tiles'],
                   recon_speeders=[u for u in colony['gaian_actors_with_original_home'] if u['prototype_id'] == 64],
                   paint=colony['paint'])
    city = witness(VERIFIED, 'late-gaian-city')
    require((city['native_turn'], city['year']) == (751, 2851)
            and city['base'] in state['native']['bases']
            and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                          state['all_faction_diplomacy']['relationships'].items()},
            'Original final Oak city witness differs')
    current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}
    for identity in (START, VERIFIED):
        name = identity + '.terminal.private.json'
        terminal = sealed(name)
        if identity == VERIFIED:
            anchor, state = current, raw[VERIFIED]
        else:
            native_name, frame_name = START + '.private.json', START + '.png'
            state = sealed(native_name)
            sealed(frame_name, binary=True)
            source = {'checkpoint_sha256': files[native_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
            anchor = {'id': START, 'year': 2841, 'source': source, 'native': {'turn': state['native']['turn']}}
            receipt = START + '.market-campaign.private.json'
            opening_world = {'native': state['native'], 'relationships': state['all_faction_diplomacy']['relationships']}
            anchor['market_witness'] = market_witness(sealed(receipt), anchor, opening_world)
            source['market-campaign_sha256'] = files[receipt]['sha256']
        require('context' in terminal and terminal['world'] == state
                and terminal['native_checkpoint_sha256'] == anchor['source']['checkpoint_sha256']
                and terminal['frame_sha256'] == anchor['source']['frame_sha256']
                and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
                'Direct original terminal differs')
        anchor['source']['terminal_source_sha256'] = files[name]['sha256']
        if identity == START:
            opening = anchor

    wanted = {entry[0] for entry in ACTIONS}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions, 'save_receipts': saves,
           'market_anchors': [opening]}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T750 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T750 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T750 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, _, _ in ACTIONS]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T750 inputs or save receipts differ')
    stages = {s['id']: s for s in route}
    for _, _, (x, y), identity, expected in ACTIONS:
        bounds, = [p['bounds'] for p in stages[identity]['paint'] if p['id'] == 'ok' and p['label'] == 'OK']
        require(bounds == expected and bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3],
                'Actual T750 input misses measured control')
    extra_keys = {
        SECRETS: {'ocr-lines_sha256', 'secrets-notice-elements_sha256'},
        COMPLETE: {'ocr-lines_sha256', 'completion-control_sha256'},
        RECEDED: {'planetologist-elements_sha256'},
        VERIFIED: {'terminal_source_sha256', 'colony-route_sha256', 'late-gaian-city_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, unit_count = (int(identity[2:]) - 2100, 0, len(native['units'])) if settled else NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        if identity in MARKET:
            keys.add('market-campaign_sha256')
        if identity in PROJECTS:
            keys.add('supercollider-campaign_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': unit_count}
                and (len(native['bases']), len(native['units'])) == (46, unit_count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {(city['x'], city['y']) for city in native['bases'] if city['owner'] == 1} == {(0, 38), (4, 38)}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T750 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T750 element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if identity in LINES:
            require([(p['label'], p['bounds']) for p in paint[:-1]] == list(LINES[identity]),
                    'Original measured notice OCR differs')
        if settled:
            require({(p['id'], p['label']) for p in paint} == {
                ('mission-year', f"MISSION YEAR {stage['year']}"), ('turn-complete', 'TURN COMPLETE')},
                'Original settled HUD differs')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(p['id']) for p in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(p['id']): {
                    'acquired': sorted(set(p['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': p['research_target'],
                } for p, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players
        if identity in MARKET:
            validate_market(stage['market_witness'], world)
        if identity in PROJECTS:
            validate_project(stage['project_registry'], world, PROJECTS[identity])

    def at(identity):
        return worlds[stages[identity]['world']]

    (opening,) = doc['market_anchors']
    require(opening['id'] == START and opening['year'] == 2841 and opening['native'] == {'turn': 741}
            and opening['source'].keys() == {
                'checkpoint_sha256', 'frame_sha256', 'market-campaign_sha256', 'terminal_source_sha256'}
            and all(SHA256.fullmatch(value) for value in opening['source'].values()), 'Opening market source differs')
    validate_market(opening['market_witness'], at('MY2841'))
    for identity, target, labs, owns84, owns86 in (
        ('MY2842', 84, 859, False, False), (SECRETS, -1, 1518, True, False),
        (SECRETS + '-acknowledged', 56, 222, True, True), ('MY2843', 56, 222, True, True),
    ):
        player = at(identity)['native']['players'][1]
        owned = player['owned_tech_ids']
        require((player['research_target'], player['research_accumulated'], 84 in owned, 86 in owned)
                == (target, labs, owns84, owns86), 'Hive Secrets research boundary differs')
    for identity, tech in (('MY2845', 56), ('MY2847', 88)):
        require(tech in stages[identity]['research_changes']['2']['acquired'], 'Observed Hive acquisition differs')
    final = stages[VERIFIED]
    hive = at(VERIFIED)['native']['players'][1]
    require((hive['research_target'], hive['research_accumulated']) == (88, 1332)
            and 88 in hive['owned_tech_ids'], 'Final Hive research differs')
    require([p['label'] for p in stages[RECEDED]['paint']] == [
        'CHIEF PLANETOLOGIST', 'HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD',
        'RETURN TO NORMAL LEVELS.', 'OK'], 'Measured Hercules notice differs')
    validate_project(stages['MY2851']['project_registry'], at(VERIFIED), PROJECTS['MY2851'])
    validate_recon(final, at(VERIFIED))
    oak = final['city_witness']
    require(oak['base'] in at(VERIFIED)['native']['bases']
            and (oak['base']['owner'], oak['base']['x'], oak['base']['y'], oak['base']['population']) == (1, 4, 38, 7)
            and oak['installed_facility_ids'] == [3], 'Final Oak native witness differs')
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T750 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T750 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
