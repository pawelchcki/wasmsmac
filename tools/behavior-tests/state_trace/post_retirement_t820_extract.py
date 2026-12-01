"""Project and validate the owner-sealed original Crossfire T810–T820 continuation."""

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

MANIFEST_SHA = '46394aca5c4735dfa0e8a62077f7f38cd7a352f9021e09e5884b5edd489eb292'
FOLLOW_ON_SHA = 'f92ce0c81e599a179c8a059cc943857f4f247e690980352e9b6cfd8f87b13f5d'
AUDIT_SHA = '29b44de3119e8f719f0db208c20381abc76984e0e1f91dd04d49ced6e83fb0d0'
BASE_RECORD_SHA = 'b22b1471329de01472faea2276594e7158e81c3838ed105d2d1fe070bb04d413'
START = 'campaign-my2911-t810-verified-map'
CAPITAL_MAP = 'campaign-my2911-orbit-production-capital-map'
CAPITAL = 'campaign-my2911-orbit-production-capital-open'
PICKER = 'campaign-my2911-orbit-production-picker'
FOCUS = 'campaign-my2911-orbit-production-aerospace-focused'
QUEUED = 'campaign-my2911-orbit-production-aerospace-queued'
RETURN = 'campaign-my2911-orbit-production-aerospace-map-return'
AWARD = 'campaign-my2921-advanced-spaceflight-award'
CHOOSER = 'campaign-my2921-after-advanced-spaceflight'
SELECTED = 'campaign-my2921-silksteel-alloys-selected'
FINAL = 'campaign-my2921-t820-verified-map'
NAMED = {
    START: (811, 0, 168),
    CAPITAL_MAP: (811, 0, 168),
    CAPITAL: (811, 0, 168),
    PICKER: (811, 1, 168),
    FOCUS: (811, 1, 168),
    QUEUED: (811, 0, 168),
    RETURN: (811, 0, 168),
    AWARD: (821, 1, 191),
    CHOOSER: (821, 1, 191),
    SELECTED: (821, 0, 191),
    FINAL: (821, 0, 191),
}
SETTLED_COUNTS = (168, 171, 173, 176, 171, 173, 177, 181, 181, 185, 191)
ORDER = ('MY2911', START, CAPITAL_MAP, CAPITAL, PICKER, FOCUS, QUEUED, RETURN,
         *(f'MY{y}' for y in range(2912, 2921)), AWARD, CHOOSER, SELECTED, 'MY2921', FINAL)
LINKS = ((2426, PICKER, 'aerospace-card'), (2427, FOCUS, 'ok'), (2450, AWARD, 'ok'),
         (2451, CHOOSER, 'card-1'))
