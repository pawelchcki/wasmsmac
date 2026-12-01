"""Project and validate the owner-sealed original Crossfire T940–T950 continuation."""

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
from state_trace.post_retirement_t890_extract import clean_survey, normalize_action, reject_glyph_matrices

from state_trace.post_retirement_t940_extract import energies, excerpt, native_city, survey_counts

MANIFEST_SHA = '35e4e902bbfce20bfb269bbf8d291cd53dc340c4f74ab915909c21427b8b2a1d'
FOLLOW_ON_SHA = '0dac4a3e067b9c5250fadba2098a03bc5488da8b147abfabbc4242d8c6db28d8'
ASSEMBLY = 'campaign-my3042-original-robotic-assembly-mineral-adjustment-audit.private.json'
ASSEMBLY_SHA = 'c240ab7e08ce30fa12839d0d24c7a08ce82e75c5622175476d119ab3d65cf2a8'
WORKED = 'campaign-my3043-original-capital-population-nine.private.json'
WORKED_SHA = 'bce739523033a64f554578ce57786881c8cccb56e7fb4c1115fd11bc19dd449b'
OBSERVER = 'campaign-my3048-original-great-clustering-observer-boundary-audit.private.json'
OBSERVER_SHA = 'ff051dc9e6cbd6d5dca59a9b2fd284a2cfe0e012f29a9dd44fdb8e71f14697d0'
ABSENCE = 'campaign-my3050-original-hive-city-absence-audit.private.json'
ABSENCE_SHA = 'de7accb0984ff43c643c7d36890cba2e19701e83f9859009c2b14a2cd45fd4d2'
LAUNCH = 'campaign-my3051-original-hive-nessus-launch-timeline.private.json'
LAUNCH_SHA = '98ec65e36d8730c940fd07e54781c72fde1d37d5e35dab11602a40e565f9fd47'
TRANSPORT = 'campaign-my3047-already-sent-ack-original-transport.private.json'
TRANSPORT_SHA = 'cf1a16dbb84ac96da4a57c4f919543b67acd38a62d4a9281500ec69bbc243bdf'
RAW_WITNESS = 'campaign-my3047-live-population-witness.raw-population.private.json'
RAW_WITNESS_SHA = 'b6e6354c03e5a1a08e700acdc1fa5555e5338509072ec4b8a4e42dd7adbf34ee'
SIDECAR = 'my3047.private.population-sidecar.private.json'
SIDECAR_SHA = '37dc3a3971eda8c750d62d47b7d97966027908140237388ae6e6e971bcdc2b74'
RECOVERY = 'my3048.private.strict-recovery.private.json'
RECOVERY_SHA = 'e9cf987079847f4750e1b6e9840b93a696fc5926d9e6721a2b5c5ef887b3354c'
HANDOFF = 'campaign-my3047-observer-sidecar-handoff.private.json'
HANDOFF_SHA = 'd37845be4729aab57518baf64b6f1e503d57c982d54ca8828aed6b5827830553'
NAMED = {'campaign-my3041-orbital-summary-t940': (941, 1, 41, 327),
 'campaign-my3041-robotic-assembly-oak-before-change': (941, 0, 41, 327),
 'campaign-my3041-robotic-assembly-oak-hurry-focused': (941, 1, 41, 327),
 'campaign-my3041-robotic-assembly-oak-hurry-paid': (941, 0, 41, 327),
 'campaign-my3041-robotic-assembly-oak-hurry-quote': (941, 1, 41, 327),
 'campaign-my3041-robotic-assembly-oak-locator': (941, 0, 41, 327),
 'campaign-my3041-robotic-assembly-oak-picker-focused': (941, 1, 41, 327),
 'campaign-my3041-robotic-assembly-oak-picker': (941, 1, 41, 327),
 'campaign-my3041-robotic-assembly-oak-queued': (941, 0, 41, 327),
 'campaign-my3041-robotic-assembly-paid-map': (941, 0, 41, 327),
 'campaign-my3041-t940-verified-map': (941, 0, 41, 327),
 'campaign-my3042-hive-society-grid-nessus-notice': (941, 1, 41, 328),
 'campaign-my3042-hive-uhq-nessus-notice': (941, 1, 41, 327),
 'campaign-my3042-robotic-assembly-oak-completion-city-ui': (942, 0, 41, 328),
 'campaign-my3042-robotic-assembly-oak-completion-locator': (942, 0, 41, 328),
 'campaign-my3042-robotic-assembly-oak-completion-popup': (942, 1, 41, 328),
 'campaign-my3042-robotic-assembly-oak-completion-proceed-focused': (942, 1, 41, 328),
 'campaign-my3042-robotic-assembly-oak-completion-settled': (942, 0, 41, 328),
 'campaign-my3043-robotic-assembly-oak-persistence': (943, 0, 41, 336),
 'campaign-my3044-hive-society-grid-nessus-notice': (943, 1, 41, 348),
 'campaign-my3045-hive-uhq-nessus-notice': (944, 1, 41, 334),
 'campaign-my3046-hive-society-grid-nessus-notice': (945, 1, 41, 342),
 'campaign-my3047-hive-uhq-nessus-notice': (946, 1, 41, 338),
 'campaign-my3048-hive-society-grid-nessus-notice': (947, 1, 41, 363),
 'campaign-my3049-hive-society-grid-nessus-notice': (948, 1, 41, 358),
 'campaign-my3049-hive-uhq-nessus-notice': (948, 1, 41, 354),
 'campaign-my3050-adaptive-economics-award': (950, 1, 40, 361),
 'campaign-my3050-adaptive-economics-chooser': (950, 1, 40, 361),
 'campaign-my3050-probability-mechanics-chosen': (950, 0, 40, 361),
 'campaign-my3051-hive-planetary-energy-grid-authorized': (950, 1, 40, 362),
 'campaign-my3051-hive-society-grid-nessus-notice': (950, 1, 40, 368),
 'campaign-my3051-hive-uhq-nessus-notice': (950, 1, 40, 363),
 'campaign-my3051-orbital-summary-t950': (951, 1, 40, 367),
 'campaign-my3051-t950-verified-map': (951, 0, 40, 367)}
