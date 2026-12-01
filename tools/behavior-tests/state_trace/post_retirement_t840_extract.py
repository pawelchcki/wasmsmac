"""Project and validate the owner-sealed original Crossfire T830–T840 continuation."""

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
from state_trace.post_retirement_t730_extract import cropped_ok

MANIFEST_SHA = '7299e66ec18c34fd266cae1e1912d0e080f1e208fe165fdd6c996933dbbf43d0'
FOLLOW_ON_SHA = '5fe77844a13a9b7de9f322c9709e617af9703ae31de6c451f41df86955f06ecf'
START = 'campaign-my2931-t830-verified-map'
COMPLETION = 'campaign-my2940-hive-living-refinery-completion-notice'
ASTEROID = 'campaign-my2940-heros-waypoint-asteroid-notice'
FINAL = 'campaign-my2941-t840-verified-map'
NAMED = {
    START: (831, 0, 45, 184),
    COMPLETION: (839, 1, 45, 191),
    ASTEROID: (840, 1, 41, 182),
    FINAL: (841, 0, 41, 182),
}
SETTLED_COUNTS = ((45, 184), (45, 186), (45, 185), (45, 185), (45, 186), (45, 186), (45, 187), (45, 189), (45, 189), (41, 180), (41, 182))
PROJECT_ORDER = (*(f'MY{y}' for y in range(2931, 2940)), COMPLETION, ASTEROID, 'MY2940', 'MY2941')
ORDER = ('MY2931', START, *PROJECT_ORDER[1:], FINAL)
DUST_STAGES = (ASTEROID, 'MY2940', 'MY2941')
LINKS = ((2508, COMPLETION, 'ok'), (2510, ASTEROID, 'ok'))
LABELS = {'11': 'Silksteel Alloys', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
REFINERY_OK = [182, 488, 840, 508]
ASTEROID_OK = [182, 422, 840, 442]
REFINERY_TITLE = 'Society Grid (Hive) builds The Living Refinery.'
AUDIT_NAME = 'campaign-my2940-original-refinery-completion-and-asteroid-audit.private.json'
AUDIT_SHA = '8972aa7dcc78786207d377f9098df606f0caef9719e316ce1568a2b7ef004ec8'
HISTORICAL_NAME = 'my2741-native-city-names.private.json'
HISTORICAL_SHA = '76f611495b4b7a93b19dbbb92f75c8100bea46358eb77b8afe4141fec03eb6ef'
REMOVED_TILES = {(24, 28), (28, 28), (28, 32), (32, 28)}
QUEUE_FIELDS = ('base_slot', 'owner', 'tile', 'project', 'waiting', 'minerals')
CONTOURS = (
    (24, 28, 64, 92),
    (25, 27, 64, 89),
    (25, 29, 64, 82),
    (26, 26, 64, 95),
    (26, 28, 64, 77),
    (26, 30, 64, 89),
    (27, 25, 64, 94),
    (27, 27, 64, 77),
    (27, 29, 64, 60),
    (27, 31, 64, 93),
    (28, 24, 64, 99),
    (28, 26, 64, 63),
    (28, 28, 64, 72),
    (28, 30, 64, 65),
    (28, 32, 64, 99),
    (29, 25, 64, 97),
    (29, 27, 64, 68),
    (29, 29, 64, 70),
    (29, 31, 64, 95),
    (30, 26, 64, 90),
    (30, 28, 64, 60),
    (30, 30, 64, 98),
    (31, 27, 64, 82),
    (31, 29, 64, 90),
    (32, 28, 64, 98),
)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (830, 831, 2931, 239072, 'f007b849c6f13b2ae69ffb8d63bc7a49e8013c5fffdae6fc205911019a6f0df5'),
    (840, 841, 2941, 237768, 'f7ceef46888c0db80669ce63f047bc0d48e09df1673b75f625cef38d2b04a4a9'),
)
INPUTS = [
    {'index': 2508, 'action': 'click', 'point': [511, 498], 'native_year': 2940},
    {'index': 2510, 'action': 'click', 'point': [511, 432], 'native_year': 2940},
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
            'Expected an owner-only T840 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 68
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T840 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-840.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T840 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2931, 2942)}, 'Unexpected T840 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in PROJECT_ORDER:
        stem = source_stem(identity)
        current, state = stages[identity], raw[identity]
        data = witness(identity, 'living-refinery-and-aerospace', stem=stem, frame_key='source_frame_sha256')
        require(data['source_checkpoint'] == stem + '.private.json'
                and data['source_frame'] == frame_name(identity)
                and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['source_original_session_sha256'] == SESSION_SHA
                and (data['native_turn'], data['actual_year']) == (current['native']['turn'], current['year'])
                and data['original_catalogue_labels'] == PROJECT_LABELS
                and all(queue_fields(q) in state['queues'] for q in data['city_queues_and_names']),
                'Original direct project source differs')
        current['project_readback'] = {key: data[key] for key in (
            'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    for identity in DUST_STAGES:
        current = stages[identity]
        receipt = witness(identity, 'dust-cloud', stem=source_stem(identity))
        require(receipt['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (receipt['native_turn'], receipt['year']) == (current['native']['turn'], current['year']),
                'Original dust checkpoint differs')
        current['dust_cloud'] = {key: receipt[key] for key in (
            'stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes')}

    for identity, pending_number, bounds in ((COMPLETION, 2507, REFINERY_OK), (ASTEROID, 2509, ASTEROID_OK)):
        current = stages[identity]
        pending_name = f'pending-{pending_number}.ocr.private.json'
        pending_frame = f'pending-{pending_number}.png'
        pending = sealed(pending_name)
        require(pending['frame_sha256'] == files[pending_frame]['sha256']
                and [bounds, 'OK'] in pending['measured_controls'], 'Measured original OK differs')
        rgb = cropped_ok(sealed(frame_name(identity), binary=True), sealed(pending_frame, binary=True), bounds)
        ocr = witness(identity, 'ocr-lines')
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original notice viewport differs')
        current['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                 control_frame_sha256=files[pending_frame]['sha256'])
        current['paint'] = [row('ok', 'OK', bounds) | {'crop_rgb_sha256': rgb}]
        current['paint'].extend(row(f'notice-line-{i}', p['label'], p['bounds'])
                                for i, p in enumerate(ocr['lines']))

    initial_city = witness(START, 'late-gaian-city')
    require(initial_city['checkpoint_sha256'] == stages[START]['source']['checkpoint_sha256']
            and initial_city['base'] in raw[START]['native']['bases']
            and initial_city['faction_energy'] == {key: rel['energy'] for key, rel in
                                                   raw[START]['all_faction_diplomacy']['relationships'].items()},
            'Original T830 capital witness differs')
    stages[START]['city_witness'] = {key: initial_city[key] for key in ('base', 'installed_facility_ids', 'labels')}

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA and files[HISTORICAL_NAME]['sha256'] == HISTORICAL_SHA,
            'Original combined audit digest differs')
    audit, historical = sealed(AUDIT_NAME), sealed(HISTORICAL_NAME)
    environment = audit['environmental_notice']
    contours, changed = compare_terrain(raw[COMPLETION]['world_tiles']['tiles'], raw[ASTEROID]['world_tiles']['tiles'])
    require(contours == environment['changed_contour_tiles'] and changed == environment['all_changed_raw_tile_rows'],
            'Original contour audit differs from the native grids')
    require((historical['year'], historical['native_turn']) == (2741, 641), 'Historical city clock differs')
    for site in environment['removed_sites']:
        city = site['native_before']
        (named,) = [loc for loc in historical['locations'] if loc['tile'] == [city['x'], city['y']]]
        require(named['original_name'] == site['historical_name_my2741'], 'Historical city label differs')
    audited = {
        'source_sha256': AUDIT_SHA, 'scope': audit['scope'], 'actual_controls': audit['actual_controls'],
        'live_registry_and_queues': audit['live_registry_and_queues'], 'environmental_notice': environment,
        'terrain_boundaries': {'before': COMPLETION, 'after': ASTEROID},
    }

    research_name = 'research-observed-my2931-my2941.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2931, 2941)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2931, 2942)), 'Original annual research differs')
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
           'audit': audited,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T840 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T840 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T840 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T840 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2931])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T840 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T840 element')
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


    validate_audit(stages, worlds, doc['audit'])
    validate_episode(stages, worlds)
    research = doc['research_source']
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and not any(change['acquired'] for stage in route for change in stage.get('research_changes', {}).values()),
            'Original annual research projection differs')


