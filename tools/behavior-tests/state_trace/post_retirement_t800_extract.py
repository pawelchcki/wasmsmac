"""Project and validate the sealed original Crossfire T790–T800 campaign."""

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
from state_trace.post_retirement_t770_extract import validate_research_point

MANIFEST_SHA = 'd530430f557b8c6b997b9891e7b257d52be8dbe5c905d33fa6331d69f41e8ce6'
FOLLOW_ON_SHA = '4b50ea786731dd65385ccb8bd60e585d531b6ffffb3ad040eef6ae5875736016'
START = 'campaign-my2891-t790-verified-map'
LOCATED = 'campaign-my2891-fungicide-plant-capital-located'
CONTEXT = 'campaign-my2891-fungicide-plant-context'
ACTIVATE = 'campaign-my2891-fungicide-plant-activation'
FIRST_SELECTION = 'campaign-my2891-fungicide-plant-former-ready'
HELD = 'campaign-my2891-fungicide-plant-capital-held-redux'
REACTIVATE = 'campaign-my2891-fungicide-plant-activation-redux'
CONFIRMED = 'campaign-my2891-fungicide-plant-actor-confirmed'
NORTH1 = 'campaign-my2891-fungicide-plant-first-north'
NORTH2 = 'campaign-my2891-fungicide-plant-second-north'
RESET = 'campaign-my2892-fungicide-plant-before-third-step'
SITE = 'campaign-my2892-fungicide-plant-site-arrival'
PLANT = 'campaign-my2892-fungicide-plant-site-terraform-expanded'
NOTICE = 'campaign-my2892-fungicide-plant-assigned'
FOCUS = 'campaign-my2892-fungicide-plant-replace-farm-focus'
COMMIT = 'campaign-my2892-fungicide-plant-replacement-committed'
FIRST = 'campaign-my2893-fungicide-plant-first-upkeep'
NEAR = 'campaign-my2896-fungicide-plant-near-complete'
PLANTED = 'campaign-my2897-fungicide-plant-completed'
READY = 'campaign-my2898-fungicide-remove-ready'
TUTORIAL = 'campaign-my2898-fungicide-remove-menu-settled'
CLOSED = 'campaign-my2898-fungicide-xenofungus-tutorial-closed'
REMOVE = 'campaign-my2898-fungicide-remove-terraform-expanded'
REMOVING = 'campaign-my2898-fungicide-remove-assigned'
AWARD = 'campaign-my2899-orbital-spaceflight-award'
CHOOSER = 'campaign-my2899-after-orbital-spaceflight'
SELECTED = 'campaign-my2899-advanced-spaceflight-selected'
UPKEEP = 'campaign-my2899-fungicide-remove-first-upkeep'
REMOVED = 'campaign-my2900-fungicide-remove-completed'
VERIFIED = 'campaign-my2901-t800-verified-map'
NAMED = {
    START: (791, 0, 148),
    LOCATED: (791, 0, 148),
    CONTEXT: (791, 1, 148),
    ACTIVATE: (791, 1, 148),
    FIRST_SELECTION: (791, 0, 148),
    HELD: (791, 0, 148),
    REACTIVATE: (791, 1, 148),
    CONFIRMED: (791, 0, 148),
    NORTH1: (791, 0, 148),
    NORTH2: (791, 0, 148),
    RESET: (792, 0, 150),
    SITE: (792, 0, 150),
    PLANT: (792, 1, 150),
    NOTICE: (792, 1, 150),
    FOCUS: (792, 1, 150),
    COMMIT: (792, 0, 150),
    FIRST: (793, 0, 150),
    NEAR: (796, 0, 155),
    PLANTED: (797, 0, 156),
    READY: (798, 0, 157),
    TUTORIAL: (798, 0, 157),
    CLOSED: (798, 0, 157),
    REMOVE: (798, 1, 157),
    REMOVING: (798, 0, 157),
    AWARD: (799, 1, 157),
    CHOOSER: (799, 1, 157),
    SELECTED: (799, 0, 157),
    UPKEEP: (799, 0, 157),
    REMOVED: (800, 0, 157),
    VERIFIED: (801, 0, 154),
}
ORDER = (
    'MY2891', START, LOCATED, CONTEXT, ACTIVATE, FIRST_SELECTION, HELD, REACTIVATE, CONFIRMED, NORTH1, NORTH2,
    'MY2892', RESET, SITE, PLANT, NOTICE, FOCUS, COMMIT,
    FIRST, 'MY2893', 'MY2894', 'MY2895', NEAR, 'MY2896', PLANTED, 'MY2897',
    'MY2898', READY, TUTORIAL, CLOSED, REMOVE, REMOVING,
    AWARD, CHOOSER, SELECTED, UPKEEP, 'MY2899', REMOVED, 'MY2900', 'MY2901', VERIFIED,
)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
LABELS = {'66': 'Advanced Spaceflight', '77': 'Orbital Spaceflight', '88': 'Transcendent Thought'}
SAVES = ((790,
  791,
  2891,
  237500,
  'febaffe1d18e70de2ac6aeaf4fc06823a2905d4b12aaa0f07a6997e1f8b9a72e'),
 (800,
  801,
  2901,
  237812,
  '2dcfda5607324da8be0891c070762610b6fc44787a7280e5000ae1fc297876fd'))
