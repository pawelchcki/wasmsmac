"""Project and validate the owner-sealed original Crossfire T920–T930 continuation."""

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
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback
from state_trace.post_retirement_t890_extract import normalize_action

from state_trace.post_retirement_t880_extract import survey_paint
from state_trace.post_retirement_t890_extract import COLUMNS, ORBITAL_COLUMN, SKY_COLUMN, clean_counter, clean_survey, reject_glyph_matrices

from state_trace.post_retirement_t920_extract import city_at, native_builder_match, sealed_audit

MANIFEST_SHA = '0d9f0fd957305d4f9facca5b80bd997752f9fedbddf5af1ea4b889a4b80b0abb'
FOLLOW_ON_SHA = '1af590da3816b6b1974d4b67157a3a92515f5fc53b95fd12911f7ccbc285308f'
START = 'campaign-my3021-t920-verified-map'
MAIN = 'campaign-my3021-orbital-menu'
REPORT_MENU = 'campaign-my3021-orbital-report-menu'
BEFORE = 'campaign-my3021-orbital-summary-before-attack'
ATTACK_OPEN = 'campaign-my3021-orbital-attack-opened'
HIVE_FOCUS = 'campaign-my3021-orbital-hive-focused'
LAB_FOCUS = 'campaign-my3021-orbital-hydroponics-focused'
DENIAL = 'campaign-my3021-orbital-attack-availability'
ACK = 'campaign-my3021-orbital-attack-denial-acknowledged'
AFTER = 'campaign-my3021-orbital-summary-after-denial'
REOPENED = 'campaign-my3021-orbital-attack-reopened'
RETURN = 'campaign-my3021-orbital-return-to-map'
LAB1 = 'campaign-my3022-hive-uhq-lab-build-notice'
SUNSPOT = 'campaign-my3022-sunspot-notice'
SUNSPOT_MAP = 'campaign-my3022-sunspot-return-to-map'
COMMLINK = 'campaign-my3022-sunspot-commlink'
QUIT = 'campaign-my3022-commlink-escape-quit-cancel-default'
CANCELED = 'campaign-my3022-quit-canceled-commlink-still-open'
LAB2 = 'campaign-my3023-hive-society-grid-lab-build-notice'
COMM_CLOSED = 'campaign-my3023-sunspot-commlink-closed-original'
LAB3 = 'campaign-my3025-hive-uhq-lab-build-notice'
LAB4 = 'campaign-my3026-hive-society-grid-lab-build-notice'
LAB5 = 'campaign-my3028-hive-uhq-lab-build-notice'
LAB6 = 'campaign-my3029-hive-society-grid-lab-build-notice'
AWARD = 'campaign-my3029-industrial-nanorobotics-award'
CHOOSER = 'campaign-my3029-industrial-nanorobotics-chooser'
SELECTED = 'campaign-my3029-adaptive-economics-chosen'
FINAL_SURVEY = 'campaign-my3031-orbital-summary-t930'
FINAL = 'campaign-my3031-t930-verified-map'
NAMED = {
    START: (921, 0, 41, 300),
    MAIN: (921, 0, 41, 300),
    REPORT_MENU: (921, 1, 41, 300),
    BEFORE: (921, 1, 41, 300),
    ATTACK_OPEN: (921, 1, 41, 300),
    HIVE_FOCUS: (921, 1, 41, 300),
    LAB_FOCUS: (921, 1, 41, 300),
    DENIAL: (921, 2, 41, 300),
    ACK: (921, 1, 41, 300),
    AFTER: (921, 1, 41, 300),
    REOPENED: (921, 1, 41, 300),
    RETURN: (921, 0, 41, 300),
    LAB1: (921, 1, 41, 300),
    SUNSPOT: (922, 1, 41, 302),
    SUNSPOT_MAP: (922, 1, 41, 302),
    COMMLINK: (922, 0, 41, 302),
    QUIT: (922, 1, 41, 302),
    CANCELED: (922, 1, 41, 303),
    LAB2: (922, 1, 41, 303),
    COMM_CLOSED: (923, 0, 41, 304),
    LAB3: (924, 1, 41, 319),
    LAB4: (925, 1, 41, 314),
    LAB5: (927, 1, 41, 311),
    LAB6: (928, 1, 41, 313),
    AWARD: (929, 1, 41, 314),
    CHOOSER: (929, 1, 41, 314),
    SELECTED: (929, 0, 41, 314),
    FINAL_SURVEY: (931, 1, 41, 313),
    FINAL: (931, 0, 41, 313),
}
SETTLED_COUNTS = ((41, 300), (41, 302), (41, 304), (41, 305), (41, 312), (41, 310), (41, 311), (41, 313), (41, 314), (41, 313), (41, 313))
SETTLED = tuple(f'MY{y}' for y in range(3021, 3032))
ORBITAL = (START, BEFORE, ATTACK_OPEN, HIVE_FOCUS, LAB_FOCUS, DENIAL, ACK, AFTER, REOPENED, RETURN)
ORDER = ('MY3021', START, MAIN, REPORT_MENU, *ORBITAL[1:], LAB1, SUNSPOT, SUNSPOT_MAP, 'MY3022',
         COMMLINK, QUIT, CANCELED, LAB2, 'MY3023', COMM_CLOSED, 'MY3024', LAB3, 'MY3025', LAB4, 'MY3026',
         'MY3027', LAB5, 'MY3028', LAB6, AWARD, CHOOSER, SELECTED, 'MY3029', 'MY3030', 'MY3031',
         FINAL_SURVEY, FINAL)
