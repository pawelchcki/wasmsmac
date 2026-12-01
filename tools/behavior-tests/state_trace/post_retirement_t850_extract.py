"""Project and validate the owner-sealed original Crossfire T840–T850 continuation."""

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
from state_trace.post_retirement_t730_extract import cropped_ok
from state_trace.post_retirement_t840_extract import compare_terrain, frame_name, queue_fields, source_stem

MANIFEST_SHA = 'be30192b6f55a92de0d6cbf6f61729b4a4915f996a3c64b3ce71e984a7a364e6'
FOLLOW_ON_SHA = '3d721fe4814435f952131629684c9d3190f2ab11bf12c778c44856eb4a5abfd8'
IMPACT = 'campaign-my2940-heros-waypoint-asteroid-notice'
START = 'campaign-my2941-t840-verified-map'
AWARD = 'campaign-my2946-silksteel-alloys-award'
CHOOSER = 'campaign-my2946-after-silksteel-alloys'
SELECTED = 'campaign-my2946-photon-wave-mechanics-selected'
ABATED = 'campaign-my2950-heros-waypoint-dust-abated'
FINAL = 'campaign-my2951-t850-verified-map'
NAMED = {
    IMPACT: (840, 1, 41, 182),
    START: (841, 0, 41, 182),
    AWARD: (846, 1, 41, 188),
    CHOOSER: (846, 1, 41, 188),
    SELECTED: (846, 0, 41, 188),
    ABATED: (850, 1, 41, 195),
    FINAL: (851, 0, 41, 194),
}
SETTLED_COUNTS = ((41, 182), (41, 183), (41, 184), (41, 184), (41, 187), (41, 188), (41, 197), (41, 194), (41, 191), (41, 192), (41, 194))
ORDER = (IMPACT, 'MY2941', START, *(f'MY{y}' for y in range(2942, 2946)), AWARD, CHOOSER, SELECTED,
         *(f'MY{y}' for y in range(2946, 2950)), ABATED, 'MY2950', 'MY2951', FINAL)
DUST_STAGES = (IMPACT, *(f'MY{y}' for y in range(2941, 2946)), AWARD,
               *(f'MY{y}' for y in range(2946, 2950)), ABATED, 'MY2950', 'MY2951')
