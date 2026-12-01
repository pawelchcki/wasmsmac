"""Extract the sealed original T690–T700 campaign episode."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference

MANIFEST_SHA = 'aa049a605d39d85068c6f039f734a2b47f80e6e5f5da8380f7ca78816d362ac2'
FOLLOW_ON_SHA = 'b3928f6566f943c7a9abfdf973fbaef74f6e2fffa03e26f52e6ab8337f92f12a'
EPIDEMIC = 'campaign-my2792-house-of-martyrs-epidemic'
HUNTER = 'campaign-my2795-hive-hunter-seeker-completion'
ELIMINATION = 'campaign-my2795-hive-hunter-seeker-acknowledged'
RESTORED = 'campaign-my2801-sunspots-communications-restored'
RESTORED_ACK = 'campaign-my2801-sunspots-restoration-acknowledged'
VERIFIED = 'campaign-my2801-t700-verified-map'
NAMED = {
    EPIDEMIC: (692, 1, 153), EPIDEMIC + '-acknowledged': (692, 0, 153),
    HUNTER: (694, 1, 147), ELIMINATION: (694, 1, 144),
    'campaign-my2795-peacekeepers-notice-dismissed': (695, 0, 144),
    RESTORED: (701, 1, 161), RESTORED_ACK: (701, 0, 158), VERIFIED: (701, 0, 158),
}
ORDER = ('MY2791', EPIDEMIC, EPIDEMIC + '-acknowledged', 'MY2792', 'MY2793', 'MY2794',
         HUNTER, ELIMINATION, 'campaign-my2795-peacekeepers-notice-dismissed',
         *(f'MY{y}' for y in range(2795, 2801)), RESTORED, RESTORED_ACK, 'MY2801', VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
OK_RGB = '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b'
CONTROLS = {
    EPIDEMIC: (2065, 2792, [182, 422, 840, 442], [511, 432]),
    HUNTER: (2073, 2794, [182, 488, 840, 508], [511, 498]),
    ELIMINATION: (2075, 2795, [182, 422, 840, 442], [511, 432]),
    RESTORED: (2089, 2801, [182, 422, 840, 442], [511, 432]),
}
LINES = {
    EPIDEMIC: (
        ('OPERATIONS DIRECTOR', [428, 266, 592, 276]),
        ('PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT HOUSE OF MARTYRS! ALL', [389, 293, 822, 308]),
        ('BASES WITHIN 5 SQUARES OF HOUSE OF MARTYRS AFFECTED, EXCEPT THOSE', [389, 313, 845, 328]),
        ('WITH HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES! (RADIUS OF', [388, 333, 814, 348]),
        ('EFFECT EQUALS HALF BASE’S POPULATION).', [389, 353, 642, 368]),
    ),
    HUNTER: (('Proletarian Knot (Hive} builds The Hunter-Seeker Algorithm.', [383, 459, 798, 481]),),
    ELIMINATION: (
        ('SECURITY CHIEF', [454, 266, 569, 276]),
        ('THE HIVE HAS ERADICATED THE PEACEKEEPERS! BROTHER LAL HAS BEEN', [388, 293, 840, 308]),
        ('CAPTURED AND INTERROGATED.', [389, 313, 569, 328]),
    ),
    RESTORED: (
        ('OPERATIONS DIRECTOR', [428, 266, 592, 276]),
        ('Sunspot activity has ended; our communications have been', [389, 293, 799, 308]),
        ('restored.', [389, 313, 449, 325]),
    ),
}
POPULATION_CHANGES = (
    ('Morgan Antimatter', 5, [4, 76], 14, 13), ('House of Martyrs', 7, [14, 24], 10, 5),
    ("Chairman's Burrow", 17, [23, 1], 9, 10), ("People's Endeavor", 19, [37, 5], 6, 7),
    ('Seat of Proper Thought', 29, [20, 28], 7, 4), ('Sheng-ji Yang Base', 42, [18, 24], 5, 3),
)
SAVES = (
    (690, 691, 2791, 238416, '858f9e5b86131cd09e8d0c55446095fc10f6200deddcbef02058e09e406c4970'),
    (700, 701, 2801, 238320, '5de8c885077926205c1d952d9bf98c07b9115769a7e7abc6a151a9a972864b55'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
PROJECT_STAGES = (HUNTER, ELIMINATION, 'MY2795')


def observed_lines(receipt):
    """Read measured OCR records without promoting OCR noise to observations."""
    if isinstance(receipt, dict):
        text = next((receipt[key] for key in ('label', 'ocr', 'text', 'painted_label')
                     if isinstance(receipt.get(key), str)), None)
        if text is not None and 'bounds' in receipt:
            yield text, receipt['bounds']
        for value in receipt.values():
            if isinstance(value, (dict, list)):
                yield from observed_lines(value)
    elif isinstance(receipt, list):
        if len(receipt) == 2 and isinstance(receipt[0], list) and isinstance(receipt[1], str):
            yield receipt[1], receipt[0]
        else:
            for value in receipt:
                if isinstance(value, (dict, list)):
                    yield from observed_lines(value)


def notice_paint(identity, receipt):
    observed = list(observed_lines(receipt))
    require(all(line in observed for line in LINES[identity]), 'Measured original notice lines differ')
    return [row(f'line-{i}', text, bounds) for i, (text, bounds) in enumerate(LINES[identity])]


def control_proof(named, pending, bounds):
    """Verify only the same measured OK crop in the two owner-private images."""
    from PIL import Image

    with Image.open(BytesIO(named)) as first, Image.open(BytesIO(pending)) as second:
        require(first.size == second.size == (1024, 768), 'Original modal viewport differs')
        a, b = (image.convert('RGB').crop(bounds).tobytes() for image in (first, second))
    require(a == b and sha256(a).hexdigest() == OK_RGB, 'Original acknowledgment RGB crop differs')
    return OK_RGB


def city_comparison(receipt, before, current):
    rows = receipt['cities']
    prior = {b['runtime_id']: b for b in before['bases']}
    now = {b['runtime_id']: b for b in current['bases']}
    require(len(rows) == len(prior) == len(now) == 47 and prior.keys() == now.keys(),
            'Epidemic native city roster differs')
    matched = set()
    changed = {}
    for entry in rows:
        base, old = entry['native_base'], entry['previous_settled_base']
        slot = base['runtime_id']
        require(slot not in matched and base == now[slot] and old == prior[slot],
                'Epidemic city receipt differs from original states')
        matched.add(slot)
        if old['population'] != base['population']:
            changed[slot] = {'name': entry['original_name'], 'native_slot': slot, 'owner': base['owner'],
                             'tile': [base['x'], base['y']], 'population_before': old['population'],
                             'population_after': base['population'],
                             'installed_facility_ids': entry['installed_facility_ids']}
    require(changed.keys() == {edge[1] for edge in POPULATION_CHANGES}, 'Observed epidemic population comparison differs')
    return [changed[edge[1]] for edge in POPULATION_CHANGES]


def verify_terminal(terminal, source, state):
    require('context' in terminal and terminal['world'] == state
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
            and terminal['frame_sha256'] == source['frame_sha256'], 'Original terminal witness differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T700 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-700.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T700 follow-on receipt')
    proof = sealed(proof_name)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, states = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        frame = sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        states[identity] = state
        current = {'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        stages[identity] = current
        return current, frame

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
        current, _ = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{year}' for year in range(2791, 2802)}, 'Unexpected T700 settlement range')

    for stem in NAMED:
        state_name = stem + '.private.json'
        current, frame = stage(stem, state_name, stem + '.png', sealed(state_name), [])
        if stem not in CONTROLS:
            continue
        name = {
            EPIDEMIC: EPIDEMIC + '.elements.private.json',
            ELIMINATION: 'campaign-my2795-peacekeepers-eliminated.elements.private.json',
        }.get(stem, stem + '.ocr-lines.private.json')
        measured = sealed(name)
        source = current['source']
        if isinstance(measured, dict):
            require(measured.get('frame_sha256', source['frame_sha256']) == source['frame_sha256']
                    and measured.get('checkpoint_sha256', source['checkpoint_sha256']) == source['checkpoint_sha256'],
                    'Original notice paint and native frame differ')
        source['paint_source_sha256'] = files[name]['sha256']
        current['paint'] = notice_paint(stem, measured)
        pending_index, _, bounds, point = CONTROLS[stem]
        pending_name = f'pending-{pending_index}'
        pending_ocr = pending_name + '.ocr.private.json'
        pending_frame = pending_name + '.png'
        pending = sealed(pending_ocr)
        require(pending['frame_sha256'] == files[pending_frame]['sha256']
                and [bounds, 'OK'] in pending['measured_controls'],
                'Measured pending OK differs')
        if stem in (EPIDEMIC, ELIMINATION):
            require(measured['ok_bounds'] == bounds and measured['input_point'] == point
                    and measured['frame_sha256'] == source['frame_sha256']
                    and measured['checkpoint_sha256'] == source['checkpoint_sha256']
                    and measured['size'] == COORDINATES['viewport_size']
                    and measured['space'] == 'viewport pixels from the top left',
                    'Named original OK witness differs')
        crop = control_proof(frame, sealed(pending_frame, binary=True), bounds)
        current['paint'].append(row('ok', 'OK', bounds) | {'crop_rgb_sha256': crop})
        source.update(control_source_sha256=files[pending_ocr]['sha256'],
                      control_frame_sha256=files[pending_frame]['sha256'])

    terminal_name = VERIFIED + '.terminal.private.json'
    verify_terminal(sealed(terminal_name), stages[VERIFIED]['source'], states[VERIFIED])
    stages[VERIFIED]['source']['terminal_source_sha256'] = files[terminal_name]['sha256']
    require(states[VERIFIED] == states[RESTORED_ACK], 'Verified T700 world differs from acknowledged raw world')

    name = EPIDEMIC + '.native-city-context.private.json'
    comparison = sealed(name)
    current = stages[EPIDEMIC]
    require(comparison['frame_sha256'] == current['source']['frame_sha256']
            and comparison['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and comparison['previous_settled_sha256'] == stages['MY2791']['source']['checkpoint_sha256'],
            'Epidemic native comparison source differs')
    current['source']['city_comparison_sha256'] = files[name]['sha256']
    current['city_population_changes'] = city_comparison(comparison, states['MY2791']['native'],
                                                          states[EPIDEMIC]['native'])

    for identity in PROJECT_STAGES:
        name = (identity if identity != 'MY2795' else 'my2795') + '.hunter-seeker-completion.private.json'
        witness = sealed(name)
        current = stages[identity]
        source = current['source']
        require(all(witness[key] == source[key] for key in ('checkpoint_sha256', 'frame_sha256'))
                and (witness['native_turn'], witness['year']) == (current['native']['turn'], current['year'])
                and all(queue in states[identity]['queues'] for queue in witness['project_city_queues']),
                'Original Hunter-Seeker direct witness differs')
        source['project_source_sha256'] = files[name]['sha256']
        current['project_registry'] = {key: witness[key] for key in (
            'project_name', 'project_location_slot', 'raw_location_slots', 'project_city_queues')}

    indexes = {pending + 1 for pending, *_ in CONTROLS.values()}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in indexes]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        saved = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(sha256(saved).hexdigest() == receipt['sha256'] and len(saved) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions, 'save_receipts': saves}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T700 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T700 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T700 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': pending + 1, 'action': 'click', 'native_year': year, 'point': point}
        for pending, year, _, point in CONTROLS.values()]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T700 input or save receipts differ')
    stages = {s['id']: s for s in route}
    require(stages[VERIFIED]['world'] == stages[RESTORED_ACK]['world']
            and stages[VERIFIED]['source']['frame_sha256'] != stages[RESTORED_ACK]['source']['frame_sha256'],
            'T700 acknowledgment and verified-map boundary differs')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = (int(identity[2:]) - 2100, 0, len(native['units'])) if settled else NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if settled or identity in CONTROLS:
            keys.add('paint_source_sha256')
        if identity in CONTROLS:
            keys.update(('control_source_sha256', 'control_frame_sha256'))
        if identity == VERIFIED:
            keys.add('terminal_source_sha256')
        if identity == EPIDEMIC:
            keys.add('city_comparison_sha256')
        if identity in PROJECT_STAGES:
            keys.add('project_source_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 47, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (47, count)
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T700 stage, native clock or source')
        paint = stage['paint']
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if identity in CONTROLS:
            bounds = CONTROLS[identity][2]
            expected = [row(f'line-{i}', text, rect) for i, (text, rect) in enumerate(LINES[identity])]
            require(paint == expected + [row('ok', 'OK', bounds) | {'crop_rgb_sha256': OK_RGB}],
                    'Original notice paint or control differs')
        elif settled:
            require([p['id'] for p in paint] == ['mission-year', 'turn-complete']
                    and [p['label'] for p in paint] == [f"MISSION YEAR {stage['year']}", 'TURN COMPLETE'],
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
        else:
            require(not paint, 'Unmeasured named-stage paint')
        if identity in PROJECT_STAGES:
            witness = stage['project_registry']
            queues = witness['project_city_queues']
            require(witness['project_name'] == 'The Hunter-Seeker Algorithm'
                    and len(witness['raw_location_slots']) == 64
                    and witness['raw_location_slots'][15] == witness['project_location_slot'] == 9
                    and witness['raw_location_slots'][10] == 5 and len(queues) == 1
                    and queues[0] in world['queues'], 'Direct project registry differs')
        else:
            require('project_registry' not in stage, 'Unmeasured project registry')

    def at(identity):
        return worlds[stages[identity]['world']]

    changes = stages[EPIDEMIC]['city_population_changes']
    require([(r['name'], r['native_slot'], r['tile'], r['population_before'], r['population_after']) for r in changes]
            == list(POPULATION_CHANGES), 'Epidemic population readbacks differ')
    for edge in changes:
        for identity, field in (('MY2791', 'population_before'), (EPIDEMIC, 'population_after')):
            city, = [b for b in at(identity)['native']['bases'] if b['runtime_id'] == edge['native_slot']]
            require([city['x'], city['y']] == edge['tile'] and city['population'] == edge[field]
                    and (identity == 'MY2791' or city['owner'] == edge['owner']),
                    'Epidemic comparison does not match the native city')

    for identity, project, minerals in zip(('MY2794', *PROJECT_STAGES), (-85, -85, 171, 171),
                                           (297, 9, 9, 9), strict=True):
        queue, = [q for q in at(identity)['queues'] if q['base_slot'] == 9]
        require((queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                == (2, [31, 1], project, minerals)
                and (identity not in PROJECT_STAGES or stages[identity]['project_registry']['project_city_queues'] == [queue]),
                'Hunter-Seeker city queue differs')
    for identity in (HUNTER, ELIMINATION, 'MY2795'):
        before = identity == HUNTER
        world = at(identity)
        city, = [b for b in world['native']['bases'] if b['runtime_id'] == 5]
        queue, = [q for q in world['queues'] if q['base_slot'] == 5]
        owner = 7 if before else 2
        require((city['owner'], city['x'], city['y'], city['population']) == (owner, 4, 76, 12 if before else 11)
                and (queue['project'], queue['minerals']) == ((-11, 64) if before else (171, 0))
                and world['native']['players'][6]['alive'] is before
                and [b['runtime_id'] for b in world['native']['bases'] if b['owner'] == 7] == ([5] if before else [])
                and [(u['runtime_id'], u['x'], u['y'], u['prototype_name']) for u in world['native']['units']
                     if u['owner'] == 7] == ([(112, 6, 56, 'Shard Squad'), (120, 22, 68, 'Shard Squad')] if before else []),
                'Peacekeeper city, faction or actor boundary differs')
    for year, tech, target in ((2795, 14, 25), (2798, 25, 69)):
        change = stages[f'MY{year}']['research_changes']['2']
        require(change['acquired'] == [tech] and change['target_after'] == target, 'Observed Hive research differs')
    for identity in (RESTORED_ACK, 'MY2801', VERIFIED):
        world = at(identity)
        gaia = world['native']['players'][0]
        cities = {(b['x'], b['y']): b['population'] for b in world['native']['bases'] if b['owner'] == 1}
        queue, = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [4, 38]]
        require(cities == {(0, 38): 7, (4, 38): 5} and (queue['project'], queue['minerals']) == (65, 18)
                and (gaia['research_target'], gaia['research_accumulated']) == (10, 52),
                'End-of-scope Gaian city, queue or labs differ')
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T700 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T700 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
