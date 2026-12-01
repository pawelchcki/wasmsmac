"""Extract the sealed original T760–T770 campaign episode."""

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
from state_trace.post_retirement_t730_extract import cropped_ok, source_matches
from state_trace.post_retirement_t740_extract import market_witness, validate_market
from state_trace.post_retirement_t750_extract import validate_project

MANIFEST_SHA = 'ff44d20db1ef67ab314c11a2701209a2e639107787883312258d392f953654ea'
FOLLOW_ON_SHA = '3c6dcd788345ad933e84e9115e3a735095404a7521f256466526ec73f4e50ee9'
START = 'campaign-my2861-t760-verified-map'
EPIDEMIC = 'campaign-my2870-manufacturing-warrens-epidemic'
ACK = EPIDEMIC + '-acknowledged'
VERIFIED = 'campaign-my2871-t770-verified-map'
NAMED = {EPIDEMIC: (770, 1, 124), ACK: (770, 0, 121), VERIFIED: (771, 0, 122)}
ORDER = (*(f'MY{y}' for y in range(2861, 2870)), EPIDEMIC, ACK, 'MY2870', 'MY2871', VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (760, 761, 2861, 235316, '269d0a35107da93c82bad09010ad4ce3193918cb8d371a73ced56b54b76c7351'),
    (770, 771, 2871, 236148, '96a900fd77ff7b6bac027a9753227aa3bf61209c3f47ee4b89446e3f7cb28125'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTION = {'index': 2279, 'action': 'click', 'point': [511, 432], 'native_year': 2870}
OK = [182, 422, 840, 442]
LINES = (
    ('Prometheus Virus epidemic breaks out at Manufacturing Warrens!', [389, 293, 837, 308]),
    ('All bases within 3 squares of Manufacturing Warrens affected,', [388, 313, 810, 328]),
    ('except those with Hospitals or other advanced medical facilities!', [389, 333, 833, 348]),
    ('(Radius of effect equals half base’s population).', [389, 353, 717, 368]),
)
CHANGES = (
    (20, 'Fort Superiority', (24, 28), 8, 7),
    (23, 'Social Engineering Den', (29, 9), 6, 3),
    (29, 'Manufacturing Warrens', (29, 13), 6, 3),
    (34, 'Paradise Swarming', (4, 10), 6, 7),
    (39, 'Great Clustering', (33, 13), 7, 3),
    (42, 'Plex Anthill', (25, 13), 7, 4),
)
MARKET = (EPIDEMIC, VERIFIED)
LABELS = {'68': 'Organic Superlubricant', '88': 'Transcendent Thought'}


def validate_city_context(rows, before, during):
    """Match every direct city comparison to its native before and during rows."""
    old = {b['runtime_id']: b for b in before['bases']}
    current = {b['runtime_id']: b for b in during['bases']}
    require(len(rows) == len(old) == len(current) == 46 and old.keys() == current.keys(),
            'Epidemic native city roster differs')
    seen = set()
    changed = []
    for entry in rows:
        base = entry['native_base']
        slot = base['runtime_id']
        require(slot not in seen and base == current[slot] and entry['previous_settled_base'] == old[slot]
                and (base['owner'], base['x'], base['y']) == (old[slot]['owner'], old[slot]['x'], old[slot]['y']),
                'Epidemic native city comparison differs')
        name = entry['original_name']
        facilities = entry['installed_facility_ids']
        require(isinstance(name, str) and name and isinstance(facilities, list)
                and all(type(value) is int and value > 0 for value in facilities)
                and len(set(facilities)) == len(facilities), 'Epidemic name or installed facility readback differs')
        seen.add(slot)
        if old[slot]['population'] != base['population']:
            changed.append((slot, name, (base['x'], base['y']), old[slot]['population'], base['population']))
    require(sorted(changed) == list(CHANGES), 'Observed epidemic population comparison differs')


def validate_recon(stage, world):
    actors = stage['recon_speeders']
    require(stage['native_selection'] == {'mode': 0, 'selected_native_slot': -1}
            and [(a['runtime_id'], a['owner'], a['prototype_id'], a['home_base_id'], a['x'], a['y']) for a in actors]
            == [(55, 1, 64, 45, 6, 38), (80, 1, 64, 45, 4, 38)]
            and all(a['prototype_name'] == 'Recon Speeder' and a['order_code'] == 2
                    and {k: v for k, v in a.items() if k != 'home_base_id'} in world['native']['units'] for a in actors),
            'Direct Recon Speeder identity, home or selection differs')


def validate_research_point(point, stage, native):
    require((point['native_turn'], point['year'], point['sha256'])
            == (native['turn'], stage['year'], stage['source']['checkpoint_sha256'])
            and point['all_seven'] == [
                {'owner': p['id'], 'alive': p['alive'], 'selected_target': p['research_target'],
                 'accumulated': p['research_accumulated'],
                 'observed_acquisitions': stage['research_changes'][str(p['id'])]['acquired']}
                for p in native['players']], 'Direct annual original research differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T770 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-770.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T770 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2861, 2872)}, 'Unexpected T770 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    current = stages[EPIDEMIC]
    paint = witness(EPIDEMIC, 'ocr-lines', checkpoint=False)
    recorded = [(p['label'], p['bounds']) for p in paint['lines']]
    require(paint['size'] == [1024, 768] and all(line in recorded for line in LINES),
            'Original epidemic report lines differ')
    current['paint'] = [row(f'line-{i}', text, bounds) for i, (text, bounds) in enumerate(LINES)]
    pending_name = 'pending-2278.ocr.private.json'
    pending_frame = 'pending-2278.png'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files[pending_frame]['sha256']
            and [OK, 'OK'] in pending['measured_controls'], 'Measured epidemic OK differs')
    digest = cropped_ok(sealed(EPIDEMIC + '.png', binary=True), sealed(pending_frame, binary=True), OK)
    current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                             control_frame_sha256=files[pending_frame]['sha256'])
    current['paint'].append(row('ok', 'OK', OK) | {'crop_rgb_sha256': digest})
    comparison = witness(EPIDEMIC, 'native-city-context')
    require(comparison['native_turn'] == 770
            and comparison['previous_settled_sha256'] == stages['MY2869']['source']['checkpoint_sha256']
            and comparison['ok_bounds'] == OK and comparison['input_point'] == ACTION['point'],
            'Original epidemic city context source differs')
    fields = ('native_base', 'previous_settled_base', 'original_name', 'installed_facility_ids')
    current['city_context'] = [{key: entry[key] for key in fields} for entry in comparison['cities']]
    validate_city_context(current['city_context'], raw['MY2869']['native'], raw[EPIDEMIC]['native'])

    research_name = 'research-observed-my2861-my2871.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2861, 2871)
            and research['executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2861, 2872)), 'Original annual research receipt differs')
    for point in research['points']:
        year = point['year']
        identity = f'MY{year}'
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[identity], raw[identity]['native'])
    research_source = {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}

    for identity in MARKET:
        current = stages[identity]
        data = witness(identity, 'market-campaign')
        current['market_witness'] = market_witness(data, current, worlds[current['world']])
    current = stages['MY2871']
    data = witness('MY2871', 'supercollider-campaign', stem='my2871')
    require((data['native_turn'], data['year']) == (771, 2871), 'Original Supercollider clock differs')
    current['project_registry'] = {key: data[key] for key in (
        'project_name', 'project_location_slot', 'raw_location_slots', 'project_city_queues')}

    current = stages[VERIFIED]
    state = raw[VERIFIED]
    colony = witness(VERIFIED, 'colony-route')
    require((colony['native_turn'], colony['year']) == (771, 2871) and colony['viewport_size'] == [1024, 768]
            and colony['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and colony['session_sha256'] == SESSION_SHA and colony['selection'] == state['active_selection'],
            'Verified T770 colony route differs')
    grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
    require(all(t == grid[t['x'], t['y']] for t in colony['native_tiles']), 'Scoped native map tile differs')
    current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                  for key, value in colony['camera'].items()},
                   native_selection=colony['selection'], scoped_tiles=colony['native_tiles'],
                   recon_speeders=[u for u in colony['gaian_actors_with_original_home'] if u['prototype_id'] == 64],
                   paint=colony['paint'])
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
            anchor = {'id': START, 'year': 2861, 'source': source, 'native': {'turn': state['native']['turn']}}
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

    wanted = {ACTION['index']}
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
           'market_anchors': [opening], 'research_source': research_source}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T770 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T770 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T770 route or world inventory')
    require(doc['original_inputs'] == [ACTION]
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T770 input or save receipts differ')
    stages = {s['id']: s for s in route}
    extra_keys = {
        EPIDEMIC: {'ocr-lines_sha256', 'control_source_sha256', 'control_frame_sha256',
                   'native-city-context_sha256'},
        'MY2871': {'supercollider-campaign_sha256'},
        VERIFIED: {'terminal_source_sha256', 'colony-route_sha256'},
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
        if identity == 'MY2871':
            keys.add('supercollider-campaign_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': unit_count}
                and (len(native['bases']), len(native['units'])) == (46, unit_count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {(city['x'], city['y']) for city in native['bases'] if city['owner'] == 1} == {(0, 38), (4, 38)}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T770 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T770 element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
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
        if identity == 'MY2871':
            validate_project(stage['project_registry'], world, (8, 164, 83))

    def at(identity):
        return worlds[stages[identity]['world']]

    (opening,) = doc['market_anchors']
    require(opening['id'] == START and opening['year'] == 2861 and opening['native'] == {'turn': 761}
            and opening['source'].keys() == {
                'checkpoint_sha256', 'frame_sha256', 'market-campaign_sha256', 'terminal_source_sha256'}
            and all(SHA256.fullmatch(value) for value in opening['source'].values()), 'Opening market source differs')
    validate_market(opening['market_witness'], at('MY2861'))
    epidemic = stages[EPIDEMIC]
    validate_city_context(epidemic['city_context'], at('MY2869')['native'], at(EPIDEMIC)['native'])
    require([(r['label'], r['bounds']) for r in epidemic['paint'][:-1]] == list(LINES)
            and epidemic['paint'][-1]['id'] == 'ok' and epidemic['paint'][-1]['label'] == 'OK'
            and epidemic['paint'][-1]['bounds'] == OK
            and SHA256.fullmatch(epidemic['paint'][-1]['crop_rgb_sha256']), 'Original epidemic report or OK differs')
    require(not stages[ACK]['paint'], 'Unmeasured acknowledged-stage paint')
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')
    for identity in ('MY2871', VERIFIED):
        native = at(identity)['native']
        require(len(native['units']) == 122
                and [(p['research_target'], p['research_accumulated']) for p in native['players'][:2]]
                == [(68, 78), (88, 1922)], 'Final T770 census or research differs')
    validate_project(stages['MY2871']['project_registry'], at(VERIFIED), (8, 164, 83))
    validate_recon(stages[VERIFIED], at(VERIFIED))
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T770 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T770 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
