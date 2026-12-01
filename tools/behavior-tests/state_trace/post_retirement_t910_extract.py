"""Project and validate the owner-sealed original Crossfire T900–T910 continuation."""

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

from state_trace.post_retirement_t880_extract import survey_paint
from state_trace.post_retirement_t890_extract import COLUMNS, ORBITAL_COLUMN, SKY_COLUMN, clean_survey, reject_glyph_matrices
from state_trace.post_retirement_t900_extract import validate_menu

MANIFEST_SHA = 'a7733cd553976987d7dd654982ac1584ef15d48b8d31a98a2bf0bec6753b3662'
FOLLOW_ON_SHA = '52d3194595362810d686e6d1be798f02a34877d60bf0aa11d0c35ab626789f01'
START = 'campaign-my3001-t900-verified-map'
LOCATED = 'campaign-my3001-tube-link-site-located'
CONTEXT = 'campaign-my3001-tube-link-site-context'
ACTIVE = 'campaign-my3001-tube-link-former-active'
STEP = 'campaign-my3001-tube-link-single-tube-step'
MAIN = 'campaign-my3001-tube-link-main-menu'
NO_ROAD = 'campaign-my3001-tube-link-no-road-terraform'
ROAD = 'campaign-my3001-tube-link-road-applied'
READY = 'campaign-my3002-tube-link-road-ready'
ROAD_NORTH = 'campaign-my3002-tube-link-road-comparison-north'
ROAD_SOUTH = 'campaign-my3002-tube-link-road-comparison-south'
ROAD_MAIN = 'campaign-my3002-tube-link-main-menu'
ROADED = 'campaign-my3002-tube-link-roaded-terraform'
ASSIGNED = 'campaign-my3002-tube-link-mag-assigned'
UPKEEP = 'campaign-my3003-tube-link-mag-first-upkeep'
COMPLETED = 'campaign-my3004-tube-link-mag-completed'
TUBE_READY = 'campaign-my3005-tube-link-traversal-ready'
TUBE_NORTH = 'campaign-my3005-tube-link-traversal-north'
TUBE_SOUTH = 'campaign-my3005-tube-link-traversal-south'
FIRST = 'campaign-my3007-hive-hydroponics-completion-notice'
FIRST_HQ = 'campaign-my3007-hive-hydroponics-hq-menu'
FIRST_SURVEY = 'campaign-my3007-hive-hydroponics-satellite-survey'
FIRST_RETURN = 'campaign-my3007-hive-hydroponics-map-return'
AWARD = 'campaign-my3009-nanominiaturization-award'
CHOOSER = 'campaign-my3009-after-nanominiaturization'
SELECTED = 'campaign-my3009-industrial-nanorobotics-selected'
SECOND = 'campaign-my3010-hive-hydroponics-second-completion-notice'
RECESSION = 'campaign-my3010-hercules-perihelion-recession'
SECOND_HQ = 'campaign-my3010-hive-hydroponics-second-hq-menu'
SECOND_SURVEY = 'campaign-my3010-hive-hydroponics-second-satellite-survey'
SECOND_RETURN = 'campaign-my3010-hive-hydroponics-second-map-return'
FINAL_HQ = 'campaign-my3011-hive-hydroponics-persistence-hq-menu'
FINAL_SURVEY = 'campaign-my3011-hive-hydroponics-persistence-satellite-survey'
FINAL_RETURN = 'campaign-my3011-hive-hydroponics-persistence-map-return'
FINAL = 'campaign-my3011-t910-verified-map'
BASELINE_SURVEY = 'campaign-my2991-hydroponics-persistence-satellite-survey'
NAMED = {
    START: (901, 0, 41, 280),
    LOCATED: (901, 0, 41, 280),
    CONTEXT: (901, 1, 41, 280),
    ACTIVE: (901, 0, 41, 280),
    STEP: (901, 0, 41, 280),
    MAIN: (901, 0, 41, 280),
    NO_ROAD: (901, 1, 41, 280),
    ROAD: (901, 0, 41, 280),
    READY: (902, 0, 41, 280),
    ROAD_NORTH: (902, 0, 41, 280),
    ROAD_SOUTH: (902, 0, 41, 280),
    ROAD_MAIN: (902, 0, 41, 280),
    ROADED: (902, 1, 41, 280),
    ASSIGNED: (902, 0, 41, 280),
    UPKEEP: (903, 0, 41, 281),
    COMPLETED: (904, 0, 41, 281),
    TUBE_READY: (905, 0, 41, 281),
    TUBE_NORTH: (905, 0, 41, 281),
    TUBE_SOUTH: (905, 0, 41, 281),
    FIRST: (906, 1, 41, 283),
    FIRST_HQ: (907, 1, 41, 284),
    FIRST_SURVEY: (907, 1, 41, 284),
    FIRST_RETURN: (907, 0, 41, 284),
    AWARD: (909, 1, 41, 283),
    CHOOSER: (909, 1, 41, 283),
    SELECTED: (909, 0, 41, 283),
    SECOND: (909, 1, 41, 284),
    RECESSION: (910, 1, 41, 290),
    SECOND_HQ: (910, 1, 41, 284),
    SECOND_SURVEY: (910, 1, 41, 284),
    SECOND_RETURN: (910, 0, 41, 284),
    FINAL_HQ: (911, 1, 41, 291),
    FINAL_SURVEY: (911, 1, 41, 291),
    FINAL_RETURN: (911, 0, 41, 291),
    FINAL: (911, 0, 41, 291),
    BASELINE_SURVEY: (891, 1, 41, 246),
}
SETTLED_COUNTS = ((41, 280), (41, 280), (41, 281), (41, 281), (41, 281), (41, 283), (41, 284), (41, 281), (41, 283), (41, 284), (41, 291))
SETTLED = tuple(f'MY{y}' for y in range(3001, 3012))
ORDER = (BASELINE_SURVEY, 'MY3001', START, LOCATED, CONTEXT, ACTIVE, STEP, MAIN, NO_ROAD, ROAD,
         'MY3002', READY, ROAD_NORTH, ROAD_SOUTH, ROAD_MAIN, ROADED, ASSIGNED, 'MY3003', UPKEEP,
         'MY3004', COMPLETED, 'MY3005', TUBE_READY, TUBE_NORTH, TUBE_SOUTH, 'MY3006', FIRST,
         'MY3007', FIRST_HQ, FIRST_SURVEY, FIRST_RETURN, 'MY3008', AWARD, CHOOSER, SELECTED, 'MY3009',
         SECOND, RECESSION, 'MY3010', SECOND_HQ, SECOND_SURVEY, SECOND_RETURN,
         'MY3011', FINAL_HQ, FINAL_SURVEY, FINAL_RETURN, FINAL)