SETTLED_COUNTS = ((41, 327),
 (41, 328),
 (41, 336),
 (41, 334),
 (41, 339),
 (41, 337),
 (41, 345),
 (41, 352),
 (41, 350),
 (40, 361),
 (40, 367))
INPUTS = [{'index': 2954, 'action': 'click', 'point': [60, 539], 'native_year': 3041},
 {'index': 2955, 'action': 'click', 'point': [27, 375], 'native_year': 3041},
 {'index': 2956, 'action': 'click', 'point': [260, 610], 'native_year': 3041},
 {'index': 2957, 'action': 'click', 'point': [636, 520], 'native_year': 3041},
 {'index': 2958, 'action': 'click', 'point': [800, 657], 'native_year': 3041},
 {'index': 2959, 'action': 'click', 'point': [576, 288], 'native_year': 3041},
 {'index': 2960, 'action': 'click', 'point': [187, 724], 'native_year': 3041},
 {'index': 2961, 'action': 'click', 'point': [512, 445], 'native_year': 3041},
 {'index': 2962, 'action': 'click', 'point': [561, 515], 'native_year': 3041},
 {'index': 2963, 'action': 'click', 'point': [187, 743], 'native_year': 3041},
 {'index': 2964, 'action': 'click', 'point': [510, 408], 'native_year': 3041},
 {'index': 2965, 'action': 'click', 'point': [510, 460], 'native_year': 3041},
 {'index': 2966, 'action': 'click', 'point': [648, 524], 'native_year': 3041},
 {'index': 2967, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3041},
 {'index': 2969, 'action': 'click', 'point': [511, 432], 'native_year': 3041},
 {'index': 2971, 'action': 'click', 'point': [511, 432], 'native_year': 3042},
 {'index': 2973, 'action': 'click', 'point': [510, 452], 'native_year': 3042},
 {'index': 2974, 'action': 'click', 'point': [676, 482], 'native_year': 3042},
 {'index': 2976, 'action': 'click', 'point': [800, 657], 'native_year': 3042},
 {'index': 2977, 'action': 'click', 'point': [576, 288], 'native_year': 3042},
 {'index': 2978, 'action': 'click', 'point': [648, 524], 'native_year': 3042},
 {'index': 2979, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3042},
 {'index': 2981, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3043},
 {'index': 2983, 'action': 'click', 'point': [511, 432], 'native_year': 3044},
 {'index': 2985, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3044},
 {'index': 2987, 'action': 'click', 'point': [511, 432], 'native_year': 3045},
 {'index': 2989, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3045},
 {'index': 2991, 'action': 'click', 'point': [511, 432], 'native_year': 3046},
 {'index': 2993, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3046},
 {'index': 2997, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3047},
 {'index': 2999, 'action': 'click', 'point': [511, 432], 'native_year': 3048},
 {'index': 3001, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3048},
 {'index': 3003, 'action': 'click', 'point': [511, 432], 'native_year': 3048},
 {'index': 3005, 'action': 'click', 'point': [511, 432], 'native_year': 3049},
 {'index': 3007, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3049},
 {'index': 3009, 'action': 'click', 'point': [512, 658], 'native_year': 3050},
 {'index': 3010, 'action': 'click', 'point': [510, 278], 'native_year': 3050},
 {'index': 3012, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3050},
 {'index': 3014, 'action': 'click', 'point': [511, 432], 'native_year': 3050},
 {'index': 3016, 'action': 'click', 'point': [511, 432], 'native_year': 3050},
 {'index': 3018, 'action': 'click', 'point': [511, 432], 'native_year': 3051}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((940, 941, 3041, 245308, '06766a615d4a445776fb8a9b55d8c9aaf58931cae210dadd73cb1f9046092443'),
 (950, 951, 3051, 247088, '879d7f17f67ae7686927d1f557009d742452b223907b0223713cbc2fcb9319f4'))
SAVE_HASHES = {940: 'd452467a70c5ac9e321fc53a831edbbe7c806bed961d542b021d0c8efe0bcad7',
 950: '65dd1253197f6a82fe2289d9ddf30bd3028908165f1fccd3862675970b5bb30b'}
TERMINAL_HASH = 'fb33399d5f09729691382cdf46eb42a80e2c10dfdd632aa482951b569b109398'
LABELS = {'29': 'Probability Mechanics', '81': 'Adaptive Economics', '88': 'Transcendent Thought'}
LABS = ((144, 2742),
 (152, 0),
 (160, 2402),
 (168, 5315),
 (176, 2295),
 (184, 4738),
 (192, 1946),
 (200, 4434),
 (208, 1744),
 (5, 4354),
 (13, 1742))

START = 'campaign-my3041-t940-verified-map'
FINAL = 'campaign-my3051-t950-verified-map'
SURVEYS = ('campaign-my3041-orbital-summary-t940', 'campaign-my3051-orbital-summary-t950')
BEFORE, LOCATOR, PICKER, FOCUSED, QUEUED, QUOTE, SPEND, PAID, PAID_MAP = (
    f'campaign-my3041-robotic-assembly-{suffix}' for suffix in (
        'oak-before-change', 'oak-locator', 'oak-picker', 'oak-picker-focused', 'oak-queued',
        'oak-hurry-quote', 'oak-hurry-focused', 'oak-hurry-paid', 'paid-map'))
POPUP, PROCEED, COMPLETE, COMPLETE_LOC, COMPLETE_UI = (
    f'campaign-my3042-robotic-assembly-oak-completion-{suffix}' for suffix in (
        'popup', 'proceed-focused', 'settled', 'locator', 'city-ui'))
PERSIST = 'campaign-my3043-robotic-assembly-oak-persistence'
AWARD = 'campaign-my3050-adaptive-economics-award'
CHOOSER = 'campaign-my3050-adaptive-economics-chooser'
CHOSEN = 'campaign-my3050-probability-mechanics-chosen'
GRID = 'campaign-my3051-hive-planetary-energy-grid-authorized'
LAUNCH_ORDER = tuple(f'campaign-my{year}-hive-{site}-nessus-notice' for year, site in (
    (3042, 'uhq'), (3042, 'society-grid'), (3044, 'society-grid'), (3045, 'uhq'),
    (3046, 'society-grid'), (3047, 'uhq'), (3048, 'society-grid'), (3049, 'uhq'),
    (3049, 'society-grid'), (3051, 'uhq'), (3051, 'society-grid')))
PRE_ACK = LAUNCH_ORDER[5]
ORDER = ('MY3041', START, SURVEYS[0], LOCATOR, BEFORE, PICKER, FOCUSED, QUEUED, QUOTE, SPEND,
         PAID, PAID_MAP, *LAUNCH_ORDER[:2], POPUP, PROCEED, COMPLETE, 'MY3042', COMPLETE_LOC, COMPLETE_UI,
         'MY3043', PERSIST, LAUNCH_ORDER[2], 'MY3044', LAUNCH_ORDER[3], 'MY3045', LAUNCH_ORDER[4],
         'MY3046', PRE_ACK, 'MY3047', LAUNCH_ORDER[6], 'MY3048', *LAUNCH_ORDER[7:9], 'MY3049',
         AWARD, CHOOSER, CHOSEN, 'MY3050', GRID, *LAUNCH_ORDER[9:], 'MY3051', SURVEYS[1], FINAL)
NOTICE_OK = [182, 422, 840, 442]
AWARD_OK = [252, 649, 772, 669]
LINKS = (
    (2957, SURVEYS[0], 'close'), (2961, PICKER, 'card'), (2962, FOCUSED, 'ok'),
    (2964, QUOTE, 'spend_292'), (2965, SPEND, 'ok'), (2969, LAUNCH_ORDER[0], 'ok'),
    (2971, LAUNCH_ORDER[1], 'ok'), (2973, POPUP, 'proceed'), (2974, PROCEED, 'ok'),
    (2983, LAUNCH_ORDER[2], 'ok'), (2987, LAUNCH_ORDER[3], 'ok'), (2991, LAUNCH_ORDER[4], 'ok'),
    (2999, LAUNCH_ORDER[6], 'ok'), (3003, LAUNCH_ORDER[7], 'ok'), (3005, LAUNCH_ORDER[8], 'ok'),
    (3009, AWARD, 'ok'), (3010, CHOOSER, 'card-1'), (3014, GRID, 'ok'),
    (3016, LAUNCH_ORDER[9], 'ok'), (3018, LAUNCH_ORDER[10], 'ok'),
)
CITY_PHASES = (BEFORE, QUOTE, PAID, LAUNCH_ORDER[1], POPUP, COMPLETE_UI)
MINERAL_PHASES = (LAUNCH_ORDER[1], POPUP, COMPLETE_UI, PERSIST, FINAL)
RAW_RECORD_SHA = '8b5f090d32c52578626dd1186f54a85892e9db3d902c7187d6c390f23c3830c1'
STRICT_READER_SHA = '655765074dd13a99634d4f1ca9b2130dff0743e4eea558cbf5c8ca07b349f955'
ANOMALOUS_ROW = {'runtime_id': 34, 'owner': 2, 'x': 33, 'y': 13, 'population': 2, 'workers': None,
                 'specialists': 6, 'worked_mask': 17169, 'raw_nutrients': 36, 'raw_minerals': 86,
                 'project_id': 131, 'doctor_codes': [6, 6, 6, 6, 6, 6]}
WORKER_FIELDS = ('population', 'specialists', 'worked_mask', 'workers')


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
            'Expected an owner-only T950 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 157
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T950 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-950.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T950 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3041, 3052)}, 'Unexpected T950 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def audit(name, digest):
        require(files[name]['sha256'] == digest, 'Original focal audit digest differs')
        result = sealed(name)
        for key, value in result['sources'].items():
            require(Path(key).name == key and files[key]['sha256'] == value, 'Original focal audit source differs')
        return result

    assembly = audit(ASSEMBLY, ASSEMBLY_SHA)
    for identity in (PICKER, FOCUSED):
        data = witness(identity, 'native-picker')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256'], 'Original picker state differs')
        current['production_picker'] = {key: data[key] for key in (
            'city_slot', 'city_tile', 'owner', 'selected_index', 'authored_index', 'authored',
            'authored_visible', 'first_index', 'visible', 'native_options')}
        current['paint'] = [row(key, {'card': 'Robotic Assembly Plant', 'card_label': 'Robotic Assembly Plant',
                                     'ok': 'OK', 'cancel': 'Cancel'}[key], bounds)
                            for key, bounds in data['measured_controls'].items()]
    require(assembly['catalogue'] == sealed(FOCUSED + '.native-picker.private.json'), 'Original Oak catalogue audit differs')
    hurry_name = 'campaign-my3041-robotic-assembly-oak-hurry-controls.private.json'
    hurry = sealed(hurry_name)
    require(hurry == assembly['original_quote_and_purchase'], 'Original Oak Hurry audit differs')
    for identity, data in zip((QUOTE, SPEND), hurry['rows'], strict=True):
        current = stages[identity]
        require(data['frame'] == frame_name(identity) and data['frame_sha256'] == current['source']['frame_sha256'],
                'Original Oak Hurry focus frame differs')
        current['source']['hurry-controls_sha256'] = files[hurry_name]['sha256']
        labels = dict(zip(('never_mind', 'spend_292', 'partial', 'ok'), hurry['explicit_labels'], strict=True))
        current['paint'] = [row(key, labels[key], bounds) | {'selected': key == data['actual_focus']}
                            for key, bounds in data['measured_controls'].items()]
        glyph = data['full_price_glyph']
        current['paint'].append(row('full-price-glyph', glyph['text'], glyph['bounds']))
    excerpt(stages[QUOTE], witness(QUOTE, 'ocr'),
            'RESPLENDENT OAK CAN COMPLETE ROBOTIC ASSEMBLY PLANT RAPIDLY AT AN ENERGY COST OF 292. '
            'WE HAVE 461 ENERGY CREDITS IN RESERVE.')
    for identity, data in zip((POPUP, PROCEED), assembly['original_completion_controls'], strict=True):
        current = stages[identity]
        require(data['frame'] == frame_name(identity)
                and assembly['sources'][data['frame']] == current['source']['frame_sha256'],
                'Original Oak completion focus frame differs')
        current['source']['completion-controls_sha256'] = ASSEMBLY_SHA
        labels = {'zoom_to_base': 'Zoom to Base Control', 'proceed': 'Proceed',
                  'dont_show_as_popup': "Don't Show As Popup", 'ok': 'OK'}
        current['paint'] = [row(key, labels[key], bounds) | {'selected': key == data['active']}
                            for key, bounds in data['controls'].items()]
    excerpt(stages[POPUP], witness(POPUP, 'ocr'), 'RESPLENDENT OAK BUILDS ROBOTIC ASSEMBLY PLANT.')

    for identity, audited in zip((BEFORE, COMPLETE_UI), assembly['city_panel_paint'], strict=True):
        data = witness(identity, 'oak-city-paint', frame_key='original_frame_sha256')
        current = stages[identity]
        require(data == audited and data['original_frame'] == frame_name(identity)
                and data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['viewport_size'] == [1024, 768], 'Original Oak city panel source differs')
        current['paint'] = [row(key, data[key]['text'], data[key]['bounds']) for key in
                            ('city_title', 'mineral_label', 'painted_intake_consumption', 'painted_surplus')]
        current['paint'].extend(row(f'facility-{i}', p['text'], p['bounds'])
                                for i, p in enumerate(data['painted_facility_rows']))
    locator = witness(LOCATOR, 'colony-route')
    require(locator['checkpoint_sha256'] == stages[LOCATOR]['source']['checkpoint_sha256']
            and locator['original_executable_sha256'] == executable and locator['session_sha256'] == SESSION_SHA,
            'Original Oak locator linkage differs')
    stages[LOCATOR].update(paint=locator['paint'], native_camera=locator['camera'], native_selection=locator['selection'])
    for identity in (*CITY_PHASES, PERSIST, START):
        data = witness(identity, 'late-gaian-city')
        current = stages[identity]
        tile = [0, 38] if identity == START else [4, 38]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['base'] == native_city(raw[identity]['native'], 1, tile)
                and data['faction_energy'] == energies(worlds[current['world']]), 'Original city witness differs')
        if identity in CITY_PHASES:
            require(data == assembly['chronological_phases'][CITY_PHASES.index(identity)], 'Oak phase audit differs')
        current['city_witness'] = {key: data[key] for key in ('base', 'installed_facility_ids', 'labels')}
    for identity in (BEFORE, PAID, COMPLETE_UI, PERSIST, 'MY3051'):
        data = witness(identity, 'dust-cloud', stem=source_stem(identity))
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original intake source differs')
        current['intake_witness'] = dust_fields(data)
    for identity in MINERAL_PHASES:
        name = identity + '.native-mineral-fields.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data['source_checkpoint'] == identity + '.private.json'
                and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'] and data['source_executable'] == executable,
                'Original stored mineral fields source differs')
        if identity in MINERAL_PHASES[:3]:
            require(data == assembly['same_native_capital_and_oak_mineral_fields'][MINERAL_PHASES.index(identity)],
                    'Original direct ore fields differ from audit')
        current['source']['native-mineral-fields_sha256'] = files[name]['sha256']
        current['native_mineral_fields'] = data['settlements']
    require(stages[COMPLETE]['source']['checkpoint_sha256'] == stages[COMPLETE_UI]['source']['checkpoint_sha256'],
            'Reopened Oak city does not share the settled mineral checkpoint')

    require(files[WORKED]['sha256'] == WORKED_SHA, 'Original capital worked source differs')
    worked = sealed(WORKED)
    require(worked['source_executable'] == executable, 'Original worked tile executable differs')
    worked_tiles = []
    for identity, data in zip(('MY3041', 'MY3042', 'MY3043'), worked['stages'], strict=True):
        current = stages[identity]
        require(data['source'] == source_stem(identity) + '.private.json'
                and data['sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'], 'Original worked tile checkpoint differs')
        for item in data['worked']:
            check_tile(raw[identity], item['tile'], item['terrain'])
        worked_tiles.append({'stage': identity, 'checkpoint_sha256': data['sha256'],
                             'native_city': data['native_city'], 'worked': data['worked']})
    stages['MY3043']['newly_worked_tile'] = worked['newly_worked']
    stages['MY3043']['source']['worked_tiles_sha256'] = WORKED_SHA

    observer = audit(OBSERVER, OBSERVER_SHA)
    expected_sources = {name: digest for name, digest in (
        (TRANSPORT, TRANSPORT_SHA), (RAW_WITNESS, RAW_WITNESS_SHA), (SIDECAR, SIDECAR_SHA),
        (RECOVERY, RECOVERY_SHA), (HANDOFF, HANDOFF_SHA))}
    require(all(observer['sources'][name] == digest for name, digest in expected_sources.items()),
            'Original observer input, witness or sidecar digest differs')
    transport, native_sample, sidecar, recovery = (sealed(name) for name in (TRANSPORT, RAW_WITNESS, SIDECAR, RECOVERY))
    sealed(HANDOFF)
    frame = native_sample['source_frame']
    require(frame == 'campaign-my3047-live-population-witness.png'
            and native_sample['frame_sha256'] == files[frame]['sha256']
            and native_sample['original_executable_sha256'] == executable
            and native_sample['original_strict_reader_sha256'] == STRICT_READER_SHA,
            'Original live sample source differs')
    sealed(frame, binary=True)
    require(native_sample['projection_error'] == 'unknown base population'
            and len(native_sample['samples']) == 3
            and all(s == native_sample['samples'][0] for s in native_sample['samples']),
            'Original three live witnesses disagree')
    for identity, receipt, available in (('MY3047', sidecar, False), ('MY3048', recovery, True)):
        current = stages[identity]
        require(receipt['world'] == source_stem(identity) + '.private.json'
                and receipt['world_sha256'] == current['source']['checkpoint_sha256']
                and receipt['native_turn'] == current['native']['turn']
                and receipt['row'] == native_city(raw[identity]['native'], 2, [33, 13])
                and receipt['derived_workers_available'] is available, 'Original sidecar or restored strict checkpoint differs')
    require(sidecar['raw_record_sha256'] == RAW_RECORD_SHA and sidecar['initialized_witness'] == RAW_WITNESS
            and sidecar['initialized_witness_sha256'] == RAW_WITNESS_SHA
            and recovery['strict_original_reader_sha256'] == STRICT_READER_SHA,
            'Original row or strict reader provenance differs')
    require(transport['ok'] is True and transport['point'] == observer['original_transport_ack'] == [511, 432]
            and transport['messages'] == [512, 513, 514], 'Original transport acknowledgment differs')
    stages['MY3047']['source'].update(population_sidecar_sha256=SIDECAR_SHA, observer_handoff_sha256=HANDOFF_SHA)
    stages['MY3048']['source']['strict_recovery_sha256'] = RECOVERY_SHA

    witness_samples = []
    for sample in native_sample['samples']:
        current = stages['MY3047']
        require((sample['turn'], sample['city_count'], sample['actor_count'], sample['diplomacy']['modal'])
                == (947, 41, 345, 0)
                and sample['diplomacy']['relationships'] == worlds[current['world']]['relationships'],
                'Original live witness phase differs from modal-zero world')
        city, = [c for c in sample['cities'] if c['violates']]
        witness_samples.append({key: city[key] for key in
                                ('slot', 'owner', 'tile', 'population', 'specialists', 'worked_mask',
                                 'raw_record_sha256', 'native_label')})

    absence = audit(ABSENCE, ABSENCE_SHA)
    require(absence['native_site'] == [38, 10] and absence['prior_raw_city_name'] == "Laborer's Throng"
            and any(c['tile'] == [38, 10] and c['native_label'] == absence['prior_raw_city_name']
                    for c in native_sample['samples'][0]['cities']), 'Original historical Hive city name differs')
    for phase in absence['phases']:
        identity = phase['source'].upper() if phase['source'].startswith('my') else phase['source']
        check_tile(raw[identity], [38, 10], phase['tile'])

    require(files[LAUNCH]['sha256'] == LAUNCH_SHA, 'Original Nessus audit digest differs')
    launches = sealed(LAUNCH)
    project_launches(stages, launches)
    for identity, endpoint in zip(SURVEYS, launches['report_endpoints'], strict=True):
        current = stages[identity]
        data = witness(identity, 'satellite-survey')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768]
                and endpoint['source'] == {'name': identity + '.satellite-survey.private.json',
                                            'sha256': current['source']['satellite-survey_sha256']}
                and endpoint['original_frame_sha256'] == current['source']['frame_sha256'],
                'Original satellite summary source differs')
        current['satellite_survey'] = clean_survey(data)
        require(current['satellite_survey']['rows'] == clean_survey(data | {'rows': endpoint['rows']})['rows'],
                'Original Nessus audit and direct clean counters differ')
        current['paint'] = survey_paint(current['satellite_survey'])
    recovered_input = {'before': PRE_ACK, 'after': 'MY3047', 'point': transport['point'],
                       'control_bounds': NOTICE_OK, 'receipt_name': TRANSPORT, 'receipt_sha256': TRANSPORT_SHA}

    for identity in (START, GRID, FINAL):
        current = stages[identity]
        data = witness(identity, 'named-project')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'] and data['original_source'] == executable,
                'Original named project readback source differs')
        current['named_project_readback'] = {key: data[key] for key in
            ('original_catalogue_id', 'original_catalogue_label', 'installed_at', 'all_queued_sites')}
    for identity, bounds in ((AWARD, AWARD_OK), (GRID, NOTICE_OK)):
        current = stages[identity]
        ocr = witness(identity, 'ocr')
        data = witness(identity, 'ocr-lines')
        require([bounds, 'OK'] in ocr['measured_controls'] and data['size'] == [1024, 768]
                and data['space'] == COORDINATES['paint'], 'Original award or authorization measurement differs')
        current['paint'] = [row('ok', 'OK', bounds)] + [
            row(f'line-{i}', p['label'], p['bounds']) for i, p in enumerate(data['lines'])
            if p['label'] not in ('EEEEEE', 'ES')]
    data = witness(CHOOSER, 'actual-cards')
    current = stages[CHOOSER]
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['viewport'] == [1024, 768] and [c['column'] for c in data['first_card_row']] == [0, 1, 2],
            'Original Probability Mechanics chooser differs')
    caption = data['caption']
    current['paint'] = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in data['first_card_row']:
        title, = card['title_rows']
        key = f"card-{card['column']}"
        current['paint'].extend([row(key, title['painted_label'], card['card_bounds']),
                                 row(key + '-title', title['painted_label'], title['bounds'])])

    data = witness('MY3051', 'living-refinery-and-aerospace', stem='my3051', frame_key='source_frame_sha256')
    current = stages['MY3051']
    require(data['source_checkpoint'] == 'my3051.private.json' and data['source_frame'] == 'my3051-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (951, 3051), 'Original final queues source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    names_source = 'my3051-native-city-names.private.json'
    names = sealed(names_source)
    require((names['year'], names['native_turn']) == (3051, 951)
            and names['chronology_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and names['settled_frame_sha256'] == current['source']['frame_sha256'],
            'Original final city name source differs')
    current['source']['native-city-names_sha256'] = files[names_source]['sha256']
    current['original_city_names'] = names['locations']
    result = {
        'assembly': {'source_sha256': ASSEMBLY_SHA, 'purchase_cost': assembly['original_price'],
                     'worked_source_sha256': WORKED_SHA, 'worked_tiles': worked_tiles},
        'observer': {'source_sha256': OBSERVER_SHA, 'sources': observer['sources'], 'phases': observer['phases'],
                     'raw_record_sha256': RAW_RECORD_SHA, 'strict_reader_sha256': STRICT_READER_SHA,
                     'sample_frame_sha256': native_sample['frame_sha256'], 'samples': witness_samples},
        'absence': {'source_sha256': ABSENCE_SHA, 'sources': absence['sources'],
                    'native_site': absence['native_site'], 'city_name': absence['prior_raw_city_name'],
                    'phases': absence['phases']},
        'launches': {'source_sha256': LAUNCH_SHA, 'notices': launches['recorded_progress_and_notices'],
                     'displayed_delta': launches['hive_nessus_displayed_delta']},
    }

    research_name = 'research-observed-my3041-my3051.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3041, 3051)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3041, 3052)), 'Original annual research differs')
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
           'save_receipts': saves, 'recovered_input': recovered_input, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T950 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'recovered_input', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T950 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T950 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T950 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3041])
                              if settled else NAMED[identity])
        label_year = int(identity[2:] if settled else identity[11:15])
        require(stage['source_label_year'] == label_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T950 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T950 element')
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
        validate_workers(native)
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
    require(doc['audit'].keys() == {'assembly', 'observer', 'absence', 'launches'}, 'Original T950 audit scope differs')
    validate_assembly(stages, worlds, doc['audit']['assembly'])
    validate_observer(stages, worlds, doc['audit']['observer'], doc['recovered_input'], doc['original_inputs'])
    validate_absence(stages, worlds, doc['audit']['absence'])
    launches = doc['audit']['launches']
    require(launches['source_sha256'] == LAUNCH_SHA and launches['displayed_delta'] == 11,
            'Original Nessus audit delta differs')
    validate_launches(stages, worlds, launches['notices'])
    for identity, mine in zip(SURVEYS, (3, 14), strict=True):
        current = stages[identity]
        survey_counts(current['satellite_survey'], 15, mine)
        require(current['paint'] == survey_paint(current['satellite_survey']), 'Original orbital paint differs')
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3041']['world']
            and stages[FINAL]['world'] == stages['MY3051']['world'], 'Original continuation seam differs')
    validate_research_and_grid(stages, worlds, doc['research_source'])