LABELS = {'11': 'Silksteel Alloys', '66': 'Advanced Spaceflight', '88': 'Transcendent Thought'}
CARD_BOUNDS = [716, 393, 848, 498]
OK_BOUNDS = [512, 505, 612, 525]
AWARD_OK = [252, 649, 772, 669]
CHOICE = {'id': 29, 'label': 'Aerospace Complex', 'details': ['55 turns', '+2 Morale:Air']}
AUDIT_NAME = 'campaign-my2919-observer-projection-audit.private.json'
INTERRUPTION = 'campaign-my2919-observer-population-interruption'
AUDIT_SCOPE = 'single actual original campaign, one explicit derived worker-count omission'
AUDIT_YEARS = ('MY2918', 'MY2919', 'MY2920', 'MY2921')
CITY_FIELDS = ('population', 'specialists', 'worked_mask', 'workers')
PICKER_LABELS = (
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
)
AUDIT_SOURCE_HASHES = {
    'my2918.private.json': '2a90d81faec3bd967be29d2454fa53f57855d25b9f63dfc13e90105f471750b6',
    'my2919.private.json': 'f8453d97e8d009e95dca85f40a79cd6bca1f1157386c7cd417db2579d06a1d41',
    'my2920.private.json': '4a7d7e4c533f68f2e78ab6d9b5d49e53b46fc012f90e9e0d60d8793e6e5b5f97',
    'my2921.private.json': 'f8394bd865607f8998a75abbe55b4de685b171dddefe8de3b5b54b91b485975c',
    'save-820.private.json': 'c1a53ff65329fc425634185d6abe2a8e57229db839c2c0c302b4eddfab70775e',
    'campaign-my2919-observer-recovery-probe.private.json': '21af1304580ba977d90447b830d93349f6aeb0a2477ec671bf2f300ed8441ef5',
    'campaign-my2919-observer-sidecar-handoff.private.json': '7b6d8916f98ae618dd3797e4f03d7d3e5663f611c513e35ecda7bf739e01a5e8',
}
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (810, 811, 2911, 238540, '5912eead4e9bb76d3d1f345ed9b920b073a8b70fcebb355e84aabc786c4c3a7f'),
    (820, 821, 2921, 239736, '8270b64cc2eb11894356a82b5131545a7fe19db29cf6b7815a07e716be413ca0'),
)
INPUTS = [
    {'index': 2424, 'action': 'click', 'point': [384, 288], 'native_year': 2911},
    {'index': 2425, 'action': 'click', 'point': [187, 724], 'native_year': 2911},
    {'index': 2426, 'action': 'click', 'point': [782, 445], 'native_year': 2911},
    {'index': 2427, 'action': 'click', 'point': [561, 515], 'native_year': 2911},
    {'index': 2428, 'action': 'key', 'key': 'Escape', 'native_year': 2911},
    {'index': 2450, 'action': 'click', 'point': [512, 658], 'native_year': 2921},
    {'index': 2451, 'action': 'click', 'point': [510, 278], 'native_year': 2921},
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
            'Expected an owner-only T820 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 79
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T820 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-820.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T820 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2911, 2922)}, 'Unexpected T820 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in (PICKER, FOCUS):
        picker = witness(identity, 'native-picker')
        card = witness(identity, 'aerospace-card')
        source = stages[identity]['source']
        require(picker['checkpoint_sha256'] == source['checkpoint_sha256']
                and card['native_picker_sha256'] == source['native-picker_sha256']
                and card['native_choice'] == picker['native_options'][card['card_index']]
                and card['picker_measured_controls'] == picker['measured_controls']
                and card['card_point'] == [782, 445], 'Original picker and card receipts differ')
        stages[identity]['picker'] = {key: picker[key] for key in (
            'native_turn', 'city_slot', 'city_tile', 'owner', 'selected_index', 'first_index', 'visible',
            'authored_index', 'authored_visible', 'authored', 'native_options')}
        label, bounds = card['measured_label']
        stages[identity]['paint'] = [
            row('aerospace-card', label, card['painted_control']) | {'selected': card['selected']},
            row('aerospace-title', label, bounds),
            row('ok', 'OK', picker['measured_controls']['ok']),
            row('cancel', 'Cancel', picker['measured_controls']['cancel']),
        ]
        require(card['card_index'] == 19, 'Original Aerospace Complex index differs')

    for identity in (QUEUED, FINAL):
        city = witness(identity, 'late-gaian-city')
        current, state = stages[identity], raw[identity]
        require(city['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (city['native_turn'], city['year']) == (current['native']['turn'], current['year'])
                and city['base'] in state['native']['bases']
                and city['faction_energy'] == {key: rel['energy'] for key, rel in
                                              state['all_faction_diplomacy']['relationships'].items()},
                'Original Gaian city source differs')
        current['city_witness'] = {key: city[key] for key in ('base', 'installed_facility_ids', 'labels', 'faction_energy')}

    start = witness(START, 'fungicide-native', frame_key='source_frame_sha256')
    source = stages[START]['source']
    require(start['source_checkpoint_sha256'] == source['checkpoint_sha256']
            and start['executable_sha256'] == executable and start['selection'] == raw[START]['active_selection']
            and (start['native_turn'], start['year']) == (811, 2911)
            and start['all_faction_slots'] == list(range(1, 8)), 'Original T810 seam receipt differs')
    tiles = [location['native_terrain'] for location in start['route_terrain_and_occupants']]
    require(all(t == tile_at(raw[START], [t['x'], t['y']]) for t in tiles), 'Original seam terrain differs')
    stages[START].update(native_selection=start['selection'], scoped_tiles=tiles,
                         native_camera_words=start['camera_words'], fungicidal_formers=start['fungicidal_formers'])

    audit = sealed(AUDIT_NAME)
    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA and audit['scope'] == AUDIT_SCOPE
            and audit['stock_native_guard_unchanged'] is True
            and audit['exact_308_record_sha256'] == BASE_RECORD_SHA
            and audit['source_sha256_by_filename'] == AUDIT_SOURCE_HASHES
            and audit['original_turn_inputs'] == [2918, 2919, 2920], 'Original worker projection audit differs')
    for name, digest in AUDIT_SOURCE_HASHES.items():
        require(files[name]['sha256'] == digest, 'Original worker projection audit link differs')
        sealed(name)
    readback_name = INTERRUPTION + '.readback.private.json'
    readback = sealed(readback_name)
    frame_name = INTERRUPTION + '.png'
    sealed(frame_name, binary=True)
    require(readback['frame_sha256'] == files[frame_name]['sha256']
            and readback['original_executable_sha256'] == executable, 'Original interruption provenance differs')
    audited = [audit_city(raw[identity]['native']) for identity in AUDIT_YEARS]
    require(audit['raw_state_checkpoints'] == audited
            and {key: audit['save'][key] for key in SAVE_FIELDS} == dict(zip(SAVE_FIELDS, SAVES[1], strict=True)),
            'Original worker audit checkpoint or save differs')
    stages['MY2919']['source']['projection_audit_sha256'] = AUDIT_SHA
    projection_audit = {
        'scope': AUDIT_SCOPE, 'source_sha256': AUDIT_SHA, 'exact_308_record_sha256': BASE_RECORD_SHA,
        'stock_native_guard_unchanged': True, 'source_sha256_by_filename': audit['source_sha256_by_filename'],
        'sample_source_sha256': files[readback_name]['sha256'], 'sample_frame_sha256': readback['frame_sha256'],
        'samples': readback['samples'], 'original_turn_inputs': audit['original_turn_inputs'],
        'raw_state_checkpoints': audited,
    }

    pending = witness(AWARD, 'ocr', stem='pending-2449')
    sealed('pending-2449.png', binary=True)
    require(files['pending-2449.png']['sha256'] == pending['frame_sha256']
            and [AWARD_OK, 'OK'] in pending['measured_controls'], 'Original research award OK differs')
    ocr = witness(AWARD, 'ocr-lines')
    require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original award viewport differs')
    stages[AWARD]['paint'] = [row(f'award-line-{i}', p['label'], p['bounds'])
                              for i, p in enumerate(ocr['lines']) if p['label'] not in {'>', 'Ml', '=', 'pT', 'OK'}]
    stages[AWARD]['paint'].append(row('ok', 'OK', AWARD_OK))
    cards = witness(CHOOSER, 'actual-cards')
    require(cards['checkpoint_sha256'] == stages[CHOOSER]['source']['checkpoint_sha256']
            and cards['viewport'] == COORDINATES['viewport_size']
            and [card['column'] for card in cards['first_card_row']] == [0, 1, 2], 'Original research chooser differs')
    caption = cards['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in cards['first_card_row']:
        key = f"card-{card['column']}"
        (title,) = card['title_rows']
        paint.extend([row(key, title['painted_label'], card['card_bounds']),
                      row(key + '-title', title['painted_label'], title['bounds'])])
    stages[CHOOSER]['paint'] = paint

    supercollider = witness('MY2921', 'supercollider-campaign', stem='my2921')
    require(supercollider['checkpoint_sha256'] == stages['MY2921']['source']['checkpoint_sha256']
            and (supercollider['native_turn'], supercollider['year']) == (821, 2921)
            and all(q in raw['MY2921']['queues'] for q in supercollider['project_city_queues']),
            'Original Supercollider source differs')
    stages['MY2921']['supercollider'] = {key: supercollider[key] for key in (
        'project_name', 'project_location_slot', 'raw_location_slots', 'project_city_queues')}

    research_name = 'research-observed-my2911-my2921.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2911, 2921)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2911, 2922)), 'Original annual research differs')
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
           'projection_audit': projection_audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T820 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'projection_audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T820 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T820 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T820 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = ((int(identity[2:]) - 2100, 0, SETTLED_COUNTS[int(identity[2:]) - 2911])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (46, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T820 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T820 element')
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


    validate_projection_audit(stages, worlds, doc['projection_audit'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2921, '1', 66)], 'Original annual research projection differs')