AUDITED_STAGES = (ACTIVE, STEP, ROAD, READY, ROAD_NORTH, ROAD_SOUTH, ASSIGNED, UPKEEP, COMPLETED,
                  TUBE_READY, TUBE_NORTH, TUBE_SOUTH)
DIRECT_STAGES = (START, LOCATED, *AUDITED_STAGES, FINAL)
MOTIONS = ((2724, ACTIVE, STEP), (2730, READY, ROAD_NORTH), (2731, ROAD_NORTH, ROAD_SOUTH),
           (2741, TUBE_READY, TUBE_NORTH), (2742, TUBE_NORTH, TUBE_SOUTH))
LINKS = (
    (2723, CONTEXT, 'activate'), (2727, NO_ROAD, 'terraform-row-6'), (2734, ROADED, 'terraform-row-7'),
    (2745, 'MY3006', 'turn-complete'), (2747, FIRST, 'ok'), (2752, FIRST_SURVEY, 'close'),
    (2755, 'MY3008', 'turn-complete'), (2757, AWARD, 'ok'), (2758, CHOOSER, 'card-2'),
    (2760, 'MY3009', 'turn-complete'), (2762, SECOND, 'ok'), (2764, RECESSION, 'ok'),
    (2769, SECOND_SURVEY, 'close'),
)
TURN_COMPARISONS = ((2728, ROAD, 'MY3001'), (2735, ASSIGNED, 'MY3002'), (2737, UPKEEP, 'MY3003'),
                    (2739, COMPLETED, 'MY3004'), (2743, TUBE_SOUTH, 'MY3005'),
                    (2753, FIRST_RETURN, 'MY3007'), (2770, SECOND_RETURN, 'MY3010'))
