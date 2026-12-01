"""Project and validate the owner-sealed original Crossfire T870–T880 continuation."""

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
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback

MANIFEST_SHA = 'b7da9b51b0d1795358d5e7a234c5af7edcee6b6840ac9ec03b99adecf112e4ea'
FOLLOW_ON_SHA = '733fbcaec8ece7a1a32b681465ae5a6e95ffdc09eea1ad5ff3aec3f8761b4ee9'
START = 'campaign-my2971-t870-verified-map'
MAIN = 'campaign-my2971-orbital-prepurchase-main-menu'
HQ = 'campaign-my2971-orbital-prepurchase-hq-menu'
BEFORE_SURVEY = 'campaign-my2971-orbital-prepurchase-satellite-survey'
LOCATED = 'campaign-my2971-orbital-prepurchase-capital-located'
BASE = 'campaign-my2971-orbital-prepurchase-base-open'
QUOTE = 'campaign-my2971-orbital-hurry-quote'
FOCUS = 'campaign-my2971-orbital-hurry-full-payment-focused'
PAID = 'campaign-my2971-orbital-hurry-full-payment-applied'
PAID_HQ = 'campaign-my2971-orbital-postpayment-hq-menu'
PAID_SURVEY = 'campaign-my2971-orbital-postpayment-satellite-survey'
READY = 'campaign-my2971-orbital-postpayment-map-ready'
COMPLETION = 'campaign-my2972-orbital-transmitter-completion-notice'
PROCEED = 'campaign-my2972-orbital-transmitter-completion-proceed-focused'
AFTER_HQ = 'campaign-my2972-orbital-postcompletion-hq-menu'
AFTER_SURVEY = 'campaign-my2972-orbital-postcompletion-satellite-survey'
RETURN = 'campaign-my2972-orbital-postcompletion-map-return'
FINAL_HQ = 'campaign-my2981-orbital-persistence-hq-menu'
FINAL_SURVEY = 'campaign-my2981-orbital-persistence-satellite-survey'
FINAL_RETURN = 'campaign-my2981-orbital-persistence-map-return'
FINAL = 'campaign-my2981-t880-verified-map'
NAMED = {
    START: (871, 0, 41, 224),
    MAIN: (871, 0, 41, 224),
    HQ: (871, 1, 41, 224),
    BEFORE_SURVEY: (871, 1, 41, 224),
    LOCATED: (871, 0, 41, 224),
    BASE: (871, 0, 41, 224),
    QUOTE: (871, 1, 41, 224),
    FOCUS: (871, 1, 41, 224),
    PAID: (871, 0, 41, 224),
    PAID_HQ: (871, 1, 41, 224),
    PAID_SURVEY: (871, 1, 41, 224),
    READY: (871, 0, 41, 224),
    COMPLETION: (872, 1, 41, 226),
    PROCEED: (872, 1, 41, 226),
    AFTER_HQ: (872, 1, 41, 226),
    AFTER_SURVEY: (872, 1, 41, 226),
    RETURN: (872, 0, 41, 226),
    FINAL_HQ: (881, 1, 41, 240),
    FINAL_SURVEY: (881, 1, 41, 240),
    FINAL_RETURN: (881, 0, 41, 240),
    FINAL: (881, 0, 41, 240),
}
SETTLED_COUNTS = ((41, 224), (41, 226), (41, 229), (41, 230), (41, 230), (41, 233), (41, 237), (41, 237), (41, 238), (41, 239), (41, 240))
SETTLED = tuple(f'MY{y}' for y in range(2971, 2982))
ORDER = ('MY2971', START, MAIN, HQ, BEFORE_SURVEY, LOCATED, BASE, QUOTE, FOCUS, PAID, PAID_HQ, PAID_SURVEY,
         READY, COMPLETION, PROCEED, 'MY2972', AFTER_HQ, AFTER_SURVEY, RETURN, *SETTLED[2:],
         FINAL_HQ, FINAL_SURVEY, FINAL_RETURN, FINAL)
