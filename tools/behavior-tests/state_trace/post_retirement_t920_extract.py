"""Project and validate the owner-sealed original Crossfire T910–T920 continuation."""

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
from state_trace.post_retirement_t800_extract import tile_at
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields, validate_dust_readback
from state_trace.post_retirement_t890_extract import normalize_action

from state_trace.post_retirement_t880_extract import survey_paint
from state_trace.post_retirement_t890_extract import COLUMNS, ORBITAL_COLUMN, SKY_COLUMN, clean_counter, clean_survey, reject_glyph_matrices

MANIFEST_SHA = '3a9ec3116cf097f187294ccbeef44c55f7c86c46306fa0c583d82eec26475dd9'
FOLLOW_ON_SHA = '45fefaf2d74be78925345059d8c689dddfa9cd0a1bbf2f188c8bed70064f113f'
START = 'campaign-my3011-t910-verified-map'
BASELINE_SURVEY = 'campaign-my3011-hive-hydroponics-persistence-satellite-survey'
OPENED = 'campaign-my3011-hovertank-workshop-opened'
CHASSIS = 'campaign-my3011-hovertank-chassis-picker'
CHASSIS_SELECTED = 'campaign-my3011-hovertank-chassis-selected'
WEAPON = 'campaign-my3011-hovertank-weapon-picker'
LASER_SELECTED = 'campaign-my3011-hovertank-laser-selected'
ARMOR = 'campaign-my3011-hovertank-armor-picker'
PREVIEW = 'campaign-my3011-hovertank-design-preview'
APPLIED = 'campaign-my3011-hovertank-design-applied'
CLOSED = 'campaign-my3011-hovertank-workshop-closed'
LOCATED = 'campaign-my3011-hovertank-capital-locator'
BASE = 'campaign-my3011-hovertank-capital-before-change'
PICKER = 'campaign-my3011-hovertank-capital-picker'
TOP = 'campaign-my3011-hovertank-capital-picker-top'
FOCUS = 'campaign-my3011-hovertank-capital-picker-focused'
QUEUED = 'campaign-my3011-hovertank-capital-queued'
QUOTE = 'campaign-my3011-hovertank-capital-hurry-quote'
HURRY_FOCUS = 'campaign-my3011-hovertank-capital-hurry-focused'
PAID = 'campaign-my3011-hovertank-capital-hurry-paid'
PAID_MAP = 'campaign-my3011-hovertank-paid-map'
BIRTH = 'campaign-my3012-hovertank-first-upkeep'
MOVED = 'campaign-my3012-hovertank-first-move'
THIRD = 'campaign-my3013-hive-third-lab-build-notice'
THIRD_SURVEY = 'campaign-my3013-hive-third-lab-satellite-survey'
FOURTH = 'campaign-my3018-hive-fourth-observed-lab-build-notice'
FOURTH_SURVEY = 'campaign-my3018-hive-fourth-observed-lab-satellite-survey'
FIFTH = 'campaign-my3021-hive-fifth-observed-lab-build-notice'
FIFTH_SURVEY = 'campaign-my3021-hive-fifth-observed-lab-satellite-survey'
FINAL = 'campaign-my3021-t920-verified-map'
NAMED = {
    START: (911, 0, 41, 291),
    BASELINE_SURVEY: (911, 1, 41, 291),
    OPENED: (911, 1, 41, 291),
    CHASSIS: (911, 2, 41, 291),
    CHASSIS_SELECTED: (911, 1, 41, 291),
    WEAPON: (911, 2, 41, 291),
    LASER_SELECTED: (911, 1, 41, 291),
    ARMOR: (911, 2, 41, 291),
    PREVIEW: (911, 1, 41, 291),
    APPLIED: (911, 1, 41, 291),
    CLOSED: (911, 0, 41, 291),
    LOCATED: (911, 0, 41, 291),
    BASE: (911, 0, 41, 291),
    PICKER: (911, 1, 41, 291),
    TOP: (911, 1, 41, 291),
    FOCUS: (911, 1, 41, 291),
    QUEUED: (911, 0, 41, 291),
    QUOTE: (911, 1, 41, 291),
    HURRY_FOCUS: (911, 1, 41, 291),
    PAID: (911, 0, 41, 291),
    PAID_MAP: (911, 0, 41, 291),
    BIRTH: (912, 0, 41, 284),
    MOVED: (912, 0, 41, 284),
    THIRD: (912, 1, 41, 284),
    THIRD_SURVEY: (913, 1, 41, 285),
    FOURTH: (917, 1, 41, 293),
    FOURTH_SURVEY: (918, 1, 41, 292),
    FIFTH: (920, 1, 41, 301),
    FIFTH_SURVEY: (921, 1, 41, 300),
    FINAL: (921, 0, 41, 300),
}
SETTLED_COUNTS = ((41, 291), (41, 284), (41, 285), (41, 290), (41, 284), (41, 286), (41, 290), (41, 292), (41, 294), (41, 298), (41, 300))
SETTLED = tuple(f'MY{y}' for y in range(3011, 3022))
ORDER = ('MY3011', START, BASELINE_SURVEY, OPENED, CHASSIS, CHASSIS_SELECTED, WEAPON, LASER_SELECTED, ARMOR,
         PREVIEW, APPLIED, CLOSED, LOCATED, BASE, PICKER, TOP, FOCUS, QUEUED, QUOTE, HURRY_FOCUS, PAID, PAID_MAP,
         BIRTH, 'MY3012', MOVED, THIRD, 'MY3013', THIRD_SURVEY, *SETTLED[3:7], FOURTH, 'MY3018', FOURTH_SURVEY,
         'MY3019', 'MY3020', FIFTH, 'MY3021', FIFTH_SURVEY, FINAL)