LABELS = {'42': 'Nanominiaturization', '73': 'Industrial Nanorobotics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
PROJECT_ORDER = (FIRST, 'MY3007', AWARD, 'MY3011')
INTAKE_ORDER = (FIRST, 'MY3007', AWARD, SECOND, RECESSION, 'MY3010', 'MY3011')
BUILDER_ORDER = (FIRST, SECOND, RECESSION, 'MY3010', 'MY3011')
SURVEYS = (BASELINE_SURVEY, FIRST_SURVEY, SECOND_SURVEY, FINAL_SURVEY)
MOVE_AUDIT = 'campaign-my3005-original-matched-mag-tube-traversal-audit.private.json'
MOVE_SHA = 'a9e927ffa625d03cd028c2ac2e465959b6ef1c46d83a69054bf5316f5e22dbc2'
HIVE_AUDIT = 'campaign-my3010-original-hive-hydroponics-two-launches-audit.private.json'
HIVE_SHA = 'd7c1df7001007eafdddc5e955a51cc86883c7fd29c9a8511a28029a2de106fd2'
PAIR = ([0, 32], [0, 34])
NOTICE_OK = [182, 422, 840, 442]
AWARD_OK = [252, 649, 772, 669]
BUILD_TITLE = 'U.N. Headquarters (Hive) builds Sky Hydroponics Lab.'
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (900, 901, 3001, 242864, '56bf2214fa6537c006de81c631b76961a214996e685f944ab22d9cf3bc017f07'),
    (910, 911, 3011, 243436, 'ce9ea3dcfaf9f3a9021ad3790325d52dea79ef8dcbb3edba773dd74bad906476'),
)
INPUTS = [
    {'index': 2722, 'action': 'click', 'point': [800, 657], 'native_year': 3001},
    {'index': 2723, 'action': 'click', 'point': [511, 215], 'native_year': 3001},
    {'index': 2724, 'action': 'key', 'key': 'KP_Down', 'native_year': 3001},
    {'index': 2725, 'action': 'click', 'point': [60, 539], 'native_year': 3001},
    {'index': 2726, 'action': 'click', 'point': [27, 447], 'native_year': 3001},
    {'index': 2727, 'action': 'click', 'point': [315, 131], 'native_year': 3001},
    {'index': 2728, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3001},
    {'index': 2730, 'action': 'key', 'key': 'KP_Up', 'native_year': 3002},
    {'index': 2731, 'action': 'key', 'key': 'KP_Down', 'native_year': 3002},
    {'index': 2732, 'action': 'click', 'point': [60, 539], 'native_year': 3002},
    {'index': 2733, 'action': 'click', 'point': [27, 447], 'native_year': 3002},
    {'index': 2734, 'action': 'click', 'point': [315, 151], 'native_year': 3002},
    {'index': 2735, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3002},
    {'index': 2737, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3003},
    {'index': 2739, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3004},
    {'index': 2741, 'action': 'key', 'key': 'KP_Up', 'native_year': 3005},
    {'index': 2742, 'action': 'key', 'key': 'KP_Down', 'native_year': 3005},
    {'index': 2743, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3005},
    {'index': 2745, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3006},
    {'index': 2747, 'action': 'click', 'point': [511, 432], 'native_year': 3007},
    {'index': 2749, 'action': 'click', 'point': [60, 539], 'native_year': 3007},
    {'index': 2750, 'action': 'click', 'point': [27, 375], 'native_year': 3007},
    {'index': 2751, 'action': 'click', 'point': [260, 610], 'native_year': 3007},
    {'index': 2752, 'action': 'click', 'point': [636, 520], 'native_year': 3007},
    {'index': 2753, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3007},
    {'index': 2755, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3008},
    {'index': 2757, 'action': 'click', 'point': [512, 658], 'native_year': 3009},
    {'index': 2758, 'action': 'click', 'point': [510, 278], 'native_year': 3009},
    {'index': 2760, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3009},
    {'index': 2762, 'action': 'click', 'point': [511, 432], 'native_year': 3010},
    {'index': 2764, 'action': 'click', 'point': [511, 432], 'native_year': 3010},
    {'index': 2766, 'action': 'click', 'point': [60, 539], 'native_year': 3010},
    {'index': 2767, 'action': 'click', 'point': [27, 375], 'native_year': 3010},
    {'index': 2768, 'action': 'click', 'point': [260, 610], 'native_year': 3010},
    {'index': 2769, 'action': 'click', 'point': [636, 520], 'native_year': 3010},
    {'index': 2770, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3010},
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


def movement_receipts(stages):
    receipts = []
    for index, before, after in MOTIONS:
        start, end = [next(unit for unit in stages[stage]['fungicidal_formers'] if unit['runtime_id'] == 90)
                      for stage in (before, after)]
        receipts.append({'index': index, 'before': before, 'after': after, 'native_slot': start['runtime_id'],
                         'owner_slot': start['owner'], 'start_tile': [start['x'], start['y']],
                         'end_tile': [end['x'], end['y']], 'spent_before': start['movement_spent'],
                         'spent_after': end['movement_spent']})
    return receipts


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T910 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 171
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T910 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-910.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T910 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3001, 3012)}, 'Unexpected T910 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in ORDER:
        stages[identity]['scoped_tiles'] = [tile_at(raw[identity], tile) for tile in PAIR]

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
            stage_data['pair_canvas_centers'] = [
                {'tile': loc['tile'], 'site_canvas_center': loc['calculated_canvas_center']}
                for loc in receipt['route_terrain_and_occupants'] if loc['tile'] in PAIR
            ]

    secondary_name = LOCATED + '.secondary-mouse.private.json'
    secondary = sealed(secondary_name)
    located = stages[LOCATED]
    require(secondary['source_native'] == located['source']['fungicide-native_sha256']
            and type(secondary['event_time_ns']) is int, 'Original secondary mouse source differs')
    located['source']['secondary-mouse_sha256'] = files[secondary_name]['sha256']
    located['secondary_mouse'] = {key: secondary[key] for key in ('tile', 'native_actor', 'input', 'source_native')}
    located['secondary_mouse']['viewport_point'] = secondary['point']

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
    for identity in BUILDER_ORDER:
        name = source_stem(identity) + '.original-builders.private.json'
        data, stage_data = sealed(name), stages[identity]
        require(data['source'] == source_stem(identity) + '.private.json'
                and data['source_sha256'] == stage_data['source']['checkpoint_sha256']
                and data['native_turn'] == stage_data['native']['turn'], 'Original Hive builder source differs')
        stage_data['source']['original-builders_sha256'] = files[name]['sha256']
        stage_data['original_builders'] = {key: data[key] for key in (
            'current_original_cities', 'previous_settled_source', 'previous_settled_sha256', 'previous_queue')}
    for identity in SURVEYS:
        data, current = witness(identity, 'satellite-survey'), stages[identity]
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768],
                'Original Satellite Summary source differs')
        current['satellite_survey'] = clean_survey(data)
        current['paint'] = survey_paint(current['satellite_survey'])

    for identity, pending_number, bounds in ((FIRST, 2746, NOTICE_OK), (AWARD, 2756, AWARD_OK),
                                             (SECOND, 2761, NOTICE_OK), (RECESSION, 2763, NOTICE_OK)):
        current = stages[identity]
        pending_name = f'pending-{pending_number}.ocr.private.json'
        pending_frame = f'pending-{pending_number}.png'
        pending = sealed(pending_name)
        require(pending['frame_sha256'] == files[pending_frame]['sha256']
                and [bounds, 'OK'] in pending['measured_controls'], 'Measured original OK differs')
        rgb = cropped_ok(sealed(frame_name(identity), binary=True), sealed(pending_frame, binary=True), bounds)
        current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                 control_frame_sha256=files[pending_frame]['sha256'])
        current['paint'] = [row('ok', 'OK', bounds) | {'crop_rgb_sha256': rgb}]
    movement_labels = {'Moves: 1', 'Moves: 2', 'ALREADY MOVED', 'Farm', 'Farm, Road', 'Farm, Mag Tube',
                       'Build Mag Tube', 'No Orders', 'Fungicidal Fusion', 'Formers'}
    for identity, labels in (
        *((i, movement_labels) for i in (STEP, READY, ROAD_SOUTH, ASSIGNED, COMPLETED, TUBE_READY, TUBE_NORTH, TUBE_SOUTH)),
        (FIRST, {BUILD_TITLE}), (SECOND, {BUILD_TITLE}), (RECESSION, None),
        (AWARD, {'Nanominiaturization', 'Hovertank (3}', 'Algorithmic Enhancement'}),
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
    name_ocr = witness(CHOOSER, 'ocr-lines')
    require(name_ocr['size'] == [1024, 768] and name_ocr['space'] == COORDINATES['paint'],
            'Original focused research OCR viewport differs')
    paint.extend(row(f'industrial-name-{i}', p['label'], p['bounds'])
                 for i, p in enumerate(name_ocr['lines']) if p['label'] in ('Industrial', 'Nanorobotics'))
    stages[CHOOSER]['paint'] = paint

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

    require(files[MOVE_AUDIT]['sha256'] == MOVE_SHA and files[HIVE_AUDIT]['sha256'] == HIVE_SHA,
            'Original continuation audit digest differs')
    move, hive = sealed(MOVE_AUDIT), sealed(HIVE_AUDIT)
    for (_, before, after), recorded in zip(MOTIONS, move['trace_world_tile_changes_on_movement'], strict=True):
        observed = changed_grid_rows(raw[before]['world_tiles']['tiles'], raw[after]['world_tiles']['tiles'])
        require(observed == recorded['differences'], 'Original movement tile audit differs from full native grid')
    audit = {'movement': {'source_sha256': MOVE_SHA, **move}, 'opponent': {'source_sha256': HIVE_SHA, **hive}}

    research_name = 'research-observed-my3001-my3011.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3001, 3011)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3001, 3012)), 'Original annual research differs')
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
           'movement_inputs': movement_receipts(stages), 'save_receipts': saves,
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T910 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'movement_inputs', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T910 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T910 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T910 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3001])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T910 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T910 element')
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
    require(doc['movement_inputs'] == movement_receipts(stages),
            'Original keyboard movement linkage differs')
    validate_movement(stages, worlds, doc['audit']['movement'])
    validate_hive(stages, worlds, doc['audit']['opponent'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(doc['audit'].keys() == {'movement', 'opponent'}
            and research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(3009, '1', 42)], 'Original annual research projection differs')


def changed_grid_rows(before, after):
    def index(rows):
        result = {tuple(r[1:3]): r for r in rows}
        require(len(result) == len(rows) and all(len(r) == len(TILE_COLUMNS) for r in rows),
                'Invalid native movement grid')
        return result

    a, b = index(before), index(after)
    require(a.keys() == b.keys(), 'Original movement grid coordinates differ')
    return [{'tile': list(tile), 'before': a[tile], 'after': b[tile]}
            for tile in sorted(a) if a[tile] != b[tile]]


def pair_tiles(stage):
    index = {(t['x'], t['y']): t for t in stage['scoped_tiles']}
    return [index[tuple(tile)] for tile in PAIR]


def packing(tile):
    return [tile[key] for key in TILE_COLUMNS]


def validate_occupancy_change(before, after, origin, destination):
    """The measured tile rows toggle item bit 0x2 in opposite directions."""
    require(before != after and (before['x'], before['y']) == (after['x'], after['y']),
            'Original movement tile identity differs')
    xy = [before['x'], before['y']]
    require(xy in (origin, destination)
            and ('items' in before and 'items' in after)
            and bool(before['items'] & 2) == (xy == origin)
            and after == before | {'items': before['items'] ^ 2},
            'Original movement changed more than occupancy bit 0x2')


def validate_actor_move(before, after, destination, spent):
    """Bound the native world difference, with raw grid rows checked separately."""
    old, new = before['native'], after['native']
    actor, = [u for u in old['units'] if u['runtime_id'] == 90]
    require(old['turn'] == new['turn'] and (actor['owner'], actor['prototype_id']) == (1, 70)
            and [actor['x'], actor['y']] in PAIR and destination in PAIR
            and [actor['x'], actor['y']] != destination, 'Original movement actor or native clock differs')
    moved = actor | {'x': destination[0], 'y': destination[1], 'movement_spent': spent}
    units = [moved if unit is actor else unit for unit in old['units']]
    locations = [loc | {'tile': destination} if loc['native_slot'] == 90 else loc
                 for loc in before['entity_locations']['units']]
    require(after == before | {
        'tile_grid_sha256': after['tile_grid_sha256'], 'native': old | {'units': units},
        'entity_locations': before['entity_locations'] | {'units': locations}},
        'Original movement changed more than actor location and spent movement')
    return [actor['x'], actor['y']]


def validate_movement(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'native_tiles', 'original_inputs', 'measured_menus',
                             'stages', 'trace_world_tile_changes_on_movement'}
            and audit['source_sha256'] == MOVE_SHA and audit['scope'] == (
                'one original Gaian Former and adjacent original land tile pair. Exact matched north then south input '
                'at different campaign years.')
            and audit['native_tiles'] == list(PAIR) and audit['original_inputs'] == {
                'activate_original_context': [384, 144], 'activate': [511, 215], 'prior_unroaded': 'KP_Down',
                'build_road': [315, 131], 'before_and_after': ['KP_Up', 'KP_Down'], 'build_mag_tube': [315, 151]},
            'Original movement audit differs')
    for identity, data in zip((NO_ROAD, ROADED), audit['measured_menus'], strict=True):
        stage = stages[identity]
        validate_menu(stage, identity == ROADED)
        require(data == {'name': identity + '.mag-tube-menu.private.json',
                         'sha256': stage['source']['mag-tube-menu_sha256'],
                         'observed': stage['road_and_tube']}, 'Original terrain menu audit differs')
    phases = ((32, 0, 0, 0), (34, 3, 0, 0), (34, 6, 0, 0), (34, 0, 0, 0), (32, 1, 0, 0),
              (34, 2, 0, 0), (34, 6, 10, 2), (34, 6, 10, 4), (34, 6, 0, 0),
              (34, 0, 0, 0), (32, 0, 0, 0), (34, 0, 0, 0))
    for identity, data, phase in zip(AUDITED_STAGES, audit['stages'], phases, strict=True):
        stage, native = stages[identity], at(identity)['native']
        actor, = [a for a in stage['fungicidal_formers'] if a['runtime_id'] == 90]
        require(tuple(actor[k] for k in ('y', 'movement_spent', 'order_code', 'work')) == phase
                and (actor['x'], actor['home_base_id']) == (0, 39), 'Original construction or movement phase differs')
        pair = []
        for tile, center, terrain in zip(PAIR, stage['pair_canvas_centers'], pair_tiles(stage), strict=True):
            require(center['tile'] == tile, 'Original projected tile identity differs')
            pair.append({'tile': tile, 'calculated_canvas_center': center['site_canvas_center'],
                         'native_terrain': terrain, 'actors': [a for a in native['units'] if [a['x'], a['y']] == tile],
                         'cities': [a for a in native['bases'] if [a['x'], a['y']] == tile]})
        require(data == {'source': identity + '.private.json', 'source_sha256': stage['source']['checkpoint_sha256'],
                         'direct_source': identity + '.fungicide-native.private.json',
                         'direct_sha256': stage['source']['fungicide-native_sha256'],
                         'native_turn': stage['native']['turn'], 'year': stage['year'], 'selected': stage['native_selection'],
                         'actor': actor, 'pair': pair}, 'Original movement audit stage linkage differs')
    for (_, before, after), data, spent in zip(MOTIONS, audit['trace_world_tile_changes_on_movement'], (3, 1, 2, 0, 0),
                                             strict=True):
        destination = [next(a['x'] for a in stages[after]['fungicidal_formers'] if a['runtime_id'] == 90),
                       next(a['y'] for a in stages[after]['fungicidal_formers'] if a['runtime_id'] == 90)]
        origin = validate_actor_move(at(before), at(after), destination, spent)
        differences = []
        for tile, old, new in zip(PAIR, pair_tiles(stages[before]), pair_tiles(stages[after]), strict=True):
            validate_occupancy_change(old, new, origin, destination)
            differences.append({'tile': tile, 'before': packing(old), 'after': packing(new)})
        require(data == {'before': AUDITED_STAGES.index(before), 'after': AUDITED_STAGES.index(after),
                         'differences': differences}, 'Original movement tile audit linkage differs')
    farm, road, tube = (pair_tiles(stages[i])[1] for i in (STEP, ROAD, COMPLETED))
    require((farm['items'], road['items'], tube['items']) == (0x20108402, 0x20108406, 0x2010840E)
            and road == farm | {'items': farm['items'] | 4}
            and tube == road | {'items': road['items'] | 8}, 'Original second Road or Mag Tube item differs')