def source_stem(identity):
    return identity.lower() if identity.startswith('MY') else identity


def frame_name(identity):
    return source_stem(identity) + ('-map.png' if identity.startswith('MY') else '.png')


def queue_fields(record):
    return {key: record[key] for key in QUEUE_FIELDS}


def compare_terrain(before, after):
    """Compare native rows by their observed tile, independent of input row order."""
    def grid(rows):
        result = {tuple(r[1:3]): r for r in rows}
        require(len(result) == len(rows) and all(len(r) == len(TILE_COLUMNS) for r in rows)
                and all(native_tile(*tile) for tile in result), 'Invalid original contour grid')
        return result

    a, b = grid(before), grid(after)
    require(a.keys() == b.keys(), 'Original contour grid coordinates differ')
    contour = TILE_COLUMNS.index('contour')
    changed = [tile for tile in sorted(a) if a[tile] != b[tile]]
    return [
        {'tile': list(tile), 'contour_word_before': a[tile][contour], 'contour_word_after': b[tile][contour]}
        for tile in changed if a[tile][contour] != b[tile][contour]
    ], len(changed)


def validate_contours(rows):
    require(all(r.keys() == {'tile', 'contour_word_before', 'contour_word_after'} for r in rows)
            and tuple((*r['tile'], r['contour_word_before'], r['contour_word_after']) for r in rows) == CONTOURS,
            'Original contour coordinates or words differ')