LINKS = (
    (2839, BEFORE, 'orbital-attack-view'), (2840, ATTACK_OPEN, 'hive'),
    (2841, HIVE_FOCUS, 'sky-hydroponics-lab'), (2842, LAB_FOCUS, 'attack'),
    (2843, DENIAL, 'ok'), (2844, ACK, 'satellite-summary'), (2845, AFTER, 'orbital-attack-view'),
    (2846, REOPENED, 'close'), (2849, LAB1, 'ok'), (2851, SUNSPOT, 'ok'), (2857, QUIT, 'ok'),
    (2858, LAB2, 'ok'), (2863, 'MY3024', 'turn-complete'), (2865, LAB3, 'ok'),
    (2867, 'MY3025', 'turn-complete'), (2869, LAB4, 'ok'), (2871, 'MY3026', 'turn-complete'),
    (2873, 'MY3027', 'turn-complete'), (2875, LAB5, 'ok'), (2877, 'MY3028', 'turn-complete'),
    (2879, LAB6, 'ok'), (2881, AWARD, 'ok'), (2882, CHOOSER, 'card-1'),
    (2884, 'MY3029', 'turn-complete'), (2886, 'MY3030', 'turn-complete'),
)
TRANSITIONS = (
    {'index': 2854, 'before': COMMLINK, 'after': QUIT, 'role': 'escape-opens-quit'},
    {'index': 2855, 'before': QUIT, 'after': LAB2, 'role': 'turn-complete-queued-while-paused'},
    {'index': 2857, 'before': QUIT, 'after': CANCELED, 'role': 'confirm-quit-cancellation'},
    {'index': 2858, 'before': LAB2, 'after': 'MY3023', 'role': 'acknowledge-pending-lab'},
    {'index': 2860, 'before': 'MY3023', 'after': COMM_CLOSED, 'role': 'close-commlink'},
)
LABELS = {'73': 'Industrial Nanorobotics', '81': 'Adaptive Economics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
NOTICE_OK = [182, 422, 840, 442]
AWARD_OK = [252, 649, 772, 669]
LAUNCHES = ((3022, LAB1), (3023, LAB2), (3025, LAB3), (3026, LAB4), (3028, LAB5), (3029, LAB6))
WIDGET_STAGES = (LAB_FOCUS, DENIAL, ACK, AFTER, REOPENED, RETURN)
SURVEYS = (BEFORE, AFTER, FINAL_SURVEY)
DENIAL_TEXT = 'We have no Orbital Defense Pods with which to conduct an attack.'
HAB_TEXT = 'Children of Earth has reached its maximum population until a Hab Complex is'
OAK_TEXT = 'E3 Governor of Resplendent Oak builds Holonram Theatre.'
ORBIT_AUDIT = 'campaign-my3021-original-orbital-attack-availability-audit.private.json'
ORBIT_SHA = '2badc34c7c08861ba3fe666ff67bbf2f3889848ce9f8e1caa2ea68af11445d57'
QUIT_AUDIT = 'campaign-my3023-original-sunspot-commlink-quit-cancellation-audit.private.json'
QUIT_SHA = 'aaf141d94b2d94cd07bf3834b69a8dfdfc0f5d0092a35092041ada284144eef6'
LAUNCH_AUDIT = 'campaign-my3031-original-hive-orbit-launch-timeline.private.json'
LAUNCH_SHA = '23e16a58b4ad35a251c4b86178521330e1e27b1cc2a543c9e18becf3ba069230'
RESEARCH_AUDIT = 'campaign-my3029-original-nanorobotics-research-audit.private.json'
RESEARCH_SHA = 'd4ee901ec245cb354562f1ff9f28daf10a87bc669b7d79db722792f85ddb282f'
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (920, 921, 3021, 243904, 'f1afde802d08d3bce100e67e3cab1a442dfec749c0c40796dff15829738b70d8'),
    (930, 931, 3031, 244580, '78ecbdd985edcf58148820771f52ddc4490fa3d1848d2e01f3711b1979bc6045'),
)
INPUTS = [
    {'index': 2832, 'action': 'click', 'point': [60, 539], 'native_year': 3021},
    {'index': 2833, 'action': 'click', 'point': [27, 375], 'native_year': 3021},
    {'index': 2834, 'action': 'click', 'point': [260, 610], 'native_year': 3021},
    {'index': 2835, 'action': 'click', 'point': [636, 520], 'native_year': 3021},
    {'index': 2836, 'action': 'click', 'point': [60, 539], 'native_year': 3021},
    {'index': 2837, 'action': 'click', 'point': [27, 375], 'native_year': 3021},
    {'index': 2838, 'action': 'click', 'point': [260, 610], 'native_year': 3021},
    {'index': 2839, 'action': 'click', 'point': [670, 40], 'native_year': 3021},
    {'index': 2840, 'action': 'click', 'point': [124, 609], 'native_year': 3021},
    {'index': 2841, 'action': 'click', 'point': [900, 609], 'native_year': 3021},
    {'index': 2842, 'action': 'click', 'point': [510, 487], 'native_year': 3021},
    {'index': 2843, 'action': 'click', 'point': [511, 464], 'native_year': 3021},
    {'index': 2844, 'action': 'click', 'point': [350, 41], 'native_year': 3021},
    {'index': 2845, 'action': 'click', 'point': [670, 40], 'native_year': 3021},
    {'index': 2846, 'action': 'click', 'point': [636, 520], 'native_year': 3021},
    {'index': 2847, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3021},
    {'index': 2849, 'action': 'click', 'point': [511, 432], 'native_year': 3022},
    {'index': 2851, 'action': 'click', 'point': [511, 432], 'native_year': 3022},
    {'index': 2853, 'action': 'click', 'point': [961, 539], 'native_year': 3022},
    {'index': 2854, 'action': 'key', 'key': 'Escape', 'native_year': 3022},
    {'index': 2855, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3022},
    {'index': 2857, 'action': 'click', 'point': [510, 482], 'native_year': 3022},
    {'index': 2858, 'action': 'click', 'point': [511, 432], 'native_year': 3023},
    {'index': 2860, 'action': 'click', 'point': [961, 539], 'native_year': 3023},
    {'index': 2861, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3023},
    {'index': 2863, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3024},
    {'index': 2865, 'action': 'click', 'point': [511, 432], 'native_year': 3025},
    {'index': 2867, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3025},
    {'index': 2869, 'action': 'click', 'point': [511, 432], 'native_year': 3026},
    {'index': 2871, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3026},
    {'index': 2873, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3027},
    {'index': 2875, 'action': 'click', 'point': [511, 432], 'native_year': 3028},
    {'index': 2877, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3028},
    {'index': 2879, 'action': 'click', 'point': [511, 432], 'native_year': 3029},
    {'index': 2881, 'action': 'click', 'point': [512, 658], 'native_year': 3029},
    {'index': 2882, 'action': 'click', 'point': [510, 278], 'native_year': 3029},
    {'index': 2884, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3029},
    {'index': 2886, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3030},
]


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    links = sorted(LINKS)
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T930 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 133
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T930 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-930.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T930 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3021, 3032)}, 'Unexpected T930 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    orbit, quit_audit, launches, research_audit = (
        sealed_audit(name, digest, files, sealed)
        for name, digest in ((ORBIT_AUDIT, ORBIT_SHA), (QUIT_AUDIT, QUIT_SHA),
                             (LAUNCH_AUDIT, LAUNCH_SHA), (RESEARCH_AUDIT, RESEARCH_SHA)))
    for sources in (quit_audit['sources'], research_audit['sources']):
        require(all(Path(name).name == name and files[name]['sha256'] == digest
                    for name, digest in sources.items()), 'Original audit source manifest linkage differs')
    for identity, entry in zip(ORBITAL, orbit['checkpoints'], strict=True):
        stage_data = stages[identity]
        source = stage_data['source']
        require(entry['frame'] == frame_name(identity) and entry['frame_sha256'] == source['frame_sha256']
                and entry['world_sha256'] == source['checkpoint_sha256']
                and entry['modal'] == stage_data['native']['modal']
                and raw[identity]['active_selection'] == raw[START]['active_selection'],
                'Original attack report frame, world or selection differs')
        stage_data['source']['orbital_audit_sha256'] = ORBIT_SHA
        stage_data['native_selection'] = raw[identity]['active_selection']
        if 'paint' in entry:
            stage_data['orbital_report'] = entry['paint']
            stage_data['paint'] = orbital_paint(entry['paint'])

    for identity in WIDGET_STAGES:
        receipt, current = witness(identity, 'registered-widgets'), stages[identity]
        require(receipt['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (receipt['native_turn'], receipt['modal']) == (921, current['native']['modal'])
                and receipt['source_executable'] == executable, 'Original registered window source differs')
        current['native_widgets'] = receipt['trees']

    denial = witness(DENIAL, 'controls')
    stages[DENIAL]['denial'] = {key: denial[key] for key in ('button', 'message')}
    stages[DENIAL]['paint'].extend([row('ok', denial['button']['label'], denial['button']['visible_bounds']),
                                   row('denial-text', denial['message']['text'], denial['message']['painted_ink'])])

    for identity in SURVEYS:
        data, current = witness(identity, 'satellite-survey'), stages[identity]
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original Satellite Summary source differs')
        current['satellite_survey'] = clean_survey(data)
        paint = survey_paint(current['satellite_survey'])
        # The attack audit measures the controls and their glyphs in the same frame.
        current['paint'].extend(p for p in paint if p['id'] not in {x['id'] for x in current['paint']})

    for (year, identity), event in zip(LAUNCHES, launches['recorded_completion_notices'], strict=True):
        ocr, current = witness(identity, 'ocr'), stages[identity]
        headline = witness(identity, 'headline')
        require(headline['frame'] == frame_name(identity)
                and headline['line']['text'] == f"{event['notice_city'].upper()} (HIVE) BUILDS SKY HYDROPONICS LAB."
                and [NOTICE_OK, 'OK'] in ocr['measured_controls'], 'Measured Hive notice or OK differs')
        text = headline['line']
        current['paint'] = [row('build-report', text['text'], text['bounds']), row('ok', 'OK', NOTICE_OK)]
        current['source']['launch_timeline_sha256'] = LAUNCH_SHA
        current['original_builders'] = {
            'current_original_cities': [{'city_name': event['notice_city'], 'city': event['city_phases'][1]}],
            'native_boundaries': [
                {'role': role, 'stage': key, 'native_turn': stages[key]['native']['turn'],
                 'source_sha256': stages[key]['source']['checkpoint_sha256'],
                 'city': city_at(raw[key]['native'], event['city_phases'][1])}
                for key, role in ((f'MY{year-1}', 'previous-settled'), (identity, 'pending'), (f'MY{year}', 'settled'))
            ],
        }

    sunspot = witness(SUNSPOT, 'ocr')
    require([NOTICE_OK, 'OK'] in sunspot['measured_controls'], 'Original Sunspot acknowledgement differs')
    excerpt = ('SUNSPOT ACTIVITY HAS DISRUPTED OUR COMMUNICATIONS! OUR DIPLOMATIC COMMLINKS MAY BE '
               'DISABLED FOR UP TO 20 TURNS! SPY REPORTS FROM ENEMY FACTIONS MAY ALSO BE SPOTTY.')
    bounds, = [bounds for bounds, text in sunspot['blocks'] if excerpt in text]
    stages[SUNSPOT]['paint'] = [row('sunspot-excerpt', excerpt, bounds) | {'measurement': 'OCR block excerpt'},
                               row('ok', 'OK', NOTICE_OK)]
    quit_source = stages[QUIT]['source']
    require(quit_audit['sources'][frame_name(QUIT)] == quit_source['frame_sha256'],
            'Original Quit control frame differs')
    quit_source['quit_audit_sha256'] = QUIT_SHA
    cancel, yes, ok = quit_audit['painted_quit_cancel_and_yes_and_ok']
    stages[QUIT]['paint'] = [row('cancel', quit_audit['quit_default'], cancel) | {'selected': True},
                            row('quit-option', 'Yes', yes) | {'selected': False}, row('ok', 'OK', ok)]
    for identity in (COMMLINK, COMM_CLOSED):
        data = witness(identity, 'ocr-lines')
        require(data['size'] == [1024, 768] and data['space'] == COORDINATES['paint'], 'Original Commlink OCR viewport differs')
        stages[identity]['paint'] = [
            row(f'line-{i}', p['label'], p['bounds']) for i, p in enumerate(data['lines'])
            if identity == COMMLINK or p['label'] == HAB_TEXT
        ]

    # This additional paint has its own frame receipt, distinct from the settled map.
    extra_name, extra_frame = 'my3027-advance.ocr-lines.private.json', 'my3027-advance.png'
    extra = sealed(extra_name)
    sealed(extra_frame, binary=True)
    require(extra['frame_sha256'] == files[extra_frame]['sha256'] and extra['size'] == [1024, 768]
            and extra['space'] == COORDINATES['paint'], 'Original Oak production paint source differs')
    stages['MY3027']['paint_witnesses'] = [{
        'id': 'advance', 'source': {'frame_sha256': extra['frame_sha256'], 'ocr-lines_sha256': files[extra_name]['sha256']},
        'paint': [row(f'line-{i}', p['label'], p['bounds']) for i, p in enumerate(extra['lines']) if p['label'] != '|'],
        'viewport_size': extra['size'], 'coordinate_space': extra['space'],
    }]

    award_control = witness(AWARD, 'ocr')
    award = witness(AWARD, 'ocr-lines')
    require([AWARD_OK, 'OK'] in award_control['measured_controls']
            and award == research_audit['painted_award'] and award['size'] == [1024, 768]
            and award['space'] == COORDINATES['paint'], 'Original research award paint differs')
    stages[AWARD]['paint'] = [row('ok', 'OK', AWARD_OK)] + [
        row(f'award-line-{i}', p['label'], p['bounds']) for i, p in enumerate(award['lines'])
        if p['label'] not in {'> \\/ 4', 'an'}]
    chooser = witness(CHOOSER, 'actual-cards')
    require(chooser == research_audit['painted_chooser'] and chooser['viewport'] == COORDINATES['viewport_size']
            and chooser['checkpoint_sha256'] == stages[CHOOSER]['source']['checkpoint_sha256']
            and [c['column'] for c in chooser['first_card_row']] == [0, 1, 2], 'Original research picker source differs')
    caption = chooser['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in chooser['first_card_row']:
        key = f"card-{card['column']}"
        title, = card['title_rows']
        paint.extend([row(key, title['painted_label'], card['card_bounds']),
                      row(key + '-title', title['painted_label'], title['bounds'])])
    stages[CHOOSER]['paint'] = paint

    current = stages['MY3031']
    data = witness('MY3031', 'living-refinery-and-aerospace', stem='my3031', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3031.private.json' and data['source_frame'] == 'my3031-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (931, 3031)
            and all(queue_fields(q) in raw['MY3031']['queues'] for q in data['city_queues_and_names']),
            'Original final project source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    data = witness('MY3031', 'dust-cloud', stem='my3031')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (931, 3031), 'Original final intake checkpoint differs')
    current['intake_witness'] = dust_fields(data)
    city = witness(FINAL, 'late-gaian-city')
    require(city['checkpoint_sha256'] == stages[FINAL]['source']['checkpoint_sha256']
            and city['base'] in raw[FINAL]['native']['bases']
            and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                          raw[FINAL]['all_faction_diplomacy']['relationships'].items()},
            'Original final capital source differs')
    stages[FINAL]['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}
    audit = clean_audits(orbit, quit_audit, launches, research_audit)

    research_name = 'research-observed-my3021-my3031.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3021, 3031)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3021, 3032)), 'Original annual research differs')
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
           'input_control_links': action_links(stages, actions),
           'transition_inputs': list(TRANSITIONS), 'save_receipts': saves,
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T930 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'transition_inputs', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T930 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T930 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T930 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3021])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T930 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T930 element')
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
    validate_transitions(stages, doc['original_inputs'], doc['input_control_links'], doc['transition_inputs'])
    validate_orbital(stages, worlds, doc['audit']['orbital'])
    validate_launches(stages, worlds, doc['audit']['launches'])
    validate_quit(stages, worlds, doc['audit']['quit'])
    validate_research(stages, worlds, doc['audit']['research'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(doc['audit'].keys() == {'orbital', 'quit', 'launches', 'research'}
            and research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(3029, '1', 73)], 'Original annual research projection differs')


def clean_rows(rows):
    return [{'owner': row['owner'], 'label': row['label'], 'counters': [clean_counter(c) for c in row['counters']]}
            for row in rows]


def clean_audits(orbital, quit_audit, launches, research):
    orbit = {key: orbital[key] for key in ('scope', 'viewport_space', 'native_turn', 'historical_start_save_sha256',
                                            'before_after_counters_receipts', 'original_actions', 'projection', 'checkpoints')}
    orbit['painted_satellite_rows'] = clean_rows(orbital['painted_satellite_rows'])
    launch = {key: launches[key] for key in ('scope', 'recorded_completion_notices', 'original_save',
                                            'hive_lab_displayed_delta', 'painted_notice_count', 'comparison')}
    launch['report_endpoints'] = [
        {'report': e['report'], 'original_frame_sha256': e['original_frame_sha256'],
         'hive_lab': clean_counter(e['hive_lab']), 'other_rows': clean_rows(e['other_rows'])}
        for e in launches['report_endpoints']
    ]
    return {'orbital': {'source_sha256': ORBIT_SHA, **orbit}, 'quit': {'source_sha256': QUIT_SHA, **quit_audit},
            'launches': {'source_sha256': LAUNCH_SHA, **launch}, 'research': {'source_sha256': RESEARCH_SHA, **research}}


def orbital_paint(receipt):
    def control(data):
        key, label = data['id'], data['label']
        state = {'selected': data['selected']} if 'selected' in data else {}
        return [row(key, label['text'], data['bounds']) | state,
                row(key + '-glyph', label['text'], label['bounds'])]

    title = receipt['title']
    paint = [row('report-title', title['text'], title['bounds'])]
    for data in receipt['controls']:
        paint.extend(control(data))
    paint.extend(row(f"report-icon-{p['index']}", 'Report icon', p['bounds']) | {'selected': p['selected']}
                 for p in receipt['footer_report_icons'])
    paint.append(row('footer-emblem', 'Report emblem', receipt['rendered_footer_emblem']))
    if 'orbital_art' in receipt:
        paint.extend([row('orbital-globe-frame', 'Orbital globe frame', receipt['orbital_art']['frame']),
                      row('orbital-globe-interior', 'Orbital globe visible interior',
                          receipt['orbital_art']['visible_nonblack_interior'])])
    for key, panel in receipt.get('target_panels', {}).items():
        heading = panel['heading']
        paint.append(row(f'{key}-heading', heading['text'], heading['bounds']))
        for data in panel['rows']:
            paint.extend(control(data))
    if 'attack' in receipt:
        attack = receipt['attack']
        paint.extend([row('attack', attack['label']['text'], attack['visible_bounds']),
                      row('attack-glyph', attack['label']['text'], attack['label']['bounds'])])
    return paint


def verify_registered_controls(stage):
    widgets = stage['native_widgets']
    require(widgets.keys() == {'map', 'lower-hud'}, 'Original native window tree shape differs')
    for tree in widgets.values():
        require(len({node['id'] for node in tree}) == len(tree)
                and all(len(node['local_bounds']) == len(node['viewport_bounds']) == 4
                        and all(type(n) is int for n in node['local_bounds'] + node['viewport_bounds'])
                        for node in tree), 'Invalid original native registry geometry')
    visible = [node for tree in widgets.values() for node in tree
               if node['kind'] == 'flat-button' and node['subtree_visible']]
    for key, bounds, selection in (
        ('hive', [13, 599, 236, 619], 1),
        ('sky-hydroponics-lab', [788, 599, 1011, 619], 1),
        ('attack', [265, 477, 759, 497], 0),
    ):
        (registered,) = [node for node in visible if node['viewport_bounds'] == bounds]
        require(registered['selection_word'] == selection, f'Original registered {key} selection differs')


def survey_counters(survey, count):
    require(survey.keys() == {'scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines', 'rows'}
            and survey['scope'] == 'visible original satellite report, top-left half-open viewport pixels'
            and survey['caption'] == 'GAIAN SATELLITE SURVEY' and survey['summary_selected'] is True
            and [r['owner'] for r in survey['rows']] == list(range(1, 8))
            and len(survey['visible_rule_lines']) == 9, 'Original Satellite Summary scope differs')
    counters = {}
    for faction in survey['rows']:
        owner = faction['owner']
        require(faction.keys() == {'owner', 'label', 'counters'}
                and tuple(c['column'] for c in faction['counters']) == COLUMNS,
                'Original Satellite Summary columns differ')
        for c in faction['counters']:
            col = c['column']
            expected = 'OO' if col == 'Orbital Defense Pod' else '0'
            ink = [[128, 128, 128]]
            if owner == 1 and col in (SKY_COLUMN, ORBITAL_COLUMN):
                expected = '1'
                ink = [[116, 156, 56]] if col == SKY_COLUMN else [[224, 156, 28]]
            if owner == 2 and col == SKY_COLUMN:
                expected, ink = str(count), [[116, 156, 56]]
            require(c.keys() == {'column', 'bounds', 'ocr', 'ink_rgb'}
                    and c['ocr'] == expected and c['ink_rgb'] == ink,
                    'Original whitelisted Satellite Summary counter differs')
            row('counter', c['ocr'], c['bounds'])
            counters[(owner, col)] = c
    return counters


def validate_orbital(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'scope', 'viewport_space', 'native_turn', 'historical_start_save_sha256',
                             'before_after_counters_receipts', 'original_actions', 'projection', 'checkpoints',
                             'painted_satellite_rows'} and audit['source_sha256'] == ORBIT_SHA
            and audit['scope'] == 'One actual original live campaign orbital report and native-window route, with no Gaian defense pods.'
            and audit['native_turn'] == 921 and audit['historical_start_save_sha256'] == SAVES[0][-1]
            and audit['original_actions'] == [a['point'] for a in INPUTS if 2836 <= a['index'] <= 2846],
            'Original Orbital Attack audit scope differs')
    for identity, data in zip(ORBITAL, audit['checkpoints'], strict=True):
        stage = stages[identity]
        source = stage['source']
        require((data['label'], data['modal'], data['world_sha256'], data['frame'], data['frame_sha256'])
                == (identity.removeprefix('campaign-my3021-'), stage['native']['modal'],
                    source['checkpoint_sha256'], frame_name(identity), source['frame_sha256'])
                and stage['world'] == stages[START]['world']
                and stage['native_selection'] == stages[START]['native_selection'],
                'Original Orbital Attack changed the native world or its selection')
        if 'paint' in data:
            require(data['paint'] == stage['orbital_report']
                    and all(p in stage['paint'] for p in orbital_paint(data['paint'])),
                    'Original orbital audit and measured paint differ')
        if identity in WIDGET_STAGES:
            require(data['native_registry_sha256'] == source['registered-widgets_sha256'],
                    'Original native report widget audit differs')
    require([stages[i]['native']['modal'] for i in (ATTACK_OPEN, DENIAL, ACK, RETURN)] == [1, 2, 1, 0],
            'Original Orbital Attack denial modal sequence differs')
    denial = {'button': {'label': 'OK', 'visible_bounds': [182, 454, 840, 474], 'click': [511, 464]},
              'message': {'text': DENIAL_TEXT, 'painted_ink': [388, 325, 843, 337]}}
    require(stages[DENIAL]['denial'] == denial
            and row('ok', 'OK', [182, 454, 840, 474]) in stages[DENIAL]['paint']
            and row('denial-text', DENIAL_TEXT, [388, 325, 843, 337]) in stages[DENIAL]['paint'],
            'Original no-Defense-Pods denial differs')
    entry = audit['checkpoints'][ORBITAL.index(DENIAL)]
    require(entry['original_denial'] == {'frame_sha256': stages[DENIAL]['source']['frame_sha256'], **denial}
            and entry['original_denial_control_sha256'] == stages[DENIAL]['source']['controls_sha256'],
            'Original denial measurement source differs')
    for identity in (LAB_FOCUS, DENIAL, ACK, REOPENED):
        stage = stages[identity]
        verify_registered_controls(stage)
        for key in ('hive', 'sky-hydroponics-lab'):
            require(any(p['id'] == key and p['selected'] is True for p in stage['paint']),
                    'Original orbital target selection was not retained')
    for identity, selected in ((BEFORE, 'satellite-summary'), (AFTER, 'satellite-summary'),
                               (REOPENED, 'orbital-attack-view')):
        require(any(p['id'] == selected and p['selected'] is True for p in stages[identity]['paint']),
                'Original Orbital Attack tab round-trip differs')
    require(audit['before_after_counters_receipts'] == [stages[i]['source']['satellite-survey_sha256'] for i in (BEFORE, AFTER)]
            and audit['painted_satellite_rows'] == stages[BEFORE]['satellite_survey']['rows']
            == stages[AFTER]['satellite_survey']['rows']
            and survey_counters(stages[BEFORE]['satellite_survey'], 5)
            == survey_counters(stages[AFTER]['satellite_survey'], 5), 'Original 35 Orbital Attack counters differ')


def validate_transitions(stages, actions, links, transitions):
    journal = {entry['index']: entry for entry in actions}
    require(transitions == list(TRANSITIONS)
            and journal[2854] == {'index': 2854, 'action': 'key', 'key': 'Escape', 'native_year': 3022}
            and journal[2855] == {'index': 2855, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3022}
            and journal[2860]['point'] == [961, 539]
            and {2854, 2855, 2860}.isdisjoint(link['index'] for link in links)
            and [stages[i]['native']['turn'] for i in (COMMLINK, QUIT, CANCELED, LAB2, 'MY3023', COMM_CLOSED)]
            == [922, 922, 922, 922, 923, 923]
            and [stages[i]['native']['modal'] for i in (COMMLINK, QUIT, CANCELED, LAB2, 'MY3023', COMM_CLOSED)]
            == [0, 1, 1, 1, 0, 0], 'Original Escape, queued turn, or Commlink boundary differs')
    require([a['index'] for a in actions if a['action'] == 'turn-complete' and a['native_year'] == 3022] == [2855],
            'Original queued turn was repeated')


def validate_quit(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'phases', 'sources', 'note', 'painted_quit_cancel_and_yes_and_ok',
                             'quit_default', 'actual_quit_cancel', 'actual_laboratory_ok', 'actual_close_comm',
                             'actual_turn_entry_index', 'society_grid_before_pending_settled'}
            and audit['source_sha256'] == QUIT_SHA
            and (audit['quit_default'], audit['actual_quit_cancel'], audit['actual_laboratory_ok'],
                 audit['actual_close_comm'], audit['actual_turn_entry_index'])
            == ('Oops, no, wait!', [510, 482], [511, 432], [961, 539], 2855)
            and audit['painted_quit_cancel_and_yes_and_ok'] == [[183, 420, 838, 440], [183, 442, 838, 462], [183, 472, 838, 492]]
            and row('cancel', 'Oops, no, wait!', [183, 420, 838, 440]) | {'selected': True} in stages[QUIT]['paint']
            and row('ok', 'OK', [183, 472, 838, 492]) in stages[QUIT]['paint'],
            'Original quit cancellation controls differ')
    for identity, data in zip(('MY3022', SUNSPOT, COMMLINK, QUIT, LAB2, 'MY3023', COMM_CLOSED), audit['phases'], strict=True):
        stage = stages[identity]
        source, native = stage['source'], stage['native']
        require(data == {'label': source_stem(identity), 'turn': native['turn'], 'city_count': native['base_count'],
                         'actors': native['unit_count'], 'modal': native['modal'],
                         'directed_relationship_projection': worlds[stage['world']]['relationships']}
                and audit['sources'][source_stem(identity) + '.private.json'] == source['checkpoint_sha256'],
                'Original Commlink audit stage linkage differs')
    require(audit['sources'][frame_name(QUIT)] == stages[QUIT]['source']['frame_sha256']
            and stages[CANCELED]['world'] == stages[LAB2]['world']
            and stages[CANCELED]['source']['checkpoint_sha256'] == stages[LAB2]['source']['checkpoint_sha256']
            and stages[CANCELED]['source']['frame_sha256'] != stages[LAB2]['source']['frame_sha256'],
            'Original post-cancellation pending notice linkage differs')
    for identity, city, stock in zip(('MY3022', LAB2, 'MY3023'), audit['society_grid_before_pending_settled'],
                                     (83, 5, 5), strict=True):
        native = worlds[stages[identity]['world']]['native']
        require(city['raw_minerals'] == stock and city['project_id'] == -65
                and native_builder_match(city, city_at(native, city)), 'Original queued-turn Society Grid stock differs')


