"""Project and validate the owner-sealed original Crossfire T820–T830 continuation."""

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
from state_trace.post_retirement_t730_extract import cropped_ok
from state_trace.post_retirement_t820_extract import AUDIT_SHA as PREVIOUS_WORKER_AUDIT_SHA

MANIFEST_SHA = '92fd18f0e1bad0d188b7901d35f1db1c36031bb0096f9480380c281c90788f05'
FOLLOW_ON_SHA = '4682c746d699618f9f7677851ae222a48a6383de0ecf53ce1a37e1ef786d4031'
START = 'campaign-my2921-t820-verified-map'
OAK_LOCATED = 'campaign-my2921-orbit-oak-located'
OAK_OPEN = 'campaign-my2921-orbit-oak-open'
OAK_PICKER = 'campaign-my2921-orbit-oak-picker'
OAK_CANCEL = 'campaign-my2921-orbit-oak-picker-cancelled'
CAPITAL_LOCATED = 'campaign-my2921-orbit-capital-located'
CAPITAL_OPEN = 'campaign-my2921-orbit-capital-open'
CAPITAL_PICKER = 'campaign-my2921-orbit-capital-picker'
CAPITAL_CANCEL = 'campaign-my2921-orbit-capital-picker-cancelled'
RETURN = 'campaign-my2921-orbit-both-catalogues-map-return'
REFINERY = 'campaign-my2922-hive-living-refinery-authorization'
RECESSION = 'campaign-my2930-hercules-perihelion-recession'
FINAL = 'campaign-my2931-t830-verified-map'
NAMED = {
    START: (821, 0, 46, 191),
    OAK_LOCATED: (821, 0, 46, 191),
    OAK_OPEN: (821, 0, 46, 191),
    OAK_PICKER: (821, 1, 46, 191),
    OAK_CANCEL: (821, 0, 46, 191),
    CAPITAL_LOCATED: (821, 0, 46, 191),
    CAPITAL_OPEN: (821, 0, 46, 191),
    CAPITAL_PICKER: (821, 1, 46, 191),
    CAPITAL_CANCEL: (821, 0, 46, 191),
    RETURN: (821, 0, 46, 191),
    REFINERY: (821, 1, 46, 193),
    RECESSION: (830, 1, 45, 190),
    FINAL: (831, 0, 45, 184),
}
SETTLED_COUNTS = ((46, 191), (46, 189), (46, 192), (46, 195), (46, 191), (46, 188), (46, 187), (46, 188), (45, 186), (45, 185), (45, 184))
ORDER = ('MY2921', START, OAK_LOCATED, OAK_OPEN, OAK_PICKER, OAK_CANCEL, CAPITAL_LOCATED,
         CAPITAL_OPEN, CAPITAL_PICKER, CAPITAL_CANCEL, RETURN, REFINERY,
         *(f'MY{y}' for y in range(2922, 2930)), RECESSION, 'MY2930', 'MY2931', FINAL)
LINKS = ((2458, OAK_PICKER, 'cancel'), (2463, CAPITAL_PICKER, 'cancel'), (2467, REFINERY, 'ok'),
         (2485, RECESSION, 'ok'))