def audit_city(native):
    (city,) = [c for c in native['bases'] if c['runtime_id'] == 19]
    require((city['owner'], city['x'], city['y']) == (2, 31, 5), 'Original audited city identity differs')
    return city


def validate_workers(native):
    """Permit only the exact n819 omission already present in the sidecar."""
    exceptions = []
    for city in native['bases']:
        workers = city['workers']
        key = (city['runtime_id'], city['owner'], city['x'], city['y'])
        if native['turn'] == 819 and key == (19, 2, 31, 5):
            require(tuple(city[f] for f in CITY_FIELDS) == (4, 5, 1041, None),
                    'Original n819 derived worker omission differs')
            exceptions.append(key)
        else:
            require(type(workers) is int and workers >= 0 and workers == city['population'] - city['specialists'],
                    'Unexpected unsupported derived worker field')
    require(len(exceptions) == int(native['turn'] == 819), 'Original n819 worker omission is missing or duplicated')


def validate_projection_audit(stages, worlds, audit):
    require(audit.keys() == {'scope', 'source_sha256', 'exact_308_record_sha256', 'stock_native_guard_unchanged',
                             'source_sha256_by_filename', 'sample_source_sha256', 'sample_frame_sha256',
                             'samples', 'original_turn_inputs', 'raw_state_checkpoints'}
            and audit['scope'] == AUDIT_SCOPE and audit['source_sha256'] == AUDIT_SHA
            and audit['exact_308_record_sha256'] == BASE_RECORD_SHA
            and audit['stock_native_guard_unchanged'] is True
            and audit['source_sha256_by_filename'] == AUDIT_SOURCE_HASHES
            and audit['sample_source_sha256'] == 'd5e858e6dbbfdce2d50410eaa580b5b524841c1d12f3f674021d84748093faaf'
            and audit['sample_frame_sha256'] == '5ae0d863c498e1cdfbcd6c13ded77afcff4b28024525cab22c0e5858cacbef0c'
            and audit['original_turn_inputs'] == [2918, 2919, 2920], 'Normalized worker audit provenance differs')
    require(stages['MY2919']['source']['projection_audit_sha256'] == AUDIT_SHA,
            'Original n819 projection audit link differs')
    rows = []
    for identity in AUDIT_YEARS:
        stage = stages[identity]
        require(stage['source']['checkpoint_sha256'] == AUDIT_SOURCE_HASHES[identity.lower() + '.private.json'],
                'Normalized worker audit stage hash differs')
        rows.append(audit_city(worlds[stage['world']]['native']))
    require(audit['raw_state_checkpoints'] == rows
            and [tuple(city[k] for k in CITY_FIELDS) for city in rows] == [
                (7, 2, 33821, 5), (4, 5, 1041, None), (3, 0, 29, 3), (3, 0, 29, 3)],
            'Original worker audit rows differ')
    sample = {'turn': 819, 'base_count': 46, 'violations': [
        {'slot': 19, 'tile': [31, 5], 'owner': 2, 'population': 4, 'specialists': 5, 'worked_mask': 1041}]}
    require(audit['samples'] == [sample] * 3, 'Original repeated worker readback differs')