def validate_launches(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'scope', 'recorded_completion_notices', 'report_endpoints',
                             'original_save', 'hive_lab_displayed_delta', 'painted_notice_count', 'comparison'}
            and audit['source_sha256'] == LAUNCH_SHA
            and audit['scope'] == 'Same original campaign, consecutive native orbital observations and end counters.'
            and audit['hive_lab_displayed_delta'] == audit['painted_notice_count'] == 6,
            'Original Hive launch timeline scope differs')
    for (year, identity), event, stock in zip(LAUNCHES, audit['recorded_completion_notices'],
        ((111, 27, 27), (83, 5, 5), (99, 15, 15), (89, 11, 11), (87, 3, 3), (95, 17, 17)), strict=True):
        owners = event['city_phases']
        stage = stages[identity]
        ordered = (f'MY{year-1}', identity, f'MY{year}')
        boundary = []
        sources = []
        require(event.keys() == {'year', 'site', 'notice_city', 'owner', 'clocks', 'city_phases', 'actors',
                                 'sources', 'measured_headline', 'measured_ok', 'actual_original_ack'}
                and event['year'] == year and event['owner'] == 2
                and (event['measured_ok'], event['actual_original_ack']) == (NOTICE_OK, [511, 432]),
                'Original Hive launch event shape or controls differ')
        for role, key, observed, minerals in zip(('previous-settled', 'pending', 'settled'), ordered, owners, stock, strict=True):
            current = stages[key]
            native = worlds[current['world']]['native']
            city = city_at(native, observed)
            require((observed['owner'], observed['x'], observed['y'], observed['raw_minerals']) == (2, *event['site'], minerals)
                    and native_builder_match(observed, city), 'Original Hive launch city or mineral phase differs')
            boundary.append({'role': role, 'stage': key, 'native_turn': current['native']['turn'],
                             'source_sha256': current['source']['checkpoint_sha256'], 'city': city})
            sources.append({'name': source_stem(key) + '.private.json', 'sha256': current['source']['checkpoint_sha256']})
        sources.extend({'name': identity + f'.{kind}.private.json', 'sha256': stage['source'][f'{kind}_sha256']}
                       for kind in ('ocr', 'headline'))
        headline = event['measured_headline']
        require(event['sources'] == sources and event['clocks'] == [b['native_turn'] for b in boundary]
                and event['actors'] == [stages[i]['native']['unit_count'] for i in ordered]
                and stage['original_builders'] == {
                    'current_original_cities': [{'city_name': event['notice_city'], 'city': owners[1]}],
                    'native_boundaries': boundary}
                and row('build-report', headline['text'], headline['bounds']) in stage['paint']
                and row('ok', 'OK', NOTICE_OK) in stage['paint'],
                'Original measured Hive launch linkage differs')
    for identity, count, event in zip((BEFORE, FINAL_SURVEY), (5, 11), audit['report_endpoints'], strict=True):
        stage = stages[identity]
        view, source = stage['satellite_survey'], stage['source']
        counts = survey_counters(view, count)
        require(event == {'report': {'name': identity + '.satellite-survey.private.json',
                                     'sha256': source['satellite-survey_sha256']},
                          'original_frame_sha256': source['frame_sha256'], 'hive_lab': counts[(2, SKY_COLUMN)],
                          'other_rows': [r for r in view['rows'] if r['owner'] != 2]},
                'Original Hive report endpoint differs')
    require(audit['original_save'] == {'name': 'save-930.private.json',
        'sha256': '607213167e92c8cc6934a88a1ab83624eee6a199d35b26994974af21b1d4acac'},
        'Original Hive launch timeline Save Game receipt differs')


