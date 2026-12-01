"""Project and validate the owner-sealed original Crossfire T860–T870 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t800_extract import tile_at
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem

MANIFEST_SHA = '5ae690d5173eb88f13b1488e75fb3d1fcc27710c6e5f80f4bae245aad521ebc3'
INVENTORY_SHA = '884f05fb6a15bdaaaa620b387c122e0bec7415d576fd85da99b4da1ac83f2483'
FOLLOW_ON_SHA = '968de8d59e1c7d6ab752ccb1e31eb7bc9a0123ed898cf47efebe4fae3ed18494'
START = 'campaign-my2961-t860-verified-map'
COMPLETION = 'campaign-my2966-aerospace-complex-completion-notice'
PROCEED = 'campaign-my2966-aerospace-complex-proceed-focused'
LOCATED = 'campaign-my2966-aerospace-postinstall-capital-located'
BASE = 'campaign-my2966-aerospace-postinstall-base-open'
PICKER = 'campaign-my2966-aerospace-postinstall-picker'
FOCUS = 'campaign-my2966-aerospace-postinstall-orbital-focused'
QUEUED = 'campaign-my2966-aerospace-postinstall-orbital-queued'
RETURN = 'campaign-my2966-aerospace-postinstall-orbital-map-return'
AWARD = 'campaign-my2968-photon-wave-mechanics-award'
CHOOSER = 'campaign-my2968-after-photon-wave-mechanics'
SELECTED = 'campaign-my2968-monopole-magnets-selected'
FINAL = 'campaign-my2971-t870-verified-map'
NAMED = {
    START: (861, 0, 41, 211),
    COMPLETION: (866, 1, 41, 221),
    PROCEED: (866, 1, 41, 221),
    LOCATED: (866, 0, 41, 221),
    BASE: (866, 0, 41, 221),
    PICKER: (866, 1, 41, 221),
    FOCUS: (866, 1, 41, 221),
    QUEUED: (866, 0, 41, 221),
    RETURN: (866, 0, 41, 221),
    AWARD: (868, 1, 41, 223),
    CHOOSER: (868, 1, 41, 223),
    SELECTED: (868, 0, 41, 223),
    FINAL: (871, 0, 41, 224),
}
SETTLED_COUNTS = ((41, 211), (41, 212), (41, 213), (41, 216), (41, 221), (41, 221), (41, 222), (41, 223), (41, 225), (41, 226), (41, 224))
ORDER = ('MY2961', START, *(f'MY{y}' for y in range(2962, 2966)), COMPLETION, PROCEED, 'MY2966',
         LOCATED, BASE, PICKER, FOCUS, QUEUED, RETURN, 'MY2967', AWARD, CHOOSER, SELECTED,
         *(f'MY{y}' for y in range(2968, 2972)), FINAL)
PROJECT_ORDER = (*(f'MY{y}' for y in range(2961, 2966)), COMPLETION, 'MY2966', QUEUED,
                 *(f'MY{y}' for y in range(2967, 2972)))
LINKS = ((2572, COMPLETION, 'proceed'), (2573, PROCEED, 'ok'), (2578, PICKER, 'orbital-power-transmitter'),
         (2579, FOCUS, 'ok'), (2585, AWARD, 'ok'), (2586, CHOOSER, 'card-1'))
LABELS = {'18': 'Monopole Magnets', '40': 'Photon/Wave Mechanics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
AWARD_OK = [252, 649, 772, 669]
AUDIT_NAME = 'campaign-my2966-aerospace-orbital-production-audit.private.json'
AUDIT_SHA = 'b77b088bf7a56825d84d33a617249a0a3d343a73e9af5e767b7c71624d376964'
PRIOR = 'campaign-my2921-orbit-capital-picker'
PRIOR_SHA = 'd018e865c6cc9d256a6154f427208be2687f1e9a9ec2506f7b57e70594ee063a'
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (860, 861, 2961, 239276, '2e46700a8ee4bcdb96cddf761db46fc15ef930d057679b6878c599c7e2727950'),
    (870, 871, 2971, 239952, '73c0150fcece33e1ec8369249d96940f9919f19af67c98a302a613d7aeba8e4e'),
)
EPISODE_INPUTS = [
    {'index': 2572, 'action': 'click', 'point': [510, 452], 'native_year': 2966},
    {'index': 2573, 'action': 'click', 'point': [675, 482], 'native_year': 2966},
    {'index': 2575, 'action': 'click', 'point': [800, 657], 'native_year': 2966},
    {'index': 2576, 'action': 'click', 'point': [384, 288], 'native_year': 2966},
    {'index': 2577, 'action': 'click', 'point': [187, 724], 'native_year': 2966},
    {'index': 2578, 'action': 'click', 'point': [377, 445], 'native_year': 2966},
    {'index': 2579, 'action': 'click', 'point': [561, 515], 'native_year': 2966},
    {'index': 2580, 'action': 'key', 'key': 'Escape', 'native_year': 2966},
    {'index': 2585, 'action': 'click', 'point': [512, 658], 'native_year': 2968},
    {'index': 2586, 'action': 'click', 'point': [390, 278], 'native_year': 2968},
]
TURN_INDICES = (2562, 2564, 2566, 2568, 2570, 2581, 2583, 2588, 2590, 2592)
TURN_INPUTS = [
    {'index': index, 'action': 'turn-complete', 'point': [890, 584], 'native_year': year}
    for index, year in zip(TURN_INDICES, range(2961, 2971), strict=True)
]
# MY2966 paint predates the new project picker and map return.
TURN_LINKS = tuple((action['index'], f"MY{action['native_year']}", 'turn-complete')
                   for action in TURN_INPUTS if action['native_year'] != 2966)
INPUTS = sorted(EPISODE_INPUTS + TURN_INPUTS, key=lambda action: action['index'])


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    links = sorted((*LINKS, *TURN_LINKS))
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T870 seal directory')
    manifest = read(root / 'manifest.private.json', binary=True)
    manifest_sha = sha256(manifest).hexdigest()
    files = json.loads(manifest)['files']
    require(manifest_sha == MANIFEST_SHA and world_hash(files) == INVENTORY_SHA,
            'Original T870 seal inventory or manifest differs')
    require(isinstance(files, dict) and len(files) == 93
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T870 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-870.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T870 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2961, 2972)}, 'Unexpected T870 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in (*PROJECT_ORDER, AWARD):
        stem = source_stem(identity)
        current, state = stages[identity], raw[identity]
        data = witness(identity, 'living-refinery-and-aerospace', stem=stem, frame_key='source_frame_sha256')
        require(data['source_checkpoint'] == stem + '.private.json' and data['source_frame'] == frame_name(identity)
                and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['source_original_session_sha256'] == SESSION_SHA
                and (data['native_turn'], data['actual_year']) == (current['native']['turn'], current['year'])
                and all(queue_fields(q) in state['queues'] for q in data['city_queues_and_names']),
                'Original direct project source differs')
        current['project_readback'] = {key: data[key] for key in (
            'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    for identity in (COMPLETION, QUEUED):
        city = witness(identity, 'late-gaian-city')
        current, state = stages[identity], raw[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (866, 2966)
                and city['base'] in state['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              state['all_faction_diplomacy']['relationships'].items()},
                'Original capital treasury or facility witness differs')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    controls = witness(COMPLETION, 'controls', frame_key='source_frame_sha256')
    require(controls['focused_frame_sha256'] == stages[PROCEED]['source']['frame_sha256']
            and controls['size'] == [1024, 768] and controls['space'] == 'viewport pixels from the top left'
            and controls['actual_input'] == [[510, 452], [675, 482]], 'Original Proceed focus source differs')
    stages[PROCEED]['source']['controls_sha256'] = stages[COMPLETION]['source']['controls_sha256']
    for identity, focus in ((COMPLETION, controls['default_focused']), (PROCEED, controls['subsequent_focused'])):
        current = stages[identity]
        current['paint'] = [
            row(c['id'], c['label'], c['painted_control']) | {'focused': c['id'] == focus}
            for c in controls['controls']
        ] + [row(c['id'] + '-glyph', c['label'], c['glyph']) for c in controls['controls']]

    located = witness(LOCATED, 'colony-route')
    current, state = stages[LOCATED], raw[LOCATED]
    require(located['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and located['original_executable_sha256'] == executable and located['session_sha256'] == SESSION_SHA
            and (located['native_turn'], located['year']) == (866, 2966)
            and located['selection'] == state['active_selection'] and located['viewport_size'] == [1024, 768]
            and all(t == tile_at(state, [t['x'], t['y']]) for t in located['native_tiles']),
            'Original capital route source differs')
    current.update(native_selection=located['selection'], scoped_tiles=located['native_tiles'], paint=located['paint'],
                   native_camera={('top_left_tile' if k == 'origin_tile' else k): v for k, v in located['camera'].items()})

    for identity in (PICKER, FOCUS):
        data = witness(identity, 'native-picker')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256'], 'Original picker checkpoint differs')
        current['picker'] = picker_fields(data)
        current['paint'] = [row('ok', 'OK', data['measured_controls']['ok']),
                            row('cancel', 'Cancel', data['measured_controls']['cancel'])]
        for entry in data['orbital_and_aerospace_entries']:
            label, paint = entry['option']['label'], entry['paint']
            key = 'orbital-power-transmitter' if entry['option']['id'] == 67 else 'sky-hydroponics-lab'
            current['paint'].extend([row(key, label, paint['card']) | {'focused': paint['focused']},
                                     row(key + '-title', label, paint['title_extent'])])

    award_ok = witness(AWARD, 'ocr', stem='pending-2584')
    sealed('pending-2584.png', binary=True)
    require(files['pending-2584.png']['sha256'] == award_ok['frame_sha256']
            and [AWARD_OK, 'OK'] in award_ok['measured_controls'], 'Measured original award OK differs')
    stages[AWARD]['paint'] = [row('ok', 'OK', AWARD_OK)]
    for identity, labels in ((COMPLETION, {'Children of Earth builds Aerospace Complex.'}),
                             (FOCUS, {'Orbital Power', 'Transmitter'}),
                             (AWARD, {'Photon/Wave Mechanics', 'Photon Wall (5}'})):
        ocr = witness(identity, 'ocr-lines')
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original OCR viewport differs')
        stages[identity]['paint'].extend(row(f'notice-line-{i}', p['label'], p['bounds'])
                                         for i, p in enumerate(ocr['lines']) if p['label'] in labels)

    chooser = witness(CHOOSER, 'research-geometry')
    require(chooser['source'] == CHOOSER + '.png' and chooser['size'] == COORDINATES['viewport_size']
            and chooser['space'] == COORDINATES['paint']
            and [c['column'] for c in chooser['cards']] == [0, 1, 2, 3], 'Original research chooser differs')
    caption = chooser['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in chooser['cards']:
        key, title = f"card-{card['column']}", card['title']
        paint.extend([row(key, title['painted_label'], card['card_bounds']),
                      row(key + '-title', title['painted_label'], title['bounds'])])
        paint.extend(row(f'{key}-title-{i}', line['painted_label'], line['bounds'])
                     for i, line in enumerate(title.get('lines', ())))
    stages[CHOOSER]['paint'] = paint

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA
            and files[PRIOR + '.native-picker.private.json']['sha256'] == PRIOR_SHA, 'Original production audit differs')
    combined = sealed(AUDIT_NAME)
    prior = sealed(PRIOR + '.native-picker.private.json')
    sealed(PRIOR + '.png', binary=True)
    require(prior['frame_sha256'] == files[PRIOR + '.png']['sha256'], 'Earlier original catalogue frame differs')
    audit = {'source_sha256': AUDIT_SHA, 'prior_catalogue_readback': picker_fields(prior),
             'prior_catalogue_source': {key: prior[key] for key in ('checkpoint_sha256', 'frame_sha256')}, **combined}

    research_name = 'research-observed-my2961-my2971.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2961, 2971)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2961, 2972)), 'Original annual research differs')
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
    actions = []
    for entry in proof['original_actions']:
        if entry['index'] not in wanted:
            continue
        action = {key: entry[key] for key in ('index', 'action', 'point', 'key') if key in entry}
        action['native_year'] = entry['year'] if entry['action'] == 'turn-complete' else entry['native_year']
        actions.append(action)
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
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': manifest_sha, 'inventory_sha256': INVENTORY_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions), 'save_receipts': saves,
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T870 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'inventory_sha256': INVENTORY_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T870 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T870 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T870 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2961])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T870 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T870 element')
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


    validate_audit(stages, doc['audit'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2968, '1', 40)], 'Original annual research projection differs')


def picker_fields(receipt):
    return {key: receipt[key] for key in ('native_turn', 'city_slot', 'city_tile', 'owner', 'selected_index',
                                          'first_index', 'visible', 'orbital_and_aerospace_entries', 'native_options')}


ORBITAL_OPTIONS = (
    (20, 65, 'Sky Hydroponics Lab', '+1 Nutrient ALL BASES', [176, 393, 308, 498], [181, 400, 300, 426]),
    (21, 67, 'Orbital Power Transmitter', '+1 Energy ALL BASES', [311, 393, 443, 498], [337, 400, 415, 426]),
)


def validate_picker(data, selected):
    require(data == picker_fields(data)
            and (data['native_turn'], data['city_slot'], data['city_tile'], data['owner'],
                 data['selected_index'], data['first_index'], data['visible']) == (866, 39, [0, 38], 1, selected, 5, 20)
            and len(data['native_options']) == 24
            and all(o.keys() == {'id', 'label', 'details'} and type(o['id']) is int
                    and isinstance(o['details'], list) and all(isinstance(d, str) for d in o['details'])
                    for o in data['native_options']), 'Original orbital picker inventory differs')
    expected = []
    for index, identifier, label, detail, bounds, glyph in ORBITAL_OPTIONS:
        option = {'id': identifier, 'label': label, 'details': ['96 turns', detail]}
        require(data['native_options'][index] == option, 'Original orbital choice differs')
        expected.append({'index': index, 'option': option, 'visible': True,
                         'paint': {'card': bounds, 'title_extent': glyph, 'focused': selected == index}})
    require(data['orbital_and_aerospace_entries'] == expected, 'Original measured orbital card differs')


def sole_project_change(before, after):
    """Check that the measured apply changes only the capital project in this projection."""
    old, new = before['native'], after['native']
    require(old['turn'] == new['turn'] == 866, 'Original orbital apply was not same-year')
    old_base, = [b for b in old['bases'] if (b['owner'], b['x'], b['y']) == (1, 0, 38)]
    old_queue, = [q for q in before['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
    require((old_base['runtime_id'], old_base['project_id'], old_queue['base_slot'], old_queue['project'],
             old_queue['minerals']) == (39, -69, 39, -69, 0), 'Original pre-apply capital differs')
    bases = [b | {'project_id': -67} if b is old_base else b for b in old['bases']]
    queues = [q | {'project': -67} if q is old_queue else q for q in before['queues']]
    require(after == before | {'native': old | {'bases': bases}, 'queues': queues},
            'Original same-year apply changed more than the capital project')


def validate_audit(stages, audit):
    require(audit.keys() == {'source_sha256', 'prior_catalogue_readback', 'prior_catalogue_source',
                             'scope', 'recording', 'installation_notice_controls', 'prior_catalogue',
                             'post_installation_catalogue', 'selected_catalogue', 'selected_original_entry',
                             'original_selection', 'original_confirmation', 'same_year_apply_world_sources',
                             'only_native_city_project_changed'}
            and audit['source_sha256'] == AUDIT_SHA
            and audit['scope'] == ('one actual original longitudinal campaign, earlier comparison differs in elapsed '
                                   'years and other research. No launch or orbital yield measured.')
            and audit['only_native_city_project_changed'] is True, 'Original Aerospace audit scope differs')
    require(audit['prior_catalogue'] == {'name': PRIOR + '.native-picker.private.json', 'sha256': PRIOR_SHA}
            and audit['prior_catalogue_source'].keys() == {'checkpoint_sha256', 'frame_sha256'}
            and all(SHA256.fullmatch(v) for v in audit['prior_catalogue_source'].values()),
            'Original earlier picker provenance differs')
    prior = audit['prior_catalogue_readback']
    require(prior == picker_fields(prior)
            and (prior['native_turn'], prior['city_slot'], prior['city_tile'], prior['owner']) == (821, 44, [0, 38], 1)
            and len(prior['native_options']) == 24
            and all('orbital' not in q['label'].lower() and 'sky hydroponics' not in q['label'].lower()
                    for q in prior['native_options']), 'Original earlier picker scope differs')
    for key, identity, suffix in (('installation_notice_controls', COMPLETION, 'controls'),
                                  ('post_installation_catalogue', PICKER, 'native-picker'),
                                  ('selected_catalogue', FOCUS, 'native-picker')):
        require(audit[key] == {'name': identity + f'.{suffix}.private.json',
                               'sha256': stages[identity]['source'][f'{suffix}_sha256']},
                'Original Aerospace input source differs')
    require(audit['same_year_apply_world_sources'] == [
        {'name': identity + '.private.json', 'sha256': stages[identity]['source']['checkpoint_sha256']}
        for identity in (FOCUS, QUEUED)]
        and audit['selected_original_entry'] == stages[FOCUS]['picker']['orbital_and_aerospace_entries'][1]
        and audit['original_selection'] == [377, 445] and audit['original_confirmation'] == [561, 515],
        'Original same-year apply audit differs')
    for identity, data in zip(PROJECT_ORDER, audit['recording'], strict=True):
        stage = stages[identity]
        names = {q['city_name']: q for q in stage['project_readback']['city_queues_and_names']}
        require(data == {'name': source_stem(identity) + '.living-refinery-and-aerospace.private.json',
                         'sha256': stage['source']['living-refinery-and-aerospace_sha256'], 'year': stage['year'],
                         'turn': stage['native']['turn'], 'capital': names['Children of Earth'],
                         'society_grid': names['Society Grid']}, 'Original production audit stage differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2961']['world']
            and stages[FINAL]['world'] == stages['MY2971']['world'], 'Original campaign seam differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    stock = (59, 60, 61, 62, 63, 0, 0, 0, 1, 2, 3, 4, 5)
    projects = (-29,) * 6 + (-69,) + (-67,) * 6
    for identity, minerals, project in zip(PROJECT_ORDER, stock, projects, strict=True):
        readback = stages[identity]['project_readback']
        queues = readback['city_queues_and_names']
        require(readback['original_catalogue_labels'] == PROJECT_LABELS and readback['project_id'] == 93
                and readback['project_location_slot'] == 26 and len(queues) == 4
                and len({tuple(q['tile']) for q in queues}) == 4
                and all(queue_fields(q) in at(identity)['queues'] for q in queues),
                'Original direct project or queue linkage differs')
        capital, refinery = (next(q for q in queues if q['tile'] == tile) for tile in ([0, 38], [17, 13]))
        facilities = [1, 3, 4, 6, 7] + ([29] if stages[identity]['native']['turn'] >= 866 else [])
        require((capital['base_slot'], capital['owner'], capital['project'], capital['minerals'],
                 capital['installed_facilities']) == (39, 1, project, minerals, facilities)
                and (refinery['city_name'], refinery['base_slot'], refinery['owner']) == ('Society Grid', 26, 2),
                'Original capital stock, facility, or Society Grid site differs')
    for identity, treasury in ((COMPLETION, 1219), (QUEUED, 1223)):
        city = stages[identity]['city_witness']
        readback = next(q for q in stages[identity]['project_readback']['city_queues_and_names'] if q['tile'] == [0, 38])
        require(city['base'] in at(identity)['native']['bases']
                and (city['base']['owner'], city['base']['x'], city['base']['y']) == (1, 0, 38)
                and city['installed_facility_ids'] == readback['installed_facilities']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in at(identity)['relationships'].items()}
                and city['faction_energy']['player:1'] == treasury, 'Original Aerospace treasury or city differs')
    for identity, expected in ((PROCEED, -29), (LOCATED, -69), (BASE, -69),
                               (PICKER, -69), (FOCUS, -69), (RETURN, -67)):
        (capital,) = [q for q in at(identity)['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
        require((capital['base_slot'], capital['project'], capital['minerals']) == (39, expected, 0),
                'Original intervening capital queue differs')
    sole_project_change(at(FOCUS), at(QUEUED))
    require(stages[PICKER]['picker']['native_options'] == stages[FOCUS]['picker']['native_options'],
            'Original orbital choices changed before apply')
    for identity, selected in ((PICKER, 22), (FOCUS, 21)):
        validate_picker(stages[identity]['picker'], selected)
        require(row('ok', 'OK', [512, 505, 612, 525]) in stages[identity]['paint']
                and row('orbital-power-transmitter', 'Orbital Power Transmitter', [311, 393, 443, 498])
                | {'focused': selected == 21} in stages[identity]['paint'], 'Original picker paint differs')

    for identity, focused in ((COMPLETION, 'zoom'), (PROCEED, 'proceed')):
        paint = {p['id']: p for p in stages[identity]['paint']}
        require(paint['proceed'] == row('proceed', 'PROCEED', [183, 442, 838, 462])
                | {'focused': focused == 'proceed'}
                and paint['ok'] == row('ok', 'OK', [514, 472, 838, 492]) | {'focused': False}
                and paint['zoom']['focused'] == (focused == 'zoom'), 'Original completion focus or bounds differ')
    require(any((p['label'], p['bounds']) == ('Children of Earth builds Aerospace Complex.', [390, 293, 700, 308])
                for p in stages[COMPLETION]['paint'])
            and row('ok', 'OK', AWARD_OK) in stages[AWARD]['paint']
            and any((p['label'], p['bounds']) == ('Photon Wall (5}', [257, 474, 348, 488])
                    for p in stages[AWARD]['paint'])
            and row('card-1', 'MONOPOLE MAGNETS', [276, 206, 507, 587]) in stages[CHOOSER]['paint'],
            'Original completion, award, or research geometry differs')
    for identity, target, labs in ((AWARD, -1, 165), (CHOOSER, -1, 165),
                                   (SELECTED, 18, 6), ('MY2968', 18, 6), (FINAL, 18, 31)):
        player = at(identity)['native']['players'][0]
        require(40 in player['owned_tech_ids'] and (player['research_target'], player['research_accumulated'])
                == (target, labs), 'Original Gaian research phase differs')
    hive = at(FINAL)['native']['players'][1]
    require((hive['research_target'], hive['research_accumulated']) == (88, 4063), 'Original final Hive research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T870 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T870 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