AUDITED_STAGES = (IMPACT, 'MY2940', *(i for i in DUST_STAGES if i not in (IMPACT, AWARD)))
LINKS = ((2525, AWARD, 'ok'), (2526, CHOOSER, 'card-1'), (2536, ABATED, 'ok'))
LABELS = {'11': 'Silksteel Alloys', '40': 'Photon/Wave Mechanics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
AWARD_OK = [252, 649, 772, 669]
DUST_OK = [182, 422, 840, 442]
AUDIT_NAME = 'campaign-my2950-original-dust-cycle-audit.private.json'
AUDIT_SHA = 'bc8640511159b04494b685a3ed2b4a59e4648402d76c679ce3b695412bd3797c'
OAK_NOTICE = 'E3 Governor of Resplendent Oak builds Hab Comolex.'
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = (
    (840, 841, 2941, 237768, 'f7ceef46888c0db80669ce63f047bc0d48e09df1673b75f625cef38d2b04a4a9'),
    (850, 851, 2951, 238392, '59a4bade5b8655691aa565a3bdaadf90fa37a98156dee018fd08a49588d8e1b5'),
)
INPUTS = [
    {'index': 2525, 'action': 'click', 'point': [512, 658], 'native_year': 2946},
    {'index': 2526, 'action': 'click', 'point': [510, 278], 'native_year': 2946},
    {'index': 2536, 'action': 'click', 'point': [511, 432], 'native_year': 2950},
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
            'Expected an owner-only T850 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 88
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T850 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-850.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T850 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2941, 2952)}, 'Unexpected T850 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in DUST_STAGES:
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

        receipt = witness(identity, 'dust-cloud', stem=stem)
        require(receipt['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (receipt['native_turn'], receipt['year']) == (current['native']['turn'], current['year']),
                'Original dust checkpoint differs')
        current['dust_cloud'] = dust_fields(receipt)

    for identity, pending_number, bounds in ((AWARD, 2524, AWARD_OK), (ABATED, 2535, DUST_OK)):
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
    for identity in (IMPACT, AWARD, ABATED, 'MY2947'):
        ocr = witness(identity, 'ocr-lines', stem='my2947-map' if identity == 'MY2947' else None)
        require(ocr['size'] == [1024, 768] and ocr['space'] == COORDINATES['paint'], 'Original OCR viewport differs')
        stages[identity]['paint'].extend(row(f'notice-line-{i}', p['label'], p['bounds'])
                                         for i, p in enumerate(ocr['lines'])
                                         if identity != AWARD or p['label'] not in {'Ml', 's', '5', '=', 'Le'})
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

    require(files[AUDIT_NAME]['sha256'] == AUDIT_SHA, 'Original dust-cycle audit digest differs')
    cycle = sealed(AUDIT_NAME)
    opening_dust = sealed('my2940.dust-cloud.private.json')
    opening_project = sealed('my2940.living-refinery-and-aerospace.private.json')
    opening_source = cycle['live_registry_and_dust_checkpoints'][1]
    require(opening_source['source'] == 'my2940.private.json'
            and opening_source['direct_projects'] == 'my2940.living-refinery-and-aerospace.private.json'
            and opening_source['intake_source'] == 'my2940.dust-cloud.private.json'
            and opening_source['direct_projects_sha256'] == files[opening_source['direct_projects']]['sha256']
            and opening_source['intake_sha256'] == files[opening_source['intake_source']]['sha256']
            and opening_dust['checkpoint_sha256'] == opening_project['source_checkpoint_sha256']
            == opening_source['source_sha256']
            and opening_dust['frame_sha256'] == opening_project['source_frame_sha256']
            and opening_project['source_original_session_sha256'] == SESSION_SHA
            and (opening_dust['native_turn'], opening_dust['year']) == (840, 2940),
            'T840 opening settled intake provenance differs')
    opening = {'source': {'checkpoint_sha256': opening_dust['checkpoint_sha256'],
                          'frame_sha256': opening_dust['frame_sha256'],
                          'dust-cloud_sha256': opening_source['intake_sha256'],
                          'living-refinery-and-aerospace_sha256': opening_source['direct_projects_sha256']},
               'dust_cloud': dust_fields(opening_dust),
               'project_readback': {key: opening_project[key] for key in (
                   'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}}
    impact_grid = raw[IMPACT]['world_tiles']['tiles']
    for identity, state in raw.items():
        contours, changed = compare_terrain(impact_grid, state['world_tiles']['tiles'])
        require(not contours, 'Original contour changed after the impact boundary')
        if identity in AUDITED_STAGES:
            audit_row = cycle['live_registry_and_dust_checkpoints'][AUDITED_STAGES.index(identity)]
            require(changed == audit_row['same_rows_changed_since_impact_notice'],
                    'Original dust-cycle native grid audit differs')
    audit = {'source_sha256': AUDIT_SHA, 'opening_settled_receipts': opening, **cycle}

    research_name = 'research-observed-my2941-my2951.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (2941, 2951)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(2941, 2952)), 'Original annual research differs')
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
           'audit': audit,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T850 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T850 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T850 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T850 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 2941])
                              if settled else NAMED[identity])
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T850 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T850 element')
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
    acquisitions = [(s['year'], owner, tech) for s in route
                    for owner, change in s.get('research_changes', {}).items() for tech in change['acquired']]
    require(research['definition_labels'] == LABELS and SHA256.fullmatch(research['source_sha256'])
            and acquisitions == [(2946, '1', 11)], 'Original annual research projection differs')


def dust_fields(receipt):
    return {key: receipt[key] for key in ('stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes')}


def city_energy(rows, city_count=41):
    by_city = {(tuple(row['tile']), row['owner']): row['intake']['energy'] for row in rows}
    require(len(by_city) == len(rows) == city_count, 'Original stored energy city inventory differs')
    return by_city


def abatement_energy(before, pending, settled, after):
    """Compare stored city energy by native tile and owner across the four samples."""
    early, modal, closed, later = map(city_energy, (before, pending, settled, after))
    require(early.keys() == modal.keys() == closed.keys() == later.keys(),
            'Original stored energy city identity differs')
    require(early == modal and tuple(sum(rows.values()) for rows in (early, modal, closed, later))
            == (177, 177, 174, 400), 'Original abatement energy samples differ')
    deltas = [later[city] - closed[city] for city in early]
    require((sum(n > 0 for n in deltas), sum(n < 0 for n in deltas), deltas.count(0)) == (25, 13, 3)
            and all(closed[(tile, 1)] - modal[(tile, 1)] == 1 for tile in ((0, 38), (4, 38))),
            'Original abatement energy differences differ')
    return [
        {'tile': list(tile), 'owner': owner, 'before': early[(tile, owner)], 'pending': modal[(tile, owner)],
         'settled': closed[(tile, owner)]}
        for tile, owner in sorted(early) if early[(tile, owner)] != closed[(tile, owner)]
    ]


def validate_dust_readback(readback, world=None):
    rows = readback['city_stored_intakes']
    require(readback.keys() == {'stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes'}
            and readback['native_treasuries'].keys() == {f'player:{i}' for i in range(1, 8)}
            and all(type(v) is int for v in readback['native_treasuries'].values())
            and all(r.keys() == {'slot', 'owner', 'tile', 'intake'}
                    and r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(v) is int for v in r['intake'].values()) for r in rows),
            'Original dust readback shape differs')
    if world is not None:
        require(readback['native_treasuries'] == {key: rel['energy'] for key, rel in world['relationships'].items()}
                and [(i['slot'], i['owner'], i['tile']) for i in rows]
                == [(b['runtime_id'], b['owner'], [b['x'], b['y']]) for b in world['native']['bases']],
                'Original treasury or intake site differs')
    city_energy(rows, len(world['native']['bases']) if world is not None else 41)


