"""Project and validate the owner-sealed original Crossfire T930–T940 continuation."""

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
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback
from state_trace.post_retirement_t880_extract import survey_paint
from state_trace.post_retirement_t890_extract import COLUMNS, ORBITAL_COLUMN, SKY_COLUMN, clean_survey, normalize_action, reject_glyph_matrices

MANIFEST_SHA = '57b996313023a4839752db6edec935051742ce0c4703ece1619f8c5978b7e342'
FOLLOW_ON_SHA = '10056486312e7f7639ce65b872657aea66b98ad23007c996df7a7f37edd1ac04'
GROWTH_AUDIT = 'campaign-my3035-original-hab-complex-growth-audit.private.json'
GROWTH_AUDIT_SHA = '09d19ba3de1197cc412dec49f3d92c65e47df3bef39fd555410b6c0a58dca270'
WORKED = 'campaign-my3035-original-hab-complex-worked-tiles.private.json'
WORKED_SHA = 'bd4b299af13b7780dfb62af22d933378a4da9db6ab9f80c19cc6f853d0ec5302'
NESSUS_AUDIT = 'campaign-my3032-original-hive-first-nessus-audit.private.json'
NESSUS_AUDIT_SHA = '9e112da4aabd1ccb045f36a2a0835c6fe5c91c2745b6aa903c5c6882d2db127b'
NANO_AUDIT = 'campaign-my3034-original-nano-factory-completion-audit.private.json'
NANO_AUDIT_SHA = 'e67e1d911d580e09cb65f28060b446d6027c1b73bbe15739e0c7df534a6a3d61'
NAMED = {'campaign-my3031-hab-complex-capital-before-change': (931, 0, 41, 313),
 'campaign-my3031-hab-complex-capital-hurry-focused': (931, 1, 41, 313),
 'campaign-my3031-hab-complex-capital-hurry-paid': (931, 0, 41, 313),
 'campaign-my3031-hab-complex-capital-hurry-quote': (931, 1, 41, 313),
 'campaign-my3031-hab-complex-capital-locator': (931, 0, 41, 313),
 'campaign-my3031-hab-complex-capital-picker-focused': (931, 1, 41, 313),
 'campaign-my3031-hab-complex-capital-picker': (931, 1, 41, 313),
 'campaign-my3031-hab-complex-capital-queued': (931, 0, 41, 313),
 'campaign-my3031-hab-complex-paid-map': (931, 0, 41, 313),
 'campaign-my3031-orbital-summary-t930': (931, 1, 41, 313),
 'campaign-my3031-t930-verified-map': (931, 0, 41, 313),
 'campaign-my3032-hab-complex-completion-city-locator': (932, 0, 41, 315),
 'campaign-my3032-hab-complex-completion-city-ui': (932, 0, 41, 315),
 'campaign-my3032-hab-complex-completion-popup': (932, 1, 41, 315),
 'campaign-my3032-hab-complex-completion-proceed-focused': (932, 1, 41, 315),
 'campaign-my3032-hab-complex-completion-settled': (932, 0, 41, 315),
 'campaign-my3032-hive-nessus-satellite-summary': (932, 1, 41, 315),
 'campaign-my3032-hive-society-grid-lab-notice': (931, 1, 41, 325),
 'campaign-my3032-hive-uhq-first-nessus-notice': (931, 1, 41, 314),
 'campaign-my3033-hab-complex-growth-wait': (933, 0, 41, 307),
 'campaign-my3034-hab-complex-growth-wait': (934, 0, 41, 313),
 'campaign-my3034-hive-nano-factory-completion': (933, 1, 41, 309),
 'campaign-my3035-hab-complex-growth-city-locator': (935, 0, 41, 315),
 'campaign-my3035-hab-complex-growth-city-ui': (935, 0, 41, 315),
 'campaign-my3035-hab-complex-growth-settled': (935, 0, 41, 315),
 'campaign-my3035-hive-society-grid-lab-notice': (934, 1, 41, 315),
 'campaign-my3036-hive-uhq-second-nessus-notice': (935, 1, 41, 315),
 'campaign-my3036-original-sunspot-restoration': (936, 1, 41, 318),
 'campaign-my3037-hive-society-grid-lab-notice': (936, 1, 41, 321),
 'campaign-my3039-hive-uhq-third-nessus-notice': (938, 1, 41, 322),
 'campaign-my3040-hive-society-grid-lab-notice': (939, 1, 41, 323),
 'campaign-my3041-orbital-summary-t940': (941, 1, 41, 327),
 'campaign-my3041-t940-verified-map': (941, 0, 41, 327)}
SETTLED_COUNTS = ((41, 313),
 (41, 315),
 (41, 307),
 (41, 313),
 (41, 315),
 (41, 318),
 (41, 321),
 (41, 322),
 (41, 323),
 (41, 325),
 (41, 327))
