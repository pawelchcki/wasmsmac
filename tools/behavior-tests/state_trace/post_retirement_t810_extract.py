"""Project and validate the owner-sealed original Crossfire T800–T810 continuation."""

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
from state_trace.post_retirement_t730_extract import cropped_ok
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t800_extract import CLEARED_ITEMS, FARM, INITIAL_ITEMS, tile_at

MANIFEST_SHA = '23801c02ff848dbb5bffd52e4521b7b9d88eaf7ea5e61e4f8f0ca08060172191'
FOLLOW_ON_SHA = '065a10b1d5ac80e88a372e0a0ba3666a7009ac788dd5c5a246913c738cc89a58'
CYCLE_SHA = 'a22c19d2fc1fb4a869ec67cde47166686fb56d4dbff3abc72674574da6978d9e'
START = 'campaign-my2901-t800-verified-map'
MAIN = 'campaign-my2901-fungicide-farm-main-menu'
MENU = 'campaign-my2901-fungicide-farm-terraform-expanded'
ASSIGNED = 'campaign-my2901-fungicide-farm-assigned'
BIRTH = 'campaign-my2902-fungicide-farm-upkeep-and-second-birth'
RESTORED = 'campaign-my2904-fungicide-farm-restored'
NOTICE = 'campaign-my2910-hercules-perihelion-notice'
FINAL = 'campaign-my2911-t810-verified-map'
NAMED = {
    START: (801, 0, 154),
    MAIN: (801, 0, 154),
    MENU: (801, 1, 154),
    ASSIGNED: (801, 0, 154),
    BIRTH: (802, 0, 156),
    RESTORED: (804, 0, 160),
    NOTICE: (810, 1, 170),
    FINAL: (811, 0, 168),
}
SETTLED_COUNTS = (154, 156, 159, 160, 162, 163, 164, 166, 166, 168, 168)
ORDER = ('MY2901', START, MAIN, MENU, ASSIGNED, BIRTH, 'MY2902', 'MY2903', RESTORED,
         *(f'MY{y}' for y in range(2904, 2910)), NOTICE, 'MY2910', 'MY2911', FINAL)
NATIVE_WITNESSES = (START, ASSIGNED, BIRTH, RESTORED, FINAL)
FARM_BOUNDS = [140, 1, 491, 21]
FARM_GLYPH = [147, 667, 174, 676]
OK_BOUNDS = [182, 422, 840, 442]
NOTICE_EXCERPT = ('HERCULES (ALPHA CENTAURI B} IS APPROACHING PERIHELION! FOR THE NEXT 20 YEARS, '
                  'WE EXPECT NATIVE LIFE ACTIVITY TO INCREASE DRAMATICALLY')