def validate_audit(stages, worlds, audit):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(audit.keys() == {'source_sha256', 'opening_settled_receipts', 'scope', 'actual_impact_control',
                             'actual_recession_control', 'observed_energy_differences_at_recession',
                             'live_registry_and_dust_checkpoints'}
            and audit['source_sha256'] == AUDIT_SHA
            and audit['scope'] == ('one actual original longitudinal campaign. Stored intake is independently '
                                   'observed and may vary by city.'), 'Original dust-cycle audit scope differs')
    for key, identity in (('actual_impact_control', IMPACT), ('actual_recession_control', ABATED)):
        require(audit[key] == {'bounds': DUST_OK, 'input': [511, 432], 'notice': identity},
                'Original dust-cycle acknowledgment audit differs')
    opening = audit['opening_settled_receipts']
    require(opening.keys() == {'source', 'dust_cloud', 'project_readback'}
            and opening['source'].keys() == {'checkpoint_sha256', 'frame_sha256', 'dust-cloud_sha256',
                                             'living-refinery-and-aerospace_sha256'}
            and all(SHA256.fullmatch(v) for v in opening['source'].values()), 'Opening dust evidence shape differs')
    validate_dust_readback(opening['dust_cloud'])
    expected_sites = set(city_energy(stages[IMPACT]['dust_cloud']['city_stored_intakes']))
    changed_rows = (0, 1, 51, 57, 63, 64, 73, 72, 86, 97, 106, 105, 107, 111)
    for identity, data, count in zip(AUDITED_STAGES, audit['live_registry_and_dust_checkpoints'], changed_rows, strict=True):
        stage = opening if identity == 'MY2940' else stages[identity]
        stem, source = source_stem(identity), stage['source']
        dust, project = stage['dust_cloud'], stage['project_readback']
        energy = city_energy(dust['city_stored_intakes'])
        turn = 840 if identity == 'MY2940' else stage['native']['turn']
        require(data.keys() == {'source', 'source_sha256', 'direct_projects', 'direct_projects_sha256', 'intake_source',
                                'intake_sha256', 'year', 'native_turn', 'dust', 'city_count', 'seven_player_actor_counts',
                                'neutral_count', 'current_terrain_rows', 'contours_changed_since_impact_notice',
                                'same_rows_changed_since_impact_notice', 'energy_sum_by_observed_city_owner',
                                'audited_named_cities', 'refinery', 'aerospace', 'oak'}
                and (data['source'], data['source_sha256']) == (stem + '.private.json', source['checkpoint_sha256'])
                and (data['direct_projects'], data['direct_projects_sha256'])
                == (stem + '.living-refinery-and-aerospace.private.json', source['living-refinery-and-aerospace_sha256'])
                and (data['intake_source'], data['intake_sha256'])
                == (stem + '.dust-cloud.private.json', source['dust-cloud_sha256'])
                and (data['native_turn'], data['year'], data['dust']) == (turn, 2100 + turn, max(0, 850 - turn))
                and data['dust'] == dust['stored_dust_cloud_word'] and data['city_count'] == 41
                and (data['current_terrain_rows'], data['contours_changed_since_impact_notice'],
                     data['same_rows_changed_since_impact_notice']) == (1600, 0, count)
                and energy.keys() == expected_sites
                and data['energy_sum_by_observed_city_owner'] == {
                    str(i): sum(v for (_, owner), v in energy.items() if owner == i) for i in range(1, 8)},
                'Original dust-cycle stage audit differs')
        names = {q['city_name']: q for q in project['city_queues_and_names']}
        require([data[k] for k in ('refinery', 'aerospace', 'oak')]
                == [names[k] for k in ('Society Grid', 'Children of Earth', 'Resplendent Oak')]
                and [r['tile'] for r in data['audited_named_cities']] == [[0, 38], [4, 38], [17, 13], [31, 1]]
                and all(r in dust['city_stored_intakes'] for r in data['audited_named_cities']),
                'Original named city audit differs')
        if identity != 'MY2940':
            units = at(identity)['native']['units']
            require([sum(u['owner'] == owner for u in units) for owner in range(1, 8)] == data['seven_player_actor_counts']
                    and sum(u['owner'] == 0 for u in units) == data['neutral_count'],
                    'Original dust-cycle actor counts differ')
    samples = [stages[i]['dust_cloud']['city_stored_intakes'] for i in ('MY2949', ABATED, 'MY2950', 'MY2951')]
    require(audit['observed_energy_differences_at_recession'] == abatement_energy(*samples),
            'Original per-city abatement audit differs')