def validate_research(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'sources', 'phases', 'painted_award', 'painted_chooser',
                             'original_award_ok', 'original_chosen_card_point'}
            and audit['source_sha256'] == RESEARCH_SHA
            and audit['original_award_ok'] == [512, 658] and audit['original_chosen_card_point'] == [510, 278],
            'Original Industrial Nanorobotics audit differs')
    for identity, data, target, labs in zip(('MY3028', AWARD, CHOOSER, SELECTED, 'MY3029', 'MY3031'),
        audit['phases'], (73, -1, -1, 81, 81, 81), (191, 202, 202, 0, 0, 24), strict=True):
        stage = stages[identity]
        native = worlds[stage['world']]['native']
        require(data == {'source': source_stem(identity), 'turn': native['turn'], 'all_seven': native['players']}
                and audit['sources'][source_stem(identity) + '.private.json'] == stage['source']['checkpoint_sha256']
                and (native['players'][0]['research_target'], native['players'][0]['research_accumulated']) == (target, labs)
                and (73 in native['players'][0]['owned_tech_ids']) == (identity != 'MY3028'),
                'Original research award and new target phase differs')
    require(audit['painted_award']['frame_sha256'] == stages[AWARD]['source']['frame_sha256']
            and audit['painted_chooser']['frame_sha256'] == stages[CHOOSER]['source']['frame_sha256']
            and row('ok', 'OK', AWARD_OK) in stages[AWARD]['paint']
            and row('card-1', 'ADAPTIVE ECONOMICS', [352, 158, 668, 636]) in stages[CHOOSER]['paint'],
            'Original award or chooser source differs')
    required = {'Industrial Nanorobotics', 'Robotic Assembly Plant', 'The Nano Factory', 'Frictionless Surfaces',
                'Digital Sentience', 'Increases COMMERCE income from', 'Treaties and Pacts.'}
    require(required <= {p['label'] for p in stages[AWARD]['paint']}
            and any(p['label'] == 'Industrial Nanorobotics' and p['bounds'] == [338, 136, 689, 167]
                    for p in stages[AWARD]['paint']), 'Original Industrial Nanorobotics glyphs differ')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY3021']['world']
            and stages[FINAL]['world'] == stages['MY3031']['world']
            and stages[FINAL_SURVEY]['world'] == stages[FINAL]['world'], 'Original campaign seam differs')
    for identity, project, minerals in (('MY3026', -11, 47), ('MY3027', -4, 0)):
        queue, = [q for q in at(identity)['queues'] if q['owner'] == 1 and q['tile'] == [4, 38]]
        require((queue['base_slot'], queue['project'], queue['minerals']) == (40, project, minerals),
                'Original Oak Theatre completion queue differs')
    witness, = stages['MY3027']['paint_witnesses']
    require(witness.keys() == {'id', 'source', 'paint', 'viewport_size', 'coordinate_space'}
            and witness['id'] == 'advance' and witness['viewport_size'] == [1024, 768]
            and witness['coordinate_space'] == COORDINATES['paint']
            and witness['source'].keys() == {'frame_sha256', 'ocr-lines_sha256'}
            and all(SHA256.fullmatch(v) for v in witness['source'].values())
            and witness['source']['frame_sha256'] != stages['MY3027']['source']['frame_sha256']
            and any(p['label'] == OAK_TEXT and p['bounds'] == [273, 623, 598, 635] for p in witness['paint']),
            'Original Oak advance-frame Theatre glyph differs')
    require(any(p['label'] == HAB_TEXT and p['bounds'] == [294, 586, 719, 606] for p in stages[COMM_CLOSED]['paint']),
            'Original capital Hab Complex requirement glyph differs')
    final = at(FINAL)
    current = stages['MY3031']
    validate_dust_readback(current['intake_witness'], final)
    project = current['project_readback']
    city = stages[FINAL]['city_witness']
    require(project['original_catalogue_labels'] == PROJECT_LABELS and project['project_id'] == 93
            and project['project_location_slot'] == 26 and len(project['city_queues_and_names']) == 4
            and all(queue_fields(q) in final['queues'] for q in project['city_queues_and_names'])
            and any(q['tile'] == [4, 38] and q['owner'] == 1 and q['installed_facilities'] == [3, 6, 11, 24]
                    for q in project['city_queues_and_names'])
            and city['base'] in final['native']['bases']
            and (city['base']['population'], city['base']['owner'], city['base']['x'], city['base']['y']) == (10, 1, 4, 38)
            and city['installed_facility_ids'] == [3, 6, 11, 24]
            and city['labels']['11'] == 'Hologram Theatre'
            and city['labels']['24'] == 'Hab Complex'
            and any(q['tile'] == [0, 38] and q['owner'] == 1 and q['installed_facilities'] == [1, 3, 4, 6, 7, 29]
                    for q in project['city_queues_and_names'])
            and any((b['runtime_id'], b['owner'], b['x'], b['y'], b['population']) == (39, 1, 0, 38, 7)
                    for b in final['native']['bases']),
            'Original final Theatre, Hab Complex or project readback differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T930 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T930 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
