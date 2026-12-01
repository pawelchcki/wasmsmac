"""Extract the sealed original T780–T790 birth and menu observations."""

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
from state_trace.post_retirement_t770_extract import validate_research_point

MANIFEST_SHA = 'd2dfe19fc1d08b2cebbaee10574121b613972364968cd4b915b5eccade689c45'
FOLLOW_ON_SHA = '9f2535188e5bc83ce18fdb42931babaa7b3dd574a10a8a552bd34d08b8e67935'
PREBIRTH = 'campaign-my2885-fungicidal-fusion-former-prebirth'
PREFIX = 'campaign-my2886-fungicidal-fusion-former-'
BORN, MAIN_MENU, TERRAFORM, CLOSED = (PREFIX + s for s in ('born-map', 'main-menu', 'terraform', 'terraform-closed'))
EPIDEMIC = 'campaign-my2887-great-clustering-epidemic'
VERIFIED = 'campaign-my2891-t790-verified-map'
NAMED = {
    PREBIRTH: (785, 0, 141), BORN: (786, 0, 142), MAIN_MENU: (786, 0, 142), TERRAFORM: (786, 1, 142),
    CLOSED: (786, 0, 142), EPIDEMIC: (787, 1, 144), VERIFIED: (791, 0, 148),
}
ORDER = (*(f'MY{y}' for y in range(2881, 2886)), PREBIRTH, 'MY2886', BORN, MAIN_MENU, TERRAFORM, CLOSED,
         EPIDEMIC, *(f'MY{y}' for y in range(2887, 2892)), VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (780, 781, 2881, 236720, 'c34c859b8a03e2f55c74838bc8f3416d7f1b8212bf18fdb753ef5ab51ab42f5d'),
    (790, 791, 2891, 237500, 'febaffe1d18e70de2ac6aeaf4fc06823a2905d4b12aaa0f07a6997e1f8b9a72e'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
LABELS = {'77': 'Orbital Spaceflight', '88': 'Transcendent Thought'}
INPUTS = [
    {'index': 2336, 'action': 'click', 'point': [60, 539], 'native_year': 2886},
    {'index': 2337, 'action': 'click', 'point': [27, 447], 'native_year': 2886},
    {'index': 2338, 'action': 'key', 'key': 'Escape', 'native_year': 2886},
    {'index': 2341, 'action': 'click', 'point': [511, 432], 'native_year': 2887},
]
LINKS = [(2336, BORN, 'map-menu'), (2337, MAIN_MENU, 'header-5'), (2341, EPIDEMIC, 'ok')]
HUD = (
    ('Fungicidal Fusion', [22, 642, 117, 653]), ('Formers', [48, 656, 94, 665]),
    ('(0-1-2*2, Fungicidal)', [17, 670, 127, 681]), ('Children of Earth', [15, 684, 105, 693]),
    ('Moves: 2', [15, 698, 61, 707]), ('No Orders', [15, 712, 70, 721]),
)
EPIDEMIC_TEXT = (
    'OPERATIONS DIRECTOR PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT GREAT CLUSTERING! '
    'ALL BASES WITHIN 2 SQUARES OF GREAT CLUSTERING AFFECTED, EXCEPT THOSE WITH HOSPITALS OR OTHER ADVANCED '
    'MEDICAL FACILITIES! (RADIUS OF EFFECT EQUALS HALF BASE’S POPULATION).'
)
OK = [182, 422, 840, 442]
FUNGUS = 0x20


def validate_survey(survey, tiles):
    require(survey['fungus_mask'] == FUNGUS and survey['untouched_native_world'] is True
            and survey['gaian_cities'] == [[0, 38], [4, 38]]
            and survey['all_terrain_tiles'] == len(tiles) == 1600, 'Original fungus survey scope differs')
    by_tile = {(t[1], t[2]): t for t in tiles}
    fungus = [t for t in tiles if t[9] & FUNGUS]
    owned = [t for t in tiles if t[7] == 1]
    require(len(by_tile) == 1600 and len(fungus) == survey['all_fungus_tiles'] == 87
            and len(owned) == survey['gaian_owned_tiles'] == 149
            and survey['gaian_owned_fungus'] == [] and not any(t[9] & FUNGUS for t in owned),
            'Original fungus counts differ')

    def distance(t):
        return min(t[1], 40 - t[1]) + abs(t[2] - 38)

    nearest = min(map(distance, fungus))
    require(nearest == 12 and survey['birth_site'] == dict(zip(TILE_COLUMNS, by_tile[0, 38], strict=True))
            and survey['nearest_fungus'] == [[nearest, dict(zip(TILE_COLUMNS, t, strict=True))]
                                             for t in fungus if distance(t) == nearest]
            and [(r['x'], r['y'], r['territory_owner_slot']) for _, r in survey['nearest_fungus']]
            == [(38, 48, 2)], 'Original nearest fungus terrain differs')


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    for index, identity, element in LINKS:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in LINKS]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T790 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 60
            and all(Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T790 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-790.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T790 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2881, 2892)}, 'Unexpected T790 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    for identity, turn in ((BORN, 786), (VERIFIED, 791)):
        current = stages[identity]
        data = witness(identity, 'colony-route')
        state = raw[identity]
        require((data['native_turn'], data['year']) == (turn, 2100 + turn)
                and data['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and data['session_sha256'] == SESSION_SHA and data['viewport_size'] == [1024, 768]
                and data['selection'] == state['active_selection'], 'Original colony route source differs')
        grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
        require(all(t == grid[t['x'], t['y']] for t in data['native_tiles']), 'Scoped native map tile differs')
        actor, = [u for u in data['gaian_actors_with_original_home'] if u['prototype_id'] == 70]
        current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                      for key, value in data['camera'].items()},
                       native_selection=data['selection'], scoped_tiles=data['native_tiles'],
                       fungicidal_former=actor, paint=data['paint'])
    hud = witness(BORN, 'ocr-lines', checkpoint=False)
    require(hud['size'] == [1024, 768] and all(line in [(p['label'], p['bounds']) for p in hud['lines']] for line in HUD),
            'Original former HUD differs')
    stages[BORN]['paint'].extend(row(f'former-hud-{i}', text, bounds) for i, (text, bounds) in enumerate(HUD))
    city = witness(BORN, 'late-gaian-city')
    require((city['native_turn'], city['year']) == (786, 2886)
            and city['base'] in raw[BORN]['native']['bases']
            and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                          raw[BORN]['all_faction_diplomacy']['relationships'].items()},
            'Original birth city witness differs')
    stages[BORN]['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}
    for identity in (MAIN_MENU, TERRAFORM):
        menu = witness(identity, 'menu', checkpoint=False)
        locations = menu['locations']
        require(locations['size'] == [1024, 768] and locations['space'] == COORDINATES['paint'],
                'Measured menu viewport differs')
        stages[identity]['paint'] = locations['elements']

    survey_name = TERRAFORM + '.fungus-survey.private.json'
    survey = sealed(survey_name)
    require(survey['checkpoint_sha256'] == stages[BORN]['source']['checkpoint_sha256']
            and survey['menu_checkpoint_sha256'] == stages[TERRAFORM]['source']['checkpoint_sha256']
            and raw[BORN]['world_tiles'] == raw[TERRAFORM]['world_tiles'] == raw[CLOSED]['world_tiles'],
            'Original fungus survey checkpoint differs')
    fields = ('fungus_mask', 'all_terrain_tiles', 'gaian_cities', 'gaian_owned_tiles', 'gaian_owned_fungus',
              'all_fungus_tiles', 'birth_site', 'nearest_fungus', 'untouched_native_world')
    stages[TERRAFORM]['fungus_survey'] = {key: survey[key] for key in fields}
    stages[TERRAFORM]['source']['fungus-survey_sha256'] = files[survey_name]['sha256']
    validate_survey(survey, raw[BORN]['world_tiles']['tiles'])

    current = stages[EPIDEMIC]
    pending_name = 'pending-2340.ocr.private.json'
    pending_frame = 'pending-2340.png'
    receipt = sealed(pending_name)
    require(receipt['frame_sha256'] == files[pending_frame]['sha256']
            and [OK, 'OK'] in receipt['measured_controls'], 'Measured epidemic OK differs')
    (report_bounds,) = [bounds for bounds, text in receipt['blocks'] if EPIDEMIC_TEXT in text]
    digest = cropped_ok(sealed(EPIDEMIC + '.png', binary=True), sealed(pending_frame, binary=True), OK)
    current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                             control_frame_sha256=files[pending_frame]['sha256'])
    current['paint'] = [row('ok', 'OK', OK) | {'crop_rgb_sha256': digest}]
    current['pending_report'] = {'label': EPIDEMIC_TEXT, 'bounds': report_bounds,
                                 'coordinate_space': COORDINATES['paint'], 'frame_sha256': receipt['frame_sha256'],
                                 'measurement': 'pending OCR block excerpt'}

    research_name = 'research-observed-my2881-my2891.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2881, 2891)
            and research['executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2881, 2892)), 'Original annual research receipt differs')
    for point in research['points']:
        year = point['year']
        identity = f'MY{year}'
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[identity], raw[identity]['native'])
    terminal_name = VERIFIED + '.terminal.private.json'
    terminal = sealed(terminal_name)
    current = stages[VERIFIED]
    require('context' in terminal and terminal['world'] == raw[VERIFIED]
            and terminal['native_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and terminal['frame_sha256'] == current['source']['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct verified T790 terminal differs')
    current['source']['terminal_source_sha256'] = files[terminal_name]['sha256']
    wanted = {a['index'] for a in INPUTS}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point', 'key') if key in entry}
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
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions), 'save_receipts': saves,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T790 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T790 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T790 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T790 input, measured control or save receipts differ')
    extras = {
        BORN: {'colony-route', 'ocr-lines', 'late-gaian-city'}, MAIN_MENU: {'menu'},
        TERRAFORM: {'menu', 'fungus-survey'}, EPIDEMIC: {'control_source', 'control_frame'},
        VERIFIED: {'colony-route'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = (int(identity[2:]) - 2100, 0, len(native['units'])) if settled else NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'} | {f'{key}_sha256' for key in extras.get(identity, ())}
        if settled:
            keys.add('paint_source_sha256')
        if identity == VERIFIED:
            keys.add('terminal_source_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (46, count) and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T790 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T790 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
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

    def at(identity):
        return worlds[stages[identity]['world']]

    def capital(identity):
        q, = [q for q in at(identity)['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
        require(q['base_slot'] == 44 and q['project'] == 70, 'Original capital project differs')
        return q['minerals']

    def formers(identity):
        return [u for u in at(identity)['native']['units'] if u['owner'] == 1 and u['prototype_id'] == 70]

    require([capital(f'MY{y}') for y in range(2881, 2892)] == [22, 24, 26, 28, 30, 0, 2, 4, 6, 8, 10]
            and (capital(PREBIRTH), capital(BORN), capital(VERIFIED)) == (30, 0, 10)
            and not formers(PREBIRTH) and all(not formers(f'MY{y}') for y in range(2881, 2886)),
            'Observed prebirth or settled production stock differs')
    for identity, slot, order, mode in ((BORN, 141, 0, 1), (VERIFIED, 140, 2, 0)):
        stage = stages[identity]
        actor = stage['fungicidal_former']
        require((actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['x'], actor['y'],
                 actor['order_code'], actor['movement_spent'], actor['work']) == (slot, 1, 70, 44, 0, 38, order, 0, 0)
                and actor['prototype_name'] == 'Fungicidal Fusion Formers'
                and stage['native_selection'] == {'mode': mode, 'selected_native_slot': slot if mode else -1}
                and formers(identity) == [{k: v for k, v in actor.items() if k != 'home_base_id'}],
                'Direct Fungicidal Former birth, home or selection differs')
    require(all(formers(stage) == formers(BORN) for stage in (MAIN_MENU, TERRAFORM, CLOSED))
            and all(at(stage)['tile_grid_sha256'] == at(BORN)['tile_grid_sha256']
                    for stage in (MAIN_MENU, TERRAFORM, CLOSED)), 'Observed menu browsing changed actor or terrain')
    city = stages[BORN]['city_witness']['base']
    require(city in at(BORN)['native']['bases']
            and (city['runtime_id'], city['owner'], city['x'], city['y']) == (44, 1, 0, 38),
            'Observed birth city differs')
    require([(p['label'], p['bounds']) for p in stages[BORN]['paint'] if p['id'].startswith('former-hud-')] == list(HUD),
            'Measured original actor HUD differs')
    require([(p['label'], p['bounds']) for p in stages[TERRAFORM]['paint']
             if p['id'] in ('terraform-row-10', 'terraform-row-11')] ==
            [('REMOVE FUNGUS (3 TURNS)', [140, 201, 491, 221]), ('PLANT FUNGUS (6 TURNS)', [140, 221, 491, 241])],
            'Original Fungicide menu rows differ')
    survey = stages[TERRAFORM]['fungus_survey']
    require((survey['fungus_mask'], survey['all_terrain_tiles'], survey['gaian_owned_tiles'],
             survey['gaian_owned_fungus'], survey['all_fungus_tiles'], survey['untouched_native_world'])
            == (FUNGUS, 1600, 149, [], 87, True) and survey['gaian_cities'] == [[0, 38], [4, 38]]
            and [(distance, p['x'], p['y'], p['territory_owner_slot']) for distance, p in survey['nearest_fungus']]
            == [(12, 38, 48, 2)], 'Normalized original fungus survey differs')
    report = stages[EPIDEMIC]['pending_report']
    require(report == {'label': EPIDEMIC_TEXT, 'bounds': [174, 119, 850, 591],
                       'coordinate_space': COORDINATES['paint'],
                       'frame_sha256': stages[EPIDEMIC]['source']['control_frame_sha256'],
                       'measurement': 'pending OCR block excerpt'}
            and len(stages[EPIDEMIC]['paint']) == 1 and stages[EPIDEMIC]['paint'][0]['bounds'] == OK
            and SHA256.fullmatch(stages[EPIDEMIC]['paint'][0]['crop_rgb_sha256']),
            'Original pending epidemic report or named OK differs')
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')
    for identity in ('MY2891', VERIFIED):
        native = at(identity)['native']
        require(len(native['units']) == 148
                and [(p['research_target'], p['research_accumulated']) for p in native['players'][:2]]
                == [(77, 78), (88, 2206)], 'Final T790 census or research differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T790 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T790 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
