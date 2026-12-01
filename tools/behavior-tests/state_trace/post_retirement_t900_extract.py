"""Project and validate the owner-sealed original Crossfire T890–T900 continuation."""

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
from state_trace.post_retirement_t800_extract import tile_at
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback
from state_trace.post_retirement_t890_extract import normalize_action

MANIFEST_SHA = '5b0b2926894a6cc4d071f4407984c06cd35797e3c0bff40c9c80b505dbef37b4'
FOLLOW_ON_SHA = '776e9ddd526b86f6ac511f7976a5f445a0fbd449828a3a24668ddd1807fc3647'
START = 'campaign-my2991-t890-verified-map'
LOCATED = 'campaign-my2991-mag-tube-site-located'
CONTEXT = 'campaign-my2991-mag-tube-site-context'
ACTIVE = 'campaign-my2991-mag-tube-former-active'
MAIN = 'campaign-my2991-mag-tube-main-menu'
NO_ROAD = 'campaign-my2991-mag-tube-no-road-terraform'
ROAD = 'campaign-my2991-mag-tube-road-command-applied'
READY = 'campaign-my2992-mag-tube-road-ready'
ROAD_MAIN = 'campaign-my2992-mag-tube-main-menu'
EXPANDED = 'campaign-my2992-mag-tube-terraform-expanded'
RETRY = 'campaign-my2992-mag-tube-main-menu-retry'
ROADED = 'campaign-my2992-mag-tube-roaded-terraform'
ASSIGNED = 'campaign-my2992-mag-tube-assigned'
UPKEEP = 'campaign-my2993-mag-tube-first-upkeep'
COMPLETED = 'campaign-my2994-mag-tube-completed'
RECOVERED = 'campaign-my2995-mag-tube-movement-recovered'
FINAL = 'campaign-my3001-t900-verified-map'
NAMED = {
    START: (891, 0, 41, 246),
    LOCATED: (891, 0, 41, 246),
    CONTEXT: (891, 1, 41, 246),
    ACTIVE: (891, 0, 41, 246),
    MAIN: (891, 0, 41, 246),
    NO_ROAD: (891, 1, 41, 246),
    ROAD: (891, 0, 41, 246),
    READY: (892, 0, 41, 250),
    ROAD_MAIN: (892, 0, 41, 250),
    EXPANDED: (892, 0, 41, 250),
    RETRY: (892, 0, 41, 250),
    ROADED: (892, 1, 41, 250),
    ASSIGNED: (892, 0, 41, 250),
    UPKEEP: (893, 0, 41, 259),
    COMPLETED: (894, 0, 41, 263),
    RECOVERED: (895, 0, 41, 267),
    FINAL: (901, 0, 41, 280),
}
SETTLED_COUNTS = ((41, 246), (41, 250), (41, 259), (41, 263), (41, 267), (41, 269), (41, 273), (41, 277), (41, 285), (41, 279), (41, 280))
SETTLED = tuple(f'MY{y}' for y in range(2991, 3002))
ORDER = ('MY2991', START, LOCATED, CONTEXT, ACTIVE, MAIN, NO_ROAD, ROAD, 'MY2992', READY,
         ROAD_MAIN, EXPANDED, RETRY, ROADED, ASSIGNED, 'MY2993', UPKEEP, 'MY2994', COMPLETED,
         'MY2995', RECOVERED, *SETTLED[5:], FINAL)
AUDITED_STAGES = (LOCATED, ACTIVE, ROAD, READY, ASSIGNED, UPKEEP, COMPLETED, RECOVERED)
DIRECT_STAGES = (START, *AUDITED_STAGES, FINAL)
LINKS = (
    (2692, CONTEXT, 'activate'), (2695, NO_ROAD, 'terraform-row-6'), (2702, ROADED, 'terraform-row-7'),
    *((2709 + 2 * i, f'MY{2995 + i}', 'turn-complete') for i in range(6)),
)
TURN_COMPARISONS = ((2696, ROAD, 'MY2991'), (2703, ASSIGNED, 'MY2992'),
                    (2705, UPKEEP, 'MY2993'), (2707, COMPLETED, 'MY2994'))