LABELS = {'11': 'Silksteel Alloys', '66': 'Advanced Spaceflight', '88': 'Transcendent Thought'}
CANCEL_BOUNDS = [615, 505, 715, 525]
OK_BOUNDS = [182, 422, 840, 442]
REFINERY_REPORT = 'NETFLASH! CHAIRMAN YANG OF THE HIVE HAS AUTHORIZED A SECRET PROJECT, CODENAMED "THE LIVING REFINERY”.'
RECESSION_REPORT = 'HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD RETURN TO NORMAL LEVELS.'
HANDOFF_STEM = 'campaign-my2921-observer-standard-restored'
CATALOGUE_NAME = 'campaign-my2921-orbit-catalogue-audit.private.json'
WINDOW_NAME = 'campaign-my2930-perihelion-window-audit.private.json'
HANDOFF_SHA = '7d2ffbfa056d5d64b76e2d90a870d56c06970c7a6a9f72880198a8acf5c342a1'
CATALOGUE_SHA = '2d40a97b42ba54fd0c60c83b9e032ae04f23ed86ac1b7539003bdf08bac3c759'
WINDOW_SHA = '60aa664b63fe3600a3d154192c498bbb3699e57674bb738dc58b8c1cac4809c5'
OAK_PICKER_LABELS = (
    'Laser Infantry',
    'Laser Needlejet',
    'Recon Speeder',
    'Scout Patrol',
    'Colony Pod',
    'Fungicidal Fusion Formers',
    'Supply Crawler',
    'Fusion Speeder Probe Team',
    'Probe Team',
    '(Relocate) Headquarters',
    "Children's Creche",
    'Perimeter Defense',
    'Energy Bank',
    'Network Node',
    'Hologram Theatre',
    'Tree Farm',
    'Fusion Lab',
    'Research Hospital',
    'Punishment Sphere',
    'Hab Complex',
    'Pressure Dome',
    'Command Center',
    'Aerospace Complex',
    'Covert Ops Center',
    'Stockpile Energy',
    "The Citizens' Defense Force",
    'The Living Refinery',
)
CAPITAL_PICKER_LABELS = (
    'Laser Infantry',
    'Laser Needlejet',
    'Recon Speeder',
    'Scout Patrol',
    'Colony Pod',
    'Fungicidal Fusion Formers',
    'Supply Crawler',
    'Fusion Speeder Probe Team',
    'Probe Team',
    "Children's Creche",
    'Network Node',
    'Hologram Theatre',
    'Tree Farm',
    'Fusion Lab',
    'Research Hospital',
    'Punishment Sphere',
    'Hab Complex',
    'Pressure Dome',
    'Command Center',
    'Aerospace Complex',
    'Covert Ops Center',
    'Stockpile Energy',
    "The Citizens' Defense Force",
    'The Living Refinery',
)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (820, 821, 2921, 239736, '8270b64cc2eb11894356a82b5131545a7fe19db29cf6b7815a07e716be413ca0'),
    (830, 831, 2931, 239072, 'f007b849c6f13b2ae69ffb8d63bc7a49e8013c5fffdae6fc205911019a6f0df5'),
)
INPUTS = [
    {'index': 2455, 'action': 'click', 'point': [800, 657], 'native_year': 2921},
    {'index': 2456, 'action': 'click', 'point': [576, 288], 'native_year': 2921},
    {'index': 2457, 'action': 'click', 'point': [187, 724], 'native_year': 2921},
    {'index': 2458, 'action': 'click', 'point': [665, 515], 'native_year': 2921},
    {'index': 2459, 'action': 'key', 'key': 'Escape', 'native_year': 2921},
    {'index': 2460, 'action': 'click', 'point': [800, 657], 'native_year': 2921},
    {'index': 2461, 'action': 'click', 'point': [384, 288], 'native_year': 2921},
    {'index': 2462, 'action': 'click', 'point': [187, 724], 'native_year': 2921},
    {'index': 2463, 'action': 'click', 'point': [665, 515], 'native_year': 2921},
    {'index': 2464, 'action': 'key', 'key': 'Escape', 'native_year': 2921},
    {'index': 2467, 'action': 'click', 'point': [511, 432], 'native_year': 2922},
    {'index': 2485, 'action': 'click', 'point': [511, 432], 'native_year': 2930},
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
            'Expected an owner-only T830 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 79
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T830 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-830.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T830 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2921, 2932)}, 'Unexpected T830 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in (OAK_LOCATED, CAPITAL_LOCATED):
        current, state = stages[identity], raw[identity]
        data = witness(identity, 'colony-route')
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (821, 2921)
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA
                and data['selection'] == state['active_selection'] and data['viewport_size'] == [1024, 768]
                and all(t == tile_at(state, [t['x'], t['y']]) for t in data['native_tiles']),
                'Original city route source differs')
        current.update(native_selection=data['selection'], scoped_tiles=data['native_tiles'], paint=data['paint'],
                       native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                      for key, value in data['camera'].items()})

    for identity in (OAK_PICKER, CAPITAL_PICKER):
        data = witness(identity, 'native-picker')
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256'],
                'Original picker checkpoint differs')
        current['picker'] = {key: data[key] for key in ('native_turn', 'city_slot', 'city_tile', 'owner',
                             'selected_index', 'first_index', 'visible', 'orbital_and_aerospace_entries', 'native_options')}
        current['paint'] = [row('ok', 'OK', data['measured_controls']['ok']),
                            row('cancel', 'Cancel', data['measured_controls']['cancel'])]
        for entry in data['orbital_and_aerospace_entries']:
            if entry['paint'] is not None:
                paint = entry['paint']
                current['paint'].extend([
                    row('aerospace-card', entry['option']['label'], paint['card']) | {'focused': paint['focused']},
                    row('aerospace-title', entry['option']['label'], paint['title_extent']),
                ])

    for identity in (REFINERY, 'MY2931'):
        data = witness(identity, 'native-secret-project', stem='my2931' if identity == 'MY2931' else None)
        current = stages[identity]
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['session_sha256'] == SESSION_SHA
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['project_city_queues'] == [q for q in raw[identity]['queues'] if q['project'] == -93],
                'Original Living Refinery source differs')
        current['secret_project'] = {key: data[key] for key in (
            'native_name', 'project_id', 'project_location_slot', 'project_city_queues')}

    for identity, pending_number, report in ((REFINERY, 2466, REFINERY_REPORT), (RECESSION, 2484, RECESSION_REPORT)):
        current = stages[identity]
        pending_name = f'pending-{pending_number}.ocr.private.json'
        pending_frame = f'pending-{pending_number}.png'
        pending = sealed(pending_name)
        require(pending['frame_sha256'] == files[pending_frame]['sha256']
                and [OK_BOUNDS, 'OK'] in pending['measured_controls'], 'Measured original OK differs')
        (bounds,) = [bounds for bounds, text in pending['blocks'] if report in text]
        digest = cropped_ok(sealed(identity + '.png', binary=True), sealed(pending_frame, binary=True), OK_BOUNDS)
        current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                 control_frame_sha256=files[pending_frame]['sha256'])
        current['paint'] = [row('ok', 'OK', OK_BOUNDS) | {'crop_rgb_sha256': digest}]
        current['pending_report'] = row('report', report, bounds) | {
            'measurement': 'pending OCR block excerpt', 'coordinate_space': COORDINATES['paint'],
            'frame_sha256': pending['frame_sha256'],
        }
    recession = witness(RECESSION, 'ocr-lines')
    require(recession['size'] == [1024, 768] and recession['space'] == COORDINATES['paint'],
            'Original recession OCR viewport differs')
    stages[RECESSION]['paint'].extend(row(f'notice-line-{i}', p['label'], p['bounds'])
                                      for i, p in enumerate(recession['lines']))

    for identity in (START, FINAL):
        city = witness(identity, 'late-gaian-city')
        current, state = stages[identity], raw[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (current['native']['turn'], current['year'])
                and city['base'] in state['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              state['all_faction_diplomacy']['relationships'].items()},
                'Original capital witness differs')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    handoff_name = HANDOFF_STEM + '.handoff.private.json'
    require(files[handoff_name]['sha256'] == HANDOFF_SHA and files[CATALOGUE_NAME]['sha256'] == CATALOGUE_SHA
            and files[WINDOW_NAME]['sha256'] == WINDOW_SHA, 'Unexpected sealed T830 audit source')
    handoff = sealed(handoff_name)
    handoff_frame = HANDOFF_STEM + '.png'
    sealed(handoff_frame, binary=True)
    require(handoff['verified_live_frame_sha256'] == files[handoff_frame]['sha256'], 'Original handoff frame differs')
    catalogue = sealed(CATALOGUE_NAME)
    window = sealed(WINDOW_NAME)
    audits = {
        'strict_observer_handoff': {'source_sha256': HANDOFF_SHA, **handoff},
        'catalogue': {'source_sha256': CATALOGUE_SHA, **catalogue},
        'perihelion_window': {'source_sha256': WINDOW_SHA, **window},
    }

    research_name = 'research-observed-my2921-my2931.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2921, 2931)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2921, 2932)), 'Original annual research differs')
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
           'audits': audits,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T830 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audits', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T830 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T830 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T830 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2921])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T830 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T830 element')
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


    validate_audits(stages, worlds, doc['audits'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2921, '1', 66)], 'Original annual research projection differs')


