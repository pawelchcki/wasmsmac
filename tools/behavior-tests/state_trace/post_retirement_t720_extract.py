"""Extract the sealed original T710–T720 campaign episode."""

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
from state_trace.post_retirement_t710_extract import SESSION_SHA, validate_market, verify_market

MANIFEST_SHA = '71c06ffef2962b2fc2f5d4c1d198885c4c0949e9126ec99ae8d096772644d2ba'
FOLLOW_ON_SHA = 'c31aa99320116bf64cfca92671fa0a4e0db92041abfb93324527cdf872d6f6b2'
DEPLOY = 'campaign-my2811-recon-speeder-deployment-'
CONTEXT, ACTIVE, EAST = (DEPLOY + suffix for suffix in ('context', 'active', 'east'))
HEAT = 'campaign-my2816-children-of-earth-heat-wave'
HEAT_ACK = HEAT + '-acknowledged'
AWARD = 'campaign-my2817-advanced-subatomic-theory-breakthrough'
CHOOSER = 'campaign-my2817-advanced-subatomic-theory-research-chooser'
SELECTED = 'campaign-my2817-applied-relativity-selected'
VERIFIED = 'campaign-my2821-t720-verified-map'
NAMED = (CONTEXT, ACTIVE, EAST, HEAT, HEAT_ACK, AWARD, CHOOSER, SELECTED, VERIFIED)
ORDER = ('MY2811', CONTEXT, ACTIVE, EAST, *(f'MY{y}' for y in range(2812, 2816)),
         HEAT, HEAT_ACK, 'MY2816', AWARD, CHOOSER, SELECTED, *(f'MY{y}' for y in range(2817, 2822)), VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (710, 711, 2811, 235668, '94f8be9b1aa983dbc684a339b90dfc47d1a362097d9c0561bdddbafce8cd715b'),
    (720, 721, 2821, 235616, '6641c2144768d2f9e89967f91f43e90a031f18cc9a3417ecdd6a9d0beb723b1e'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
PREVIOUS = {
    'source_checkpoint_sha256': '3bc066b8c7a8fc089f9b31ecf3115ac3aa7f915a1e62e80bdc3e4151d66c9cf5',
    'source_frame_sha256': 'adfbfe34da75d8fdbe4a35b004dbec8d8ca859b92722ed4dc409ab8305048160',
    'source_camera_receipt_sha256': 'f6ee02548854e9eab9db2df1ea690d6fc0d9bb095d05db707d87da1f508ce94b',
}
JOURNAL = [
    {'index': 2124, 'action': 'click', 'point': [620, 343], 'native_year': 2811},
    {'index': 2125, 'action': 'key', 'key': 'KP_Right', 'native_year': 2811},
    {'index': 2136, 'action': 'click', 'point': [511, 432], 'native_year': 2816},
    {'index': 2140, 'action': 'click', 'point': [512, 658], 'native_year': 2817},
    {'index': 2141, 'action': 'click', 'point': [391, 124], 'native_year': 2817},
]
HUD_LINES = (
    ('Recon Speeder', [29, 642, 115, 653]), ('(2-2-2*2)', [48, 656, 95, 667]),
    ('Very Green (+)', [14, 670, 91, 681]), ('Resplendent Oak', [15, 684, 110, 695]),
    ('Moves: 1', [15, 698, 61, 707]), ('No Orders', [15, 712, 70, 721]),
)
HEAT_LABELS = ('CHIEF PLANETOLOGIST', 'HEAT WAVE AT CHILDREN OF EARTH! +1 ENERGY IN EVERY SQUARE FOR',
               'NEXT 10 YEARS!', 'OK')
INTAKE_ENERGY = {HEAT: 3, 'MY2816': 9, AWARD: 9, 'MY2821': 9}


def source_matches(receipt, stage):
    require(all(receipt[key] == stage['source'][key] for key in ('checkpoint_sha256', 'frame_sha256')),
            'Direct original receipt source differs')


def secondary_input(receipt):
    require(all(receipt[key] == value for key, value in PREVIOUS.items())
            and receipt['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and receipt['native_turn'] == 711 and receipt['tile'] == [4, 38]
            and receipt['input'] == 'original secondary mouse button', 'T710 secondary input source differs')
    x, y = receipt['viewport_point']
    require(type(x) is int and type(y) is int and 0 <= x < 1024 and 0 <= y < 768,
            'Invalid original secondary input point')
    return {'index': '2123-secondary', 'action': 'secondary-click', 'native_year': 2811,
            'point': [x, y], 'native_tile': receipt['tile']}


def chooser_paint(receipt):
    require(receipt['viewport'] == COORDINATES['viewport_size']
            and [card['column'] for card in receipt['first_card_row']] == [0, 1, 2, 3],
            'Original four-card chooser differs')
    caption = receipt['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in receipt['first_card_row']:
        key = f"card-{card['column']}"
        titles = card['title_rows']
        paint.append(row(key, ' '.join(title['painted_label'] for title in titles), card['card_bounds']))
        paint.extend(row(f'{key}-title-{i}', title['painted_label'], title['bounds']) for i, title in enumerate(titles))
    return paint


def verify_intake(receipt, stage, world):
    source_matches(receipt, stage)
    require((receipt['native_turn'], receipt['year']) == (stage['native']['turn'], stage['year']),
            'Original intake clock differs')
    observed = {key: receipt[key] for key in ('stored_flare_word', 'native_treasuries', 'city_stored_intakes')}
    validate_intake(observed, world, INTAKE_ENERGY[stage['id']])
    return observed


def validate_intake(witness, world, energy):
    rows = witness['city_stored_intakes']
    actual = {(r['slot'], r['owner'], *r['tile']) for r in rows}
    require(len(rows) == len(actual) == 47 and witness['stored_flare_word'] == 0
            and actual == {(b['runtime_id'], b['owner'], b['x'], b['y']) for b in world['native']['bases']}
            and witness['native_treasuries'] == {key: rel['energy'] for key, rel in world['relationships'].items()}
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(value) is int for value in r['intake'].values()) for r in rows),
            'Direct intake roster, word or treasury differs')
    gaia = {r['slot']: r['intake'] for r in rows if r['owner'] == 1}
    require(gaia == {45: {'nutrients': 20, 'minerals': 2, 'energy': energy},
                     46: {'nutrients': 13, 'minerals': 1, 'energy': 1}}, 'Gaian stored intake differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T720 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-720.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T720 follow-on receipt')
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

    def witness(identity, suffix, *, stem=None, checkpoint=True):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data['frame_sha256'] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        if checkpoint:
            source_matches(data, current)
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
    require(stages.keys() == {f'MY{y}' for y in range(2811, 2822)}, 'Unexpected T720 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    secondary_name = CONTEXT + '-input.private.json'
    receipt = sealed(secondary_name)
    action = secondary_input(receipt)
    stages[CONTEXT]['source']['secondary_click_sha256'] = files[secondary_name]['sha256']
    stages[CONTEXT]['secondary_source'] = dict(PREVIOUS)
    command = witness(CONTEXT, 'activate-command', checkpoint=False)
    require(command['source_checkpoint_sha256'] == stages[CONTEXT]['source']['checkpoint_sha256']
            and command['activation_input'] == [620, 343] and command['size'] == [1024, 768],
            'Original activation command source differs')
    stages[CONTEXT]['paint'] = [row('activate', command['label'], command['row_bounds']),
                                row('activate-glyph', command['label'], command['ink_bounds'])]
    for identity in (ACTIVE, EAST):
        current = stages[identity]
        measured = witness(identity, 'colony-route')
        state = raw[identity]
        require((measured['native_turn'], measured['year']) == (711, 2811)
                and measured['viewport_size'] == [1024, 768]
                and measured['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and measured['session_sha256'] == SESSION_SHA
                and measured['selection'] == state['active_selection'],
                'Original deployment colony route differs')
        grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
        require(all(tile == grid[tile['x'], tile['y']] for tile in measured['native_tiles']),
                'Scoped deployment native tile differs')
        actor, = [u for u in measured['gaian_actors_with_original_home'] if u['runtime_id'] == 94]
        require({key: value for key, value in actor.items() if key != 'home_base_id'} in state['native']['units'],
                'Recon home witness differs from original actor')
        current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                      for key, value in measured['camera'].items()},
                       native_selection=measured['selection'],
                       camera_calculated_not_measured_paint=measured['camera_calculated_not_measured_paint'],
                       scoped_tiles=measured['native_tiles'], recon_speeder=actor, paint=measured['paint'])
    hud = witness(EAST, 'ocr-lines', checkpoint=False)
    lines = [(item['label'], item['bounds']) for item in hud['lines']]
    require(all(edge in lines for edge in HUD_LINES) and hud['size'] == [1024, 768], 'Measured actor HUD differs')
    stages[EAST]['paint'].extend(row(f'actor-hud-{i}', text, bounds) for i, (text, bounds) in enumerate(HUD_LINES))

    heat_paint = witness(HEAT, 'planetologist-elements', checkpoint=False)
    require(heat_paint['size'] == [1024, 768], 'Original Heat Wave viewport differs')
    stages[HEAT]['paint'] = heat_paint['elements']
    for identity in INTAKE_ENERGY:
        current = stages[identity]
        stem = identity.lower() if identity.startswith('MY') else identity
        measured = witness(identity, 'solar-flare', stem=stem)
        current['intake_witness'] = verify_intake(measured, current, worlds[current['world']])
    for identity in (HEAT, VERIFIED):
        current = stages[identity]
        current['market_witness'] = verify_market(witness(identity, 'market-campaign'),
                                                   current, worlds[current['world']])

    award = sealed('pending-2139.ocr.private.json')
    current = stages[AWARD]
    require(award['frame_sha256'] == files['pending-2139.png']['sha256'] == current['source']['frame_sha256'],
            'Pending breakthrough OCR is not the named original frame')
    sealed('pending-2139.png', binary=True)
    current['source']['paint_source_sha256'] = files['pending-2139.ocr.private.json']['sha256']
    current['paint'] = [row(identity, text, bounds) for identity, (bounds, text)
                        in zip(('headline', 'technology'), award['blocks'], strict=True)]
    (bounds, label), = award['measured_controls']
    current['paint'].append(row('ok', label, bounds))
    stages[CHOOSER]['paint'] = chooser_paint(witness(CHOOSER, 'actual-cards'))
    current = stages[VERIFIED]
    terminal_name = VERIFIED + '.terminal.private.json'
    terminal = sealed(terminal_name)
    require('context' in terminal and terminal['world'] == raw[VERIFIED]
            and terminal['native_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and terminal['frame_sha256'] == current['source']['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct verified T720 terminal differs')
    current['source']['terminal_source_sha256'] = files[terminal_name]['sha256']

    wanted = {entry['index'] for entry in JOURNAL}
    observed = [action] + [{key: entry[key] for key in ('index', 'action', 'native_year', 'point', 'key') if key in entry}
                           for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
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
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': observed, 'save_receipts': saves}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T720 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T720 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T720 route or world inventory')
    secondary, *journal = doc['original_inputs']
    require(journal == JOURNAL and secondary == {'index': '2123-secondary', 'action': 'secondary-click',
                                                'native_year': 2811, 'point': secondary['point'], 'native_tile': [4, 38]}
            and len(secondary['point']) == 2 and all(type(v) is int and 0 <= v < limit
                                                    for v, limit in zip(secondary['point'], (1024, 768), strict=True))
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T720 inputs or save receipts differ')
    stages = {s['id']: s for s in route}
    require(stages[CONTEXT]['secondary_source'] == PREVIOUS, 'T710 secondary input source differs')
    for index, identity, element, expected in (
        (0, CONTEXT, 'activate', [529, 333, 782, 353]),
        (2, HEAT, 'ok', [182, 422, 840, 442]),
        (3, AWARD, 'ok', [252, 649, 772, 669]),
        (4, CHOOSER, 'card-1', [276, 54, 507, 395]),
    ):
        bounds, = [p['bounds'] for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        require(bounds == expected and bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3],
                'Actual T720 input misses measured control')
    extra_keys = {
        CONTEXT: {'secondary_click_sha256', 'activate-command_sha256'}, ACTIVE: {'colony-route_sha256'},
        EAST: {'colony-route_sha256', 'ocr-lines_sha256'},
        HEAT: {'planetologist-elements_sha256', 'solar-flare_sha256', 'market-campaign_sha256'},
        'MY2816': {'solar-flare_sha256'}, AWARD: {'solar-flare_sha256', 'paint_source_sha256'},
        CHOOSER: {'actual-cards_sha256'}, 'MY2821': {'solar-flare_sha256'},
        VERIFIED: {'terminal_source_sha256', 'market-campaign_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn = int(identity[2:]) - 2100 if settled else int(identity.removeprefix('campaign-my')[:4]) - 2100
        modal = int(identity in (CONTEXT, HEAT, AWARD, CHOOSER))
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 47,
                                        'unit_count': len(native['units'])}
                and len(native['bases']) == 47 and source.keys() == keys
                and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T720 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T720 element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if settled:
            require({p['id'] for p in paint} <= {'mission-year', 'turn-complete'} and paint, 'Original settled HUD differs')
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
        if identity in INTAKE_ENERGY:
            validate_intake(stage['intake_witness'], world, INTAKE_ENERGY[identity])
        if identity in (HEAT, VERIFIED):
            validate_market(stage['market_witness'], world)

    def at(identity):
        return worlds[stages[identity]['world']]['native']

    for identity, x, spent in ((ACTIVE, 4, 0), (EAST, 6, 3)):
        stage = stages[identity]
        actor = stage['recon_speeder']
        require(stage['native_selection'] == {'mode': 1, 'selected_native_slot': 94}
                and (actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['home_base_id'],
                     actor['x'], actor['y'], actor['movement_spent']) == (94, 1, 64, 46, x, 38, spent)
                and {k: v for k, v in actor.items() if k != 'home_base_id'} in at(identity)['units']
                and stage['native_camera'] == {'zoom': 0, 'target_tile': [4, 38], 'top_left_tile': [33, 25],
                                               'pixel_origin': [0, 0], 'pixels_per_full_tile': [96, 48],
                                               'pixels_per_half_tile': [48, 24]}
                and [(t['x'], t['y']) for t in stage['scoped_tiles']] == [(0, 38), (2, 38), (4, 38), (6, 38)]
                and stage['camera_calculated_not_measured_paint'] ==
                [{'native_tile': [tile, 38], 'canvas_tile_center': [pixel, 312]}
                 for tile, pixel in ((0, 336), (2, 432), (4, 528), (6, 624))],
                'Original Recon movement or camera context differs')
    for identity in (ACTIVE, EAST, VERIFIED):
        old = [a for a in at(identity)['units'] if a['owner'] == 1 and a['prototype_id'] == 65]
        require(len(old) == 5 and all((a['x'], a['y']) == (0, 38) for a in old), 'Older Recon Rover census differs')
    require([p['label'] for p in stages[HEAT]['paint']] == list(HEAT_LABELS)
            and [p['label'] for p in stages[AWARD]['paint']] ==
            ['OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', 'ADVANCED SUBATOMIC THEORY', 'OK']
            and [p['label'] for p in stages[CHOOSER]['paint'] if p['id'] == 'card-1'] == ['APPLIED RELATIVITY'],
            'Measured original notice or chooser text differs')
    for identity, target, labs, owns in (
        ('MY2816', 12, 67, False), (AWARD, -1, 77, True), (CHOOSER, -1, 77, True),
        (SELECTED, 9, 0, True), ('MY2817', 9, 0, True),
    ):
        p = at(identity)['players'][0]
        require((p['research_target'], p['research_accumulated'], 12 in p['owned_tech_ids']) == (target, labs, owns),
                'Original Advanced Subatomic Theory or Applied Relativity readback differs')
    for year, tech in ((2814, 63), (2819, 21)):
        require(stages[f'MY{year}']['research_changes']['2']['acquired'] == [tech], 'Observed Hive acquisition differs')
    final = at(VERIFIED)
    require(len(final['units']) == 106 and [p['id'] for p in final['players'] if p['alive']] == [1, 2]
            and {(b['x'], b['y']): b['population'] for b in final['bases'] if b['owner'] == 1}
            == {(0, 38): 7, (4, 38): 6}
            and [(u['x'], u['y']) for u in final['units'] if u['owner'] == 1 and u['prototype_id'] == 64] == [(6, 38)],
            'Final T720 native census differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T720 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T720 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