INPUTS = [{'index': 2352, 'action': 'click', 'point': [800, 657], 'native_year': 2891},
 {'index': 2353, 'action': 'click', 'point': [511, 319], 'native_year': 2891},
 {'index': 2354, 'action': 'click', 'point': [415, 484], 'native_year': 2891},
 {'index': 2355, 'action': 'click', 'point': [360, 569], 'native_year': 2891},
 {'index': 2356, 'action': 'key', 'key': 'h', 'native_year': 2891},
 {'index': 2357, 'action': 'click', 'point': [511, 319], 'native_year': 2891},
 {'index': 2358, 'action': 'click', 'point': [237, 484], 'native_year': 2891},
 {'index': 2359, 'action': 'click', 'point': [360, 569], 'native_year': 2891},
 {'index': 2360, 'action': 'key', 'key': 'KP_Up', 'native_year': 2891},
 {'index': 2361, 'action': 'key', 'key': 'KP_Up', 'native_year': 2891},
 {'index': 2364, 'action': 'key', 'key': 'KP_Up', 'native_year': 2892},
 {'index': 2365, 'action': 'click', 'point': [60, 539], 'native_year': 2892},
 {'index': 2366, 'action': 'click', 'point': [27, 447], 'native_year': 2892},
 {'index': 2367, 'action': 'click', 'point': [27, 447], 'native_year': 2892},
 {'index': 2368, 'action': 'click', 'point': [315, 231], 'native_year': 2892},
 {'index': 2369, 'action': 'click', 'point': [313, 373], 'native_year': 2892},
 {'index': 2370, 'action': 'click', 'point': [510, 402], 'native_year': 2892},
 {'index': 2383, 'action': 'click', 'point': [60, 539], 'native_year': 2898},
 {'index': 2384, 'action': 'click', 'point': [250, 735], 'native_year': 2898},
 {'index': 2385, 'action': 'click', 'point': [60, 539], 'native_year': 2898},
 {'index': 2386, 'action': 'click', 'point': [27, 447], 'native_year': 2898},
 {'index': 2387, 'action': 'click', 'point': [315, 191], 'native_year': 2898},
 {'index': 2390, 'action': 'click', 'point': [512, 658], 'native_year': 2899},
 {'index': 2391, 'action': 'click', 'point': [390, 278], 'native_year': 2899}]