LINKS = (
    (2776, BASELINE_SURVEY, 'close'), (2778, OPENED, 'chassis'), (2779, CHASSIS, 'hovertank'),
    (2781, WEAPON, 'laser'), (2783, ARMOR, 'no-armor'), (2784, PREVIEW, 'apply'),
    (2790, TOP, 'recon-tank-card'), (2791, FOCUS, 'ok'),
    (2793, QUOTE, 'spend-144'), (2794, HURRY_FOCUS, 'ok'),
    (2801, THIRD, 'ok'), (2806, THIRD_SURVEY, 'close'), (2809, 'MY3014', 'turn-complete'),
    (2811, 'MY3015', 'turn-complete'), (2813, 'MY3016', 'turn-complete'), (2815, 'MY3017', 'turn-complete'),
    (2817, FOURTH, 'ok'), (2822, FOURTH_SURVEY, 'close'), (2825, 'MY3019', 'turn-complete'),
    (2827, 'MY3020', 'turn-complete'), (2829, FIFTH, 'ok'),
)
WORKSHOP = (OPENED, CHASSIS, WEAPON, ARMOR, PREVIEW, APPLIED)
SURVEYS = (BASELINE_SURVEY, THIRD_SURVEY, FOURTH_SURVEY, FIFTH_SURVEY)
MOVE = {'index': 2798, 'before': BIRTH, 'after': MOVED, 'native_slot': 283, 'owner_slot': 1,
        'start_tile': [0, 38], 'end_tile': [2, 38], 'spent_before': 0, 'spent_after': 3}