INPUTS = [{'index': 2889, 'action': 'click', 'point': [60, 539], 'native_year': 3031},
 {'index': 2890, 'action': 'click', 'point': [27, 375], 'native_year': 3031},
 {'index': 2891, 'action': 'click', 'point': [260, 610], 'native_year': 3031},
 {'index': 2892, 'action': 'click', 'point': [636, 520], 'native_year': 3031},
 {'index': 2893, 'action': 'click', 'point': [800, 657], 'native_year': 3031},
 {'index': 2894, 'action': 'click', 'point': [384, 288], 'native_year': 3031},
 {'index': 2895, 'action': 'click', 'point': [187, 724], 'native_year': 3031},
 {'index': 2896, 'action': 'click', 'point': [512, 445], 'native_year': 3031},
 {'index': 2897, 'action': 'click', 'point': [561, 515], 'native_year': 3031},
 {'index': 2898, 'action': 'click', 'point': [187, 743], 'native_year': 3031},
 {'index': 2899, 'action': 'click', 'point': [510, 408], 'native_year': 3031},
 {'index': 2900, 'action': 'click', 'point': [510, 460], 'native_year': 3031},
 {'index': 2901, 'action': 'click', 'point': [648, 524], 'native_year': 3031},
 {'index': 2902, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3031},
 {'index': 2904, 'action': 'click', 'point': [511, 432], 'native_year': 3031},
 {'index': 2906, 'action': 'click', 'point': [511, 432], 'native_year': 3032},
 {'index': 2908, 'action': 'click', 'point': [510, 452], 'native_year': 3032},
 {'index': 2909, 'action': 'click', 'point': [676, 482], 'native_year': 3032},
 {'index': 2911, 'action': 'click', 'point': [60, 539], 'native_year': 3032},
 {'index': 2912, 'action': 'click', 'point': [27, 375], 'native_year': 3032},
 {'index': 2913, 'action': 'click', 'point': [260, 610], 'native_year': 3032},
 {'index': 2914, 'action': 'click', 'point': [636, 520], 'native_year': 3032},
 {'index': 2915, 'action': 'click', 'point': [800, 657], 'native_year': 3032},
 {'index': 2916, 'action': 'click', 'point': [384, 288], 'native_year': 3032},
 {'index': 2917, 'action': 'click', 'point': [648, 524], 'native_year': 3032},
 {'index': 2918, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3032},
 {'index': 2920, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3033},
 {'index': 2922, 'action': 'click', 'point': [511, 498], 'native_year': 3034},
 {'index': 2924, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3034},
 {'index': 2926, 'action': 'click', 'point': [511, 432], 'native_year': 3035},
 {'index': 2928, 'action': 'click', 'point': [800, 657], 'native_year': 3035},
 {'index': 2929, 'action': 'click', 'point': [384, 288], 'native_year': 3035},
 {'index': 2930, 'action': 'click', 'point': [648, 524], 'native_year': 3035},
 {'index': 2931, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3035},
 {'index': 2933, 'action': 'click', 'point': [511, 432], 'native_year': 3036},
 {'index': 2935, 'action': 'click', 'point': [511, 432], 'native_year': 3036},
 {'index': 2937, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3036},
 {'index': 2939, 'action': 'click', 'point': [511, 432], 'native_year': 3037},
 {'index': 2941, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3037},
 {'index': 2943, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3038},
 {'index': 2945, 'action': 'click', 'point': [511, 432], 'native_year': 3039},
 {'index': 2947, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3039},
 {'index': 2949, 'action': 'click', 'point': [511, 432], 'native_year': 3040},
 {'index': 2951, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3040}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((930,
  931,
  3031,
  244580,
  '78ecbdd985edcf58148820771f52ddc4490fa3d1848d2e01f3711b1979bc6045'),
 (940,
  941,
  3041,
  245308,
  '06766a615d4a445776fb8a9b55d8c9aaf58931cae210dadd73cb1f9046092443'))
SAVE_HASHES = {930: '607213167e92c8cc6934a88a1ab83624eee6a199d35b26994974af21b1d4acac', 940: 'd452467a70c5ac9e321fc53a831edbbe7c806bed961d542b021d0c8efe0bcad7'}
TERMINAL_HASH = '2f74345a957896f133d465bf3b7214f29195bfbdfb9163879ab865406c636944'
LABELS = {'81': 'Adaptive Economics', '88': 'Transcendent Thought'}

START = 'campaign-my3031-t930-verified-map'
FINAL = 'campaign-my3041-t940-verified-map'
BEFORE, LOCATOR, PICKER, FOCUSED, QUEUED, QUOTE, SPEND, PAID, PAID_MAP = (
    f'campaign-my3031-hab-complex-{suffix}' for suffix in (
        'capital-before-change', 'capital-locator', 'capital-picker', 'capital-picker-focused',
        'capital-queued', 'capital-hurry-quote', 'capital-hurry-focused', 'capital-hurry-paid', 'paid-map'))
POPUP, PROCEED, COMPLETE, COMPLETE_LOC, COMPLETE_UI = (
    f'campaign-my3032-hab-complex-completion-{suffix}' for suffix in (
        'popup', 'proceed-focused', 'settled', 'city-locator', 'city-ui'))
WAIT1 = 'campaign-my3033-hab-complex-growth-wait'
WAIT2 = 'campaign-my3034-hab-complex-growth-wait'
GROWN = 'campaign-my3035-hab-complex-growth-settled'
GROWN_LOC = 'campaign-my3035-hab-complex-growth-city-locator'
GROWN_UI = 'campaign-my3035-hab-complex-growth-city-ui'
NANO = 'campaign-my3034-hive-nano-factory-completion'
RESTORATION = 'campaign-my3036-original-sunspot-restoration'
MINES = tuple(f'campaign-my{year}-hive-uhq-{ordinal}-nessus-notice'
              for year, ordinal in ((3032, 'first'), (3036, 'second'), (3039, 'third')))
LABS = tuple(f'campaign-my{year}-hive-society-grid-lab-notice' for year in (3032, 3035, 3037, 3040))
SURVEYS = ('campaign-my3031-orbital-summary-t930', 'campaign-my3032-hive-nessus-satellite-summary',
           'campaign-my3041-orbital-summary-t940')
ORDER = ('MY3031', START, SURVEYS[0], LOCATOR, BEFORE, PICKER, FOCUSED, QUEUED, QUOTE, SPEND, PAID,
         PAID_MAP, LABS[0], MINES[0], POPUP, PROCEED, COMPLETE, 'MY3032', SURVEYS[1], COMPLETE_LOC,
         COMPLETE_UI, 'MY3033', WAIT1, NANO, 'MY3034', WAIT2, LABS[1], 'MY3035', GROWN, GROWN_LOC,
         GROWN_UI, MINES[1], RESTORATION, 'MY3036', LABS[2], 'MY3037', 'MY3038',
         MINES[2], 'MY3039', LABS[3], 'MY3040', 'MY3041', SURVEYS[2], FINAL)
LINKS = (
    (2892, SURVEYS[0], 'close'), (2914, SURVEYS[1], 'close'),
    (2896, PICKER, 'card'), (2897, FOCUSED, 'ok'), (2899, QUOTE, 'spend_252'),
    (2900, SPEND, 'ok'), (2904, LABS[0], 'ok'), (2906, MINES[0], 'ok'),
    (2908, POPUP, 'proceed'), (2909, PROCEED, 'ok'), (2922, NANO, 'ok'),
    (2926, LABS[1], 'ok'), (2933, MINES[1], 'ok'), (2935, RESTORATION, 'ok'),
    (2939, LABS[2], 'ok'), (2945, MINES[2], 'ok'), (2949, LABS[3], 'ok'),
)
CAPITAL_PHASES = (BEFORE, QUOTE, PAID, POPUP, COMPLETE, WAIT1, WAIT2, GROWN, FINAL)
PROJECT_STAGES = (NANO, WAIT2, FINAL)
NOTICE_OK = [182, 422, 840, 442]
MINE_TEXT = 'U.N. HEADQUARTERS (HIVE) BUILDS NESSUS MINING STATION.'
LAB_TEXT = 'SOCIETY GRID (HIVE) BUILDS SKY HYDROPONICS LAB.'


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
            'Expected an owner-only T940 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 161
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T940 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-940.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T940 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else int(identity[2:]),
                   'source': source, 'paint': paint,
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
    require(stages.keys() == {f'MY{y}' for y in range(3031, 3042)}, 'Unexpected T940 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    historical = {'my3031.dust-cloud.private.json':
                  'f558f5fee11ab992b32a6d8dbf320b54d4062e7115d9b10c83c3d056d1504b45'}

    def audit(name, digest, prior=None):
        require(files[name]['sha256'] == digest, 'Original focal audit digest differs')
        result = sealed(name)
        for key, value in result['sources'].items():
            require(Path(key).name == key, 'Unexpected audit source path')
            actual = files[key]['sha256'] if key in files else (prior or {}).get(key)
            require(actual == value, 'Original focal audit source differs')
        return result

    growth = audit(GROWTH_AUDIT, GROWTH_AUDIT_SHA)
    nessus = audit(NESSUS_AUDIT, NESSUS_AUDIT_SHA, historical)
    nano = audit(NANO_AUDIT, NANO_AUDIT_SHA)
    for identity in (PICKER, FOCUSED):
        data = witness(identity, 'native-picker')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256'], 'Original picker state differs')
        current['production_picker'] = {key: data[key] for key in (
            'city_slot', 'city_tile', 'owner', 'selected_index', 'authored_index', 'authored',
            'authored_visible', 'first_index', 'visible', 'native_options')}
        current['paint'] = [row(key, {'card': 'Hab Complex', 'card_label': 'Hab Complex',
                                      'ok': 'OK', 'cancel': 'Cancel'}[key], bounds)
                            for key, bounds in data['measured_controls'].items()]
    require(growth['catalogue'] == sealed(FOCUSED + '.native-picker.private.json'), 'Original Hab catalogue audit differs')

    hurry_name = 'campaign-my3031-hab-complex-capital-hurry-controls.private.json'
    hurry = sealed(hurry_name)
    require(hurry == growth['purchase'], 'Original Hurry audit differs')
    for identity, data in zip((QUOTE, SPEND), hurry['rows'], strict=True):
        current = stages[identity]
        require(data['frame'] == frame_name(identity) and data['frame_sha256'] == current['source']['frame_sha256'],
                'Original Hurry focus frame differs')
        current['source']['hurry-controls_sha256'] = files[hurry_name]['sha256']
        labels = dict(zip(('never_mind', 'spend_252', 'partial', 'ok'), hurry['explicit_labels'], strict=True))
        current['paint'] = [
            row(key, labels[key], bounds) | {'selected': key == data['actual_focus']}
            for key, bounds in data['measured_controls'].items()]
        glyph = data['full_price_glyph']
        current['paint'].append(row('full-price-glyph', glyph['text'], glyph['bounds']))
    ocr = witness(QUOTE, 'ocr')
    excerpt(stages[QUOTE], ocr, 'HAB COMPLEX RAPIDLY AT AN ENERGY COST OF 252. WE HAVA 673 ENERGY CREDITS IN RESERVE.')
    for identity, data in zip((POPUP, PROCEED), growth['completion_controls'], strict=True):
        current = stages[identity]
        require(data['frame'] == frame_name(identity)
                and growth['sources'][data['frame']] == current['source']['frame_sha256'],
                'Original completion focus frame differs')
        current['source']['completion-controls_sha256'] = GROWTH_AUDIT_SHA
        labels = {'zoom_to_base': 'Zoom to Base Control', 'proceed': 'Proceed',
                  'dont_show_as_popup': "Don't Show As Popup", 'ok': 'OK'}
        current['paint'] = [row(key, labels[key], bounds) | {'selected': key == data['active']}
                            for key, bounds in data['controls'].items()]
    excerpt(stages[POPUP], witness(POPUP, 'ocr'), 'CHILDREN OF EARTH BUILDS HAB COMPLEX.')

    for identity in (BEFORE, COMPLETE_UI, GROWN_UI):
        data = witness(identity, 'hab-city-paint', frame_key='original_frame_sha256')
        current = stages[identity]
        require(data['original_frame'] == frame_name(identity) and data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['viewport_size'] == [1024, 768], 'Original city panel source differs')
        current['paint'] = [row(key, obj['text'], obj['bounds']) for key, obj in data['measured'].items()
                            if obj['text'] is not None]
    for identity in (LOCATOR, COMPLETE_LOC):
        data = witness(identity, 'colony-route')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and data['session_sha256'] == SESSION_SHA, 'Original capital locator source differs')
        current['paint'] = data['paint']
        current['native_camera'] = data['camera']
        current['native_selection'] = data['selection']

    for identity in (*MINES, *LABS, RESTORATION):
        current = stages[identity]
        ocr = witness(identity, 'ocr')
        require([NOTICE_OK, 'OK'] in ocr['measured_controls'], 'Original notice OK differs')
        current['paint'].append(row('ok', 'OK', NOTICE_OK))
        if identity in MINES:
            excerpt(current, ocr, MINE_TEXT)
        elif identity in LABS:
            excerpt(current, ocr, LAB_TEXT)
        else:
            data = witness(identity, 'ocr-lines')
            require(data['size'] == [1024, 768] and data['space'] == COORDINATES['paint'],
                    'Original restoration OCR space differs')
            current['paint'].extend(row(f'line-{i}', p['label'], p['bounds']) for i, p in enumerate(data['lines']))
        if identity != RESTORATION:
            tile, label = ([14, 60], 'U.N. Headquarters') if identity in MINES else ([17, 13], 'Society Grid')
            current['original_builders'] = {'current_original_cities': [
                {'city_name': label, 'city': native_city(raw[identity]['native'], 2, tile)}]}
    headline = nessus['painted_headline']
    stages[MINES[0]]['source']['headline_audit_sha256'] = NESSUS_AUDIT_SHA
    stages[MINES[0]]['paint'].append(row('build-report', headline['text'], headline['bounds']))
    for identity in SURVEYS:
        current = stages[identity]
        data = witness(identity, 'satellite-survey')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original satellite summary source differs')
        current['satellite_survey'] = clean_survey(data)
        current['paint'] = survey_paint(current['satellite_survey'])

    for identity in CAPITAL_PHASES:
        city = witness(identity, 'late-gaian-city')
        current = stages[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (current['native']['turn'], current['year'])
                and city['base'] == native_city(raw[identity]['native'], 1, [0, 38])
                and city['faction_energy'] == energies(worlds[current['world']]),
                'Original capital witness differs from checkpoint')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels')}
        if identity != FINAL:
            phase = next(p for p in growth['chronological_phases'] if p['source'] == identity)
            require(phase['original'] == city, 'Original growth phase differs from direct witness')
    for identity in (BEFORE, PAID, POPUP, COMPLETE, WAIT1, WAIT2, GROWN, MINES[0], 'MY3041'):
        data = witness(identity, 'dust-cloud', stem=source_stem(identity))
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original intake source differs')
        current['intake_witness'] = dust_fields(data)
    for phase in growth['chronological_phases']:
        if 'native_stored_intake' in phase:
            require(intake(stages[phase['source']]['intake_witness']['city_stored_intakes'], 1, [0, 38])
                    == phase['native_stored_intake'], 'Original growth intake audit differs')

    require(files[WORKED]['sha256'] == WORKED_SHA, 'Original worked tiles source differs')
    worked = sealed(WORKED)
    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    require(worked['source_executable'] == executable and worked['newly_worked'] == growth['new_original_worked_tile'],
            'Original worked tiles audit differs')
    worked_tiles = []
    for identity, data in zip((f'MY{y}' for y in range(3031, 3036)), worked['stages'], strict=True):
        current = stages[identity]
        require(data['source'] == source_stem(identity) + '.private.json'
                and data['sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'], 'Original worked tiles checkpoint differs')
        tiles = {tuple(t[1:3]): t for t in raw[identity]['world_tiles']['tiles']}
        for item in data['worked']:
            require([item['terrain'][key] for key in TILE_COLUMNS] == tiles[tuple(item['tile'])], 'Original worked terrain row differs')
        worked_tiles.append({'stage': identity, 'checkpoint_sha256': data['sha256'], 'native_city': data['native_city'],
                             'worked': data['worked']})
    stages[GROWN]['newly_worked_tile'] = worked['newly_worked']
    stages[GROWN]['source']['worked_tiles_sha256'] = WORKED_SHA

    for identity in PROJECT_STAGES:
        current = stages[identity]
        data = witness(identity, 'named-project')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'] and data['original_source'] == executable,
                'Original Nano Factory readback source differs')
        if identity != FINAL:
            require(data == nano['native_installed_project'][PROJECT_STAGES.index(identity)],
                    'Original Nano Factory audit and direct registry receipt differ')
        current['named_project_readback'] = {key: data[key] for key in
            ('original_catalogue_id', 'original_catalogue_label', 'installed_at', 'all_queued_sites')}
    nano_paint = witness(NANO, 'ocr-lines')
    require(nano_paint['size'] == [1024, 768] and nano_paint['space'] == COORDINATES['paint']
            and [nano['original_ok'], 'OK'] in witness(NANO, 'ocr')['measured_controls'],
            'Original Nano Factory controls differ')
    build, = nano['result_paint']
    require(build in nano_paint['lines'], 'Original Nano Factory build glyph differs')
    stages[NANO]['paint'] = [row('build-report', build['label'], build['bounds']), row('ok', 'OK', nano['original_ok'])]

    data = witness('MY3041', 'living-refinery-and-aerospace', stem='my3041', frame_key='source_frame_sha256')
    current = stages['MY3041']
    require(data['source_checkpoint'] == 'my3041.private.json' and data['source_frame'] == 'my3041-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (941, 3041),
            'Original final Living Refinery source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    prior_cap = 'campaign-my3023-sunspot-commlink-closed-original'
    prior_paint_name = prior_cap + '.ocr-lines.private.json'
    sealed(prior_cap + '.private.json')
    prior_paint = sealed(prior_paint_name)
    prior_frame = frame_name(prior_cap)
    sealed(prior_frame, binary=True)
    require(prior_paint['frame_sha256'] == files[prior_frame]['sha256']
            and growth['original_prior_maximum_notice'] in prior_paint['lines'],
            'Original prior population-cap frame differs')

    result = {
        'growth': {'source_sha256': GROWTH_AUDIT_SHA, 'purchase_cost': growth['purchase_cost'],
                   'worked_source_sha256': WORKED_SHA, 'worked_tiles': worked_tiles,
                   'prior_cap_notice': {
                       'source': {'checkpoint_sha256': files[prior_cap + '.private.json']['sha256'],
                                  'frame_sha256': files[prior_frame]['sha256'],
                                  'ocr-lines_sha256': files[prior_paint_name]['sha256']},
                       'paint': growth['original_prior_maximum_notice']}},
        'nessus': {'source_sha256': NESSUS_AUDIT_SHA, 'prior_receipts': historical,
                   'all_city_storage_intakes': nessus['all_city_storage_intakes'],
                   'native_boundaries': nessus['same_site_raw_production']},
        'nano': {'source_sha256': NANO_AUDIT_SHA, 'native_boundaries': nano['city_states'],
                 'original_prototype': nano['next_selected_original_prototype']},
    }
    require([clean_survey(stages[i]['satellite_survey'] | {'rows': rows})['rows']
             for i, rows in zip(SURVEYS[:2], nessus['observed_satellite_rows'], strict=True)] == [stages[i]['satellite_survey']['rows'] for i in SURVEYS[:2]],
            'Original first Nessus audit and direct clean counters differ')

    research_name = 'research-observed-my3031-my3041.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3031, 3041)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3031, 3042)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, FINAL):
        name = identity + '.terminal.private.json'
        require(identity != FINAL or files[name]['sha256'] == TERMINAL_HASH, 'Original final terminal digest differs')
        terminal, source = sealed(name), stages[identity]['source']
        turn, modal, cities, units = NAMED[identity]
        require(terminal['world'] == raw[identity]
                and all(terminal['context'][k] == v for k, v in
                        {'turn': turn, 'modal_flag': modal, 'human_mask': 2, 'alive_mask': 7,
                         'base_count': cities, 'unit_count': units}.items())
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
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T940 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T940 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T940 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T940 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3031])
                              if settled else NAMED[identity])
        label_year = int(identity[2:] if settled else identity[11:15])
        require(stage['source_label_year'] == label_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T940 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T940 element')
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
    validate_growth(stages, worlds, doc['audit']['growth'])
    validate_nessus(stages, worlds, doc['audit']['nessus'])
    validate_nano(stages, worlds, doc['audit']['nano'])
    require(doc['audit'].keys() == {'growth', 'nessus', 'nano'}
            and doc['research_source'].keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(doc['research_source']['source_sha256'])
            and doc['research_source']['definition_labels'] == LABELS
            and stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[FINAL]['world'] == stages['MY3041']['world']
            and stages[START]['world'] == stages['MY3031']['world'], 'Original continuation seam differs')
    for offset in range(11):
        stage = stages[f'MY{3031 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(gaia['research_target'] == 81 and gaia['research_accumulated'] == 24 + 12 * offset
                and hive['research_target'] == 88
                and hive['research_accumulated'] == HIVE_LABS[offset]
                and all(not change['acquired'] for change in stage['research_changes'].values()),
                'Original annual research target, labs or acquisition differs')


HIVE_LABS = (1725, 3684, 455, 2423, 4846, 1883, 4019, 1111, 3307, 418, 2742)


def native_city(native, owner, tile):
    (city,) = [b for b in native['bases'] if b['owner'] == owner and [b['x'], b['y']] == tile]
    return city


def intake(rows, owner, tile):
    (current,) = [r for r in rows if r['owner'] == owner and r['tile'] == tile]
    return current['intake']


def energies(world):
    return {key: value['energy'] for key, value in world['relationships'].items()}


def excerpt(stage, ocr, label):
    bounds = next((bounds for bounds, text in ocr['blocks'] if label in text), None)
    require(bounds is not None, 'Original semantic OCR block differs')
    stage['paint'].append(row('notice-excerpt', label, bounds) | {'measurement': 'OCR block excerpt'})


def validate_growth(stages, worlds, growth):
    require(growth.keys() == {'source_sha256', 'purchase_cost', 'worked_source_sha256', 'worked_tiles', 'prior_cap_notice'}
            and growth['source_sha256'] == GROWTH_AUDIT_SHA and growth['purchase_cost'] == 252
            and growth['worked_source_sha256'] == WORKED_SHA, 'Original Hab Complex audit differs')
    prior = growth['prior_cap_notice']
    require(prior['source'].keys() == {'checkpoint_sha256', 'frame_sha256', 'ocr-lines_sha256'}
            and all(SHA256.fullmatch(value) for value in prior['source'].values())
            and prior['paint'] == {'label': 'Children of Earth has reached its maximum population until a Hab Complex is',
                                   'bounds': [294, 586, 719, 606]}, 'Original prior cap paint differs')
    phases = (
        (7, 35, 71, 1, 673), (7, 35, -24, 1, 673), (7, 35, -24, 64, 421),
        (7, 35, -24, 0, 421), (7, 42, -69, 0, 425), (7, 49, -69, 0, 429),
        (7, 56, -69, 0, 433), (8, 8, -69, 0, 437), (8, 56, -69, 0, 461))
    for index, (identity, expected) in enumerate(zip(CAPITAL_PHASES, phases, strict=True)):
        stage = stages[identity]
        world = worlds[stage['world']]
        data = stage['city_witness']
        city = data['base']
        installed = [1, 3, 4, 6, 7, 29] if index < 3 else [1, 3, 4, 6, 7, 24, 29]
        require(city == native_city(world['native'], 1, [0, 38]) and city['runtime_id'] == 39
                and (city['population'], city['raw_nutrients'], city['project_id'], city['raw_minerals'],
                     energies(world)['player:1']) == expected
                and (city['workers'], city['specialists'], city['worked_mask']) ==
                    ((5, 2, 63) if index < 7 else (6, 2, 127))
                and data['installed_facility_ids'] == installed,
                'Original Hab Complex payment, installation or growth phase differs')
        if identity != QUOTE:
            witness = stages['MY3041' if identity == FINAL else identity]['intake_witness']
            validate_dust_readback(witness, world)
            require(intake(witness['city_stored_intakes'], 1, [0, 38])
                    == {'nutrients': 21 if index < 7 else 24, 'minerals': 2, 'energy': 4},
                    'Original capital intake differs')
    for identity in (PICKER, FOCUSED):
        stage = stages[identity]
        picker = stage['production_picker']
        require((picker['city_slot'], picker['owner'], picker['city_tile'], picker['authored_index'],
                 picker['authored_visible'], picker['selected_index']) ==
                (39, 1, [0, 38], 17, True, 17 if identity == FOCUSED else 0)
                and picker['authored'] == picker['native_options'][17]
                and picker['authored']['id'] == 24 and picker['authored']['label'] == 'Hab Complex'
                and 'Increase Population Limit' in picker['authored']['details']
                and row('card', 'Hab Complex', [446, 393, 578, 498]) in stage['paint'],
                'Original measured Hab Complex catalogue choice differs')
    require(stages[QUOTE]['world'] == stages[SPEND]['world'], 'Original Hurry focus changed world')
    for key, element in ((QUOTE, 'never_mind'), (SPEND, 'spend_252'), (POPUP, 'zoom_to_base'), (PROCEED, 'proceed')):
        require([p['id'] for p in stages[key]['paint'] if p.get('selected')] == [element],
                'Original Hab Complex focus differs')
    require(row('growth-timer', 'GROWTH: 3 TURNS', [204, 231, 285, 240]) in stages[COMPLETE_UI]['paint']
            and row('nutrient-intake-consumption', '024 - 016', [456, 334, 508, 343]) in stages[GROWN_UI]['paint']
            and row('facility-row-after-energy-bank', 'HAB COMPLEX', [720, 196, 794, 207]) in stages[GROWN_UI]['paint'],
            'Original measured growth or city panel differs')
    validate_worked_tiles(stages, worlds, growth['worked_tiles'])


def validate_worked_tiles(stages, worlds, series):
    require([entry['stage'] for entry in series] == [f'MY{y}' for y in range(3031, 3036)],
            'Original worked tile chronology differs')
    for entry in series:
        current = stages[entry['stage']]
        native = worlds[current['world']]['native']
        city = entry['native_city']
        worked = entry['worked']
        bits = [item['bit'] for item in worked]
        require(entry['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and city == native_city(native, 1, [0, 38])
                and bits == [bit for bit in range(25) if city['worked_mask'] & (1 << bit)]
                and len({tuple(item['tile']) for item in worked}) == len(worked)
                and all(native_tile(*item['tile']) and item['tile'] == [item['terrain']['x'], item['terrain']['y']]
                        for item in worked), 'Original worked mask and tile coordinates differ')
    added = series[-1]['worked'][-1]
    require((added['bit'], added['tile']) == (6, [38, 38])
            and stages[GROWN]['newly_worked_tile'] == added
            and stages[GROWN]['source']['worked_tiles_sha256'] == WORKED_SHA,
            'Original newly worked tile differs')


def survey_counts(survey, hive_lab, hive_mine):
    rows = survey['rows']
    require(survey.keys() == {'scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines', 'rows'}
            and survey['scope'] == 'visible original satellite report, top-left half-open viewport pixels'
            and survey['caption'] == 'GAIAN SATELLITE SURVEY' and survey['summary_selected'] is True
            and [r['owner'] for r in rows] == list(range(1, 8)), 'Original report scope differs')
    palettes = {SKY_COLUMN: [[116, 156, 56]], ORBITAL_COLUMN: [[224, 156, 28]],
                'Nessus Mining Station': [[144, 184, 228]]}
    nonzero = {(1, SKY_COLUMN): 1, (1, ORBITAL_COLUMN): 1,
               (2, SKY_COLUMN): hive_lab, (2, 'Nessus Mining Station'): hive_mine}
    for faction in rows:
        require(faction.keys() == {'owner', 'label', 'counters'}
                and tuple(c['column'] for c in faction['counters']) == COLUMNS, 'Original report columns differ')
        for counter in faction['counters']:
            column = counter['column']
            count = nonzero.get((faction['owner'], column), 0)
            require(counter.keys() == {'column', 'ocr', 'bounds', 'ink_rgb'}
                    and counter['ocr'] == (str(count) if count else ('OO' if column == 'Orbital Defense Pod' else '0'))
                    and counter['ink_rgb'] == (palettes[column] if count else [[128, 128, 128]]),
                    'Original whitelisted satellite readback differs')
            row('counter', counter['ocr'], counter['bounds'])


def validate_nessus(stages, worlds, evidence):
    require(evidence['source_sha256'] == NESSUS_AUDIT_SHA and evidence['prior_receipts'] ==
            {'my3031.dust-cloud.private.json': 'f558f5fee11ab992b32a6d8dbf320b54d4062e7115d9b10c83c3d056d1504b45'},
            'Original first Nessus provenance differs')
    for identity, counts in zip(SURVEYS, ((11, 0), (12, 1), (15, 3)), strict=True):
        stage = stages[identity]
        survey_counts(stage['satellite_survey'], *counts)
        require(stage['paint'] == survey_paint(stage['satellite_survey']), 'Original satellite paint differs')
    require(row('build-report', MINE_TEXT, [389, 293, 769, 308]) in stages[MINES[0]]['paint'],
            'Original first Nessus headline differs')
    phases = ('MY3031', MINES[0], COMPLETE)
    values = ((-66, 111, 12), (-66, 27, 12), (-65, 22, 13))
    for identity, original, intakes, expected in zip(
            phases, evidence['native_boundaries'], evidence['all_city_storage_intakes'], values, strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        city = native_city(world['native'], 2, [14, 60])
        require(original == city and city['runtime_id'] == 3
                and (city['project_id'], city['raw_minerals'], intake(intakes, 2, [14, 60])['minerals']) == expected
                and [(i['slot'], i['owner'], i['tile']) for i in intakes]
                    == [(b['runtime_id'], b['owner'], [b['x'], b['y']]) for b in world['native']['bases']],
                'Original Nessus city or stored intake differs')
        if identity != 'MY3031':
            validate_dust_readback(stage['intake_witness'], world)
            require(stage['intake_witness']['city_stored_intakes'] == intakes, 'Original direct intake source differs')
    for identity in (*MINES, *LABS):
        stage = stages[identity]
        builder, = stage['original_builders']['current_original_cities']
        tile, label = ([14, 60], 'U.N. Headquarters') if identity in MINES else ([17, 13], 'Society Grid')
        require(builder == {'city_name': label, 'city': native_city(worlds[stage['world']]['native'], 2, tile)}
                and row('ok', 'OK', NOTICE_OK) in stage['paint'], 'Original orbital notice builder or control differs')


def validate_nano(stages, worlds, evidence):
    require(evidence['source_sha256'] == NANO_AUDIT_SHA, 'Original Nano Factory audit differs')
    for identity, expected, claims in zip(
            ('MY3033', NANO, WAIT2), ((-92, 354), (-92, 35), (131, 28)), evidence['native_boundaries'], strict=True):
        stage = stages[identity]
        city = native_city(worlds[stage['world']]['native'], 2, [27, 1])
        require(claims == city and (city['runtime_id'], city['project_id'], city['raw_minerals'])
                == (13, *expected), 'Original Nano Factory production phase differs')
    for identity in PROJECT_STAGES:
        stage = stages[identity]
        data = stage['named_project_readback']
        world = worlds[stage['world']]
        city = native_city(world['native'], 2, [27, 1])
        require(data['original_catalogue_id'] == 92 and data['original_catalogue_label'] == 'The Nano Factory'
                and data['installed_at'] == {'name': 'The Colony', 'state': city}
                and data['all_queued_sites'] == [b for b in world['native']['bases'] if b['project_id'] == -92],
                'Original Nano Factory direct registry readback differs')
    require(evidence['original_prototype'] in worlds[stages[WAIT2]['world']]['prototype_registry']
            and evidence['original_prototype']['name'] == 'ECM Stasis Garrison'
            and row('build-report', 'The Colony (Hive) builds The Nano Factory.', [388, 459, 688, 474])
            in stages[NANO]['paint'], 'Original Nano Factory notice or subsequent project differs')
    final = stages['MY3041']
    data = final['project_readback']
    require(data['project_id'] == 93 and data['project_location_slot'] == 26
            and all(queue_fields(q) in worlds[final['world']]['queues'] for q in data['city_queues_and_names']),
            'Original final Living Refinery or named queues differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T940 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T940 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