def validate_picker(picker, identity):
    oak = identity == OAK_PICKER
    slot, tile, labels = (45, [4, 38], OAK_PICKER_LABELS) if oak else (44, [0, 38], CAPITAL_PICKER_LABELS)
    require((picker['native_turn'], picker['city_slot'], picker['city_tile'], picker['owner'],
             picker['selected_index'], picker['first_index'], picker['visible']) == (821, slot, tile, 1, 19, 0, 20)
            and tuple(entry['label'] for entry in picker['native_options']) == labels
            and all(entry.keys() == {'id', 'label', 'details'} and type(entry['id']) is int
                    and isinstance(entry['details'], list) and all(isinstance(d, str) for d in entry['details'])
                    for entry in picker['native_options']), 'Original picker inventory differs')
    index, turns = (22, '26 turns') if oak else (19, '45 turns')
    option = picker['native_options'][index]
    geometry = None if oak else {'card': [716, 393, 848, 498], 'title_extent': [723, 400, 838, 411], 'focused': True}
    require(option == {'id': 29, 'label': 'Aerospace Complex', 'details': [turns, '+2 Morale:Air']}
            and picker['orbital_and_aerospace_entries'] == [
                {'index': index, 'option': option, 'visible': not oak, 'paint': geometry}],
            'Original Aerospace catalogue witness differs')