LINKS = ((2400, MENU, 'cultivate-farm'), (2419, NOTICE, 'ok'))
LABELS = {'66': 'Advanced Spaceflight', '88': 'Transcendent Thought'}
CYCLE_NAME = 'campaign-fungicide-primary-farm-cycle.private.json'
CYCLE_IDS = (
    'arrived',
    'plant-assigned',
    'plant-upkeep-1',
    'plant-upkeep-2',
    'plant-upkeep-3',
    'plant-upkeep-4',
    'plant-completed',
    'remove-ready',
    'remove-assigned',
    'remove-upkeep-1',
    'remove-completed',
    'farm-ready',
    'farm-assigned',
    'farm-upkeep-1',
    'farm-upkeep-2',
    'farm-restored',
)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (800, 801, 2901, 237812, '2dcfda5607324da8be0891c070762610b6fc44787a7280e5000ae1fc297876fd'),
    (810, 811, 2911, 238540, '5912eead4e9bb76d3d1f345ed9b920b073a8b70fcebb355e84aabc786c4c3a7f'),
)
INPUTS = [
    {'index': 2398, 'action': 'click', 'point': [60, 539], 'native_year': 2901},
    {'index': 2399, 'action': 'click', 'point': [27, 447], 'native_year': 2901},
    {'index': 2400, 'action': 'click', 'point': [315, 11], 'native_year': 2901},
    {'index': 2419, 'action': 'click', 'point': [511, 432], 'native_year': 2910},
]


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
            'Expected an owner-only T810 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 65
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T810 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-810.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T810 follow-on receipt')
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

    def witness(identity, suffix, *, stem=None, frame_key='frame_sha256'):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data[frame_key] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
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
    require(stages.keys() == {f'MY{y}' for y in range(2901, 2912)}, 'Unexpected T810 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in ORDER:
        state = raw[identity]
        stages[identity]['scoped_tiles'] = [tile_at(state, [0, 32])]
    for identity in NATIVE_WITNESSES:
        data = witness(identity, 'fungicide-native', frame_key='source_frame_sha256')
        current, state = stages[identity], raw[identity]
        require(data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['executable_sha256'] == executable and data['all_faction_slots'] == list(range(1, 8))
                and data['selection'] == state['active_selection'], 'Direct original former witness differs')
        terrain = []
        for location in data['route_terrain_and_occupants']:
            tile = location['tile']
            require(location['native_terrain'] == tile_at(state, tile)
                    and all(location[key] == [obj for obj in state['native'][domain]
                                              if [obj['x'], obj['y']] == tile]
                            for key, domain in (('actors', 'units'), ('cities', 'bases'))),
                    'Direct original route terrain or occupants differ')
            terrain.append(location['native_terrain'])
        require(data['gaian_city_queues'] == [q for q in state['queues'] if q['owner'] == 1],
                'Direct original Gaian queues differ')
        current.update(native_selection=data['selection'], scoped_tiles=terrain,
                       native_camera_words=data['camera_words'], fungicidal_formers=data['fungicidal_formers'])

    city = witness(BIRTH, 'late-gaian-city')
    require(city['checkpoint_sha256'] == stages[BIRTH]['source']['checkpoint_sha256']
            and (city['native_turn'], city['year']) == (802, 2902)
            and city['base'] in raw[BIRTH]['native']['bases']
            and city['faction_energy'] == {key: obj['energy'] for key, obj in
                                          raw[BIRTH]['all_faction_diplomacy']['relationships'].items()},
            'Original capital birth receipt differs')
    stages[BIRTH]['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}

    menu = witness(MENU, 'menu')
    farm = menu['original_farm_row']
    require(menu['farm_input_point'] == [315, 11] and menu['locations']['size'] == [1024, 768]
            and menu['locations']['space'] == COORDINATES['paint'], 'Original Farm menu source differs')
    stages[MENU]['paint'] = [row('cultivate-farm', farm['label'], farm['bounds']),
                             row('cultivate-farm-glyph', farm['label'], farm['glyph_bounds'])]
    hud_labels = {'Fungicidal Fusion', 'Formers', 'Children of Earth', '(0-1-2*2, Fungicidal)',
                  'Moves: 2', 'No Orders', 'ALREADY MOVED', 'Cultivate Farm', 'TURNS TO GO: 4', 'Farm', '(0, 32)'}
    for identity in (ASSIGNED, BIRTH, RESTORED, NOTICE):
        ocr = witness(identity, 'ocr-lines')
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original OCR viewport differs')
        stages[identity]['paint'] = [row(f'line-{i}', p['label'], p['bounds'])
                                      for i, p in enumerate(ocr['lines'])
                                      if identity == NOTICE or p['label'] in hud_labels]

    pending_name = 'pending-2418.ocr.private.json'
    pending_frame = 'pending-2418.png'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files[pending_frame]['sha256']
            and [OK_BOUNDS, 'OK'] in pending['measured_controls'], 'Measured perihelion OK differs')
    (bounds,) = [bounds for bounds, text in pending['blocks'] if NOTICE_EXCERPT in text]
    digest = cropped_ok(sealed(NOTICE + '.png', binary=True), sealed(pending_frame, binary=True), OK_BOUNDS)
    current = stages[NOTICE]
    current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                             control_frame_sha256=files[pending_frame]['sha256'])
    current['paint'].append(row('ok', 'OK', OK_BOUNDS) | {'crop_rgb_sha256': digest})
    current['pending_report'] = row('report', NOTICE_EXCERPT, bounds) | {
        'measurement': 'pending OCR block excerpt', 'coordinate_space': COORDINATES['paint'],
        'frame_sha256': pending['frame_sha256'],
    }

    require(files[CYCLE_NAME]['sha256'] == CYCLE_SHA, 'Unexpected original Farm cycle receipt')
    cycle = sealed(CYCLE_NAME)
    require(cycle['scope'] == 'one actual original longitudinal campaign', 'Unexpected Farm cycle scope')
    cycle_rows = cycle['checkpoints']
    current_ids = {'farm-ready': START, 'farm-assigned': ASSIGNED, 'farm-upkeep-1': BIRTH,
                   'farm-upkeep-2': 'MY2903', 'farm-restored': RESTORED}
    for record in cycle_rows:
        if record['id'] not in current_ids:
            continue
        identity = current_ids[record['id']]
        current, state = stages[identity], raw[identity]
        require(record['source_sha256'] == current['source']['checkpoint_sha256']
                and record['frame_sha256'] == current['source']['frame_sha256']
                and record['tile'] == tile_at(state, [0, 32])
                and record['actor'] in state['native']['units'], 'Original Farm cycle source differs')
        if 'native_home_source' in record:
            home = record['native_home_source']
            require(home['sha256'] == current['source']['fungicide-native_sha256'] and home['home'] == 44,
                    'Original Farm cycle home differs')
    require(cycle['second_birth'] == {'source': BIRTH + '.fungicide-native.private.json',
                                     'sha256': stages[BIRTH]['source']['fungicide-native_sha256']},
            'Original cycle second birth link differs')

    project_stage = stages['MY2911']
    supercollider = witness('MY2911', 'supercollider-campaign', stem='my2911')
    require(supercollider['checkpoint_sha256'] == project_stage['source']['checkpoint_sha256']
            and (supercollider['native_turn'], supercollider['year']) == (811, 2911)
            and all(q in raw['MY2911']['queues'] for q in supercollider['project_city_queues']),
            'Original Supercollider source differs')
    project_stage['supercollider'] = {key: supercollider[key] for key in (
        'project_name', 'project_location_slot', 'raw_location_slots', 'project_city_queues')}

    research_name = 'research-observed-my2901-my2911.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2901, 2911)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2901, 2912)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, FINAL):
        name = identity + '.terminal.private.json'
        terminal, source = sealed(name), stages[identity]['source']
        require(terminal['world'] == raw[identity]
                and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
                and terminal['frame_sha256'] == source['frame_sha256']
                and terminal['original_executable_sha256'] == executable, 'Original terminal witness differs')
        source['terminal_source_sha256'] = files[name]['sha256']

    wanted = {a['index'] for a in INPUTS}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point', 'key') if key in entry}
               for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        require(edge['save']['source'] == f'TRACE{turn}.SAV'
                and edge['receipt']['source'] == f'save-{turn}.private.json', 'Original save names differ')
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
           'farm_cycle': {'source_sha256': CYCLE_SHA, 'checkpoints': cycle_rows},
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T810 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T810 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T810 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T810 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = ((int(identity[2:]) - 2100, 0, SETTLED_COUNTS[int(identity[2:]) - 2901])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (46, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T810 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T810 element')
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


    verify_focal_route(stages, worlds, doc['farm_cycle'])
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')


def validate_restoration(before, restored, pre_plant):
    require(all(t.keys() == set(TILE_COLUMNS) and (t['x'], t['y'], t['territory_owner_slot']) == (0, 32, 1)
                for t in (before, restored, pre_plant)), 'Invalid original Farm tile shape')
    require(before['items'] == CLEARED_ITEMS and restored['items'] == INITIAL_ITEMS
            and restored == (before | {'items': before['items'] | FARM})
            and restored == pre_plant, 'Original Farm restoration changed the complete tile row')


def cycle_index(cycle):
    require(cycle.keys() == {'source_sha256', 'checkpoints'} and cycle['source_sha256'] == CYCLE_SHA,
            'Invalid original Farm cycle provenance')
    records = cycle['checkpoints']
    require(tuple(r['id'] for r in records) == CYCLE_IDS, 'Unexpected original Farm cycle stages')
    for record in records:
        required = {'id', 'year', 'completed', 'source', 'source_sha256', 'frame', 'frame_sha256', 'actor', 'tile'}
        require(record.keys() in (required, required | {'native_home_source'})
                and record['completed'] == record['year'] - 2101
                and all(Path(record[k]).name == record[k] for k in ('source', 'frame'))
                and all(SHA256.fullmatch(record[k]) for k in ('source_sha256', 'frame_sha256'))
                and record['tile'].keys() == set(TILE_COLUMNS)
                and record['actor'].keys() == {'runtime_id', 'owner', 'x', 'y', 'prototype_id', 'prototype_name',
                                                'damage', 'order_code', 'movement_spent', 'work'}
                and (record['actor']['owner'], record['actor']['prototype_id'], record['actor']['x'],
                     record['actor']['y']) == (1, 70, 0, 32), 'Invalid original Farm cycle checkpoint')
        if 'native_home_source' in record:
            home = record['native_home_source']
            require(home.keys() == {'source', 'sha256', 'home'} and Path(home['source']).name == home['source']
                    and SHA256.fullmatch(home['sha256']) and home['home'] == 44,
                    'Invalid Farm cycle home receipt')
    return {r['id']: r for r in records}


def validate_neutral_window(before, pending, after):
    def neutrals(units):
        return {(u['runtime_id'], u['prototype_name'].casefold(), u['x'], u['y']) for u in units if u['owner'] == 0}

    before, pending, after = map(neutrals, (before, pending, after))
    temporary = {(168, 'sealurk', 26, 6), (169, 'locusts of chiron', 26, 6)}
    old = (105, 'spore launcher', 4, 6)
    require(temporary <= pending and temporary.isdisjoint(before | after)
            and all(old in roster for roster in (before, pending, after)), 'Original perihelion neutral window differs')


def verify_focal_route(stages, worlds, cycle):
    def at(identity):
        return worlds[stages[identity]['world']]

    for named, settled in ((START, 'MY2901'), (BIRTH, 'MY2902'), (RESTORED, 'MY2904'), (FINAL, 'MY2911')):
        require(stages[named]['world'] == stages[settled]['world'], 'Original named and settled native world differs')
    for identity, slot, order, work, spent in (
        (START, 136, 0, 0, 0), (ASSIGNED, 136, 4, 2, 6), (BIRTH, 136, 4, 4, 6),
        ('MY2903', 136, 4, 6, 6), (RESTORED, 136, 0, 0, 6), (FINAL, 136, 2, 0, 0),
    ):
        (actor,) = [a for a in at(identity)['native']['units']
                    if a['owner'] == 1 and a['prototype_id'] == 70 and (a['x'], a['y']) == (0, 32)]
        require((actor['runtime_id'], actor['order_code'], actor['work'], actor['movement_spent'])
                == (slot, order, work, spent), f'Original Farm phase differs at {identity}')

    for identity, count in zip(NATIVE_WITNESSES, (1, 1, 2, 2, 2), strict=True):
        stage = stages[identity]
        former_rows = stage['fungicidal_formers']
        native = at(identity)['native']['units']
        require(len(former_rows) == count
                and len(stage['native_camera_words']) == 11
                and all(a['home_base_id'] == 44 and a['owner'] == 1 and a['prototype_id'] == 70
                        and {k: v for k, v in a.items() if k != 'home_base_id'} in native for a in former_rows)
                and len({a['runtime_id'] for a in former_rows}) == count
                and 'fungicide-native_sha256' in stage['source'], 'Original direct Formers roster differs')
    for identity, spent, order, selected in ((BIRTH, 0, 0, 155), (FINAL, 0, 2, -1)):
        (born,) = [a for a in stages[identity]['fungicidal_formers'] if (a['x'], a['y']) == (0, 38)]
        require((born['runtime_id'], born['prototype_name'], born['movement_spent'], born['order_code'], born['work'])
                == (155, 'Fungicidal Fusion Formers', spent, order, 0)
                and stages[identity]['native_selection'] == {'mode': int(selected >= 0), 'selected_native_slot': selected},
                'Original capital Formers or selection differs')

    for identity, minerals in ((START, 30), (BIRTH, 0), (FINAL, 9)):
        (capital,) = [q for q in at(identity)['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
        require((capital['base_slot'], capital['project'], capital['minerals']) == (44, 70, minerals),
                'Original capital queue differs')
    city = stages[BIRTH]['city_witness']['base']
    require(city in at(BIRTH)['native']['bases'] and city['runtime_id'] == 44
            and (city['x'], city['y']) == (0, 38), 'Original birth city differs')

    indexed = cycle_index(cycle)
    for identity, stage in stages.items():
        tiles = stage['scoped_tiles']
        require(len({(t['x'], t['y']) for t in tiles}) == len(tiles)
                and all(t.keys() == set(TILE_COLUMNS) and native_tile(t['x'], t['y']) for t in tiles),
                'Invalid original scoped terrain')
        (site,) = [t for t in tiles if (t['x'], t['y']) == (0, 32)]
        expected = indexed['farm-assigned' if stage['native']['turn'] < 804 else 'farm-restored']['tile']
        require(site['items'] == expected['items'] and site['territory_owner_slot'] == 1,
                f'Original scoped Farm readback differs at {identity}')
    validate_restoration(indexed['farm-upkeep-2']['tile'], indexed['farm-restored']['tile'], indexed['arrived']['tile'])
    for cycle_id, identity in (('farm-ready', START), ('farm-assigned', ASSIGNED), ('farm-upkeep-1', BIRTH),
                               ('farm-upkeep-2', 'MY2903'), ('farm-restored', RESTORED)):
        record, stage = indexed[cycle_id], stages[identity]
        require(record['source_sha256'] == stage['source']['checkpoint_sha256']
                and record['frame_sha256'] == stage['source']['frame_sha256']
                and record['tile'] in stage['scoped_tiles'] and record['actor'] in at(identity)['native']['units'],
                'Normalized Farm cycle linkage differs')

    for identity, element, label, bounds in (
        (MENU, 'cultivate-farm', 'CULTIVATE FARM (4 TURNS)', FARM_BOUNDS),
        (NOTICE, 'ok', 'OK', OK_BOUNDS),
    ):
        (paint,) = [p for p in stages[identity]['paint'] if p['id'] == element]
        require((paint['label'], paint['bounds']) == (label, bounds), 'Original measured control differs')
    require(any((p['label'], p['bounds']) == ('Farm', FARM_GLYPH) for p in stages[RESTORED]['paint']),
            'Original restored Farm glyph differs')
    notice = stages[NOTICE]
    require(notice['pending_report'] == row('report', NOTICE_EXCERPT, [174, 119, 850, 591]) | {
        'measurement': 'pending OCR block excerpt', 'coordinate_space': COORDINATES['paint'],
        'frame_sha256': notice['source']['control_frame_sha256'],
    } and any(p['id'] == 'ok' and SHA256.fullmatch(p['crop_rgb_sha256']) for p in notice['paint']),
            'Original perihelion OCR or OK provenance differs')
    validate_neutral_window(*(at(identity)['native']['units'] for identity in ('MY2909', NOTICE, 'MY2910')))
    final = at(FINAL)
    require([(p['research_target'], p['research_accumulated']) for p in final['native']['players'][:2]]
            == [(66, 84), (88, 2258)], 'Final original research differs')
    supercollider = stages['MY2911']['supercollider']
    require(supercollider['project_location_slot'] == supercollider['raw_location_slots'][12] == 8
            and supercollider['project_city_queues'] == [q for q in final['queues'] if q['base_slot'] == 8],
            'Original installed Supercollider readback differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T810 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T810 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