PROJECT_ORDER = (*SETTLED, COMPLETION)
INTAKE_ORDER = (*SETTLED, PAID, COMPLETION)
SURVEYS = (BEFORE_SURVEY, PAID_SURVEY, AFTER_SURVEY, FINAL_SURVEY)
LINKS = (
    (2597, HQ, 'orbital-status'), (2598, BEFORE_SURVEY, 'close'),
    (2601, BASE, 'hurry-glyph'), (2602, QUOTE, 'full'), (2603, FOCUS, 'ok'),
    (2608, PAID_SURVEY, 'close'), (2611, COMPLETION, 'proceed'), (2612, PROCEED, 'ok'),
    (2617, AFTER_SURVEY, 'close'), *((2620 + 2 * i, f'MY{2973 + i}', 'turn-complete') for i in range(8)),
)
LABELS = {'18': 'Monopole Magnets', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
AUDIT_NAME = 'campaign-my2972-original-orbital-payment-launch-audit.private.json'
AUDIT_SHA = '632e96ab983bbab02dc7042ab910375c5f2424a89df941dd88d2b920c3f3a7d1'
PROBE_TITLE = 'E3 Governor of Resplendent Oak builds Fusion Speeder Probe Team.'
ORBITAL_COLUMN = 'Orbital Power Transmitter'
COLUMNS = ('Sky Hydroponics Lab', 'Nessus Mining Station', ORBITAL_COLUMN, 'Orbital Defense Pod', 'Geosynchronous Survey Pod')
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (870, 871, 2971, 239952, '73c0150fcece33e1ec8369249d96940f9919f19af67c98a302a613d7aeba8e4e'),
    (880, 881, 2981, 240784, '85be837615ee3cb15e51ba85179826b0cd5fd24bc903fb43d1cb77bfc56d3c38'),
)
INPUTS = [
    {'index': 2595, 'action': 'click', 'point': [60, 539], 'native_year': 2971},
    {'index': 2596, 'action': 'click', 'point': [27, 375], 'native_year': 2971},
    {'index': 2597, 'action': 'click', 'point': [260, 610], 'native_year': 2971},
    {'index': 2598, 'action': 'click', 'point': [636, 520], 'native_year': 2971},
    {'index': 2599, 'action': 'click', 'point': [800, 657], 'native_year': 2971},
    {'index': 2600, 'action': 'click', 'point': [384, 288], 'native_year': 2971},
    {'index': 2601, 'action': 'click', 'point': [187, 743], 'native_year': 2971},
    {'index': 2602, 'action': 'click', 'point': [510, 408], 'native_year': 2971},
    {'index': 2603, 'action': 'click', 'point': [510, 460], 'native_year': 2971},
    {'index': 2604, 'action': 'key', 'key': 'Escape', 'native_year': 2971},
    {'index': 2605, 'action': 'click', 'point': [60, 539], 'native_year': 2971},
    {'index': 2606, 'action': 'click', 'point': [27, 375], 'native_year': 2971},
    {'index': 2607, 'action': 'click', 'point': [260, 610], 'native_year': 2971},
    {'index': 2608, 'action': 'click', 'point': [636, 520], 'native_year': 2971},
    {'index': 2609, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2971},
    {'index': 2611, 'action': 'click', 'point': [510, 452], 'native_year': 2972},
    {'index': 2612, 'action': 'click', 'point': [675, 482], 'native_year': 2972},
    {'index': 2614, 'action': 'click', 'point': [60, 539], 'native_year': 2972},
    {'index': 2615, 'action': 'click', 'point': [27, 375], 'native_year': 2972},
    {'index': 2616, 'action': 'click', 'point': [260, 610], 'native_year': 2972},
    {'index': 2617, 'action': 'click', 'point': [636, 520], 'native_year': 2972},
    {'index': 2618, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2972},
    {'index': 2620, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2973},
    {'index': 2622, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2974},
    {'index': 2624, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2975},
    {'index': 2626, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2976},
    {'index': 2628, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2977},
    {'index': 2630, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2978},
    {'index': 2632, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2979},
    {'index': 2634, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2980},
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
            'Expected an owner-only T880 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 123
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T880 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-880.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T880 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2971, 2982)}, 'Unexpected T880 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in PROJECT_ORDER:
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

    for identity in INTAKE_ORDER:
        current = stages[identity]
        data = witness(identity, 'dust-cloud', stem=source_stem(identity))
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original intake checkpoint differs')
        current['intake_witness'] = dust_fields(data)

    for identity in (BASE, QUOTE, PAID):
        city = witness(identity, 'late-gaian-city')
        current, state = stages[identity], raw[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (871, 2971)
                and city['base'] in state['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              state['all_faction_diplomacy']['relationships'].items()},
                'Original capital treasury or facility witness differs')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    for identity in (LOCATED, FINAL):
        located = witness(identity, 'colony-route')
        current, state = stages[identity], raw[identity]
        require(located['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and located['original_executable_sha256'] == executable and located['session_sha256'] == SESSION_SHA
                and (located['native_turn'], located['year']) == (current['native']['turn'], current['year'])
                and located['selection'] == state['active_selection'] and located['viewport_size'] == [1024, 768]
                and all(t == tile_at(state, [t['x'], t['y']]) for t in located['native_tiles']),
                'Original colony route source differs')
        current.update(native_selection=located['selection'], scoped_tiles=located['native_tiles'], paint=located['paint'],
                       native_camera={('top_left_tile' if k == 'origin_tile' else k): v for k, v in located['camera'].items()})
        if identity == FINAL:
            actors = [a for a in located['gaian_actors_with_original_home'] if a['prototype_id'] == 67]
            require(all({k: v for k, v in a.items() if k != 'home_base_id'} in state['native']['units'] for a in actors),
                    'Original direct Probe home roster differs')
            current['probe_home_witness'] = actors

    controls = witness(QUOTE, 'controls', frame_key='source_frame_sha256')
    require(controls['focused_frame_sha256'] == stages[FOCUS]['source']['frame_sha256']
            and controls['size'] == [1024, 768] and controls['space'] == 'viewport pixels from the top left'
            and controls['actual_focus'] == [510, 408] and controls['confirmed_next_point'] == [510, 460],
            'Original hurry focus source differs')
    stages[FOCUS]['source']['controls_sha256'] = stages[QUOTE]['source']['controls_sha256']
    stages[QUOTE]['hurry_quote'] = {key: controls[key] for key in ('quote_energy_cost', 'available_native_energy')}
    for identity, focus in ((QUOTE, controls['default_focused']), (FOCUS, controls['subsequent_focused'])):
        stages[identity]['paint'] = [
            row(c['id'], c['label'], c['painted_control']) | {'focused': c['id'] == focus}
            for c in controls['controls']
        ] + [row(c['id'] + '-glyph', c['label'], c['glyph']) for c in controls['controls']]

    menu = witness(HQ, 'hq-menu')
    orbital = menu['row']
    stages[HQ]['paint'] = [row('orbital-status', orbital['label'], orbital['bounds']),
                            row('orbital-status-glyph', orbital['label'], orbital['glyph_bounds'])]
    for identity in SURVEYS:
        data = witness(identity, 'satellite-survey')
        current = stages[identity]
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original Satellite Summary source differs')
        current['satellite_survey'] = {key: data[key] for key in (
            'scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines', 'rows')}
        current['satellite_survey']['rows'] = [
            faction | {'counters': [satellite_measurement(counter) for counter in faction['counters']]}
            for faction in data['rows']
        ]
        current['paint'] = survey_paint(current['satellite_survey'])

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA, 'Original orbital audit digest differs')
    combined = sealed(AUDIT_NAME)
    completion = combined['completion_control']
    pending = witness(COMPLETION, 'ocr', stem='pending-2610')
    sealed('pending-2610.png', binary=True)
    require(files['pending-2610.png']['sha256'] == pending['frame_sha256']
            and [completion['proceed'], 'PROCEED'] in pending['measured_controls']
            and completion['notice_sha256'] == stages[COMPLETION]['source']['frame_sha256']
            and completion['focused_sha256'] == stages[PROCEED]['source']['frame_sha256'],
            'Original launch acknowledgment source differs')
    for identity, focused in ((COMPLETION, False), (PROCEED, True)):
        current = stages[identity]
        current['source']['launch_controls_audit_sha256'] = AUDIT_SHA
        current['paint'] = [row('proceed', 'PROCEED', completion['proceed']) | {'focused': focused},
                            row('ok', 'OK', completion['ok'])]
    for identity, stem, label, element in (
        (BASE, None, 'HURRY', 'hurry-glyph'),
        (COMPLETION, None, 'Children of Earth builds Orbital Power Transmitter.', 'build-notice'),
        ('MY2979', 'my2979-map', PROBE_TITLE, 'governor-builds'),
    ):
        ocr = witness(identity, 'ocr-lines', stem=stem)
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original OCR viewport differs')
        (match,) = [p for p in ocr['lines'] if p['label'] == label]
        stages[identity]['paint'].append(row(element, label, match['bounds']))
    audit = {'source_sha256': AUDIT_SHA, **combined}
    audit['only_changed_painted_satellite_counter'] = [
        {'owner': change['owner'], 'old': satellite_measurement(change['old']),
         'new': satellite_measurement(change['new'])}
        for change in combined['only_changed_painted_satellite_counter']
    ]

    research_name = 'research-observed-my2971-my2981.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2971, 2981)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2971, 2982)), 'Original annual research differs')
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
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions), 'save_receipts': saves,
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T880 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T880 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T880 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T880 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2971])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T880 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T880 element')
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