def hive_site(native):
    rows = [b for b in native['bases'] if (b['x'], b['y']) == (31, 5)]
    require(len(rows) <= 1, 'Duplicate original city at (31,5)')
    return rows[0] if rows else None


def neutral_count(world):
    return sum(u['owner'] == 0 for u in world['native']['units'])


def validate_audits(stages, worlds, audits):
    def at(identity):
        return worlds[stages[identity]['world']]

    handoff = audits['strict_observer_handoff']
    require(handoff.keys() == {'source_sha256', 'pinned_original_executable_sha256', 'original_campaign_source_sha256',
                               'standard_native_source_sha256', 'previous_world_sha256',
                               'specialist_boundary_audit_sha256', 'attachment_source_sha256',
                               'verified_live_frame_sha256', 'current_native_turn', 'pending',
                               'full_prior_world_exact', 'reader_is_original_native'}
            and all(SHA256.fullmatch(v) for key, v in handoff.items() if key.endswith('_sha256'))
            and handoff['source_sha256'] == HANDOFF_SHA
            and handoff['pinned_original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and handoff['previous_world_sha256'] == stages['MY2921']['source']['checkpoint_sha256']
            and handoff['specialist_boundary_audit_sha256'] == PREVIOUS_WORKER_AUDIT_SHA
            and handoff['original_campaign_source_sha256'] == (
                'e372999aa1c884b152d8918722c6567108bc5b4ae923ac2bc6aec5107b2e662f')
            and handoff['standard_native_source_sha256'] == (
                '655765074dd13a99634d4f1ca9b2130dff0743e4eea558cbf5c8ca07b349f955')
            and (handoff['current_native_turn'], handoff['pending'], handoff['full_prior_world_exact'],
                 handoff['reader_is_original_native']) == (821, None, True, True), 'Strict observer handoff differs')

    catalogue = audits['catalogue']
    require(catalogue.keys() == {'source_sha256', 'scope', 'year', 'native_turn', 'native_tech', 'per_city',
                                 'gaian_queues_before_after_agree', 'world_sources', 'base_differences'}
            and catalogue['source_sha256'] == CATALOGUE_SHA
            and (catalogue['year'], catalogue['native_turn'], catalogue['native_tech']) == (2921, 821, 66)
            and catalogue['scope'] == (
                'both live original human city native picker catalogues only, no orbital prerequisite or timing inferred')
            and catalogue['base_differences'] == [], 'Original catalogue audit differs')
    require(catalogue['world_sources'] == [
        {'source': name, 'sha256': stages[identity]['source']['checkpoint_sha256']}
        for identity, name in (('MY2921', 'my2921.private.json'), (RETURN, RETURN + '.private.json'))],
        'Original catalogue audit world links differ')
    expected = []
    for identity in (OAK_PICKER, CAPITAL_PICKER):
        stage = stages[identity]
        data = stage['picker']
        expected.append({'source': identity + '.native-picker.private.json', 'sha256': stage['source']['native-picker_sha256'],
                         'slot': data['city_slot'], 'tile': data['city_tile'], 'option_count': len(data['native_options']),
                         'actual_cancel': [665, 515], 'cancel_bounds': CANCEL_BOUNDS,
                         'orbital_and_aerospace': data['orbital_and_aerospace_entries']})
    require(catalogue['per_city'] == expected, 'Original catalogue audit picker links differ')
    for identity in ('MY2921', OAK_CANCEL, CAPITAL_CANCEL, RETURN):
        require([q for q in at(identity)['queues'] if q['owner'] == 1] == catalogue['gaian_queues_before_after_agree'],
                'Original cancelled picker changed a Gaian queue')
    require(at('MY2921')['native']['bases'] == at(RETURN)['native']['bases'], 'Original catalogue audit base rows differ')

    window = audits['perihelion_window']
    require(window.keys() == {'source_sha256', 'scope', 'notices', 'settled'}
            and window['source_sha256'] == WINDOW_SHA
            and window['scope'] == 'actual original notice pair and settled neutral count, no measurement of activity rate or event causality',
            'Original perihelion audit differs')
    early, late = window['notices']
    for notice in (early, late):
        require(notice.keys() == {'source', 'sha256', 'frame', 'frame_sha256', 'native_turn', 'neutral_count',
                                  'forecast', 'okay_bounds', 'okay_input'}
                and notice['okay_bounds'] == OK_BOUNDS and notice['okay_input'] == [511, 432]
                and all(SHA256.fullmatch(notice[k]) for k in ('sha256', 'frame_sha256')),
                'Original notice audit row differs')
    require((early['native_turn'], late['native_turn']) == (810, 830)
            and early['source'] == 'campaign-my2910-hercules-perihelion-notice.private.json'
            and early['frame'] == 'campaign-my2910-hercules-perihelion-notice.png'
            and early['sha256'] == '7664aea7e5f62b9571face880a6823e1de7f74b0698cf3bb5ea0a81c0b6397f0'
            and early['frame_sha256'] == '8349a660cf549239b1cefb403b33b98e4613ec78b970a5187669fb98ab9f0d4f'
            and early['neutral_count'] == 3
            and late['source'] == RECESSION + '.private.json' and late['frame'] == RECESSION + '.png'
            and late['sha256'] == stages[RECESSION]['source']['checkpoint_sha256']
            and late['frame_sha256'] == stages[RECESSION]['source']['frame_sha256']
            and late['neutral_count'] == neutral_count(at(RECESSION)) == 16,
            'Original perihelion notice source or native clock differs')
    require([r['native_turn'] for r in window['settled']] == list(range(809, 832)),
            'Original perihelion audit calendar differs')
    for record in window['settled']:
        year = record['native_turn'] + 2100
        require(record.keys() == {'native_turn', 'source', 'sha256', 'year', 'neutral_actor_count', 'hive_base_31_5'}
                and record['year'] == year and record['source'] == f'my{year}.private.json'
                and SHA256.fullmatch(record['sha256']), 'Original perihelion settled audit row differs')
        identity = f'MY{year}'
        if identity in stages:
            world = at(identity)
            require(record['sha256'] == stages[identity]['source']['checkpoint_sha256']
                    and record['neutral_actor_count'] == neutral_count(world)
                    and record['hive_base_31_5'] == hive_site(world['native']),
                    'Original perihelion settled audit native linkage differs')
    require([neutral_count(at(identity)) for identity in ('MY2929', RECESSION, 'MY2930', FINAL)] == [12, 16, 13, 11],
            'Original perihelion neutral census differs')


REFINERY_SCHEDULE = ((), ((8, (31, 1), 146),), ((8, (31, 1), 146),), (), (),
                     ((31, (17, 13), 115),), ((31, (17, 13), 166),), ((31, (17, 13), 130),),
                     ((30, (17, 13), 203),), ((30, (17, 13), 223),), ((30, (17, 13), 170),))


def refinery_queues(world):
    return tuple((q['base_slot'], tuple(q['tile']), q['minerals']) for q in world['queues']
                 if q['owner'] == 2 and q['project'] == -93)


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2921']['world']
            and stages[FINAL]['world'] == stages['MY2931']['world'], 'Original campaign seam differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    require(66 in at(START)['native']['players'][0]['owned_tech_ids'], 'Original picker technology prerequisite scope differs')
    for identity in (OAK_PICKER, CAPITAL_PICKER):
        validate_picker(stages[identity]['picker'], identity)
        require(row('cancel', 'Cancel', CANCEL_BOUNDS) in stages[identity]['paint'], 'Original Cancel bounds differ')
    for identity, report in ((REFINERY, REFINERY_REPORT), (RECESSION, RECESSION_REPORT)):
        current = stages[identity]
        require(current['pending_report'] == row('report', report, [174, 119, 850, 591]) | {
            'measurement': 'pending OCR block excerpt', 'coordinate_space': COORDINATES['paint'],
            'frame_sha256': current['source']['control_frame_sha256']}
            and any(p['id'] == 'ok' and p['label'] == 'OK' and p['bounds'] == OK_BOUNDS
                    and SHA256.fullmatch(p['crop_rgb_sha256']) for p in current['paint']),
                'Original named notice geometry or OCR differs')
    (prior_city,) = [q for q in at('MY2921')['queues'] if q['tile'] == [31, 1]]
    require((prior_city['base_slot'], prior_city['owner'], prior_city['project'], prior_city['minerals'])
            == (8, 2, 179, 81) and refinery_queues(at(REFINERY)) == ((8, (31, 1), 102),),
            'Original Living Refinery authorization boundary differs')
    require(tuple(refinery_queues(at(f'MY{year}')) for year in range(2921, 2932)) == REFINERY_SCHEDULE,
            'Original settled Living Refinery queue sequence differs')
    for identity in (REFINERY, 'MY2931'):
        project = stages[identity]['secret_project']
        require((project['native_name'], project['project_id'], project['project_location_slot'])
                == ('The Living Refinery', 93, -1) and project['project_city_queues']
                == [q for q in at(identity)['queues'] if q['project'] == -93],
                'Original Living Refinery installation readback differs')

    before, after = (at(identity)['native'] for identity in ('MY2928', 'MY2929'))
    prior = hive_site(before)
    require(prior is not None and (prior['runtime_id'], prior['owner'], prior['population'], prior['worked_mask'])
            == (19, 2, 1, 3) and hive_site(after) is None, 'Original Hive city census boundary differs')
    for native, slots in ((before, (44, 45)), (after, (43, 44))):
        require([(b['runtime_id'], b['x'], b['y']) for b in native['bases'] if b['owner'] == 1]
                == [(slots[0], 0, 38), (slots[1], 4, 38)], 'Original Gaian native slot compaction differs')
    final = at(FINAL)
    require([(q['base_slot'], q['tile'], q['project'], q['minerals']) for q in final['queues'] if q['owner'] == 1]
            == [(43, [0, 38], -29, 29), (44, [4, 38], -24, 48)]
            and final['relationships']['player:1']['energy'] == 1092
            and [(p['research_target'], p['research_accumulated']) for p in final['native']['players'][:2]]
            == [(11, 68), (88, 2672)], 'Original final queues, treasury or research differ')
    for identity in (START, FINAL):
        city = stages[identity]['city_witness']
        world = at(identity)
        require(city['installed_facility_ids'] == [1, 3, 4, 6, 7]
                and city['base'] in world['native']['bases']
                and (city['base']['owner'], city['base']['x'], city['base']['y']) == (1, 0, 38)
                and city['faction_energy'] == {key: rel['energy'] for key, rel in world['relationships'].items()},
                'Original capital facility or city witness differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T830 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T830 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
