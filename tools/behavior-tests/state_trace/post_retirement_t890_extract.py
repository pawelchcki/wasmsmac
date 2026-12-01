"""Project and validate the owner-sealed original Crossfire T880–T890 continuation."""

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
from state_trace.post_retirement_t730_extract import cropped_ok
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t800_extract import tile_at
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback
from state_trace.post_retirement_t870_extract import picker_fields
from state_trace.post_retirement_t880_extract import capital_queue, survey_paint

MANIFEST_SHA = '71dcf6a8fd8432d7620132270f3bc95afbb5e6769ab66382ed6a66ad09508d72'
FOLLOW_ON_SHA = 'fe1fd5f02d2f1886e79cdd7fb0f68fc64db5d7504d9470714983e25beb744fa2'
START = 'campaign-my2981-t880-verified-map'
BEFORE_SURVEY = 'campaign-my2981-orbital-persistence-satellite-survey'
LOCATED = 'campaign-my2981-hydroponics-capital-located'
BASE = 'campaign-my2981-hydroponics-base-open'
PICKER = 'campaign-my2981-hydroponics-production-picker'
PRODUCTION_FOCUS = 'campaign-my2981-hydroponics-production-focused'
QUEUED = 'campaign-my2981-hydroponics-production-queued'
QUOTE = 'campaign-my2981-hydroponics-hurry-quote'
FOCUS = 'campaign-my2981-hydroponics-full-payment-focused'
PAID = 'campaign-my2981-hydroponics-full-payment-applied'
PAID_HQ = 'campaign-my2981-hydroponics-postpayment-hq-menu'
PAID_SURVEY = 'campaign-my2981-hydroponics-postpayment-satellite-survey'
READY = 'campaign-my2981-hydroponics-postpayment-map-ready'
COMPLETION = 'campaign-my2982-hydroponics-completion-notice'
PROCEED = 'campaign-my2982-hydroponics-completion-proceed-focused'
AFTER_HQ = 'campaign-my2982-hydroponics-postcompletion-hq-menu'
AFTER_SURVEY = 'campaign-my2982-hydroponics-postcompletion-satellite-survey'
RETURN = 'campaign-my2982-hydroponics-postcompletion-map-return'
AWARD = 'campaign-my2988-monopole-magnets-award'
CHOOSER = 'campaign-my2988-after-monopole-magnets'
SELECTED = 'campaign-my2988-nanominiaturization-selected'
PERIHELION = 'campaign-my2990-hercules-perihelion-return'
FINAL_HQ = 'campaign-my2991-hydroponics-persistence-hq-menu'
FINAL_SURVEY = 'campaign-my2991-hydroponics-persistence-satellite-survey'
FINAL_RETURN = 'campaign-my2991-hydroponics-persistence-map-return'
FINAL = 'campaign-my2991-t890-verified-map'
NAMED = {
    START: (881, 0, 41, 240),
    BEFORE_SURVEY: (881, 1, 41, 240),
    LOCATED: (881, 0, 41, 240),
    BASE: (881, 0, 41, 240),
    PICKER: (881, 1, 41, 240),
    PRODUCTION_FOCUS: (881, 1, 41, 240),
    QUEUED: (881, 0, 41, 240),
    QUOTE: (881, 1, 41, 240),
    FOCUS: (881, 1, 41, 240),
    PAID: (881, 0, 41, 240),
    PAID_HQ: (881, 1, 41, 240),
    PAID_SURVEY: (881, 1, 41, 240),
    READY: (881, 0, 41, 240),
    COMPLETION: (882, 1, 41, 237),
    PROCEED: (882, 1, 41, 237),
    AFTER_HQ: (882, 1, 41, 237),
    AFTER_SURVEY: (882, 1, 41, 237),
    RETURN: (882, 0, 41, 237),
    AWARD: (888, 1, 41, 241),
    CHOOSER: (888, 1, 41, 241),
    SELECTED: (888, 0, 41, 241),
    PERIHELION: (890, 1, 41, 250),
    FINAL_HQ: (891, 1, 41, 246),
    FINAL_SURVEY: (891, 1, 41, 246),
    FINAL_RETURN: (891, 0, 41, 246),
    FINAL: (891, 0, 41, 246),
}
SETTLED_COUNTS = ((41, 240), (41, 237), (41, 237), (41, 234), (41, 239), (41, 239), (41, 241), (41, 241), (41, 244), (41, 246), (41, 246))
SETTLED = tuple(f'MY{y}' for y in range(2981, 2992))
ORDER = ('MY2981', START, BEFORE_SURVEY, LOCATED, BASE, PICKER, PRODUCTION_FOCUS, QUEUED, QUOTE, FOCUS,
         PAID, PAID_HQ, PAID_SURVEY, READY, COMPLETION, PROCEED, 'MY2982', AFTER_HQ, AFTER_SURVEY, RETURN,
         *SETTLED[2:7], AWARD, CHOOSER, SELECTED, 'MY2988', 'MY2989', PERIHELION, 'MY2990', 'MY2991',
         FINAL_HQ, FINAL_SURVEY, FINAL_RETURN, FINAL)