def satellite_measurement(counter):
    return {key: counter[key] for key in ('column', 'bounds', 'ocr', 'ink_rgb', 'grey_ink') if key in counter}


def survey_paint(survey):
    paint = [row(obj['id'], obj['id'].replace('-', ' ').title(), obj['bounds']) for obj in survey['controls']]
    paint.extend(row(f'report-line-{i}', p['label'], p['bounds']) for i, p in enumerate(survey['visible_rule_lines']))
    paint.extend(
        row(f"counter-{faction['owner']}-{i}", f"{faction['label']} {counter['column']}: {counter['ocr']}",
            counter['bounds'])
        for faction in survey['rows'] for i, counter in enumerate(faction['counters'])
    )
    return paint


def survey_counters(survey, launched):
    require(survey.keys() == {'scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines', 'rows'}
            and survey['scope'] == 'visible original satellite report, top-left half-open viewport pixels'
            and survey['caption'] == 'GAIAN SATELLITE SURVEY' and survey['summary_selected'] is True
            and [r['owner'] for r in survey['rows']] == list(range(1, 8))
            and len(survey['visible_rule_lines']) == 9
            and next(c['bounds'] for c in survey['controls'] if c['id'] == 'close') == [513, 510, 759, 530],
            'Original Satellite Summary scope differs')
    counters = {}
    for faction in survey['rows']:
        owner = faction['owner']
        require(faction.keys() == {'owner', 'label', 'counters'}
                and tuple(c['column'] for c in faction['counters']) == COLUMNS,
                'Original Satellite Summary columns differ')
        for c in faction['counters']:
            column = c['column']
            expected = 'OO' if column == 'Orbital Defense Pod' else '0'
            if launched and owner == 1 and column == ORBITAL_COLUMN:
                expected = '1'
                require(c['bounds'] == [572, 126, 577, 135], 'Original amber satellite numeral bounds differ')
            ink = c.get('ink_rgb', c.get('grey_ink'))
            required = {'column', 'bounds', 'ocr'} | ({'ink_rgb'} if 'ink_rgb' in c else {'grey_ink'})
            require(c.keys() == required
                    and c['ocr'] == expected and ink == ([[224, 156, 28]] if expected == '1' else [[128, 128, 128]]),
                    'Original Satellite Summary counter differs')
            row('counter', c['ocr'], c['bounds'])
            counters[(owner, column)] = {k: v for k, v in c.items() if k != 'grey_ink'} | {'ink_rgb': ink}
    return counters