LABELS = {'42': 'Nanominiaturization', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
AUDIT_NAME = 'campaign-my2994-original-road-mag-tube-construction-audit.private.json'
AUDIT_SHA = '91f670b5daae723d65e47e850d45b229447a4327e92ae102a5928d29e6acbf5a'
SITE = [0, 32]
FARM_ITEMS = 0x20108402
ROAD_ITEMS = 0x20108406
TUBE_ITEMS = 0x2010840E
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (890, 891, 2991, 241096, '5859448029fbeabcb71d4c57f9a2e0305bb521d2282943c65a340b3c5c48a9ab'),
    (900, 901, 3001, 242864, '56bf2214fa6537c006de81c631b76961a214996e685f944ab22d9cf3bc017f07'),
)
INPUTS = [
    {'index': 2687, 'action': 'click', 'point': [60, 539], 'native_year': 2991},
    {'index': 2688, 'action': 'click', 'point': [27, 375], 'native_year': 2991},
    {'index': 2689, 'action': 'click', 'point': [260, 610], 'native_year': 2991},
    {'index': 2690, 'action': 'click', 'point': [636, 520], 'native_year': 2991},
    {'index': 2691, 'action': 'click', 'point': [800, 657], 'native_year': 2991},
    {'index': 2692, 'action': 'click', 'point': [511, 215], 'native_year': 2991},
    {'index': 2693, 'action': 'click', 'point': [60, 539], 'native_year': 2991},
    {'index': 2694, 'action': 'click', 'point': [27, 447], 'native_year': 2991},
    {'index': 2695, 'action': 'click', 'point': [315, 131], 'native_year': 2991},
    {'index': 2696, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2991},
    {'index': 2698, 'action': 'click', 'point': [60, 539], 'native_year': 2992},
    {'index': 2699, 'action': 'click', 'point': [27, 447], 'native_year': 2992},
    {'index': 2700, 'action': 'click', 'point': [60, 539], 'native_year': 2992},
    {'index': 2701, 'action': 'click', 'point': [27, 447], 'native_year': 2992},
    {'index': 2702, 'action': 'click', 'point': [315, 151], 'native_year': 2992},
    {'index': 2703, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2992},
    {'index': 2705, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2993},
    {'index': 2707, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2994},
    {'index': 2709, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2995},
    {'index': 2711, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2996},
    {'index': 2713, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2997},
    {'index': 2715, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2998},
    {'index': 2717, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2999},
    {'index': 2719, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3000},
]


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    compared = [(index, identity, 'turn-complete') for index, identity, _ in TURN_COMPARISONS
                if any(p['id'] == 'turn-complete' for p in stages.get(identity, {}).get('paint', ()))]
    links = sorted((*LINKS, *compared))
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T900 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 93
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T900 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-900.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T900 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2991, 3002)}, 'Unexpected T900 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in ORDER:
        stages[identity]['scoped_tiles'] = [tile_at(raw[identity], SITE)]

    for identity in DIRECT_STAGES:
        receipt = witness(identity, 'fungicide-native', frame_key='source_frame_sha256')
        stage_data, state = stages[identity], raw[identity]
        require(receipt['source_checkpoint_sha256'] == stage_data['source']['checkpoint_sha256']
                and (receipt['native_turn'], receipt['year']) == (stage_data['native']['turn'], stage_data['year'])
                and receipt['executable_sha256'] == executable and receipt['all_faction_slots'] == list(range(1, 8))
                and receipt['selection'] == state['active_selection'], 'Direct original Former witness differs')
        terrain = []
        for location in receipt['route_terrain_and_occupants']:
            tile = location['tile']
            require(location['native_terrain'] == tile_at(state, tile)
                    and all(location[key] == [obj for obj in state['native'][domain]
                                              if [obj['x'], obj['y']] == tile]
                            for key, domain in (('actors', 'units'), ('cities', 'bases'))),
                    'Direct original road terrain or occupant differs')
            terrain.append(location['native_terrain'])
        require(receipt['gaian_city_queues'] == [q for q in state['queues'] if q['owner'] == 1],
                'Direct original Gaian queues differ')
        stage_data.update(native_selection=receipt['selection'], scoped_tiles=terrain,
                          native_camera_words=receipt['camera_words'], fungicidal_formers=receipt['fungicidal_formers'])
        if identity in AUDITED_STAGES:
            (site,) = [t for t in receipt['route_terrain_and_occupants'] if t['tile'] == SITE]
            stage_data['site_canvas_center'] = site['calculated_canvas_center']

    secondary_name = LOCATED + '.secondary-mouse.private.json'
    secondary = sealed(secondary_name)
    located = stages[LOCATED]
    require(secondary['source_native'] == located['source']['fungicide-native_sha256']
            and type(secondary['event_time_ns']) is int, 'Original secondary mouse source differs')
    located['source']['secondary-mouse_sha256'] = files[secondary_name]['sha256']
    located['secondary_mouse'] = {'viewport_point': secondary['point']} | {
        key: secondary[key] for key in ('tile', 'native_actor', 'input', 'source_native')
    }

    context = witness(CONTEXT, 'activate-command')
    require(context['size'] == [1024, 768] and context['space'] == 'viewport pixels from the top left'
            and context['input_point'] == [511, 215], 'Original Activate control viewport differs')
    stages[CONTEXT]['paint'] = [row('activate', context['label'], context['row_bounds']),
                                row('activate-glyph', context['label'], context['glyph_bounds'])]
    for identity in (NO_ROAD, ROADED):
        menu = witness(identity, 'mag-tube-menu')
        current = stages[identity]
        require(menu['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and menu['locations']['size'] == [1024, 768]
                and menu['locations']['space'] == COORDINATES['paint'], 'Original Terraform menu source differs')
        current['terraform_menu'] = menu['menu']
        current['road_and_tube'] = menu['road_and_tube']
        current['paint'] = menu['locations']['elements']

    labels = {'Fungicidal Fusion', 'Formers', 'Children of Earth', 'Farm', 'Farm, Road', 'Farm, Mag Tube', 'Moves: 2',
              'ALREADY MOVED', 'No Orders', 'Build Mag Tube', 'TURNS TO GO: 2', 'TURNS TO GO: 3', '(0, 32)'}
    for identity in (ACTIVE, ROAD, ASSIGNED, UPKEEP, COMPLETED, RECOVERED):
        ocr = witness(identity, 'ocr-lines')
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original HUD viewport differs')
        stages[identity]['paint'] = [row(f'hud-{i}', p['label'], p['bounds'])
                                      for i, p in enumerate(ocr['lines']) if p['label'] in labels]

    for _, identity, canonical in TURN_COMPARISONS:
        (button,) = [p for p in stages[canonical]['paint'] if p['id'] == 'turn-complete']
        try:
            digest = cropped_ok(sealed(frame_name(identity), binary=True),
                                sealed(frame_name(canonical), binary=True), button['bounds'])
        except ValueError as exc:
            if str(exc) != 'Original OK RGB crop differs':
                raise
            continue
        stages[identity]['paint'].append(button | {'crop_rgb_sha256': digest})
        stages[identity]['source']['control_frame_sha256'] = stages[canonical]['source']['frame_sha256']

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA, 'Original Road and Mag Tube audit digest differs')
    combined = sealed(AUDIT_NAME)
    audit = {key: combined[key] for key in ('scope', 'native_tile', 'prepared_by', 'controls', 'measured_menus', 'stages')}
    audit['source_sha256'] = AUDIT_SHA

    current = stages['MY3001']
    data = witness('MY3001', 'living-refinery-and-aerospace', stem='my3001', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3001.private.json' and data['source_frame'] == 'my3001-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (901, 3001)
            and all(queue_fields(q) in raw['MY3001']['queues'] for q in data['city_queues_and_names']),
            'Original final project source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    data = witness('MY3001', 'dust-cloud', stem='my3001')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (901, 3001), 'Original final intake checkpoint differs')
    current['intake_witness'] = dust_fields(data)

    research_name = 'research-observed-my2991-my3001.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2991, 3001)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2991, 3002)), 'Original annual research differs')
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
    actions = [normalize_action(entry) for entry in proof['original_actions'] if entry['index'] in wanted]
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
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T900 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T900 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T900 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T900 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2991])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T900 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T900 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint if p['id'] in ('mission-year', 'turn-complete')} == {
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


    validate_audit(stages, worlds, doc['audit'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')


def target_tile(stage):
    (tile,) = [t for t in stage['scoped_tiles'] if (t['x'], t['y']) == (0, 32)]
    return tile


def validate_tile_changes(farm, road, tube):
    require(all(t.keys() == set(TILE_COLUMNS) and (t['x'], t['y'], t['territory_owner_slot']) == (0, 32, 1)
                for t in (farm, road, tube)), 'Original construction target tile shape differs')
    require((farm['items'], road['items'], tube['items']) == (FARM_ITEMS, ROAD_ITEMS, TUBE_ITEMS)
            and road == farm | {'items': farm['items'] | 0x4}
            and tube == road | {'items': road['items'] | 0x8},
            'Original Road or Mag Tube added more than its measured item bit')


def validate_menu(stage, roaded):
    menu, selected = stage['terraform_menu'], stage['road_and_tube']
    child = menu['child']
    require(menu.keys() == {'headers', 'menu_bounds', 'child'}
            and child.keys() == {'parent_index', 'bounds', 'rows'}
            and child['parent_index'] == 5 and len(menu['headers']) == 9
            and len(child['rows']) == (35 if roaded else 34)
            and [r['index'] for r in child['rows']] == list(range(len(child['rows']))),
            'Original complete Terraform menu differs')
    names = ('BUILD ROAD (3 TURNS)', 'BUILD MAG TUBE (3 TURNS)', 'CONSTRUCT TUBE TO') if roaded else (
        'BUILD ROAD (1 TURNS)', 'CONSTRUCT TUBE TO')
    require(tuple(r['label'] for r in selected) == names
            and [r['label'] for r in child['rows'] if r.get('label', '').startswith(
                ('BUILD ROAD (', 'BUILD MAG TUBE (', 'CONSTRUCT TUBE TO'))] == list(names),
            'Original Road and direct Mag Tube availability differs')
    for item in selected:
        index = item['index']
        require({key: value for key, value in item.items() if key != 'control_center'} == child['rows'][index],
                'Original Terraform control and native menu row differ')
        x0, y0, x1, y1 = item['bounds']
        require(item['control_center'] == [(x0 + x1) // 2, (y0 + y1) // 2]
                and any(p['id'] == f'terraform-row-{index}' and p['label'] == item['label']
                        and p['bounds'] == item['bounds'] for p in stage['paint']),
                'Original Terraform control or paint differs')
    measured = selected[1] if roaded else selected[0]
    require(measured['bounds'] == ([140, 141, 491, 161] if roaded else [140, 121, 491, 141]),
            'Original issued Terraform command bounds differ')


def validate_audit(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'scope', 'native_tile', 'prepared_by', 'controls',
                             'measured_menus', 'stages'} and audit['source_sha256'] == AUDIT_SHA
            and audit['scope'] == ('one original Gaian Former and one original land tile. Movement spend/recovery '
                                   'observed; no movement along a tube was performed.')
            and audit['native_tile'] == SITE
            and audit['prepared_by'] == 'ordinary original Build Road and Build Mag Tube controls'
            and audit['controls'] == {'original_unit_context': [384, 144], 'activate': [511, 215],
                                      'build_road': [315, 131], 'build_mag_tube': [315, 151]},
            'Original construction audit scope or inputs differ')
    for identity, data in zip((NO_ROAD, ROADED), audit['measured_menus'], strict=True):
        stage = stages[identity]
        require(data == {'name': identity + '.mag-tube-menu.private.json',
                         'sha256': stage['source']['mag-tube-menu_sha256'],
                         'observed': stage['road_and_tube']},
                'Original audited Terraform menu source differs')
    for identity, data in zip(AUDITED_STAGES, audit['stages'], strict=True):
        stage = stages[identity]
        native = worlds[stage['world']]['native']
        (actor,) = [u for u in stage['fungicidal_formers'] if [u['x'], u['y']] == SITE]
        occupants = {key: [obj for obj in native[domain] if [obj['x'], obj['y']] == SITE]
                     for key, domain in (('actors', 'units'), ('cities', 'bases'))}
        require(data == {
            'source': identity + '.private.json', 'source_sha256': stage['source']['checkpoint_sha256'],
            'direct_source': identity + '.fungicide-native.private.json',
            'direct_sha256': stage['source']['fungicide-native_sha256'],
            'native_turn': stage['native']['turn'], 'year': stage['year'], 'selected': stage['native_selection'],
            'actor': actor, 'site': {'tile': SITE, 'calculated_canvas_center': stage['site_canvas_center'],
                                     'native_terrain': target_tile(stage), **occupants},
        }, 'Original audited native terrain, selection or actor source differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2991']['world']
            and stages[FINAL]['world'] == stages['MY3001']['world'], 'Original campaign seam differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    farm, road, tube = (target_tile(stages[i]) for i in (ACTIVE, ROAD, COMPLETED))
    validate_tile_changes(farm, road, tube)
    for identity in ORDER:
        stage = stages[identity]
        tiles = stage['scoped_tiles']
        require(len({(t['x'], t['y']) for t in tiles}) == len(tiles)
                and all(t.keys() == set(TILE_COLUMNS) and native_tile(t['x'], t['y']) for t in tiles),
                'Invalid original scoped terrain')
        turn = stage['native']['turn']
        expected = farm if turn == 891 and identity != ROAD else road if turn < 894 else tube
        require(target_tile(stage) == expected, f'Original retained target tile differs at {identity}')
    phases = ((2, 0, 0, -1), (0, 0, 0, 92), (0, 6, 0, -1), (0, 0, 0, 92),
              (10, 6, 2, -1), (10, 6, 4, -1), (0, 6, 0, -1), (0, 0, 0, 92))
    for identity, (order, spent, work, selected) in zip(AUDITED_STAGES, phases, strict=True):
        stage = stages[identity]
        (actor,) = [a for a in stage['fungicidal_formers'] if [a['x'], a['y']] == SITE]
        require((actor['runtime_id'], actor['order_code'], actor['movement_spent'], actor['work'])
                == (92, order, spent, work)
                and stage['native_selection'] == {'mode': int(selected >= 0), 'selected_native_slot': selected},
                'Original construction actor phase differs')
    for identity in DIRECT_STAGES:
        stage = stages[identity]
        require(len(stage['native_camera_words']) == 11 and len(stage['fungicidal_formers']) == 2
                and all((a['owner'], a['prototype_id'], a['home_base_id']) == (1, 70, 39)
                        and {k: v for k, v in a.items() if k != 'home_base_id'} in at(identity)['native']['units']
                        for a in stage['fungicidal_formers']), 'Original direct Former or home roster differs')
    source = stages[LOCATED]['source']
    require(stages[LOCATED]['secondary_mouse'] == {
        'viewport_point': [384, 144], 'tile': SITE, 'native_actor': 92, 'input': 'original secondary mouse button',
        'source_native': source['fungicide-native_sha256']}
        and 'secondary-mouse_sha256' in source, 'Original secondary mouse evidence differs')
    require(row('activate', 'ACTIVATE UNIT HERE A', [385, 205, 638, 225]) in stages[CONTEXT]['paint'],
            'Original Activate control differs')
    validate_menu(stages[NO_ROAD], False)
    validate_menu(stages[ROADED], True)
    for identity, label, bounds in ((ROAD, 'Farm, Road', [147, 667, 210, 678]),
                                    (COMPLETED, 'Farm, Mag Tube', [147, 667, 234, 678]),
                                    (RECOVERED, 'Moves: 2', [15, 698, 61, 707])):
        require(any((p['label'], p['bounds']) == (label, bounds) for p in stages[identity]['paint']),
                'Original construction HUD differs')
    for _, identity, canonical in TURN_COMPARISONS:
        stage = stages[identity]
        measures = [p for p in stage['paint'] if p['id'] == 'turn-complete']
        if measures:
            button, = measures
            require(stage['source']['control_frame_sha256']
                    == stages[canonical]['source']['frame_sha256']
                    and SHA256.fullmatch(button['crop_rgb_sha256'])
                    and {k: v for k, v in button.items() if k != 'crop_rgb_sha256'} in stages[canonical]['paint'],
                    'Original Turn Complete paint comparison differs')
        else:
            require('control_frame_sha256' not in stage['source'],
                    'Original Turn Complete comparison lacks its paint row')

    final = at(FINAL)
    require([(a['runtime_id'], a['x'], a['y'], a['home_base_id']) for a in stages[FINAL]['fungicidal_formers']]
            == [(90, 0, 32, 39), (101, 0, 38, 39)]
            and [sum(a['owner'] == owner for a in final['native']['units']) for owner in range(8)]
            == [11, 12, 257, 0, 0, 0, 0, 0]
            and [sum(b['owner'] == owner for b in final['native']['bases']) for owner in range(1, 8)]
            == [2, 39, 0, 0, 0, 0, 0]
            and [(p['research_target'], p['research_accumulated']) for p in final['native']['players'][:2]]
            == [(42, 123), (88, 201)], 'Original final actor, city or research census differs')
    current = stages['MY3001']
    validate_dust_readback(current['intake_witness'], final)
    project = current['project_readback']
    require(project['original_catalogue_labels'] == PROJECT_LABELS and project['project_id'] == 93
            and project['project_location_slot'] == 26 and len(project['city_queues_and_names']) == 4
            and all(queue_fields(q) in final['queues'] for q in project['city_queues_and_names']),
            'Original final direct project readback differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T900 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T900 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