def check_tile(state, point, observed):
    (tile,) = [t for t in state['world_tiles']['tiles'] if t[1:3] == point]
    require([observed[key] for key in TILE_COLUMNS] == tile, 'Original audited native terrain row differs')


def validate_workers(native):
    """Allow the one exact raw n947 city row already present in the sidecar."""
    exceptions = []
    for city in native['bases']:
        exceptional_site = (native['turn'], city['runtime_id'], city['owner'], city['x'], city['y']) == (947, 34, 2, 33, 13)
        if exceptional_site:
            exceptions.append(city)
        else:
            workers = city['workers']
            require(type(workers) is int and workers >= 0 and workers == city['population'] - city['specialists'],
                    'Unexpected native workers projection')
    require(exceptions == ([ANOMALOUS_ROW] if native['turn'] == 947 else []),
            'Original n947 sidecar row differs')


def validate_observer(stages, worlds, observer, receipt, actions):
    sources = observer['sources']
    require(observer['source_sha256'] == OBSERVER_SHA and observer['raw_record_sha256'] == RAW_RECORD_SHA
            and observer['strict_reader_sha256'] == STRICT_READER_SHA
            and all(sources[name] == digest for name, digest in (
                (TRANSPORT, TRANSPORT_SHA), (RAW_WITNESS, RAW_WITNESS_SHA), (SIDECAR, SIDECAR_SHA),
                (RECOVERY, RECOVERY_SHA), (HANDOFF, HANDOFF_SHA)))
            and SHA256.fullmatch(observer['sample_frame_sha256']), 'Original observer proof differs')
    expected_sample = {'slot': 34, 'owner': 2, 'tile': [33, 13], 'population': 2, 'specialists': 6,
                       'worked_mask': 17169, 'raw_record_sha256': RAW_RECORD_SHA, 'native_label': 'Great Clustering'}
    require(observer['samples'] == [expected_sample] * 3, 'Original three live row samples differ')
    for identity, phase, expected in zip(('MY3046', PRE_ACK, 'MY3047', 'MY3048'), observer['phases'],
                                         ((10, 6, 17169, 4), (10, 6, 17169, 4), (2, 6, 17169, None),
                                          (3, 0, 785, 3)), strict=True):
        stage = stages[identity]
        stem = source_stem(identity)
        city = native_city(worlds[stage['world']]['native'], 2, [33, 13])
        require(phase == {'source': stem, 'turn': stage['native']['turn'], 'raw_city': city}
                and city['runtime_id'] == 34 and tuple(city[k] for k in WORKER_FIELDS) == expected
                and sources[stem + '.private.json'] == stage['source']['checkpoint_sha256'],
                'Original sidecar and strict boundary differ')
    require(receipt == {'before': PRE_ACK, 'after': 'MY3047', 'point': [511, 432],
                        'control_bounds': NOTICE_OK, 'receipt_name': TRANSPORT, 'receipt_sha256': TRANSPORT_SHA}
            and row('ok', 'OK', NOTICE_OK) in stages[PRE_ACK]['paint']
            and stages[PRE_ACK]['native']['modal'] == 1 and stages['MY3047']['native']['modal'] == 0
            and stages['MY3047']['source']['population_sidecar_sha256'] == SIDECAR_SHA
            and stages['MY3047']['source']['observer_handoff_sha256'] == HANDOFF_SHA
            and stages['MY3048']['source']['strict_recovery_sha256'] == RECOVERY_SHA
            and [a['index'] for a in actions if 2993 <= a['index'] <= 2997] == [2993, 2997],
            'Original recovered transport was merged into the journal or misbound')