def capital_queue(world, tile=(0, 38)):
    (queue,) = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == list(tile)]
    return queue


def validate_audit(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'calendar_project_and_stock', 'global_resource_checkpoints',
                             'original_survey_refs', 'only_changed_painted_satellite_counter', 'report_inputs',
                             'completion_control', 'separate_oak_probe_birth'}
            and audit['source_sha256'] == AUDIT_SHA and audit['scope'] == (
                'one actual original longitudinal campaign. Satellite fields are measured painted counters; '
                'city intakes and user energy are direct native reads.'), 'Original orbital audit scope differs')
    for identity, data in zip((BASE, QUOTE, PAID, COMPLETION, 'MY2972', 'MY2981'),
                              audit['calendar_project_and_stock'], strict=True):
        stage = stages[identity]
        require(data == {'name': source_stem(identity) + '.private.json',
                         'sha256': stage['source']['checkpoint_sha256'], 'turn': stage['native']['turn'],
                         'capital': capital_queue(at(identity))}, 'Original orbital capital audit differs')
    for identity, data in zip(('MY2971', PAID, COMPLETION, 'MY2972', 'MY2973', 'MY2981'),
                              audit['global_resource_checkpoints'], strict=True):
        stage = stages[identity]
        readback = stage['intake_witness']
        require(data == {'name': source_stem(identity) + '.dust-cloud.private.json',
                         'sha256': stage['source']['dust-cloud_sha256'], 'turn': stage['native']['turn'],
                         'treasury': readback['native_treasuries'], 'all_city_intake': readback['city_stored_intakes'],
                         'gaian_energy': [r['intake']['energy'] for r in readback['city_stored_intakes']
                                          if r['owner'] == 1]},
                'Original orbital resource audit differs')

    require(audit['original_survey_refs'] == [
        {'name': i + '.satellite-survey.private.json', 'sha256': stages[i]['source']['satellite-survey_sha256']}
        for i in SURVEYS], 'Original Satellite Summary source audit differs')
    counts = [survey_counters(stages[i]['satellite_survey'], index >= 2) for index, i in enumerate(SURVEYS)]
    differences = [{'owner': owner, 'old': counts[1][(owner, col)], 'new': value}
                   for (owner, col), value in counts[2].items() if counts[1][(owner, col)] != value]
    require(differences == audit['only_changed_painted_satellite_counter']
            and len(differences) == 1 and differences[0]['owner'] == 1
            and differences[0]['new']['column'] == ORBITAL_COLUMN,
            'Original measured satellite transition differs')
    require(all(counts[0][key]['ocr'] == counts[1][key]['ocr']
                and counts[2][key]['ocr'] == counts[3][key]['ocr'] for key in counts[0]),
            'Original pre-launch or persistent satellite quantities differ')
    require(audit['report_inputs'] == {
        'main': [60, 539], 'hq': [27, 375], 'orbital_and_space_status': [260, 610], 'close': [636, 520]},
        'Original report input audit differs')
    require(audit['completion_control'] == {
        'default': 'Zoom to Base Control', 'focused': 'Proceed', 'proceed': [183, 442, 838, 462],
        'ok': [514, 472, 838, 492], 'inputs': [[510, 452], [675, 482]],
        'notice_sha256': stages[COMPLETION]['source']['frame_sha256'],
        'focused_sha256': stages[PROCEED]['source']['frame_sha256']}, 'Original completion controls differ')
    probe = audit['separate_oak_probe_birth']
    require(probe.keys() == {'records', 'home_read'} and probe['home_read'] == {
        'name': FINAL + '.colony-route.private.json', 'sha256': stages[FINAL]['source']['colony-route_sha256']},
        'Original probe home source differs')
    for identity, data in zip(('MY2978', 'MY2979', 'MY2980', 'MY2981'), probe['records'], strict=True):
        require(data == [
            [u for u in at(identity)['native']['units'] if u['owner'] == 1 and u['prototype_id'] == 67],
            {'name': source_stem(identity) + '.private.json',
             'sha256': stages[identity]['source']['checkpoint_sha256']}], 'Original Probe roster audit differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2971']['world']
            and stages[FINAL]['world'] == stages['MY2981']['world']
            and stages[QUOTE]['world'] == stages[FOCUS]['world'],
            'Original campaign seam or full-payment focus world differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    for identity in PROJECT_ORDER:
        readback = stages[identity]['project_readback']
        queues = readback['city_queues_and_names']
        require(readback['original_catalogue_labels'] == PROJECT_LABELS and readback['project_id'] == 93
                and readback['project_location_slot'] == 26 and len(queues) == 4
                and all(queue_fields(q) in at(identity)['queues'] for q in queues),
                'Original typed project readback differs')
    for identity in INTAKE_ORDER:
        validate_dust_readback(stages[identity]['intake_witness'], at(identity))
    for identity, project, minerals in (
        (BASE, -67, 5), (QUOTE, -67, 5), (FOCUS, -67, 5), (PAID, -67, 96), (READY, -67, 96),
        (COMPLETION, -67, 1), ('MY2972', -69, 1), ('MY2981', -69, 1),
    ):
        q = capital_queue(at(identity))
        require((q['base_slot'], q['project'], q['minerals']) == (39, project, minerals),
                'Original hurry or completed orbital stock differs')
    require(stages[QUOTE]['hurry_quote'] == {'quote_energy_cost': 364, 'available_native_energy': 1238},
            'Original Orbital Power Transmitter quote differs')
    for identity, energy in ((BASE, 1238), (QUOTE, 1238), (FOCUS, 1238), (PAID, 874)):
        require(at(identity)['relationships']['player:1']['energy'] == energy, 'Original payment treasury differs')
    before, paid = (stages[i]['intake_witness']['city_stored_intakes'] for i in ('MY2971', PAID))
    require(before == paid, 'Original payment changed stored city intake')
    for identity, expected in (
        ('MY2971', (3, 2)), (PAID, (3, 2)), (COMPLETION, (3, 2)),
        ('MY2972', (4, 3)), ('MY2973', (4, 3)), ('MY2981', (4, 3)),
    ):
        energy = {tuple(r['tile']): r['intake']['energy']
                  for r in stages[identity]['intake_witness']['city_stored_intakes'] if r['owner'] == 1}
        require(energy == dict(zip(((0, 38), (4, 38)), expected, strict=True)), 'Original Gaian stored energy differs')
    for identity, focused in ((QUOTE, False), (FOCUS, True)):
        paint = stages[identity]['paint']
        require(row('full', 'SPEND 364 ENERGY CREDITS.', [212, 398, 809, 418]) | {'focused': focused} in paint
                and row('ok', 'OK', [212, 450, 809, 470]) | {'focused': False} in paint,
                'Original payment dialog control or focus differs')
    require(row('build-notice', 'Children of Earth builds Orbital Power Transmitter.', [390, 293, 732, 305])
            in stages[COMPLETION]['paint']
            and row('governor-builds', PROBE_TITLE, [273, 587, 657, 599]) in stages['MY2979']['paint'],
            'Original completion or probe birth glyph differs')
    for identity, project, minerals in (('MY2978', 67, 31), ('MY2979', -11, 0), (FINAL, -11, 2)):
        q = capital_queue(at(identity), (4, 38))
        require((q['base_slot'], q['project'], q['minerals']) == (40, project, minerals),
                'Original Oak production boundary differs')
    born, = [a for a in at('MY2979')['native']['units'] if a['owner'] == 1 and a['prototype_id'] == 67]
    final_probe, = stages[FINAL]['probe_home_witness']
    require((born['runtime_id'], born['x'], born['y'], born['order_code'], born['movement_spent']) == (237, 4, 38, 0, 0)
            and (final_probe['runtime_id'], final_probe['x'], final_probe['y'], final_probe['owner'],
                 final_probe['prototype_id'], final_probe['home_base_id']) == (234, 4, 38, 1, 67, 40)
            and {k: v for k, v in final_probe.items() if k != 'home_base_id'} in at(FINAL)['native']['units'],
            'Original native Probe birth or final home differs')
    require([(p['research_target'], p['research_accumulated']) for p in at(FINAL)['native']['players'][:2]]
            == [(18, 121), (88, 1081)], 'Original final research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T880 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T880 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