def hive_queue(world):
    queue, = [q for q in world['queues'] if q['owner'] == 2 and q['tile'] == [14, 60]]
    return queue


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
                expected = str(count)
                ink = [[116, 156, 56]] if count else ink
                require(c['bounds'] == ([368, 175, 373, 184] if count else [367, 175, 374, 184]),
                        'Original Hive Sky numeral bounds differ')
            require(c.keys() == {'column', 'bounds', 'ocr', 'ink_rgb'}
                    and c['ocr'] == expected and c['ink_rgb'] == ink,
                    'Original whitelisted Satellite Summary counter differs')
            row('counter', c['ocr'], c['bounds'])
            counters[(owner, col)] = c
    return counters


def validate_hive(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'scope', 'actual_builds', 'original_survey_refs',
                             'native_intake_checkpoints', 'perihelion_new_recession_witness'}
            and audit['source_sha256'] == HIVE_SHA and audit['scope'] == (
                'one actual original longitudinal campaign. Original displayed orbit counts and direct native '
                'builder/stock/intakes kept distinct.'), 'Original opponent audit scope differs')
    for identity, prior in ((FIRST, 'MY3006'), (SECOND, 'MY3009'), (RECESSION, 'MY3009'),
                            ('MY3010', 'MY3009'), ('MY3011', 'MY3010')):
        current = stages[identity]['original_builders']
        (named,) = current['current_original_cities']
        city = named['city']
        native, = [b for b in at(identity)['native']['bases'] if (b['owner'], b['x'], b['y']) == (2, 14, 60)]
        require(current.keys() == {'current_original_cities', 'previous_settled_source', 'previous_settled_sha256',
                                    'previous_queue'}
                and current['previous_settled_source'] == source_stem(prior) + '.private.json'
                and current['previous_settled_sha256'] == stages[prior]['source']['checkpoint_sha256']
                and current['previous_queue'] == hive_queue(at(prior))
                and named['city_name'] == 'U.N. Headquarters' and 29 in named['facility_ids']
                and city.keys() == native.keys() and city['doctor_codes'] is None
                and all(city[k] == native[k] for k in city if k != 'doctor_codes'),
                'Original named builder city or prior queue differs')
    for identity, prior, data, stock, old_stock in zip(
        (FIRST, SECOND), ('MY3006', 'MY3009'), audit['actual_builds'], (0, 2), (84, 50), strict=True,
    ):
        stage = stages[identity]
        stock_now, stock_before = hive_queue(at(identity)), hive_queue(at(prior))
        require((stock_now['base_slot'], stock_now['project'], stock_now['minerals'],
                 stock_before['base_slot'], stock_before['project'], stock_before['minerals'])
                == (3, -65, stock, 3, -65, old_stock), 'Original Hive launch mineral boundary differs')
        require(data == {'name': identity + '.original-builders.private.json',
                         'sha256': stage['source']['original-builders_sha256'],
                         'measure': {'name': identity + '.ocr-lines.private.json',
                                     'sha256': stage['source']['ocr-lines_sha256']},
                         'native': stage['original_builders']['current_original_cities'][0],
                         'previous_minerals': old_stock, 'native_turn': stage['native']['turn'],
                         'original_ok': [511, 432], 'original_ok_bounds': NOTICE_OK},
                'Original measured Hive build audit differs')
    satellite = []
    for identity, count, data in zip(SURVEYS, (0, 1, 2, 2), audit['original_survey_refs'], strict=True):
        stage = stages[identity]
        view = stage['satellite_survey']
        counters = survey_counters(view, count)
        require(stage['paint'] == survey_paint(view)
                and data == {'name': identity + '.satellite-survey.private.json',
                             'sha256': stage['source']['satellite-survey_sha256'], 'count': str(count),
                             'count_bounds': counters[(2, SKY_COLUMN)]['bounds']}, 'Original Hive survey audit differs')
        satellite.append({key: value for key, value in counters.items() if key != (2, SKY_COLUMN)})
    require(all(rowset == satellite[0] for rowset in satellite), 'Other Satellite Summary cells changed')
    for identity, nutrients, data in zip((FIRST, 'MY3007', SECOND, RECESSION, 'MY3010', 'MY3011'),
                                         (57, 58, 58, 59, 59, 59), audit['native_intake_checkpoints'], strict=True):
        stage = stages[identity]
        rows = stage['intake_witness']['city_stored_intakes']
        builder, = [r['intake'] for r in rows if r['owner'] == 2 and r['tile'] == [14, 60]]
        gaia = [r['intake'] for r in rows if r['owner'] == 1]
        require(builder['nutrients'] == nutrients and [i['nutrients'] for i in gaia] == [21, 21]
                and data == {'name': source_stem(identity) + '.dust-cloud.private.json',
                             'sha256': stage['source']['dust-cloud_sha256'], 'week': stage['native']['turn'],
                             'builder': builder, 'gaia': gaia}, 'Original Hive intake audit differs')
    opening, *witnesses = audit['perihelion_new_recession_witness']
    require(opening == {'name': 'my2990.private.json',
                        'sha256': 'd829608341fac3e53bd5c6fa9baec2bb0ce4b09a9c2659a057e5922fd0f28ad7',
                        'turn': 890, 'neutral_units': 7}, 'Original prior perihelion scope differs')
    for identity, count, data in zip(('MY3009', RECESSION, 'MY3010', 'MY3011'), (14, 16, 13, 24), witnesses, strict=True):
        stage = stages[identity]
        require(sum(u['owner'] == 0 for u in at(identity)['native']['units']) == count
                and data == {'name': source_stem(identity) + '.private.json',
                             'sha256': stage['source']['checkpoint_sha256'], 'turn': stage['native']['turn'],
                             'neutral_units': count}, 'Original perihelion native census differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY3001']['world']
            and stages[FINAL]['world'] == stages['MY3011']['world'], 'Original campaign seam differs')
    for identity in ORDER:
        tiles = stages[identity]['scoped_tiles']
        require(len({(t['x'], t['y']) for t in tiles}) == len(tiles)
                and all(t.keys() == set(TILE_COLUMNS) and native_tile(t['x'], t['y']) for t in tiles),
                'Invalid original scoped terrain')
    for identity in DIRECT_STAGES:
        stage = stages[identity]
        require(len(stage['native_camera_words']) == 11 and len(stage['fungicidal_formers']) == 2
                and all((a['owner'], a['prototype_id'], a['home_base_id']) == (1, 70, 39)
                        and {k: v for k, v in a.items() if k != 'home_base_id'} in at(identity)['native']['units']
                        for a in stage['fungicidal_formers']), 'Original direct Former or home roster differs')
    source = stages[LOCATED]['source']
    require(stages[LOCATED]['secondary_mouse'] == {
        'viewport_point': [384, 144], 'tile': [0, 32], 'native_actor': 90, 'input': 'original secondary mouse button',
        'source_native': source['fungicide-native_sha256']}
        and 'secondary-mouse_sha256' in source, 'Original secondary mouse evidence differs')
    require(row('activate', 'ACTIVATE UNIT HERE A', [385, 205, 638, 225]) in stages[CONTEXT]['paint'],
            'Original Activate control differs')
    for identity, label in ((STEP, 'Moves: 1'), (TUBE_READY, 'Moves: 2'), (TUBE_NORTH, 'Moves: 2'),
                            (TUBE_SOUTH, 'Moves: 2')):
        require(any((p['label'], p['bounds']) == (label, [15, 698, 61, 707]) for p in stages[identity]['paint']),
                'Original movement HUD differs')
    for identity in INTAKE_ORDER:
        validate_dust_readback(stages[identity]['intake_witness'], at(identity))
    for identity in PROJECT_ORDER:
        data = stages[identity]['project_readback']
        queues = data['city_queues_and_names']
        require(data['original_catalogue_labels'] == PROJECT_LABELS and data['project_id'] == 93
                and data['project_location_slot'] == 26 and len(queues) == 4
                and all(queue_fields(q) in at(identity)['queues'] for q in queues)
                and any(q['base_slot'] == 26 and q['owner'] == 2 and q['tile'] == [17, 13] for q in queues),
                'Original Society Grid project location or queues differ')
    for identity, bounds in ((FIRST, NOTICE_OK), (SECOND, NOTICE_OK), (RECESSION, NOTICE_OK), (AWARD, AWARD_OK)):
        stage = stages[identity]
        require(any(p['id'] == 'ok' and p['label'] == 'OK' and p['bounds'] == bounds
                    and SHA256.fullmatch(p['crop_rgb_sha256']) for p in stage['paint'])
                and {'control_source_sha256', 'control_frame_sha256'} <= stage['source'].keys(),
                'Original acknowledgment provenance or bounds differ')
    for identity in (FIRST, SECOND):
        require(row('notice-line-0', BUILD_TITLE, [382, 289, 764, 314]) in stages[identity]['paint'],
                'Original Hive build paint differs')
    require(row('notice-line-0', 'Hercules has receded from perihelion. Native life activity should',
                [389, 293, 832, 308]) in stages[RECESSION]['paint']
            and row('notice-line-8', 'Hovertank (3}', [257, 474, 336, 488]) in stages[AWARD]['paint']
            and row('notice-line-9', 'Algorithmic Enhancement', [256, 491, 404, 505]) in stages[AWARD]['paint']
            and row('card-2', None, [421, 206, 600, 587]) in stages[CHOOSER]['paint']
            and {(p['label'], tuple(p['bounds'])) for p in stages[CHOOSER]['paint'] if p['id'].startswith('industrial-name-')}
            == {('Industrial', (470, 216, 542, 231)), ('Nanorobotics', (456, 240, 561, 255))},
            'Original recession, award, or research text differs')
    for identity, target, labs in ((SELECTED, 73, 6), ('MY3009', 73, 6), (FINAL, 73, 24)):
        gaian = at(identity)['native']['players'][0]
        require(42 in gaian['owned_tech_ids'] and (gaian['research_target'], gaian['research_accumulated']) == (target, labs),
                'Original Gaian research phase differs')
    for _, identity, canonical in TURN_COMPARISONS:
        stage = stages[identity]
        measures = [p for p in stage['paint'] if p['id'] == 'turn-complete']
        if measures:
            button, = measures
            require(stage['source']['control_frame_sha256'] == stages[canonical]['source']['frame_sha256']
                    and SHA256.fullmatch(button['crop_rgb_sha256'])
                    and {k: v for k, v in button.items() if k != 'crop_rgb_sha256'} in stages[canonical]['paint'],
                    'Original Turn Complete paint comparison differs')
        else:
            require('control_frame_sha256' not in stage['source'],
                    'Original Turn Complete comparison lacks its paint row')
    final = at(FINAL)
    require([(a['runtime_id'], a['x'], a['y'], a['home_base_id']) for a in stages[FINAL]['fungicidal_formers']]
            == [(88, 0, 34, 39), (99, 0, 38, 39)]
            and [t['items'] & 0xC for t in pair_tiles(stages[FINAL])] == [0xC, 0xC]
            and [sum(a['owner'] == owner for a in final['native']['units']) for owner in range(8)]
            == [24, 12, 255, 0, 0, 0, 0, 0]
            and (final['native']['players'][1]['research_target'], final['native']['players'][1]['research_accumulated'])
            == (88, 2424), 'Original final tubes, census or Hive research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T910 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T910 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