def validate_episode(stages, worlds):
    def at(identity):
        return worlds[stages[identity]['world']]

    require(stages[START]['world'] == stages['MY2941']['world']
            and stages[FINAL]['world'] == stages['MY2951']['world'], 'Original campaign seam differs')
    require(all(type(b['workers']) is int and b['workers'] >= 0 and b['workers'] == b['population'] - b['specialists']
                for world in worlds.values() for b in world['native']['bases']), 'Strict city worker projection differs')
    impact_sites = {(b['owner'], b['x'], b['y']) for b in at(IMPACT)['native']['bases']}
    for identity in ORDER:
        require({(b['owner'], b['x'], b['y']) for b in at(identity)['native']['bases']} == impact_sites,
                'Original city sites differ during dust window')
    require(stages[AWARD]['dust_cloud']['stored_dust_cloud_word'] == 4, 'Original award dust word differs')
    for identity in DUST_STAGES:
        stage, world = stages[identity], at(identity)
        validate_dust_readback(stage['dust_cloud'], world)
        readback = stage['project_readback']
        queues = readback['city_queues_and_names']
        require(readback['original_catalogue_labels'] == PROJECT_LABELS and readback['project_id'] == 93
                and readback['project_location_slot'] == 26 and len(queues) == 4
                and len({tuple(q['tile']) for q in queues}) == 4
                and all(queue_fields(q) in world['queues'] for q in queues), 'Original typed project readback differs')
        refinery, capital, oak = (
            next(q for q in queues if q['tile'] == tile) for tile in ([17, 13], [0, 38], [4, 38]))
        require((refinery['city_name'], refinery['base_slot'], refinery['owner']) == ('Society Grid', 26, 2)
                and (capital['base_slot'], capital['owner'], capital['project'], capital['installed_facilities'])
                == (39, 1, -29, [1, 3, 4, 6, 7])
                and (oak['base_slot'], oak['owner'], oak['installed_facilities'])
                == (40, 1, [3, 6] if stage['native']['turn'] < 847 else [3, 6, 24]),
                'Original facility, project location or Gaian site differs')

    oak = [next(q for q in stages[i]['project_readback']['city_queues_and_names'] if q['tile'] == [4, 38])
           for i in ('MY2946', 'MY2947', 'MY2951')]
    require([(q['project'], q['minerals']) for q in oak] == [(-24, 63), (67, 0), (67, 4)]
            and row('notice-line-0', OAK_NOTICE, [273, 587, 573, 599]) in stages['MY2947']['paint'],
            'Original Oak Hab Complex completion differs')
    for identity, owned, target, labs in ((AWARD, True, -1, 155), (CHOOSER, True, -1, 155),
                                          (SELECTED, True, 40, 0), (FINAL, True, 40, 30)):
        player = at(identity)['native']['players'][0]
        require((11 in player['owned_tech_ids'], player['research_target'], player['research_accumulated'])
                == (owned, target, labs), 'Original human research stage differs')
    for identity, bounds in ((AWARD, AWARD_OK), (ABATED, DUST_OK)):
        stage = stages[identity]
        require(any(p['id'] == 'ok' and p['label'] == 'OK' and p['bounds'] == bounds
                    and SHA256.fullmatch(p['crop_rgb_sha256']) for p in stage['paint'])
                and {'control_source_sha256', 'control_frame_sha256'} <= stage['source'].keys(),
                'Original acknowledgment provenance or bounds differ')
    require(row('notice-line-0', 'Silksteel Alloys', [398, 136, 627, 175]) in stages[AWARD]['paint']
            and row('notice-line-7', 'Silksteel Armor (4}', [257, 474, 370, 488]) in stages[AWARD]['paint']
            and row('card-1', 'PHOTON/WAVE MECHANICS', [352, 158, 668, 636]) in stages[CHOOSER]['paint']
            and row('notice-line-0', 'Dust clouds have abated; energy production has returned to',
                    [389, 293, 803, 308]) in stages[ABATED]['paint']
            and row('notice-line-1', 'normal.', [389, 313, 437, 325]) in stages[ABATED]['paint'],
            'Original award, research card or abatement glyph differs')
    final = at(FINAL)
    require([(q['base_slot'], q['tile'], q['project'], q['minerals']) for q in final['queues'] if q['owner'] == 1]
            == [(39, [0, 38], -29, 49), (40, [4, 38], 67, 4)]
            and (final['native']['players'][1]['research_target'], final['native']['players'][1]['research_accumulated'])
            == (88, 886), 'Original final queues or Hive research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T850 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T850 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