def validate_audit(stages, worlds, audit):
    require(audit.keys() == {'source_sha256', 'scope', 'actual_controls', 'live_registry_and_queues',
                             'environmental_notice', 'terrain_boundaries'}
            and audit['source_sha256'] == AUDIT_SHA and audit['scope'] == (
                'one actual original longitudinal campaign. Concurrent original city and terrain changes '
                'by checkpoint; historical site names explicitly labelled')
            and audit['terrain_boundaries'] == {'before': COMPLETION, 'after': ASTEROID},
            'Original combined audit provenance differs')
    require(audit['actual_controls'] == [
        {'stem': COMPLETION, 'bounds': REFINERY_OK, 'input': [511, 498]},
        {'stem': ASTEROID, 'bounds': ASTEROID_OK, 'input': [511, 432]}],
        'Original audited acknowledgments differ')
    require(len(audit['live_registry_and_queues']) == len(PROJECT_ORDER), 'Original project audit length differs')
    for identity, record in zip(PROJECT_ORDER, audit['live_registry_and_queues'], strict=True):
        stage = stages[identity]
        source, readback = stage['source'], stage['project_readback']
        names = {q['city_name']: q for q in readback['city_queues_and_names']}
        require(record == {
            'source': source_stem(identity) + '.private.json', 'source_sha256': source['checkpoint_sha256'],
            'direct_source': source_stem(identity) + '.living-refinery-and-aerospace.private.json',
            'direct_sha256': source['living-refinery-and-aerospace_sha256'], 'year': stage['year'],
            'native_turn': stage['native']['turn'], 'refinery_installation_slot': readback['project_location_slot'],
            'refinery': names['Society Grid'], 'aerospace': names['Children of Earth'],
        }, 'Original project audit stage linkage differs')
    env = audit['environmental_notice']
    require(env.keys() == {'native_dust', 'changed_contour_tiles', 'all_changed_raw_tile_rows',
                           'removed_sites', 'historical_names_source', 'historical_names_sha256'}
            and env['historical_names_source'] == HISTORICAL_NAME and env['historical_names_sha256'] == HISTORICAL_SHA
            and env['all_changed_raw_tile_rows'] == 361, 'Original terrain or historical-name provenance differs')
    validate_contours(env['changed_contour_tiles'])
    require(len(env['native_dust']) == len(DUST_STAGES), 'Original dust audit length differs')
    for identity, record in zip(DUST_STAGES, env['native_dust'], strict=True):
        stage = stages[identity]
        require(record == {'source': source_stem(identity) + '.dust-cloud.private.json',
                           'sha256': stage['source']['dust-cloud_sha256'],
                           'native_turn': stage['native']['turn'],
                           'stored_dust_cloud_word': stage['dust_cloud']['stored_dust_cloud_word']},
                'Original dust audit stage linkage differs')
    before, after = (worlds[stages[i]['world']]['native']['bases'] for i in (COMPLETION, ASTEROID))
    before_by_tile = {(b['x'], b['y']): b for b in before}
    after_tiles = {(b['x'], b['y']) for b in after}
    require(before_by_tile.keys() - after_tiles == REMOVED_TILES and after_tiles <= before_by_tile.keys()
            and len(env['removed_sites']) == len(REMOVED_TILES), 'Original city census boundary differs')
    names_by_tile = {(24, 28): 'Fort Superiority', (28, 28): "Hero's Waypoint",
                     (28, 32): 'Defiance Freehold', (32, 28): 'Parade Ground'}
    require(env['removed_sites'] == [
        {'native_before': before_by_tile[tile], 'historical_name_my2741': names_by_tile[tile]}
        for tile in sorted(REMOVED_TILES)] and all(before_by_tile[tile]['owner'] == 2 for tile in REMOVED_TILES),
        'Original removed Hive sites differ')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2931']['world']
            and stages[FINAL]['world'] == stages['MY2941']['world'], 'Original campaign seam differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    for index, identity in enumerate(PROJECT_ORDER):
        readback = stages[identity]['project_readback']
        slot = 30 if index < 10 else 26
        stock = (170, 260, 280, 210, 222, 266, 356, 264, 396, 17, 17, 17, 29)[index]
        location = -1 if index < 9 else slot
        queues = readback['city_queues_and_names']
        require(readback['original_catalogue_labels'] == PROJECT_LABELS and readback['project_id'] == 93
                and readback['project_location_slot'] == location and len(queues) == 4
                and len({tuple(q['tile']) for q in queues}) == 4
                and all(queue_fields(q) in at(identity)['queues'] for q in queues),
                'Original project registry or queue linkage differs')
        refinery, capital, oak = (
            next(q for q in queues if q['tile'] == tile) for tile in ([17, 13], [0, 38], [4, 38]))
        require((refinery['city_name'], refinery['base_slot'], refinery['owner'], refinery['project'],
                 refinery['minerals']) == ('Society Grid', slot, 2, -93 if index < 10 else 131, stock)
                and (capital['base_slot'], capital['owner'], capital['project'], capital['installed_facilities'])
                == (43 if index < 10 else 39, 1, -29, [1, 3, 4, 6, 7])
                and (oak['base_slot'], oak['owner'], oak['project']) == (44 if index < 10 else 40, 1, -24),
                'Original Society Grid or Gaian site readback differs')

    for identity, bounds in ((COMPLETION, REFINERY_OK), (ASTEROID, ASTEROID_OK)):
        stage = stages[identity]
        require(any(p['id'] == 'ok' and p['label'] == 'OK' and p['bounds'] == bounds
                    and SHA256.fullmatch(p['crop_rgb_sha256']) for p in stage['paint'])
                and {'control_source_sha256', 'control_frame_sha256'} <= stage['source'].keys(),
                'Original acknowledgment provenance or bounds differ')
    require(row('notice-line-0', REFINERY_TITLE, [389, 459, 708, 474]) in stages[COMPLETION]['paint']
            and row('notice-line-0', 'Major Asteroid Strike near Hero’s Waypoint! Massive casualties!',
                    [389, 293, 830, 308]) in stages[ASTEROID]['paint']
            and row('notice-line-1', 'Dust clouds will reduce global energy production for next ten',
                    [389, 313, 810, 328]) in stages[ASTEROID]['paint']
            and row('notice-line-2', 'years.', [388, 336, 429, 348]) in stages[ASTEROID]['paint'],
            'Original notice glyphs differ')

    for identity, word, energy in zip(DUST_STAGES, (10, 10, 9), (1124, 1127, 1129), strict=True):
        data, world = stages[identity]['dust_cloud'], at(identity)
        intake = data['city_stored_intakes']
        require(data['stored_dust_cloud_word'] == word
                and data['native_treasuries'] == {key: rel['energy'] for key, rel in world['relationships'].items()}
                and data['native_treasuries']['player:1'] == energy
                and [(i['slot'], i['owner'], i['tile']) for i in intake]
                == [(b['runtime_id'], b['owner'], [b['x'], b['y']]) for b in world['native']['bases']]
                and all(i.keys() == {'slot', 'owner', 'tile', 'intake'}
                        and i['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                        and all(type(v) is int for v in i['intake'].values()) for i in intake),
                'Original dust or stored city intake differs')
    final = at(FINAL)
    require([(q['base_slot'], q['tile'], q['project'], q['minerals']) for q in final['queues'] if q['owner'] == 1]
            == [(39, [0, 38], -29, 39), (40, [4, 38], -24, 58)]
            and [(p['research_target'], p['research_accumulated']) for p in final['native']['players'][:2]]
            == [(11, 130), (88, 1864)], 'Original final queues or research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T840 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T840 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