PROJECT_ORDER = (*SETTLED, COMPLETION, AWARD, PERIHELION)
INTAKE_ORDER = (*SETTLED, PAID, COMPLETION, AWARD, PERIHELION)
SURVEYS = (BEFORE_SURVEY, PAID_SURVEY, AFTER_SURVEY, FINAL_SURVEY)
LINKS = (
    (2637, START, 'map-menu'), (2640, BEFORE_SURVEY, 'close'), (2644, PICKER, 'sky-hydroponics-lab'), (2645, PRODUCTION_FOCUS, 'ok'),
    (2647, QUOTE, 'full'), (2648, FOCUS, 'ok'), (2653, PAID_SURVEY, 'close'),
    (2656, COMPLETION, 'proceed'), (2657, PROCEED, 'ok'), (2662, AFTER_SURVEY, 'close'),
    *((2665 + 2 * i, f'MY{2983 + i}', 'turn-complete') for i in range(5)),
    (2675, AWARD, 'ok'), (2676, CHOOSER, 'card-2'), (2678, 'MY2988', 'turn-complete'),
    (2680, 'MY2989', 'turn-complete'), (2682, PERIHELION, 'ok'), (2684, 'MY2990', 'turn-complete'),
)
LABELS = {'18': 'Monopole Magnets', '42': 'Nanominiaturization', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
AUDIT_NAME = 'campaign-my2982-original-hydroponics-payment-launch-audit.private.json'
AUDIT_SHA = '27194315560d0c7a6b16e88c3a29f5c86506bc6cbf8ec792416497ee1b6a7bc4'
SKY_COLUMN = 'Sky Hydroponics Lab'
ORBITAL_COLUMN = 'Orbital Power Transmitter'
COLUMNS = (SKY_COLUMN, 'Nessus Mining Station', ORBITAL_COLUMN, 'Orbital Defense Pod', 'Geosynchronous Survey Pod')
SKY_BOUNDS = [176, 393, 308, 498]
AWARD_OK = [252, 649, 772, 669]
NOTICE_OK = [182, 422, 840, 442]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (880, 881, 2981, 240784, '85be837615ee3cb15e51ba85179826b0cd5fd24bc903fb43d1cb77bfc56d3c38'),
    (890, 891, 2991, 241096, '5859448029fbeabcb71d4c57f9a2e0305bb521d2282943c65a340b3c5c48a9ab'),
)
INPUTS = [
    {'index': 2637, 'action': 'click', 'point': [60, 539], 'native_year': 2981},
    {'index': 2638, 'action': 'click', 'point': [27, 375], 'native_year': 2981},
    {'index': 2639, 'action': 'click', 'point': [260, 610], 'native_year': 2981},
    {'index': 2640, 'action': 'click', 'point': [636, 520], 'native_year': 2981},
    {'index': 2641, 'action': 'click', 'point': [800, 657], 'native_year': 2981},
    {'index': 2642, 'action': 'click', 'point': [384, 288], 'native_year': 2981},
    {'index': 2643, 'action': 'click', 'point': [187, 724], 'native_year': 2981},
    {'index': 2644, 'action': 'click', 'point': [242, 445], 'native_year': 2981},
    {'index': 2645, 'action': 'click', 'point': [561, 515], 'native_year': 2981},
    {'index': 2646, 'action': 'click', 'point': [187, 743], 'native_year': 2981},
    {'index': 2647, 'action': 'click', 'point': [510, 408], 'native_year': 2981},
    {'index': 2648, 'action': 'click', 'point': [510, 460], 'native_year': 2981},
    {'index': 2649, 'action': 'key', 'key': 'Escape', 'native_year': 2981},
    {'index': 2650, 'action': 'click', 'point': [60, 539], 'native_year': 2981},
    {'index': 2651, 'action': 'click', 'point': [27, 375], 'native_year': 2981},
    {'index': 2652, 'action': 'click', 'point': [260, 610], 'native_year': 2981},
    {'index': 2653, 'action': 'click', 'point': [636, 520], 'native_year': 2981},
    {'index': 2654, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2981},
    {'index': 2656, 'action': 'click', 'point': [510, 452], 'native_year': 2982},
    {'index': 2657, 'action': 'click', 'point': [675, 482], 'native_year': 2982},
    {'index': 2659, 'action': 'click', 'point': [60, 539], 'native_year': 2982},
    {'index': 2660, 'action': 'click', 'point': [27, 375], 'native_year': 2982},
    {'index': 2661, 'action': 'click', 'point': [260, 610], 'native_year': 2982},
    {'index': 2662, 'action': 'click', 'point': [636, 520], 'native_year': 2982},
    {'index': 2663, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2982},
    {'index': 2665, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2983},
    {'index': 2667, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2984},
    {'index': 2669, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2985},
    {'index': 2671, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2986},
    {'index': 2673, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2987},
    {'index': 2675, 'action': 'click', 'point': [512, 658], 'native_year': 2988},
    {'index': 2676, 'action': 'click', 'point': [510, 278], 'native_year': 2988},
    {'index': 2678, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2988},
    {'index': 2680, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2989},
    {'index': 2682, 'action': 'click', 'point': [511, 432], 'native_year': 2990},
    {'index': 2684, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2990},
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
            'Expected an owner-only T890 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 144
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T890 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-890.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T890 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2981, 2992)}, 'Unexpected T890 settlement range')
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

    for identity in (QUOTE, PAID):
        city = witness(identity, 'late-gaian-city')
        current, state = stages[identity], raw[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (881, 2981)
                and city['base'] in state['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              state['all_faction_diplomacy']['relationships'].items()},
                'Original capital treasury or facility witness differs')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    for identity in (START, LOCATED):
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

    for identity in (PICKER, PRODUCTION_FOCUS):
        data = witness(identity, 'native-picker')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256'], 'Original picker checkpoint differs')
        current['picker'] = picker_fields(data)
        current['paint'] = [row('ok', 'OK', data['measured_controls']['ok']),
                            row('cancel', 'Cancel', data['measured_controls']['cancel'])]
        for entry in data['orbital_and_aerospace_entries']:
            label, paint = entry['option']['label'], entry['paint']
            key = 'sky-hydroponics-lab' if entry['option']['id'] == 65 else 'orbital-power-transmitter'
            current['paint'].extend([row(key, label, paint['card']) | {'focused': paint['focused']},
                                     row(key + '-title', label, paint['title_extent'])])

    for identity in SURVEYS:
        data = witness(identity, 'satellite-survey')
        current = stages[identity]
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original Satellite Summary source differs')
        current['satellite_survey'] = clean_survey(data)
        current['paint'] = survey_paint(current['satellite_survey'])

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA, 'Original Hydroponics audit digest differs')
    combined = sealed(AUDIT_NAME)
    completion = combined['completion_control']
    pending = witness(COMPLETION, 'ocr', stem='pending-2655')
    sealed('pending-2655.png', binary=True)
    require(files['pending-2655.png']['sha256'] == pending['frame_sha256']
            and [completion['proceed'], 'PROCEED'] in pending['measured_controls']
            and completion['notice_sha256'] == stages[COMPLETION]['source']['frame_sha256']
            and completion['focused_sha256'] == stages[PROCEED]['source']['frame_sha256'],
            'Original launch acknowledgment source differs')
    for identity, focused in ((COMPLETION, False), (PROCEED, True)):
        current = stages[identity]
        current['source']['launch_controls_audit_sha256'] = AUDIT_SHA
        current['paint'] = [row('proceed', 'PROCEED', completion['proceed']) | {'focused': focused},
                            row('ok', 'OK', completion['ok'])]

    award_control = witness(AWARD, 'ocr', stem='pending-2674')
    sealed('pending-2674.png', binary=True)
    require(files['pending-2674.png']['sha256'] == award_control['frame_sha256']
            and [AWARD_OK, 'OK'] in award_control['measured_controls'], 'Measured Monopole award OK differs')
    stages[AWARD]['paint'] = [row('ok', 'OK', AWARD_OK)]
    pending_name = 'pending-2681.ocr.private.json'
    pending_frame = 'pending-2681.png'
    perihelion = sealed(pending_name)
    require(perihelion['frame_sha256'] == files[pending_frame]['sha256']
            and [NOTICE_OK, 'OK'] in perihelion['measured_controls'], 'Measured perihelion OK differs')
    digest = cropped_ok(sealed(PERIHELION + '.png', binary=True), sealed(pending_frame, binary=True), NOTICE_OK)
    stages[PERIHELION]['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                      control_frame_sha256=files[pending_frame]['sha256'])
    stages[PERIHELION]['paint'] = [row('ok', 'OK', NOTICE_OK) | {'crop_rgb_sha256': digest}]
    for identity, labels in (
        (PRODUCTION_FOCUS, {'Sky Hydroponics Lab'}),
        (COMPLETION, {'Children of Earth builds Sky Hydroponics Lab.'}),
        (AWARD, {'Monopole Magnets', 'Formers can execute the "Build Mag', 'Tube” order.'}),
        (PERIHELION, None),
    ):
        ocr = witness(identity, 'ocr-lines')
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original OCR viewport differs')
        stages[identity]['paint'].extend(row(f'notice-line-{i}', p['label'], p['bounds'])
                                         for i, p in enumerate(ocr['lines']) if labels is None or p['label'] in labels)

    chooser = witness(CHOOSER, 'research-geometry')
    require(chooser['source'] == CHOOSER + '.png' and chooser['size'] == COORDINATES['viewport_size']
            and chooser['space'] == COORDINATES['paint']
            and [c['column'] for c in chooser['cards']] == list(range(5)), 'Original research chooser differs')
    caption = chooser['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in chooser['cards']:
        key, title = f"card-{card['column']}", card['title']
        paint.extend([row(key, title['painted_label'], card['card_bounds']),
                      row(key + '-title', title['painted_label'], title['bounds'])])
        paint.extend(row(f'{key}-title-{i}', line['painted_label'], line['bounds'])
                     for i, line in enumerate(title.get('lines', ())))
    stages[CHOOSER]['paint'] = paint
    audit = clean_audit(combined)

    research_name = 'research-observed-my2981-my2991.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2981, 2991)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2981, 2992)), 'Original annual research differs')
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
    """Check normalized T890 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T890 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T890 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T890 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2981])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T890 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T890 element')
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


    reject_glyph_matrices(doc)
    validate_audit(stages, worlds, doc['audit'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2988, '1', 18)], 'Original annual research projection differs')


def normalize_action(entry):
    action = {key: entry[key] for key in ('index', 'action', 'point', 'key') if key in entry}
    action['native_year'] = entry['year'] if entry['action'] == 'turn-complete' else entry['native_year']
    return action


def clean_counter(counter):
    """Export the measured readback only, including the original palette."""
    require(('ink_rgb' in counter) != ('grey_ink' in counter), 'Expected one original ink measurement')
    return {'column': counter['column'], 'ocr': counter['ocr'], 'bounds': counter['bounds'],
            'ink_rgb': counter.get('ink_rgb', counter.get('grey_ink'))}


def clean_survey(receipt):
    data = {key: receipt[key] for key in ('scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines')}
    data['rows'] = [
        {'owner': r['owner'], 'label': r['label'], 'counters': [clean_counter(c) for c in r['counters']]}
        for r in receipt['rows']
    ]
    return data


def clean_audit(receipt):
    data = {key: receipt[key] for key in ('scope', 'calendar_project_and_stock', 'global_resource_checkpoints',
                                         'original_survey_refs', 'report_inputs', 'completion_control')}
    data['source_sha256'] = AUDIT_SHA
    data['only_changed_painted_satellite_counter'] = [
        {'owner': c['owner'], 'old': clean_counter(c['old']), 'new': clean_counter(c['new'])}
        for c in receipt['only_changed_painted_satellite_counter']
    ]
    return data


def reject_glyph_matrices(value):
    if isinstance(value, dict):
        require('glyph_pixels' not in value, 'Satellite glyph matrices must stay outside normalized output')
        for child in value.values():
            reject_glyph_matrices(child)
    elif isinstance(value, list):
        for child in value:
            reject_glyph_matrices(child)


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
            ink = [[128, 128, 128]]
            if owner == 1 and column == ORBITAL_COLUMN:
                expected, ink = '1', [[224, 156, 28]]
                require(c['bounds'] == [572, 126, 577, 135], 'Original retained Transmitter numeral differs')
            if launched and owner == 1 and column == SKY_COLUMN:
                expected, ink = '1', [[116, 156, 56]]
                require(c['bounds'] == [368, 126, 373, 135], 'Original green hydroponics numeral differs')
            require(c.keys() == {'column', 'bounds', 'ocr', 'ink_rgb'} and c['ocr'] == expected and c['ink_rgb'] == ink,
                    'Original whitelisted Satellite Summary counter differs')
            row('counter', c['ocr'], c['bounds'])
            counters[(owner, column)] = c
    return counters


def validate_audit(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'calendar_project_and_stock', 'global_resource_checkpoints',
                             'original_survey_refs', 'only_changed_painted_satellite_counter', 'report_inputs',
                             'completion_control'}
            and audit['source_sha256'] == AUDIT_SHA and audit['scope'] == (
                'one actual original longitudinal campaign. Satellite fields are measured painted counters; '
                'city intakes and user energy are direct native reads.'), 'Original Hydroponics audit scope differs')
    for identity, data in zip((BASE, QUOTE, PAID, COMPLETION, 'MY2982', 'MY2991'),
                              audit['calendar_project_and_stock'], strict=True):
        stage = stages[identity]
        require(data == {'name': source_stem(identity) + '.private.json',
                         'sha256': stage['source']['checkpoint_sha256'], 'turn': stage['native']['turn'],
                         'capital': capital_queue(at(identity))}, 'Original hydroponics capital audit differs')
    for identity, data in zip(('MY2981', PAID, COMPLETION, 'MY2982', 'MY2983', 'MY2991'),
                              audit['global_resource_checkpoints'], strict=True):
        stage = stages[identity]
        readback = stage['intake_witness']
        gaian = [r['intake'] for r in readback['city_stored_intakes'] if r['owner'] == 1]
        require(data == {'name': source_stem(identity) + '.dust-cloud.private.json',
                         'sha256': stage['source']['dust-cloud_sha256'], 'turn': stage['native']['turn'],
                         'treasury': readback['native_treasuries'], 'all_city_intake': readback['city_stored_intakes'],
                         'gaian_nutrients': [r['nutrients'] for r in gaian], 'gaian_energy': [r['energy'] for r in gaian]},
                'Original hydroponics resource audit differs')
    require(audit['original_survey_refs'] == [
        {'name': i + '.satellite-survey.private.json', 'sha256': stages[i]['source']['satellite-survey_sha256']}
        for i in SURVEYS], 'Original Satellite Summary source audit differs')
    counts = [survey_counters(stages[i]['satellite_survey'], index >= 2) for index, i in enumerate(SURVEYS)]
    require(all(stages[i]['paint'] == survey_paint(stages[i]['satellite_survey']) for i in SURVEYS),
            'Original Satellite Summary viewport projection differs')
    differences = [{'owner': owner, 'old': counts[1][(owner, col)], 'new': value}
                   for (owner, col), value in counts[2].items() if counts[1][(owner, col)] != value]
    require(differences == audit['only_changed_painted_satellite_counter']
            and len(differences) == 1 and differences[0]['owner'] == 1
            and differences[0]['new']['column'] == SKY_COLUMN
            and counts[0] == counts[1] and counts[2] == counts[3], 'Original measured hydroponics transition differs')
    require(audit['report_inputs'] == {
        'main': [60, 539], 'hq': [27, 375], 'orbital_and_space_status': [260, 610], 'close': [636, 520]},
        'Original report input audit differs')
    require(audit['completion_control'] == {
        'default': 'Zoom to Base Control', 'focused': 'Proceed', 'proceed': [183, 442, 838, 462],
        'ok': [514, 472, 838, 492], 'inputs': [[510, 452], [675, 482]],
        'notice_sha256': stages[COMPLETION]['source']['frame_sha256'],
        'focused_sha256': stages[PROCEED]['source']['frame_sha256']}, 'Original completion controls differ')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2981']['world']
            and stages[FINAL]['world'] == stages['MY2991']['world']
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
        (BASE, -69, 1), (PICKER, -69, 1), (PRODUCTION_FOCUS, -69, 1), (QUEUED, -65, 1),
        (QUOTE, -65, 1), (FOCUS, -65, 1), (PAID, -65, 96), (READY, -65, 96),
        (COMPLETION, -65, 1), ('MY2982', -69, 1), ('MY2991', -69, 1),
    ):
        q = capital_queue(at(identity))
        require((q['base_slot'], q['project'], q['minerals']) == (39, project, minerals),
                'Original hydroponics queue or stock differs')
    require(stages[QUOTE]['hurry_quote'] == {'quote_energy_cost': 380, 'available_native_energy': 928},
            'Original hydroponics quote differs')
    for identity, energy in ((QUOTE, 928), (FOCUS, 928), (PAID, 548)):
        require(at(identity)['relationships']['player:1']['energy'] == energy, 'Original payment treasury differs')
    before, paid = (stages[i]['intake_witness']['city_stored_intakes'] for i in ('MY2981', PAID))
    require(before == paid, 'Original payment changed stored city intake')
    for identity, expected in (
        ('MY2981', (20, 17)), (PAID, (20, 17)), (COMPLETION, (20, 17)),
        ('MY2982', (21, 18)), ('MY2983', (21, 18)), ('MY2991', (21, 18)),
    ):
        intake = {tuple(r['tile']): (r['intake']['nutrients'], r['intake']['energy'])
                  for r in stages[identity]['intake_witness']['city_stored_intakes'] if r['owner'] == 1}
        require(intake == {(0, 38): (expected[0], 4), (4, 38): (expected[1], 3)},
                'Original Gaian stored nutrients or energy differs')
    for identity, index in ((PICKER, 22), (PRODUCTION_FOCUS, 20)):
        current = stages[identity]
        picker, paint = current['picker'], current['paint']
        require(picker == picker_fields(picker)
                and (picker['native_turn'], picker['city_slot'], picker['owner'], picker['city_tile'],
                     picker['selected_index'], picker['first_index'], picker['visible']) == (881, 39, 1, [0, 38], index, 5, 20)
                and len(picker['native_options']) == 24
                and picker['native_options'][20] == {'id': 65, 'label': SKY_COLUMN, 'details': ['95 turns', '+1 Nutrient ALL BASES']}
                and picker['orbital_and_aerospace_entries'][0] == {
                    'index': 20, 'option': picker['native_options'][20], 'visible': True,
                    'paint': {'card': SKY_BOUNDS, 'title_extent': [181, 400, 300, 426], 'focused': index == 20}}
                and row('sky-hydroponics-lab', SKY_COLUMN, SKY_BOUNDS) | {'focused': index == 20} in paint
                and row('ok', 'OK', [512, 505, 612, 525]) in paint, 'Original Sky Hydroponics picker differs')
    require(stages[PICKER]['picker']['native_options'] == stages[PRODUCTION_FOCUS]['picker']['native_options'],
            'Original catalogue changed during focus')
    for identity, focused in ((QUOTE, False), (FOCUS, True)):
        paint = stages[identity]['paint']
        require(row('full', 'SPEND 380 ENERGY CREDITS.', [212, 398, 809, 418]) | {'focused': focused} in paint
                and row('ok', 'OK', [212, 450, 809, 470]) | {'focused': False} in paint,
                'Original payment dialog control or focus differs')
    require(any((p['label'], p['bounds']) == ('Children of Earth builds Sky Hydroponics Lab.', [390, 293, 707, 308])
                for p in stages[COMPLETION]['paint'])
            and row('proceed', 'PROCEED', [183, 442, 838, 462]) | {'focused': False} in stages[COMPLETION]['paint']
            and row('ok', 'OK', [514, 472, 838, 492]) in stages[PROCEED]['paint']
            and any((p['label'], p['bounds']) == ('Formers can execute the "Build Mag', [518, 474, 729, 488])
                    for p in stages[AWARD]['paint'])
            and any((p['label'], p['bounds']) == ('Tube” order.', [517, 491, 589, 502])
                    for p in stages[AWARD]['paint'])
            and row('ok', 'OK', AWARD_OK) in stages[AWARD]['paint']
            and row('card-2', 'NANOMINIATURIZATION', [421, 206, 600, 587]) in stages[CHOOSER]['paint'],
            'Original completion or research geometry differs')
    for identity, target, labs in ((SELECTED, 42, 6), ('MY2988', 42, 6), (FINAL, 42, 33)):
        gaian = at(identity)['native']['players'][0]
        require(18 in gaian['owned_tech_ids'] and (gaian['research_target'], gaian['research_accumulated']) == (target, labs),
                'Original Gaian research phase differs')
    for identity in (AWARD, CHOOSER):
        gaian = at(identity)['native']['players'][0]
        require(18 in gaian['owned_tech_ids'] and gaian['research_target'] == -1, 'Original Monopole award phase differs')
    hive = at(FINAL)['native']['players'][1]
    require((hive['research_target'], hive['research_accumulated']) == (88, 3695), 'Original final Hive research differs')
    require([sum(u['owner'] == 0 for u in at(i)['native']['units']) for i in ('MY2989', PERIHELION, 'MY2990')] == [6, 10, 7]
            and any(p['id'] == 'ok' and p['bounds'] == NOTICE_OK and SHA256.fullmatch(p['crop_rgb_sha256'])
                    for p in stages[PERIHELION]['paint'])
            and any(p['label'].startswith('Hercules (Alpha Centauri B) is approaching perihelion!')
                    for p in stages[PERIHELION]['paint']), 'Original renewed perihelion scope differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T890 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T890 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