LINKS = (
    (2353, CONTEXT, 'activate'), (2355, ACTIVATE, 'ok'),
    (2368, PLANT, 'plant-fungus'), (2369, NOTICE, 'continue'), (2370, NOTICE, 'ok'),
    (2384, TUTORIAL, 'close'), (2387, REMOVE, 'remove-fungus'), (2390, AWARD, 'ok'),
    (2391, CHOOSER, 'card-1'),
)
NATIVE_WITNESSES = (
    LOCATED, FIRST_SELECTION, HELD, CONFIRMED, NORTH1, NORTH2, RESET, SITE, NOTICE, COMMIT,
    FIRST, PLANTED, READY, REMOVING, REMOVED, VERIFIED,
)
SETTLED_COUNTS = (148, 150, 150, 153, 155, 155, 156, 157, 157, 157, 154)
FARM = 0x8000
FUNGUS = 0x20
APPROACH_ITEMS = 0x20108400
INITIAL_ITEMS = 0x20108402
PLANTED_ITEMS = 0x20100422
CLEARED_ITEMS = 0x20100402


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
            'Expected an owner-only T800 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 152
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T800 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-800.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T800 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2891, 2902)}, 'Unexpected T800 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in ORDER:
        state = raw[identity]
        stages[identity]['scoped_tiles'] = [tile_at(state, [0, 32])]
    start = witness(START, 'colony-route')
    require(start['checkpoint_sha256'] == stages[START]['source']['checkpoint_sha256']
            and start['original_executable_sha256'] == executable and start['session_sha256'] == SESSION_SHA
            and start['selection'] == raw[START]['active_selection'], 'Original T790 map witness differs')
    stages[START].update(native_selection=start['selection'], paint=start['paint'],
                         native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                        for key, value in start['camera'].items()})
    for identity in NATIVE_WITNESSES:
        data = witness(identity, 'fungicide-native', frame_key='source_frame_sha256')
        stage_data, state = stages[identity], raw[identity]
        require(data['source_checkpoint_sha256'] == stage_data['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (stage_data['native']['turn'], stage_data['year'])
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
        stage_data.update(native_selection=data['selection'], scoped_tiles=terrain,
                          native_camera_words=data['camera_words'], fungicidal_formers=data['fungicidal_formers'])

    for identity in (LOCATED, HELD):
        data = witness(identity, 'secondary-mouse', frame_key='source_frame_sha256')
        source = stages[identity]['source']
        require(data['source_checkpoint_sha256'] == source['checkpoint_sha256']
                and data['native_receipt_sha256'] == source['fungicide-native_sha256'],
                'Original secondary mouse source differs')
        stages[identity]['secondary_mouse'] = {key: data[key] for key in ('tile', 'viewport_point', 'input')}

    name = SITE + '.site-eligibility.private.json'
    eligibility = sealed(name)
    current = stages[SITE]
    require(eligibility['source_sha256'] == current['source']['checkpoint_sha256']
            and eligibility['original_executable_sha256'] == executable, 'Original workable-area witness differs')
    current['source']['site_eligibility_sha256'] = files[name]['sha256']
    current['site_eligibility'] = {key: eligibility[key] for key in (
        'sourced_native_offsets', 'bases', 'site', 'site_outside_both_workable_areas')}

    context = witness(CONTEXT, 'activate-command')
    stages[CONTEXT]['paint'] = [row('activate', context['label'], context['row_bounds']),
                                row('activate-glyph', context['label'], context['glyph_bounds'])]
    activation = witness(ACTIVATE, 'activation-control')
    (former_control,) = activation['elements']
    stages[ACTIVATE]['paint'] = [row('former-row', former_control['label'], former_control['bounds']),
                                 row('ok', 'OK', activation['ok_control'])]
    for identity in (PLANT, REMOVE):
        menu = witness(identity, 'menu')['locations']
        require(menu['size'] == [1024, 768] and menu['space'] == COORDINATES['paint'],
                'Original Terraform menu viewport differs')
        paint = []
        for element in menu['elements']:
            if element['id'] in ('header-5', 'header-5-label'):
                paint.append(element)
            label = element['label'] or ''
            if label.startswith(('PLANT FUNGUS', 'REMOVE FUNGUS')):
                kind = 'plant-fungus' if label.startswith('PLANT') else 'remove-fungus'
                suffix = '-glyph' if element['role'] == 'text' else ''
                paint.append(row(kind + suffix, label, element['bounds']))
        stages[identity]['paint'] = paint

    form = witness(NOTICE, 'controls', stem=NOTICE.replace('-assigned', '-replace-farm-notice'))
    stages[NOTICE]['paint'] = [
        row(control['id'], control['label'], control['painted_control_bounds'])
        for control in form['controls']
    ] + [row(control['id'] + '-glyph', control['label'], control['glyph_bounds']) for control in form['controls']]
    ocr = witness(NOTICE, 'ocr')
    report = 'A PREVIOUS TERRAIN ENHANCEMENT (FARM) WILL BE REPLACED BY THIS'
    (bounds,) = [bounds for bounds, text in ocr['blocks'] if 'PLANETARY ECOLOGIST' in text and report in text]
    stages[NOTICE]['paint'].append(row('replacement-report-block', report, bounds)
                                  | {'measurement': 'OCR block excerpt'})
    stages[NOTICE]['default_choice'] = form['default']
    tutorial = witness(TUTORIAL, 'tutorial-control')
    stages[TUTORIAL]['paint'] = [row('close', tutorial['label'], tutorial['control_bounds']),
                                 row('close-glyph', tutorial['label'], tutorial['glyph_bounds'])]

    hud_labels = {'Fungicidal Fusion', 'Formers', '(0-1-2*2, Fungicidal)', 'Plant Fungus',
                  'Remove Fungus', 'Xenofungus'}
    for identity in (COMMIT, PLANTED, REMOVING, REMOVED, READY):
        hud = witness(identity, 'ocr-lines')
        require(hud['size'] == [1024, 768] and hud['space'] == COORDINATES['paint'], 'Original former HUD differs')
        stages[identity]['paint'] = [
            row(f'former-hud-{i}', entry['label'], entry['bounds'])
            for i, entry in enumerate(hud['lines'])
            if entry['label'] in hud_labels or (
                identity == READY and entry['label'] in (
                    'Xenofungus is a plant form nativ', 'in squares containing fungus unl'))
        ]

    award_control = witness(AWARD, 'ocr', stem='pending-2389')
    title = witness(AWARD, 'ocr-lines')['lines'][0]
    require([AWARD_OK, 'OK'] in award_control['measured_controls'], 'Measured original award OK differs')
    stages[AWARD]['paint'] = [row('award-title', title['label'], title['bounds']), row('ok', 'OK', AWARD_OK)]
    chooser = witness(CHOOSER, 'research-geometry')
    require(chooser['source'] == CHOOSER + '.png' and chooser['size'] == [1024, 768]
            and chooser['space'] == COORDINATES['paint'], 'Original research card source differs')
    stages[CHOOSER]['paint'] = [row('caption', chooser['caption']['painted_label'], chooser['caption']['bounds'])]
    for i, card in enumerate(chooser['cards']):
        title = card['title']
        stages[CHOOSER]['paint'].extend([
            row(f'card-{i}', title['painted_label'], card['card_bounds']),
            row(f'card-{i}-title', title['painted_label'], title['bounds']),
            *(row(f'card-{i}-title-{j}', line['painted_label'], line['bounds'])
              for j, line in enumerate(title.get('lines', ()))),
        ])

    research_name = 'research-observed-my2891-my2901.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2891, 2901)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2891, 2902)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, VERIFIED):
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
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


AWARD_OK = [252, 649, 772, 669]


def tile_at(state, tile):
    (packed,) = [entry for entry in state['world_tiles']['tiles'] if entry[1:3] == tile]
    return dict(zip(TILE_COLUMNS, packed, strict=True))


def validate_items(before, planted, cleared):
    require((before, planted, cleared) == (INITIAL_ITEMS, PLANTED_ITEMS, CLEARED_ITEMS)
            and before ^ planted == FARM | FUNGUS and planted ^ cleared == FUNGUS
            and not cleared & FARM, 'Original Farm and fungus item transition differs')


def validate(doc):
    """Check normalized T800 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T800 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T800 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T800 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = ((int(identity[2:]) - 2100, 0, SETTLED_COUNTS[int(identity[2:]) - 2891])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (46, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T800 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T800 element')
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


    verify_focal_route(stages, worlds)
    validate_control_bounds(stages)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2899, '1', 77)], 'Original annual research projection differs')



CONTROL_BOUNDS = {
    (CONTEXT, 'activate'): [385, 309, 638, 329],
    (ACTIVATE, 'former-row'): [265, 476, 532, 491],
    (ACTIVATE, 'ok'): [211, 559, 508, 579],
    (PLANT, 'plant-fungus'): [140, 221, 491, 241],
    (NOTICE, 'continue'): [270, 361, 751, 382],
    (NOTICE, 'ok'): [270, 389, 751, 414],
    (TUTORIAL, 'close'): [24, 725, 474, 745],
    (REMOVE, 'remove-fungus'): [140, 181, 491, 201],
    (AWARD, 'ok'): AWARD_OK,
    (CHOOSER, 'card-1'): [276, 206, 507, 587],
}


def validate_control_bounds(stages):
    for (identity, element), bounds in CONTROL_BOUNDS.items():
        (paint,) = [p for p in stages[identity]['paint'] if p['id'] == element]
        require(paint['bounds'] == bounds, f'Original measured bounds differ at {identity}/{element}')


def verify_focal_route(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    seam = '945ceeeb71c6ad1c3400bb2afb2431ee7564a849cdddee037e5bf76d10efb3bc'
    require(stages['MY2891']['world'] == stages[START]['world'] == seam
            and stages['MY2901']['world'] == stages[VERIFIED]['world'],
            'Original T790 overlap or T800 verified world differs')

    phases = (
        (START, 140, 38, 2, 0, 0), (CONFIRMED, 140, 38, 0, 0, 0),
        (NORTH1, 140, 36, 0, 3, 0), (NORTH2, 140, 34, 0, 6, 0),
        (RESET, 140, 34, 0, 0, 0), (SITE, 140, 32, 0, 3, 0),
        (NOTICE, 140, 32, 0, 3, 0), (FOCUS, 140, 32, 0, 3, 0),
        (COMMIT, 140, 32, 15, 6, 2), ('MY2893', 140, 32, 15, 6, 4),
        ('MY2894', 140, 32, 15, 6, 6), ('MY2895', 140, 32, 15, 6, 8),
        ('MY2896', 140, 32, 15, 6, 10), (PLANTED, 140, 32, 0, 6, 0),
        (READY, 140, 32, 0, 0, 0), (REMOVING, 140, 32, 14, 6, 2),
        (UPKEEP, 139, 32, 14, 6, 4), (REMOVED, 137, 32, 0, 6, 0),
        (VERIFIED, 136, 32, 0, 0, 0),
    )
    for identity, slot, y, order, spent, work in phases:
        (actor,) = [a for a in at(identity)['native']['units'] if a['owner'] == 1 and a['prototype_id'] == 70]
        fields = ('runtime_id', 'x', 'y', 'order_code', 'movement_spent', 'work')
        require(tuple(actor[key] for key in fields) == (slot, 0, y, order, spent, work),
                f'Original former phase differs at {identity}')
    for identity in NATIVE_WITNESSES:
        current = stages[identity]
        (actor,) = current['fungicidal_formers']
        require(actor['home_base_id'] == 44
                and {key: value for key, value in actor.items() if key != 'home_base_id'}
                in at(identity)['native']['units']
                and SHA256.fullmatch(current['source']['fungicide-native_sha256'])
                and len(current['native_camera_words']) == 11,
                f'Original direct actor, home or camera differs at {identity}')
    require(stages[VERIFIED]['native_selection'] == {'mode': 1, 'selected_native_slot': 136},
            'Original T800 selection differs')

    first_arrival = ORDER.index(SITE)
    for index, (identity, stage) in enumerate(stages.items()):
        tiles = stage['scoped_tiles']
        require(len({(t['x'], t['y']) for t in tiles}) == len(tiles)
                and all(t.keys() == set(TILE_COLUMNS) and native_tile(t['x'], t['y']) for t in tiles),
                'Invalid native scoped terrain')
        (site,) = [t for t in tiles if (t['x'], t['y']) == (0, 32)]
        turn = stage['native']['turn']
        if index < first_arrival:
            expected, occupant = APPROACH_ITEMS, 2
        else:
            expected = INITIAL_ITEMS if turn < 797 else PLANTED_ITEMS if turn < 800 else CLEARED_ITEMS
            occupant = 1
        require((site['items'], site['occupant_slot'], site['territory_owner_slot']) == (expected, occupant, 1),
                f'Original target tile differs at {identity}')

    def items(identity):
        return next(t['items'] for t in stages[identity]['scoped_tiles'] if (t['x'], t['y']) == (0, 32))

    validate_items(items(COMMIT), items(PLANTED), items(REMOVED))
    eligibility = stages[SITE]['site_eligibility']
    require(eligibility['site'] == [0, 32] and eligibility['site_outside_both_workable_areas'] is True
            and [(base['base_slot'], base['tile']) for base in eligibility['bases']] == [(44, [0, 38]), (45, [4, 38])]
            and all([0, 32] not in base['workable_tiles'] for base in eligibility['bases']),
            'Original site eligibility differs')
    require(stages[NOTICE]['default_choice'] == 'Cancel action', 'Original replacement default differs')
    selected = stages[FIRST_SELECTION]['native_selection']
    require(selected == {'mode': 1, 'selected_native_slot': 20}
            and any((unit['runtime_id'], unit['owner'], unit['prototype_id']) == (20, 1, 0)
                    for unit in at(FIRST_SELECTION)['native']['units'])
            and stages[CONFIRMED]['native_selection'] == {'mode': 1, 'selected_native_slot': 140},
            'Original activation retry did not retain both actual selections')
    require(stages[SITE]['native_selection'] == {'mode': 1, 'selected_native_slot': 140},
            'Original planting site selection differs')
    for identity in (LOCATED, HELD):
        require(stages[identity]['secondary_mouse'] == {
            'tile': [0, 38], 'viewport_point': [384, 288], 'input': 'original secondary mouse button'},
            'Original secondary mouse readback differs')
    for identity, element, label in (
        (PLANT, 'plant-fungus', 'PLANT FUNGUS (6 TURNS)'),
        (REMOVE, 'remove-fungus', 'REMOVE FUNGUS (3 TURNS)'),
        (AWARD, 'award-title', 'Orbital Spaceflight'),
        (CHOOSER, 'card-1', 'ADVANCED SPACEFLIGHT'),
        (CHOOSER, 'card-0-title-1', 'RRAIN'),
    ):
        require(any(p['id'] == element and p['label'] == label for p in stages[identity]['paint']),
                f'Original measured label differs at {identity}/{element}')

    for identity, owned, target, labs in (
        ('MY2898', False, 77, 126), (AWARD, True, -1, 133), (CHOOSER, True, -1, 133),
        (SELECTED, True, 66, 0), (VERIFIED, True, 66, 14),
    ):
        player = at(identity)['native']['players'][0]
        require((77 in player['owned_tech_ids'], player['research_target'], player['research_accumulated'])
                == (owned, target, labs), 'Original human research phase differs')
    hive = at(VERIFIED)['native']['players'][1]
    require((hive['research_target'], hive['research_accumulated']) == (88, 1825), 'Final Hive research differs')
    (capital,) = [q for q in at(VERIFIED)['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
    require((capital['base_slot'], capital['project'], capital['minerals']) == (44, 70, 30),
            'Final original capital queue differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T800 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T800 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
