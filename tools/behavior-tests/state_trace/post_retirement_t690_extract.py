"""Project the original T680–T690 expansion, founding, and research receipts."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference


MANIFEST_SHA = '3a0d1de09a4dac76e4d4544ed86f657b9ba3bd2cd5ebcf7b63a0ff8a08388ed7'
FOLLOW_ON_SHA = '8ff38e65740c9150cc7b1bd6019577f0274b14608cfcc715497766ee482f5e02'
VERIFIED_START = 'campaign-my2781-t680-verified-map'
VERIFIED_END = 'campaign-my2791-t690-verified-map'
PRE = 'campaign-my2781-second-city-route-'
STEP = 'campaign-my2782-second-city-route-'
FOUNDING = 'campaign-my2783-second-city-route-'
RESEARCH = 'campaign-my2784-second-city-route-'
ARRIVAL = FOUNDING + 'settled-arrival'
NAME = FOUNDING + 'founding-prompt'
FOUNDED = FOUNDING + 'founded'
CITY = FOUNDING + 'city-control'
AWARD = RESEARCH + 'first-turn-research-breakthrough'
CHOOSER = RESEARCH + 'research-chooser'
SELECTED = RESEARCH + 'fusion-power-selected'
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_RECEIPTS = (
    (680, 681, 2781, 238516, 'b6164076f1c1313924f69cb3af24a105ff02335ac5c9950a90665d9a36ef2e51'),
    (690, 691, 2791, 238416, '858f9e5b86131cd09e8d0c55446095fc10f6200deddcbef02058e09e406c4970'),
)
STEPS = (
    (PRE + 'pod-ready', 85, 681, [0, 38], 0, 1),
    (PRE + 'first-east-step', 85, 681, [2, 38], 3, 0),
    (STEP + 'settled-pod', 84, 682, [2, 38], 0, 1),
    (STEP + 'arrival', 84, 682, [4, 38], 3, 0),
    (ARRIVAL, 83, 683, [4, 38], 0, 1),
)



def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T690 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-690.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T690 follow-on receipt')
    proof = sealed(proof_name)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, settled = {}, {}

    def stage(identity, year, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        return {'id': identity, 'year': year, 'source': {
            'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256'],
        }, 'paint': paint, **state_reference(state, worlds)}

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        state_ref, frame_ref = fact['native_world'], fact['map_frame']
        state_name, frame_name = state_ref['source'], frame_ref['source']
        require(state_ref['sha256'] == files[state_name]['sha256']
                and frame_ref['sha256'] == files[frame_name]['sha256'], 'Settled stage references differ')
        record = sealed(state_name)
        require(year not in settled and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(f'MY{year}', year, state_name, frame_name, record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
        settled[year] = current

    def witness(stem, suffix, current, checkpoint_key='checkpoint_sha256'):
        filename = f'{stem}.{suffix}.private.json'
        measured = sealed(filename)
        source = current['source']
        require(measured['frame_sha256'] == source['frame_sha256'], f'Measured original frame differs: {suffix}')
        if checkpoint_key:
            require(measured[checkpoint_key] == source['checkpoint_sha256'],
                    f'Measured original checkpoint differs: {suffix}')
        source[f'{suffix}_sha256'] = files[filename]['sha256']
        return measured

    def named(stem, year, colony_route=False):
        state_name, frame_name = stem + '.private.json', stem + '.png'
        current = stage(stem, year, state_name, frame_name, sealed(state_name), [])
        if colony_route:
            measured = witness(stem, 'colony-route', current)
            current['paint'].extend(measured['paint'])
            current['native_camera'] = {
                ('top_left_tile' if key == 'origin_tile' else key): value for key, value in measured['camera'].items()
            }
            current['native_selection'] = measured['selection']
            current['expansion_tiles'] = measured['native_tiles']
            current['gaian_actors'] = measured['gaian_actors_with_original_home']
        return current

    start = named(VERIFIED_START, 2781, True)
    hit = witness(VERIFIED_START, 'world-map-hit-area', start)
    start['paint'].extend((row('world-map', 'World Map', hit['native_hit_area']),
                           row('world-map-view', 'World Map white viewport frame', hit['measured_white_current_frame'])))

    located = named(PRE + 'located', 2781, True)
    glyph = witness(located['id'], 'city-map-glyph', located, None)
    located['paint'].append(row('children-city-label', glyph['text'], glyph['glyph_bounds']))
    located['city_pointer'] = glyph['projected_tile_center']

    stack = named(PRE + 'stack', 2781)
    returned = named(PRE + 'map-return', 2781, True)
    secondary_name = returned['id'] + '.map-context-input.private.json'
    secondary = sealed(secondary_name)
    require(secondary['source_checkpoint_sha256'] == returned['source']['checkpoint_sha256']
            and secondary['source_frame_sha256'] == returned['source']['frame_sha256']
            and secondary['source_camera_receipt_sha256'] == returned['source']['colony-route_sha256']
            and secondary['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and secondary['native_turn'] == 681 and secondary['tile'] == [0, 38]
            and secondary['input'] == 'original secondary mouse button', 'Actual right-click receipt differs')
    returned['source']['secondary_click_sha256'] = files[secondary_name]['sha256']

    context = named(PRE + 'context-menu', 2781)
    command = witness(context['id'], 'activate-command', context, None)
    context['paint'].extend((row('activate', command['label'], command['row_bounds']),
                             row('activate-glyph', command['label'], command['ink_bounds'])))
    activate = named(PRE + 'activation', 2781)
    require(command['source_checkpoint_sha256'] == activate['source']['checkpoint_sha256'],
            'Context receipt does not reference the observed activation readback')
    activate['paint'] = witness(activate['id'], 'activation-elements', activate)['elements']
    for element in activate['paint']:
        if element['measurement'] == 'painted-focus':
            element['focused'] = True

    travel = [named(identity, 2100 + turn, True) for identity, _, turn, *_ in STEPS]
    name = named(NAME, 2783)
    dlg = witness(NAME, 'name-elements', name)
    name['paint'] = [row('edit-selected', dlg['values']['value'], dlg['bounds']['edit_selected']) | {'selected': True},
                     row('name-ok', 'OK', dlg['bounds']['ok']), row('name-cancel', 'CANCEL', dlg['bounds']['cancel'])]

    def notice(current, stem, suffix, block_count, control):
        region = witness(stem, suffix, current, None)
        current['paint'].extend(row(f'notice-text-{i}', text, bounds)
                                for i, (bounds, text) in enumerate(region['blocks'][:block_count]))
        bounds, label = region['measured_controls'][control]
        current['paint'].append(row('notice-ok', label, bounds))

    founded = named(FOUNDED, 2783, True)
    notice(founded, FOUNDED, 'ocr', 2, 0)
    native_city = witness(FOUNDED, 'native-city', founded)
    founded['new_city'] = {'name': native_city['original_city_name'], 'base': native_city['city']}

    city = named(CITY, 2783)
    city_witness = witness(CITY, 'city-elements', city)
    city['paint'] = [row(f'base-control-{i}', obj.get('label', obj.get('observed_glyph_ocr')), obj['bounds'])
                     for i, obj in enumerate(city_witness['elements'])]
    city_native = witness(CITY, 'late-gaian-city', city)
    city['installed_facility_ids'] = city_native['installed_facility_ids']
    require(city_native['base'] == founded['new_city']['base'], 'Named city differs on opening Base Control')

    map_found = named(FOUNDING + 'returned-map', 2783, True)
    hud_name = 'my2783-second-city-hud-witness.private.json'
    original_hud = sealed(hud_name)
    first, same, last = original_hud['frames']
    require(original_hud['year'] == 2783 and original_hud['same_world_first_comparison']
            and first['sha256'] == same['sha256'] == settled[2783]['source']['frame_sha256']
            == travel[-1]['source']['frame_sha256'] and last['sha256'] == map_found['source']['frame_sha256']
            and first['elements'][0]['bounds'] is None, 'Original mission-year paint boundary differs')
    map_found['source']['original_hud_sha256'] = files[hud_name]['sha256']
    map_found['paint'].extend(row(obj['id'], obj['painted_label'], obj['bounds']) for obj in last['elements'])

    award = named(AWARD, 2784)
    require(files['pending-2045.png']['sha256'] == award['source']['frame_sha256'],
            'Original breakthrough measurement used a different frame')
    sealed('pending-2045.png', binary=True)
    notice(award, 'pending-2045', 'ocr', 2, 1)
    chooser = named(CHOOSER, 2784)
    cards = witness(CHOOSER, 'actual-cards', chooser)
    chooser['paint'] = [row('research-caption', cards['caption']['painted_label'], cards['caption']['bounds'])]
    for card in cards['cards']:
        title, = card['title_rows']
        card_id = f'research-card-{card["column"]}'
        chooser['paint'].extend((row(card_id, title['painted_label'], card['card_bounds']),
                                 row(card_id + '-title', title['painted_label'], title['bounds'])))
    selected = named(SELECTED, 2784)
    end = named(VERIFIED_END, 2791)
    receipt = witness(VERIFIED_END, 'terminal', end, 'native_checkpoint_sha256')
    require(receipt['world'] == sealed(VERIFIED_END + '.private.json')
            and receipt['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Original T690 direct terminal differs')

    route = [settled[2781], start, located, stack, returned, context, activate, *travel[:2],
             settled[2782], *travel[2:4], settled[2783], travel[-1], name, founded, city, map_found,
             award, chooser, selected, *(settled[y] for y in range(2784, 2792)), end]
    recorded = {a['index']: a for a in proof['original_actions']}
    original_inputs = []
    for index in (2028, 2029, 2030, '2030-secondary', 2031, 2032, 2033, 2034, 2035, 2037, 2038,
                  2040, 2041, 2042, 2043, 2044, 2046, 2047):
        if index == '2030-secondary':
            original_inputs.append({'index': index, 'action': 'secondary-click', 'native_year': 2781,
                                    'point': secondary['viewport_point'], 'native_tile': secondary['tile']})
        else:
            action = recorded[index]
            entry = {key: action[key] for key in ('index', 'action', 'point', 'key') if key in action}
            entry['native_year'] = action['native_year'] if 'native_year' in action else action['year']
            original_inputs.append(entry)
    require(recorded[2028]['point'] == hit['measured_input_point']
            and recorded[2029]['point'] == located['city_pointer']
            and recorded[2031]['point'] == command['activation_input'], 'Original route input receipt differs')

    saves = []
    for turn in (680, 690):
        entry = proof['sources_saves'][str(turn)]
        binary = sealed(entry['save']['source'], binary=True)
        receipt = sealed(entry['receipt']['source'])
        require(sha256(binary).hexdigest() == receipt['sha256'] == entry['save']['sha256']
                and len(binary) == receipt['byte_count'] == entry['save']['bytes'], 'Original Save Game differs')
        saves.append({field: receipt[field] for field in SAVE_FIELDS})
    doc = {'version': 1, 'mode': 'one consecutive original campaign',
           'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': route, 'worlds': worlds, 'original_inputs': original_inputs, 'save_receipts': saves}
    validate(doc)
    return doc


def validate(doc):
    """Check the original route boundaries without opening private evidence."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768],
            }, 'Original T690 provenance or coordinates differ')
    route, worlds = doc['route'], doc['worlds']
    stages = {s['id']: s for s in route}
    require(len(stages) == len(route) == 30 and len(worlds) == 16
            and {s['world'] for s in route} == worlds.keys() and sum(len(s['paint']) for s in route) == 70, 'Original stage inventory differs')
    require(tuple(s['year'] for s in route if s['id'].startswith('MY')) == tuple(range(2781, 2792)),
            'Original settled calendar differs')
    require(tuple(tuple(r[k] for k in SAVE_FIELDS) for r in doc['save_receipts']) == SAVE_RECEIPTS, 'Original save anchors differ')
    for digest, world in worlds.items():
        native = world['native']
        require(world_hash(world) == digest and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and tuple(p['id'] for p in native['players']) == tuple(range(1, 8))
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Original native world, grid digest, or faction roster differs')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({row['runtime_id'] for row in actors}),
                    f'Unexpected original {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y = actor['x'], actor['y']
                require(native_tile(x, y) and (actor['runtime_id'], actor['owner'], [x, y])
                        == (location['native_slot'], location['owner'], location['tile']),
                        'Original actor location differs')
    for stage in route:
        world = worlds[stage['world']]
        native = world['native']
        modal_ids = {PRE + 'context-menu', PRE + 'activation', NAME, FOUNDED, AWARD, CHOOSER}
        require(stage['year'] == 2100 + native['turn']
                and all(SHA256.fullmatch(value) for value in stage['source'].values())
                and stage['native'] == {
            'turn': native['turn'], 'modal': int(stage['id'] in modal_ids), 'base_count': len(native['bases']),
            'unit_count': len(native['units']),
        }, 'Original native stage readback differs')
        for paint in stage['paint']:
            row(paint['id'], paint['label'], paint['bounds'])
    for identity, slot, turn, tile, spent, mode in STEPS:
        stage = stages[identity]
        observed, = [a for a in stage['gaian_actors'] if a['runtime_id'] == slot]
        native, = [a for a in worlds[stage['world']]['native']['units'] if a['runtime_id'] == slot]
        require(native == {k: observed[k] for k in native}
                and (observed['owner'], observed['prototype_id'], [observed['x'], observed['y']], observed['movement_spent'],
                     observed['home_base_id']) == (1, 0, tile, spent, -1)
                and stage['native']['turn'] == turn
                and stage['native_selection'] == {'mode': mode, 'selected_native_slot': slot if mode else -1},
                'Original Pod movement or selection differs')
    bits = [[t['items'] & 3 for t in stages[identity]['expansion_tiles']] for identity, *_ in STEPS]
    require(bits == [[3, 0, 0, 0], [3, 2, 0, 0], [3, 2, 0, 0], [3, 0, 2, 0], [3, 0, 2, 0]]
            and [t['items'] & 3 for t in stages[FOUNDED]['expansion_tiles']] == [3, 0, 1, 0],
            'Original tile item change at the movement or founding target differs')
    old, founded = (worlds[stages[name]['world']]['native'] for name in (ARRIVAL, FOUNDED))
    city = stages[FOUNDED]['new_city']['base']
    require([b for b in founded['bases'] if b not in old['bases']] == [city]
            and stages[FOUNDED]['new_city']['name'] == 'Resplendent Oak'
            and tuple(city[k] for k in ('runtime_id', 'owner', 'x', 'y', 'population', 'workers', 'project_id', 'raw_minerals'))
            == (46, 1, 4, 38, 1, 1, 65, 0) and stages[CITY]['installed_facility_ids'] == [],
            'Original new base roster differs')
    unit_rows = [Counter((u['owner'], u['prototype_id'], u['x'], u['y']) for u in native['units'])
                 for native in (old, founded)]
    require(unit_rows[0] - unit_rows[1] == Counter({(1, 0, 4, 38): 1}) and not unit_rows[1] - unit_rows[0],
            'Original Pod consumption differs')
    require([stages[key]['native_camera']['target_tile'] for key in (VERIFIED_START, PRE + 'located', PRE + 'map-return')]
            == [[14, 58], [3, 39], [0, 38]], 'Original World Map and city camera route differs')
    final_native = worlds[stages['MY2791']['world']]['native']
    require([(b['runtime_id'], b['x'], b['y'], b['population'], b['project_id'], b['raw_minerals'])
             for b in final_native['bases'] if b['owner'] == 1] == [(45, 0, 38, 7, -69, 2), (46, 4, 38, 3, 65, 8)]
            and (final_native['players'][0]['research_target'], final_native['players'][0]['research_accumulated']) == (10, 22)
            and stages[VERIFIED_END]['native'] == stages['MY2791']['native']
            == {'turn': 691, 'modal': 0, 'base_count': 47, 'unit_count': 160}, 'Original final cities or research differs')
    require(stages['MY2784']['research_changes']['1'] == {'acquired': [30], 'target_before': 30, 'target_after': 10},
            'Original human research selection differs')
    research_states = (FOUNDING + 'returned-map', AWARD, CHOOSER, SELECTED, 'MY2784')
    researchers = [worlds[stages[identity]['world']]['native']['players'][0] for identity in research_states]
    require([(r['research_target'], r['research_accumulated'], 30 in r['owned_tech_ids']) for r in researchers]
            == [(30, 50, False), (-1, 52, True), (-1, 52, True), (10, 1, True), (10, 1, True)],
            'Original research award and selected goal boundaries differ')
    hits = {entry['index']: entry['point'] for entry in doc['original_inputs'] if 'point' in entry}
    require(tuple(hits) == (2028, 2029, '2030-secondary', 2031, 2032, 2033, 2035, 2038, 2041, 2042, 2044, 2046, 2047) and hits['2030-secondary'] == [528, 312]
            and hits[2047] == [510, 239], 'Original playback pointer inventory differs')
    for identity, hit_index, element in ((NAME, 2041, 'name-ok'), (FOUNDED, 2042, 'notice-ok'),
                                          (AWARD, 2046, 'notice-ok'), (CHOOSER, 2047, 'research-card-1')):
        bounds, = [r['bounds'] for r in stages[identity]['paint'] if r['id'] == element]
        x, y = hits[hit_index]
        require(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3], 'Original input missed measured control')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path, help='Owner-only original T690 seal')
    parser.add_argument('--out', required=True, type=Path, help='New normalized output file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode()
    os.umask(0o077)
    with args.out.open('xb') as stream:
        stream.write(data)
    print(sha256(data).hexdigest())


if __name__ == '__main__':
    main()