def validate_assembly(stages, worlds, evidence):
    require(evidence['source_sha256'] == ASSEMBLY_SHA and evidence['worked_source_sha256'] == WORKED_SHA
            and evidence['purchase_cost'] == 292, 'Original Robotic Assembly audit differs')
    for index, (identity, expected) in enumerate(zip(
            CITY_PHASES, ((-4, 14, 461), (-19, 14, 461), (-19, 160, 169), (-19, 160, 169),
                          (-19, 1, 168), (-69, 1, 164)), strict=True)):
        stage = stages[identity]
        world = worlds[stage['world']]
        data = stage['city_witness']
        city = data['base']
        require(city == native_city(world['native'], 1, [4, 38]) and city['runtime_id'] == 40
                and (city['project_id'], city['raw_minerals'], energies(world)['player:1']) == expected
                and data['installed_facility_ids'] == ([3, 6, 11, 24] if index < 4 else [3, 6, 11, 19, 24]),
                'Original Oak Robotic Assembly queue, purchase or installation differs')
    require(stages[QUOTE]['world'] == stages[SPEND]['world']
            and stages[COMPLETE]['world'] == stages[COMPLETE_UI]['world']
            and stages[COMPLETE]['source']['checkpoint_sha256'] == stages[COMPLETE_UI]['source']['checkpoint_sha256'],
            'Original focus or reopened Oak checkpoint differs')
    for identity, selected_index in ((PICKER, 11), (FOCUSED, 17)):
        stage = stages[identity]
        p = stage['production_picker']
        require((p['city_slot'], p['city_tile'], p['owner'], p['authored_index'], p['selected_index'])
                == (40, [4, 38], 1, 17, selected_index)
                and p['authored'] == p['native_options'][17] == {
                    'id': 19, 'label': 'Robotic Assembly Plant', 'details': ['146 turns', 'Minerals Bonus']}
                and row('card', 'Robotic Assembly Plant', [446, 393, 578, 498]) in stage['paint'],
                'Original Oak chooser differs')
    for key, element in ((QUOTE, 'never_mind'), (SPEND, 'spend_292'), (POPUP, 'zoom_to_base'), (PROCEED, 'proceed')):
        require([p['id'] for p in stages[key]['paint'] if p.get('selected')] == [element],
                'Original Oak focus differs')
    for identity, texts in ((BEFORE, ('002-001', '= +001')), (COMPLETE_UI, ('003-001', '= +002*'))):
        require(row('painted_intake_consumption', texts[0], [456, 355, 507, 364]) in stages[identity]['paint']
                and row('painted_surplus', texts[1], [715, 355, 755 if identity == BEFORE else 761, 364])
                in stages[identity]['paint'], 'Original Oak mineral paint differs')
    for identity, expected in zip(MINERAL_PHASES, ((2, 2, 1), (2, 2, 1), (2, 3, 2), (2, 3, 2), (2, 3, 2)), strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        capital, oak = stage['native_mineral_fields']
        for field, tile, ore in ((capital, [0, 38], (2, 2, 0)), (oak, [4, 38], expected)):
            city = native_city(world['native'], 1, tile)
            stock, intake, adjusted, surplus = (field['stored_ore_fields'][k] for k in
                                                ('minerals_stored', 'mineral_intake', 'mineral_intake_2', 'mineral_surplus'))
            require(field['city'] == city and stock == city['raw_minerals'] and (intake, adjusted, surplus) == ore,
                    'Original raw and adjusted mineral fields differ')
    for identity in (BEFORE, PAID, COMPLETE_UI, PERSIST, 'MY3051'):
        stage = stages[identity]
        validate_dust_readback(stage['intake_witness'], worlds[stage['world']])
    series = evidence['worked_tiles']
    require([entry['stage'] for entry in series] == ['MY3041', 'MY3042', 'MY3043'],
            'Original worked tile chronology differs')
    for entry, expected in zip(series, ((8, 6, 127), (8, 6, 127), (9, 7, 255)), strict=True):
        stage = stages[entry['stage']]
        city = entry['native_city']
        worked = entry['worked']
        require(entry['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and city == native_city(worlds[stage['world']]['native'], 1, [0, 38])
                and (city['population'], city['workers'], city['worked_mask']) == expected
                and city['specialists'] == 2 and [item['bit'] for item in worked] == list(range(city['workers'] + 1))
                and len({tuple(item['tile']) for item in worked}) == len(worked)
                and all(native_tile(*item['tile']) and item['tile'] == [item['terrain']['x'], item['terrain']['y']]
                        for item in worked), 'Original capital population or worked mask differs')
    added = series[-1]['worked'][-1]
    require((added['bit'], added['tile']) == (7, [39, 37]) and stages['MY3043']['newly_worked_tile'] == added
            and stages['MY3043']['source']['worked_tiles_sha256'] == WORKED_SHA,
            'Original bit-seven city tile differs')


def validate_absence(stages, worlds, audit):
    require(audit['source_sha256'] == ABSENCE_SHA and audit['native_site'] == [38, 10]
            and audit['city_name'] == "Laborer's Throng" and audit['sources'][RAW_WITNESS] == RAW_WITNESS_SHA,
            'Original city absence audit differs')
    for identity, phase, count in zip(('MY3047', 'MY3048', 'MY3049', AWARD, 'MY3050'),
                                      audit['phases'], (1, 1, 1, 0, 0), strict=True):
        stage = stages[identity]
        native = worlds[stage['world']]['native']
        cities = [c for c in native['bases'] if [c['x'], c['y']] == [38, 10]]
        actors = [c for c in native['units'] if [c['x'], c['y']] == [38, 10]]
        stem = source_stem(identity)
        require((phase['source'], phase['native_turn'], phase['city'], phase['actors'])
                == (stem, stage['native']['turn'], cities, actors)
                and len(cities) == count and [phase['tile']['x'], phase['tile']['y']] == [38, 10]
                and audit['sources'][stem + '.private.json'] == stage['source']['checkpoint_sha256'],
                'Original Hive city site absence boundary differs')
        if identity == 'MY3049':
            city, = cities
            require((city['runtime_id'], city['owner'], city['population'], city['project_id'], city['raw_minerals'])
                    == (27, 2, 12, -19, 103), 'Original last seen Hive city production differs')


def launch_stages(event):
    year = event['year']
    locations = {'SOCIETY GRID': ('society-grid', [17, 13]), 'U.N. HEADQUARTERS': ('uhq', [14, 60])}
    suffix, tile = locations[event['site_city']]
    require(event['site'] == tile and event['site_owner'] == 2, 'Original Nessus builder differs')
    return f'MY{year-1}', f'campaign-my{year}-hive-{suffix}-nessus-notice', f'MY{year}'


def project_launches(stages, timeline):
    events = timeline['recorded_progress_and_notices']
    require(timeline['count_measured_notices'] == len(events) == 11, 'Original Nessus notice inventory differs')
    for event in events:
        _, identity, _ = launch_stages(event)
        current = stages[identity]
        headline = event['painted_headline']
        current['source']['launch_timeline_sha256'] = LAUNCH_SHA
        current['paint'] = [row('build-report', headline['text'], headline['bounds']),
                            row('ok', 'OK', event['measured_ok'])]
        current['original_builders'] = {'current_original_cities': [
            {'city_name': event['site_city'], 'city': event['city_phases'][1]}]}


def validate_launches(stages, worlds, events):
    require(len(events) == 11 and {launch_stages(e)[1] for e in events} == set(LAUNCH_ORDER),
            'Original Nessus launches differ')
    for event in events:
        ordered = launch_stages(event)
        identity = ordered[1]
        stage = stages[identity]
        sources = []
        for key, observed in zip(ordered, event['city_phases'], strict=True):
            current = stages[key]
            city = native_city(worlds[current['world']]['native'], 2, event['site'])
            require(observed == city, 'Original Nessus native builder phase differs')
            sources.append({'name': source_stem(key) + '.private.json', 'sha256': current['source']['checkpoint_sha256']})
        sources.append({'name': frame_name(identity), 'sha256': stage['source']['frame_sha256']})
        headline = event['painted_headline']
        paint_bounds = [389, 293, 728 if event['site'] == [17, 13] else 769, 308]
        require(sources == event['sources']
                and event['clocks'] == [stages[key]['native']['turn'] for key in ordered]
                and event['actors'] == [stages[key]['native']['unit_count'] for key in ordered]
                and headline == {'text': f"{event['site_city']} (HIVE) BUILDS NESSUS MINING STATION.", 'bounds': paint_bounds}
                and event['measured_ok'] == NOTICE_OK and event['actual_original_ack'] == [511, 432]
                and stage['source']['launch_timeline_sha256'] == LAUNCH_SHA
                and stage['paint'] == [row('build-report', headline['text'], headline['bounds']), row('ok', 'OK', NOTICE_OK)]
                and stage['original_builders']['current_original_cities'] ==
                    [{'city_name': event['site_city'], 'city': event['city_phases'][1]}],
                'Original Nessus notice frame or geometry differs')


def validate_research_and_grid(stages, worlds, source):
    require(source['definition_labels'] == LABELS and SHA256.fullmatch(source['source_sha256']),
            'Original research labels differ')
    for i, labs in enumerate(LABS):
        stage = stages[f'MY{3041 + i}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require((gaia['research_target'], hive['research_target']) == (81 if i < 9 else 29, 88)
                and (gaia['research_accumulated'], hive['research_accumulated']) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [81] if o == 1 and i == 9 else [] for o in range(1, 8)},
                'Original annual research target, ownership or labs differ')
    for identity, target, labs in ((AWARD, -1, 211), (CHOOSER, -1, 211), (CHOSEN, 29, 5)):
        gaia = worlds[stages[identity]['world']]['native']['players'][0]
        require((gaia['research_target'], gaia['research_accumulated']) == (target, labs)
                and 81 in gaia['owned_tech_ids'], 'Original Adaptive Economics transition differs')
    require({('Thermocline Transducer', (256, 372, 398, 383)),
             ('The Planetary Energy Grid', (256, 389, 411, 403)),
             ('Planetary Economics', (518, 372, 640, 386))} <=
            {(p['label'], tuple(p['bounds'])) for p in stages[AWARD]['paint']}
            and row('card-1', 'PROBABILITY MECHANICS', [352, 158, 668, 636]) in stages[CHOOSER]['paint'],
            'Original research paint differs')
    for identity in (GRID, FINAL):
        stage = stages[identity]
        data = stage['named_project_readback']
        world = worlds[stage['world']]
        builder = native_city(world['native'], 2, [32, 20])
        require(data == {'original_catalogue_id': 106, 'original_catalogue_label': 'The Planetary Energy Grid',
                         'installed_at': None, 'all_queued_sites': [builder]}
                and (builder['runtime_id'], builder['project_id'], builder['raw_minerals']) == (1, -106, 1),
                'Original Planetary Energy Grid authorization or uninstalled registry differs')
    final = stages['MY3051']
    data = final['project_readback']
    require(data['project_id'] == 93 and all(queue_fields(q) in worlds[final['world']]['queues']
                                            for q in data['city_queues_and_names']),
            'Original final Living Refinery or named queues differ')
    names = final['original_city_names']
    native_cities = worlds[final['world']]['native']['bases']
    require(final['source']['native-city-names_sha256'] ==
                '18c13b05ce589a88024ef71e08cf06ca6ca9259641d305e5f41a201a0ffb1fc2'
            and len(names) == len(native_cities) == 40
            and all(name.keys() == {'native_slot', 'owner', 'tile', 'original_name'}
                    and isinstance(name['original_name'], str) and name['original_name'].strip()
                    and (name['native_slot'], name['owner'], name['tile']) ==
                        (city['runtime_id'], city['owner'], [city['x'], city['y']])
                    for name, city in zip(names, native_cities, strict=True))
            and names[1]['original_name'] == 'Sparta Command', 'Original final city names or locations differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T950 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T950 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