def validate_picker(picker, index):
    require((picker['native_turn'], picker['city_slot'], picker['city_tile'], picker['owner'],
             picker['selected_index'], picker['first_index'], picker['visible']) == (811, 44, [0, 38], 1, index, 0, 20)
            and tuple(entry['label'] for entry in picker['native_options']) == PICKER_LABELS
            and all(entry.keys() == {'id', 'label', 'details'} and type(entry['id']) is int
                    and isinstance(entry['details'], list) and all(isinstance(d, str) for d in entry['details'])
                    for entry in picker['native_options'])
            and picker['native_options'][19] == CHOICE
            and picker['authored_index'] == 5 and picker['authored_visible'] is True
            and picker['authored'] == picker['native_options'][5], 'Original capital picker inventory differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    for identity in (START, CAPITAL_MAP, CAPITAL, PICKER, FOCUS):
        require(stages[identity]['world'] == stages['MY2911']['world'], 'Original pre-queue native world differs')
    for identity in (SELECTED, FINAL):
        require(stages[identity]['world'] == stages['MY2921']['world'], 'Original final native world differs')
    for identity, index in ((PICKER, 5), (FOCUS, 19)):
        stage = stages[identity]
        validate_picker(stage['picker'], index)
        paint = {p['id']: p for p in stage['paint']}
        require(paint['aerospace-card'] == row('aerospace-card', 'AEROSPACE COMPLEX', CARD_BOUNDS)
                | {'selected': index == 19} and paint['ok'] == row('ok', 'OK', OK_BOUNDS),
                'Original Aerospace selection or picker OK differs')
    require(stages[PICKER]['picker']['native_options'] == stages[FOCUS]['picker']['native_options'],
            'Original picker inventory changed during focus')
    for identity, project, minerals, treasury in (
        (PICKER, 70, 9, 1012), (FOCUS, 70, 9, 1012), (QUEUED, -29, 9, 1012),
        (RETURN, -29, 9, 1012), (FINAL, -29, 19, 1052),
    ):
        world = at(identity)
        (capital,) = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [0, 38]]
        require((capital['base_slot'], capital['project'], capital['minerals'],
                 world['relationships']['player:1']['energy']) == (44, project, minerals, treasury),
                'Original capital queue or treasury differs')
        if identity in (QUEUED, FINAL):
            city = stages[identity]['city_witness']
            require(city['installed_facility_ids'] == [1, 3, 4, 6, 7]
                    and city['base'] in world['native']['bases'] and city['base']['runtime_id'] == 44
                    and city['faction_energy'] == {key: rel['energy'] for key, rel in world['relationships'].items()},
                    'Original capital facility or city witness differs')
    start = stages[START]
    require(start['native_selection'] == {'mode': 0, 'selected_native_slot': -1}
            and len(start['native_camera_words']) == 11
            and [(a['runtime_id'], a['prototype_id'], a['x'], a['y'], a['home_base_id'])
                 for a in start['fungicidal_formers']] == [(136, 70, 0, 32, 44), (155, 70, 0, 38, 44)]
            and all({k: v for k, v in a.items() if k != 'home_base_id'} in at(START)['native']['units']
                    for a in start['fungicidal_formers'])
            and all(t.keys() == set(TILE_COLUMNS) and native_tile(t['x'], t['y']) for t in start['scoped_tiles']),
            'Original T810 seam actor or terrain differs')
    for identity, owns, target, labs in (
        ('MY2920', False, 66, 141), (AWARD, True, -1, 143), (CHOOSER, True, -1, 143),
        (SELECTED, True, 11, 4), (FINAL, True, 11, 4),
    ):
        player = at(identity)['native']['players'][0]
        require((66 in player['owned_tech_ids'], player['research_target'], player['research_accumulated'])
                == (owns, target, labs), 'Original human research stage differs')
    require(row('ok', 'OK', AWARD_OK) in stages[AWARD]['paint']
            and ('Orbital Power Transmitter', [257, 372, 404, 383])
            in [(p['label'], p['bounds']) for p in stages[AWARD]['paint']]
            and row('card-1', 'SILKSTEEL ALLOYS', [352, 158, 668, 636]) in stages[CHOOSER]['paint'],
            'Original award or selected research geometry differs')
    hive = at(FINAL)['native']['players'][1]
    require((hive['research_target'], hive['research_accumulated']) == (88, 2232), 'Original final Hive research differs')
    project = stages['MY2921']['supercollider']
    require(project['project_location_slot'] == project['raw_location_slots'][12] == 8
            and project['project_city_queues'] == [q for q in at(FINAL)['queues'] if q['base_slot'] == 8]
            and project['project_city_queues'] == [
                {'base_slot': 8, 'owner': 2, 'tile': [31, 1], 'project': 179, 'waiting': [], 'minerals': 81}],
            'Original Supercollider readback differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T820 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T820 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