LABELS = {'73': 'Industrial Nanorobotics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
NOTICE_OK = [182, 422, 840, 442]
TANK_OPTION = {'id': 71, 'label': 'Recon Tank', 'details': ['23 turns', '2-1-3*2']}
TANK_AUDIT = 'campaign-my3012-original-recon-tank-workshop-purchase-birth-traversal-audit.private.json'
TANK_SHA = 'afde6742c0b7ab10116f78ae94abbc7964e04cb2634d9aec28778eab435739c0'
HIVE_AUDIT = 'campaign-my3018-original-hive-orbit-and-locust-projection-audit.private.json'
HIVE_SHA = '32c8de315cc3102f461b698d8f57091d76f6716fcb73674924acfa551d861277'
PERSIST_AUDIT = 'campaign-my3021-original-recon-tank-persistence-and-hive-fifth-lab-audit.private.json'
PERSIST_SHA = '7367cf53dc7903e9a4e9eb5db2a26d5cf24143ac7dba650a47b4e4b17b64465d'
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (910, 911, 3011, 243436, 'ce9ea3dcfaf9f3a9021ad3790325d52dea79ef8dcbb3edba773dd74bad906476'),
    (920, 921, 3021, 243904, 'f1afde802d08d3bce100e67e3cab1a442dfec749c0c40796dff15829738b70d8'),
)
INPUTS = [
    {'index': 2773, 'action': 'click', 'point': [60, 539], 'native_year': 3011},
    {'index': 2774, 'action': 'click', 'point': [27, 375], 'native_year': 3011},
    {'index': 2775, 'action': 'click', 'point': [260, 610], 'native_year': 3011},
    {'index': 2776, 'action': 'click', 'point': [636, 520], 'native_year': 3011},
    {'index': 2777, 'action': 'key', 'key': 'u', 'native_year': 3011},
    {'index': 2778, 'action': 'click', 'point': [295, 215], 'native_year': 3011},
    {'index': 2779, 'action': 'click', 'point': [511, 217], 'native_year': 3011},
    {'index': 2780, 'action': 'click', 'point': [295, 315], 'native_year': 3011},
    {'index': 2781, 'action': 'click', 'point': [403, 217], 'native_year': 3011},
    {'index': 2782, 'action': 'click', 'point': [295, 402], 'native_year': 3011},
    {'index': 2783, 'action': 'click', 'point': [295, 217], 'native_year': 3011},
    {'index': 2784, 'action': 'click', 'point': [295, 499], 'native_year': 3011},
    {'index': 2785, 'action': 'click', 'point': [295, 525], 'native_year': 3011},
    {'index': 2786, 'action': 'click', 'point': [800, 657], 'native_year': 3011},
    {'index': 2787, 'action': 'click', 'point': [384, 288], 'native_year': 3011},
    {'index': 2788, 'action': 'click', 'point': [187, 724], 'native_year': 3011},
    {'index': 2789, 'action': 'click', 'point': [876, 99], 'native_year': 3011},
    {'index': 2790, 'action': 'click', 'point': [242, 120], 'native_year': 3011},
    {'index': 2791, 'action': 'click', 'point': [561, 515], 'native_year': 3011},
    {'index': 2792, 'action': 'click', 'point': [187, 743], 'native_year': 3011},
    {'index': 2793, 'action': 'click', 'point': [510, 408], 'native_year': 3011},
    {'index': 2794, 'action': 'click', 'point': [510, 460], 'native_year': 3011},
    {'index': 2795, 'action': 'key', 'key': 'Escape', 'native_year': 3011},
    {'index': 2796, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3011},
    {'index': 2798, 'action': 'key', 'key': 'KP_Right', 'native_year': 3012},
    {'index': 2799, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3012},
    {'index': 2801, 'action': 'click', 'point': [511, 432], 'native_year': 3013},
    {'index': 2803, 'action': 'click', 'point': [60, 539], 'native_year': 3013},
    {'index': 2804, 'action': 'click', 'point': [27, 375], 'native_year': 3013},
    {'index': 2805, 'action': 'click', 'point': [260, 610], 'native_year': 3013},
    {'index': 2806, 'action': 'click', 'point': [636, 520], 'native_year': 3013},
    {'index': 2807, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3013},
    {'index': 2809, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3014},
    {'index': 2811, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3015},
    {'index': 2813, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3016},
    {'index': 2815, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3017},
    {'index': 2817, 'action': 'click', 'point': [511, 432], 'native_year': 3018},
    {'index': 2819, 'action': 'click', 'point': [60, 539], 'native_year': 3018},
    {'index': 2820, 'action': 'click', 'point': [27, 375], 'native_year': 3018},
    {'index': 2821, 'action': 'click', 'point': [260, 610], 'native_year': 3018},
    {'index': 2822, 'action': 'click', 'point': [636, 520], 'native_year': 3018},
    {'index': 2823, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3018},
    {'index': 2825, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3019},
    {'index': 2827, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3020},
    {'index': 2829, 'action': 'click', 'point': [511, 432], 'native_year': 3021},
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
            'Expected an owner-only T920 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 131
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T920 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-920.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T920 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3011, 3022)}, 'Unexpected T920 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in WORKSHOP:
        data, stage_data = witness(identity, 'workshop'), stages[identity]
        require(data['native_source_sha256'] == stage_data['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (911, 3011), 'Original Workshop source differs')
        stage_data['workshop'] = {key: data[key] for key in ('mode', 'draft', 'native_window', 'native_card_bounds',
                                                             'measured_controls')}
        if data['measured_controls'] is not None:
            stage_data['paint'] = [row(key, key.replace('-', ' ').title(), control['painted_bounds'])
                                    for key, control in data['measured_controls'].items()]
    chassis = witness(CHASSIS, 'hover-option')
    require(chassis['frame_source'] == frame_name(CHASSIS) and chassis['click_point'] == [511, 217],
            'Original Hovertank option source differs')
    stages[CHASSIS]['paint'] = [
        row('hovertank' if c == chassis['hovertank'] else f"chassis-{c['row']}-{c['column']}", c['label'], c['box'])
        for c in chassis['all_observed']
    ] + [chassis['movement']]
    for identity, suffix, key, element, point in (
        (WEAPON, 'laser-option', 'laser', 'laser', [403, 217]),
        (ARMOR, 'no-armor-option', 'armor', 'no-armor', [295, 217]),
    ):
        option = witness(identity, suffix)[key]
        require(option['click_point'] == point, 'Original component input differs')
        stages[identity]['paint'] = [row(element, option['label'], option['box']),
                                     row(element + '-glyph', option['label'], option['ink'])]
    preview = witness(PREVIEW, 'quote')
    stages[PREVIEW]['paint'].extend([row('design-name', preview['name'], preview['name_ink']),
                                    row('design-cost', str(preview['quoted_minerals']), preview['cost_ink'])])

    for identity in (PICKER, TOP, FOCUS):
        data, stage_data = witness(identity, 'native-picker'), stages[identity]
        require(data['checkpoint_sha256'] == stage_data['source']['checkpoint_sha256']
                and (data['native_turn'], data['city_slot'], data['owner'], data['city_tile'])
                == (911, 39, 1, [0, 38]), 'Original capital picker source differs')
        stage_data['picker'] = {key: data[key] for key in ('native_turn', 'city_slot', 'city_tile', 'owner',
                                 'selected_index', 'first_index', 'visible', 'authored_index', 'authored_visible', 'authored')}
        if 'native_options' in data:
            stage_data['picker']['native_options'] = data['native_options']
        paint = [row('ok', 'OK', data['measured_controls']['ok']),
                 row('cancel', 'Cancel', data['measured_controls']['cancel'])]
        if data['authored_visible']:
            paint.extend([row('recon-tank-card', data['authored']['label'], data['measured_controls']['card'])
                          | {'focused': data['selected_index'] == data['authored_index']},
                          row('recon-tank-title', data['authored']['label'], data['measured_controls']['card_label'])])
        stage_data['paint'] = paint

    for identity in (QUOTE, PAID, BIRTH):
        data, stage_data = witness(identity, 'late-gaian-city'), stages[identity]
        require(data['checkpoint_sha256'] == stage_data['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (stage_data['native']['turn'], stage_data['year'])
                and data['base'] in raw[identity]['native']['bases']
                and data['faction_energy'] == {key: rel['energy'] for key, rel in
                                              raw[identity]['all_faction_diplomacy']['relationships'].items()},
                'Original capital or treasury source differs')
        stage_data['city_witness'] = {key: data[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    for identity in (LOCATED, BIRTH, MOVED):
        data, stage_data, state = witness(identity, 'colony-route'), stages[identity], raw[identity]
        require(data['checkpoint_sha256'] == stage_data['source']['checkpoint_sha256']
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA
                and (data['native_turn'], data['year']) == (stage_data['native']['turn'], stage_data['year'])
                and data['selection'] == state['active_selection'] and data['viewport_size'] == [1024, 768]
                and all(t == tile_at(state, [t['x'], t['y']]) for t in data['native_tiles']),
                'Original Recon Tank route source differs')
        stage_data.update(native_selection=data['selection'], scoped_tiles=data['native_tiles'], paint=data['paint'],
                          native_camera={('top_left_tile' if k == 'origin_tile' else k): v for k, v in data['camera'].items()})
        if identity != LOCATED:
            actor, = [a for a in data['gaian_actors_with_original_home'] if a['prototype_id'] == 71]
            require({k: v for k, v in actor.items() if k != 'home_base_id'} in state['native']['units'],
                    'Original direct Recon Tank home roster differs')
            stage_data['recon_tank'] = actor
            hud = witness(identity, 'ocr-lines')
            require(hud['size'] == [1024, 768] and hud['space'] == COORDINATES['paint'], 'Original unit HUD viewport differs')
            stage_data['paint'].extend(row(f'unit-hud-{i}', p['label'], p['bounds'])
                                        for i, p in enumerate(hud['lines']) if p['label'] in {
                                            'Recon Tank', 'Moves: 3', 'Moves: 2', '(3 Children of Earth builds Recon Tank'})
    proto_name = MOVED + '.prototype-registry.private.json'
    registry = sealed(proto_name)
    require(registry['checkpoint_sha256'] == stages[MOVED]['source']['checkpoint_sha256']
            and registry['executable_sha256'] == executable and registry['native_turn'] == 912,
            'Original post-birth registry source differs')
    stages[MOVED]['source']['prototype-registry_sha256'] = files[proto_name]['sha256']
    stages[MOVED]['prototype_readback'] = {key: registry[key] for key in ('design', 'registry')}

    tank_audit, hive_audit, persist = (
        sealed_audit(name, digest, files, sealed)
        for name, digest in ((TANK_AUDIT, TANK_SHA), (HIVE_AUDIT, HIVE_SHA), (PERSIST_AUDIT, PERSIST_SHA)))
    for sources in (tank_audit['source_digests'], hive_audit['sources']):
        require(all(Path(name).name == name and files[name]['sha256'] == digest
                    for name, digest in sources.items()), 'Original audit source manifest linkage differs')
    for identity, data in zip((QUOTE, HURRY_FOCUS), tank_audit['capital']['hurry_controls'], strict=True):
        ocr = witness(identity, 'ocr')
        require(data['source'] == frame_name(identity) and files[data['source']]['sha256'] == ocr['frame_sha256']
                and any('ENERGY COST OF 144. WE HAVE 714 ENERGY CREDITS IN RESERVE' in text for _, text in ocr['blocks']),
                'Original native hurry quote or control source differs')
        stages[identity]['source']['hurry_controls_audit_sha256'] = TANK_SHA
        labels = {'never_mind': 'NEVER MIND.', 'spend_144': 'SPEND 144 ENERGY CREDITS.',
                  'partial': 'MAKE PARTIAL PAYMENT.', 'ok': 'OK'}
        stages[identity]['paint'] = [
            row(k.replace('_', '-'), labels[k], bounds) | {'focused': data['focus'] == k}
            for k, bounds in data['viewport_px'].items()]

    for identity in SURVEYS:
        data, current = witness(identity, 'satellite-survey'), stages[identity]
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original Satellite Summary source differs')
        current['satellite_survey'] = clean_survey(data)
        current['paint'] = survey_paint(current['satellite_survey'])

    for identity, entry, prior, settled, city_name in zip(
        (THIRD, FOURTH, FIFTH),
        (hive_audit['third_launch'], hive_audit['later_observed_launch'], persist['hive_fifth_launch']),
        ('MY3012', 'MY3017', 'MY3020'), ('MY3013', 'MY3018', 'MY3021'),
        ('U.N. Headquarters', 'Society Grid', 'Society Grid'), strict=True,
    ):
        ocr = witness(identity, 'ocr')
        report = f'{city_name.upper()} (HIVE) BUILDS SKY HYDROPONICS LAB.'
        require([NOTICE_OK, 'OK'] in ocr['measured_controls'], 'Measured original builder OK differs')
        bounds, = [bounds for bounds, text in ocr['blocks'] if report in text]
        stages[identity]['paint'] = [row('ok', 'OK', NOTICE_OK),
                                     row('build-report', report, bounds) | {'measurement': 'OCR block excerpt'}]
        audit_sha = PERSIST_SHA if identity == FIFTH else HIVE_SHA
        stages[identity]['source']['builder_audit_sha256'] = audit_sha
        rows = [entry['city']] if identity == FIFTH else entry['native_city']
        stages[identity]['original_builders'] = {
            'current_original_cities': [{'city_name': city_name, 'city': rows[0 if identity == FIFTH else 1]}],
            'native_boundaries': [builder_boundary(stages[key], raw[key]['native'], rows[0], roles)
                                  for key, roles in ((prior, 'previous-settled'), (identity, 'pending'), (settled, 'settled'))],
        }

    current = stages['MY3021']
    data = witness('MY3021', 'living-refinery-and-aerospace', stem='my3021', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3021.private.json' and data['source_frame'] == 'my3021-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (921, 3021)
            and all(queue_fields(q) in raw['MY3021']['queues'] for q in data['city_queues_and_names']),
            'Original final project source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    data = witness('MY3021', 'dust-cloud', stem='my3021')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (921, 3021), 'Original final intake checkpoint differs')
    current['intake_witness'] = dust_fields(data)
    audit = clean_audits(tank_audit, hive_audit, persist)

    research_name = 'research-observed-my3011-my3021.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3011, 3021)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3011, 3022)), 'Original annual research differs')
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
           'movement_inputs': [MOVE], 'save_receipts': saves,
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T920 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'movement_inputs', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T920 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T920 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T920 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3011])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T920 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T920 element')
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
    require(doc['movement_inputs'] == [MOVE], 'Original keyboard movement linkage differs')
    validate_tank(stages, worlds, doc['audit']['tank'])
    validate_hive(stages, worlds, doc['audit']['hive'], doc['audit']['persistence'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    require(doc['audit'].keys() == {'tank', 'hive', 'persistence'}
            and research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')


def sealed_audit(name, digest, files, sealed):
    require(files[name]['sha256'] == digest, 'Original T920 audit digest differs')
    return sealed(name)


def clean_audits(tank, hive, persistence):
    normalized_hive = {key: hive[key] for key in ('scope', 'native_tile_space', 'paint_space', 'third_launch',
                                                  'later_observed_launch', 'locust_projection', 'sources')}
    normalized_hive['satellite_ui'] = [
        {'frame': p['frame'], 'frame_sha256': p['frame_sha256'], 'glyph': clean_counter(p['glyph'])}
        for p in hive['satellite_ui']
    ]
    normalized_persistence = {key: persistence[key] for key in ('scope', 'points', 'hive_fifth_launch',
                                                                  'actor_identity_scope')}
    normalized_persistence['observed_hive_satellite_summary'] = [
        {'source': p['source'], 'sha256': p['sha256'], 'counter': clean_counter(p['counter'])}
        for p in persistence['observed_hive_satellite_summary']
    ]
    return {'tank': {'source_sha256': TANK_SHA, **tank}, 'hive': {'source_sha256': HIVE_SHA, **normalized_hive},
            'persistence': {'source_sha256': PERSIST_SHA, **normalized_persistence}}


def city_at(native, reference):
    city, = [b for b in native['bases']
             if (b['owner'], b['x'], b['y']) == (reference['owner'], reference['x'], reference['y'])]
    return city


def native_builder_match(observation, city):
    # The supplemental AI builder rows did not decode specialist codes.
    return (observation.keys() == city.keys() and observation['doctor_codes'] is None
            and all(city[k] == v for k, v in observation.items() if k != 'doctor_codes'))


def builder_boundary(stage, native, reference, role):
    return {'role': role, 'stage': stage['id'], 'native_turn': stage['native']['turn'],
            'source_sha256': stage['source']['checkpoint_sha256'], 'city': city_at(native, reference)}


def design(world, slot):
    return next((d for d in world['prototype_registry'] if d['slot'] == slot), None)


def capital(world):
    queue, = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
    return queue


def validate_first_move(birth, moved):
    require({k: v for k, v in moved.items() if k not in ('x', 'movement_spent')}
            == {k: v for k, v in birth.items() if k not in ('x', 'movement_spent')}
            and (birth['runtime_id'], birth['owner'], birth['prototype_id'], birth['home_base_id'],
                 birth['x'], birth['y'], birth['order_code'], birth['movement_spent'],
                 moved['x'], moved['movement_spent']) == (283, 1, 71, 39, 0, 38, 0, 0, 2, 3),
            'Original Hovertank birth or first move differs')


def validate_tank(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'native_tile_space', 'paint_space', 'native_turns',
                             'workshop', 'capital', 'deployment', 'source_digests'}
            and audit['source_sha256'] == TANK_SHA
            and audit['scope'] == 'Same original campaign, human design, payment, actual next-year birth and same-year first move'
            and audit['native_turns'] == [911, 912]
            and all(Path(name).name == name and SHA256.fullmatch(digest)
                    for name, digest in audit['source_digests'].items()), 'Original Hovertank audit scope differs')
    c, w = audit['capital'], audit['workshop']
    require((c['tile'], c['slot'], c['stock'], c['queue'], c['option'], c['full_price'],
             c['selected_spend_click'], c['confirmed_payment_click'])
            == ([0, 38], 39, [1, 24, 1], [-69, 71, 71, 71], TANK_OPTION, 144, [510, 408], [510, 460]),
            'Original capital design, queue or hurry audit differs')
    require(c['treasury_vectors'] == [
        stages[i]['city_witness']['faction_energy'] for i in (QUOTE, PAID)]
        and c['treasury_vectors'][0]['player:1'] == 714 and c['treasury_vectors'][1]['player:1'] == 570
        and all(c['treasury_vectors'][0][f'player:{i}'] == c['treasury_vectors'][1][f'player:{i}']
                for i in range(2, 8)), 'Original treasury payment audit differs')
    require(stages[LOCATED]['native_camera'] == {
        ('top_left_tile' if key == 'origin_tile' else key): value for key, value in c['camera'].items()},
        'Original capital camera audit differs')
    require(w['chassis']['box'] == [459, 172, 564, 263] and w['chassis']['label'] == 'HOVERTANK'
            and w['chassis_movement']['label'] == '3'
            and w['weapon']['label'] == 'LASER' and w['armor']['label'] == 'NO ARMOR'
            and w['preview']['frame_sha256'] == stages[PREVIEW]['source']['frame_sha256']
            and (w['preview']['name'], w['preview']['quoted_minerals']) == ('RECON TANK', 24)
            and w['apply'] == stages[PREVIEW]['workshop']['measured_controls']['apply']
            and w['done'] == stages[PREVIEW]['workshop']['measured_controls']['done'],
            'Original workshop design or control audit differs')
    require(w['registered'] == {
        'slot': 71, 'name': 'Recon Tank', 'chassis_id': 2, 'weapon_id': 1, 'armor_id': 0, 'reactor_id': 2,
        'ability_flags': 0, 'stored_cost': 3, 'obsolete_for_player': False, 'prototyped': False}
        and w['after_birth'] == w['registered'] | {'prototyped': True}
        and w['after_birth'] == stages[MOVED]['prototype_readback']['design']
        and w['registry_boundary_changes'] == {
            '68': {'obsolete_for_player': [False, True]}, '71': {'prototyped': [False, True]}},
        'Original prototype transition audit differs')
    require(design(at(PREVIEW), 71) is None
            and (design(at(PAID), 68)['obsolete'], design(at(BIRTH), 68)['obsolete']) == (0, 2),
            'Original before/after design registry differs')
    for identity, prototyped, flags in ((APPLIED, False, 1), (PAID, False, 1), (BIRTH, True, 5), (MOVED, True, 5)):
        record = design(at(identity), 71)
        require(tuple(record[k] for k in ('name', 'chassis', 'weapon', 'armor', 'reactor', 'abilities', 'cost',
                                        'flags', 'prototyped'))
                == ('Recon Tank', 2, 1, 0, 2, 0, 3, flags, prototyped), 'Original Recon Tank design registry differs')
    for identity, item, center, move_label in zip((BIRTH, MOVED), audit['deployment'], ([528, 312], [624, 312]),
                                                   ('Moves: 3', 'Moves: 2'), strict=True):
        stage_data = stages[identity]
        require(item['source'] == identity and item['native'] == stage_data['recon_tank']
                and item['calculated_tile_center'] == center
                and all(t in stage_data['scoped_tiles'] for t in item['terrain'])
                and item['measured_unit_name'] == {'label': 'Recon Tank', 'bounds': [39, 642, 105, 651]}
                and item['measured_movement'] == {'label': move_label, 'bounds': [15, 698, 61, 707]}
                and all(any(p['label'] == glyph['label'] and p['bounds'] == glyph['bounds']
                            for p in stage_data['paint'])
                        for glyph in (item['measured_unit_name'], item['measured_movement'], *item['painted_production_notice'])),
                'Original native deployment or painted HUD audit differs')
    validate_first_move(stages[BIRTH]['recon_tank'], stages[MOVED]['recon_tank'])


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
                require(c['bounds'] == ([367, 175, 374, 184] if count == 4 else [368, 175, 373, 184]),
                        'Original Hive Sky numeral bounds differ')
            require(c.keys() == {'column', 'bounds', 'ocr', 'ink_rgb'}
                    and c['ocr'] == expected and c['ink_rgb'] == ink,
                    'Original whitelisted Satellite Summary counter differs')
            row('counter', c['ocr'], c['bounds'])
            counters[(owner, col)] = c
    return counters


def validate_hive(stages, worlds, audit, persistence):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'native_tile_space', 'paint_space', 'third_launch',
                             'later_observed_launch', 'locust_projection', 'sources', 'satellite_ui'}
            and audit['source_sha256'] == HIVE_SHA
            and audit['scope'] == 'Same original campaign, painted Hive orbital production notices and settled Hive Locust placement'
            and persistence.keys() == {'source_sha256', 'scope', 'points', 'hive_fifth_launch',
                                       'actor_identity_scope', 'observed_hive_satellite_summary'}
            and persistence['source_sha256'] == PERSIST_SHA
            and persistence['scope'] == 'Consecutive settled original worlds and a fifth painted Hive orbital lab',
            'Original opponent and persistence audit scope differs')
    satellite = []
    for identity, count in zip(SURVEYS, (2, 3, 4, 5), strict=True):
        stage = stages[identity]
        view = stage['satellite_survey']
        require(stage['paint'] == survey_paint(view), 'Original Satellite Summary geometry differs')
        satellite.append(survey_counters(view, count))
    require(all(all(row[key] == satellite[0][key] for key in row if key != (2, SKY_COLUMN))
                for row in satellite), 'Other Satellite Summary cells changed')
    require(audit['satellite_ui'] == [
        {'frame': frame_name(i), 'frame_sha256': stages[i]['source']['frame_sha256'], 'glyph': c[(2, SKY_COLUMN)]}
        for i, c in zip(SURVEYS[:3], satellite[:3], strict=True)]
        and persistence['observed_hive_satellite_summary'] == [
            {'source': i + '.satellite-survey.private.json', 'sha256': stages[i]['source']['satellite-survey_sha256'],
             'counter': c[(2, SKY_COLUMN)]} for i, c in zip(SURVEYS[2:], satellite[2:], strict=True)],
        'Original opponent audit satellite linkage differs')
    for identity, prior, settled, city_name, rows, audit_sha in (
        (THIRD, 'MY3012', 'MY3013', 'U.N. Headquarters', audit['third_launch']['native_city'], HIVE_SHA),
        (FOURTH, 'MY3017', 'MY3018', 'Society Grid', audit['later_observed_launch']['native_city'], HIVE_SHA),
        (FIFTH, 'MY3020', 'MY3021', 'Society Grid', [persistence['hive_fifth_launch']['city']], PERSIST_SHA),
    ):
        stage = stages[identity]
        expected = [builder_boundary(stages[i], at(i)['native'], rows[0], role)
                    for i, role in ((prior, 'previous-settled'), (identity, 'pending'), (settled, 'settled'))]
        require(stage['source']['builder_audit_sha256'] == audit_sha
                and stage['original_builders'] == {
                    'current_original_cities': [{'city_name': city_name, 'city': rows[0 if identity == FIFTH else 1]}],
                    'native_boundaries': expected},
                'Original builder city boundary linkage differs')
        targets = expected[1:2] if identity == FIFTH else expected
        require(len(rows) == len(targets)
                and all(native_builder_match(p, q['city']) for p, q in zip(rows, targets, strict=True)),
                'Original supplemental builder city differs')
        report = f'{city_name.upper()} (HIVE) BUILDS SKY HYDROPONICS LAB.'
        require(row('build-report', report, [174, 119, 850, 591]) | {'measurement': 'OCR block excerpt'} in stage['paint']
                and row('ok', 'OK', NOTICE_OK) in stage['paint'], 'Original builder notice paint differs')
    for identity, start, end, key in ((THIRD, 912, 913, 'third_launch'), (FOURTH, 917, 918, 'later_observed_launch')):
        data = audit[key]
        require((data['clock'], data['painted_ok'], data['actual_input']) == ([start, start, end], NOTICE_OK, [511, 432])
                and any(p['label'] == data['reported_city'] for p in stages[identity]['paint']),
                'Original observed launch clock or input differs')
    fifth = persistence['hive_fifth_launch']
    require((fifth['source'], fifth['sha256'], fifth['native_turn']) == (
        FIFTH + '.private.json', stages[FIFTH]['source']['checkpoint_sha256'], 920),
        'Original fifth Hydroponics notice source differs')

    locust = audit['locust_projection']
    records = [at(i)['native'] for i in ('MY3015', 'MY3016')]
    locusts = [[u for u in native['units'] if u['owner'] == 2 and u['prototype_id'] == 10] for native in records]
    require(locust['clock'] == [915, 916] and locust['all_hive_locusts'] == locusts
            and locust['attribution'] == ('Settled queue exit and appearing same-owner/design actor share the tile. '
                                          'The allocator and exact sequence within upkeep were not captured.')
            and all(native_builder_match(city, city_at(native, city))
                    for city, native in zip(locust['site'], records, strict=True))
            and [(c['project_id'], c['raw_minerals']) for c in locust['site']] == [(10, 79), (-65, 11)],
            'Original Locust queue and roster audit differs')
    observed = locust['appearing']
    require(observed in locusts[1] and not any((u['x'], u['y']) == (14, 60) for u in locusts[0])
            and tuple(observed[k] for k in ('runtime_id', 'owner', 'prototype_id', 'x', 'y',
                                            'order_code', 'movement_spent')) == (282, 2, 10, 14, 60, 2, 24),
            'Original newly sampled same-tile Locust differs')

    for identity, point in zip(SETTLED, persistence['points'], strict=True):
        stage, native = stages[identity], at(identity)['native']
        require((point['year'], point['native_turn'], point['source'], point['sha256'])
                == (stage['year'], stage['native']['turn'], source_stem(identity) + '.private.json',
                    stage['source']['checkpoint_sha256'])
                and point['original_all_faction_research'] == native['players']
                and point['research_changes'] == stage['research_changes']
                and point['gaian_cities'] == [b for b in native['bases'] if b['owner'] == 1]
                and point['gaian_recon_tank_projection'] == [
                    u for u in native['units'] if u['owner'] == 1 and u['prototype_id'] == 71]
                and all(native_builder_match(city, city_at(native, city))
                        for city in point['selected_hive_production_cities'])
                and point['native_census'] == {
                    str(owner): {'bases': sum(b['owner'] == owner for b in native['bases']),
                                 'units': sum(u['owner'] == owner for u in native['units'])}
                    for owner in range(1, 8)}, 'Original settled persistence audit differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY3011']['world']
            and stages[FINAL]['world'] == stages['MY3021']['world']
            and stages[QUOTE]['world'] == stages[HURRY_FOCUS]['world'],
            'Original campaign seam or full-payment focus world differs')
    for identity, project, minerals in (
        (BASE, -69, 1), (PICKER, -69, 1), (TOP, -69, 1), (FOCUS, -69, 1), (QUEUED, 71, 1),
        (QUOTE, 71, 1), (HURRY_FOCUS, 71, 1), (PAID, 71, 24), (PAID_MAP, 71, 24),
        (BIRTH, 71, 1), (MOVED, 71, 1),
    ):
        q = capital(at(identity))
        require((q['base_slot'], q['project'], q['minerals']) == (39, project, minerals),
                'Original capital design or purchase queue differs')
    for identity, first, index, visible in ((PICKER, 5, 23, False), (TOP, 0, 23, True), (FOCUS, 0, 0, True)):
        picker = stages[identity]['picker']
        require((picker['first_index'], picker['selected_index'], picker['authored_visible'], picker['authored_index'],
                 picker['authored']) == (first, index, visible, 0, TANK_OPTION), 'Original capital picker state differs')
    require(stages[PREVIEW]['workshop']['draft'] == {
        'slot': 71, 'chassis_id': 2, 'weapon_id': 1, 'armor_id': 0, 'reactor_id': 2, 'ability_flags': 0, 'custom_name': ''}
        and row('hovertank', 'HOVERTANK', [459, 172, 564, 263]) in stages[CHASSIS]['paint']
        and row('design-cost', '24', [483, 229, 540, 238]) in stages[PREVIEW]['paint']
        and row('recon-tank-card', 'Recon Tank', [176, 69, 308, 174]) | {'focused': False} in stages[TOP]['paint'],
        'Original Recon Tank draft or measured presentation differs')
    require(row('spend-144', 'SPEND 144 ENERGY CREDITS.', [212, 398, 809, 418]) | {'focused': False}
            in stages[QUOTE]['paint'] and row('ok', 'OK', [212, 450, 809, 470]) | {'focused': False}
            in stages[HURRY_FOCUS]['paint'], 'Original hurry control geometry differs')
    require(not any(u['owner'] == 1 and u['prototype_id'] == 71 for u in at(PAID)['native']['units'])
            and [u for u in at(BIRTH)['native']['units'] if u['owner'] == 1 and u['prototype_id'] == 71]
            == [{k: v for k, v in stages[BIRTH]['recon_tank'].items() if k != 'home_base_id'}],
            'Original before/after Recon Tank birth differs')
    for i, identity in enumerate(SETTLED):
        tank = [u for u in at(identity)['native']['units'] if u['owner'] == 1 and u['prototype_id'] == 71]
        require(len(tank) == int(i > 0) and all((u['x'], u['y']) == (0 if i == 1 else 2, 38) for u in tank),
                'Original annual Recon Tank location differs')
    final = at(FINAL)
    require([(p['research_target'], p['research_accumulated']) for p in final['native']['players'][:2]]
            == [(73, 114), (88, 1379)], 'Original final research differs')
    current = stages['MY3021']
    validate_dust_readback(current['intake_witness'], final)
    project = current['project_readback']
    require(project['original_catalogue_labels'] == PROJECT_LABELS and project['project_id'] == 93
            and project['project_location_slot'] == 26 and len(project['city_queues_and_names']) == 4
            and all(queue_fields(q) in final['queues'] for q in project['city_queues_and_names']),
            'Original final direct project readback differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T920 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T920 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
