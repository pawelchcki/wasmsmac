"""Extract the sealed original T670–T680 campaign through the verified map."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference

MANIFEST_SHA = 'ef26cf246a95ce710ffba08ecc882b05e81cc8c17054dcbdeeeb8594aafcc67a'
FOLLOW_ON_SHA = '757fae0625a34549c988528c6b37660aaacb515bcad9417f110ca07a09356a5b'
NOTICE = 'campaign-my2781-sunspots-disrupt-communications'
ACKNOWLEDGED = 'campaign-my2781-sunspots-notice-acknowledged'
VERIFIED = 'campaign-my2781-t680-verified-map'
ORDER = (*(f'MY{y}' for y in range(2771, 2781)), NOTICE, ACKNOWLEDGED, 'MY2781', VERIFIED)
VIEWPORT = 'viewport-pixels-top-left'
COORDINATES = {'world': 'original-map-tile', 'paint': VIEWPORT, 'viewport_size': [1024, 768]}
ACK = {'index': 2025, 'action': 'click', 'native_year': 2781, 'point': [511, 432]}
SELECTION = {'mode': 0, 'selected_native_slot': -1}
CAMERA = {'zoom': 0, 'target_tile': [14, 58], 'top_left_tile': [3, 45], 'pixel_origin': [0, 0],
          'pixels_per_full_tile': [96, 48], 'pixels_per_half_tile': [48, 24]}
MENU = {'id': 'menu', 'label': 'MENU', 'bounds': [44, 533, 84, 543]}
HIT_AREA = {'coordinate_space': VIEWPORT, 'native_hit_area': [780, 599, 1019, 718],
            'measured_white_current_frame': [797, 665, 935, 704], 'measured_input_point': [800, 657]}
NOTICE_LINES = (
    ([410, 260, 605, 280], 'OPERATIONS DIRECTOR'),
    ([382, 289, 836, 309], '| SUNSPOT ACTIVITY HAS DISRUPTED OUR COMMUNICATIONS! OUR'),
    ([382, 310, 836, 330], '| DIPLOMATIC COMMLINKS MAY BE DISABLED FOR UP TO 20 TURNS! SPY'),
    ([380, 330, 839, 351], 'REPORTS FROM ENEMY FACTIONS MAY ALSO BE SPOTTY.'),
)
NOTICE_NOISE = [[380, 350, 839, 372], 'EEE']
OK = [[182, 422, 840, 442], 'OK']
SAVES = [
    {'completed_turns': 670, 'native_turn': 671, 'year': 2771, 'byte_count': 237416,
     'sha256': 'f9de7dbe5e478f61185779c1a2562f2d1dee3406947ab172fe02a7926c3c2be7'},
    {'completed_turns': 680, 'native_turn': 681, 'year': 2781, 'byte_count': 238516,
     'sha256': 'b6164076f1c1313924f69cb3af24a105ff02335ac5c9950a90665d9a36ef2e51'},
]


def notice_paint(receipt, frame_sha):
    require(receipt['frame_sha256'] == frame_sha, 'Original Sunspots OCR frame differs')
    expected = [[bounds, label] for bounds, label in NOTICE_LINES]
    require(receipt['blocks'] in (expected, expected + [NOTICE_NOISE])
            and receipt['measured_controls'] == [OK], 'Original Sunspots OCR or control differs')
    return [row(f'line-{i}', label, bounds) for i, (bounds, label) in enumerate(NOTICE_LINES)] + [
        row('ok', OK[1], OK[0])]


def verify_terminal(terminal, source, state):
    require('context' in terminal and terminal['world'] == state
            and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
            and terminal['frame_sha256'] == source['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct terminal receipt differs from original frame, executable or world')


def verify_stage_source(receipt, source):
    require(all(receipt[key] == source[key] for key in ('checkpoint_sha256', 'frame_sha256')),
            'Map geometry receipt source differs')


def verified_map_geometry(colony, hit, source, state):
    verify_stage_source(colony, source)
    verify_stage_source(hit, source)
    selection = colony['selection']
    camera = {('top_left_tile' if key == 'origin_tile' else key): value for key, value in colony['camera'].items()}
    require(selection == state['active_selection'] == SELECTION and camera == CAMERA
            and any(all(item.get(key) == value for key, value in MENU.items() if key != 'id')
                    for item in colony['paint']), 'Original verified map selection, camera or MENU glyph differs')
    geometry = {'coordinate_space': VIEWPORT} | {key: hit[key] for key in HIT_AREA if key != 'coordinate_space'}
    require(geometry == HIT_AREA, 'Original world-map hit geometry differs')
    return {'native_camera': camera, 'active_selection': selection, 'world_map_hit_area': geometry,
            'paint': [row(MENU['id'], MENU['label'], MENU['bounds']),
                      row('world-map-current-frame', 'World map current frame',
                          geometry['measured_white_current_frame'])]}


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T680 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-680.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T680 follow-on receipt')
    proof = sealed(proof_name)
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages = {}, {}
    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        source = {'checkpoint_sha256': native['sha256'], 'frame_sha256': frame['sha256'],
                  'paint_source_sha256': FOLLOW_ON_SHA}
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        sealed(frame['source'], binary=True)
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        stages[identity] = {'id': identity, 'year': year, 'source': source, 'paint': paint,
                            'research_changes': fact['research_changes'], **state_reference(record['state'], worlds)}
    require(stages.keys() == {f'MY{y}' for y in range(2771, 2782)}, 'Unexpected T680 settlement range')

    direct = {}
    for stem in (NOTICE, ACKNOWLEDGED, VERIFIED):
        native_name, frame_name = stem + '.private.json', stem + '.png'
        state = sealed(native_name)
        direct[stem] = state
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[native_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        stage = {'id': stem, 'year': 2781, 'source': source, 'paint': [], **state_reference(state, worlds)}
        if stem in (NOTICE, VERIFIED):
            name = stem + '.terminal.private.json'
            verify_terminal(sealed(name), source, state)
            source['terminal_source_sha256'] = files[name]['sha256']
        if stem == NOTICE:
            name = stem + '.ocr.private.json'
            stage['paint'] = notice_paint(sealed(name), source['frame_sha256'])
            source['paint_source_sha256'] = files[name]['sha256']
        if stem == VERIFIED:
            colony_name, hit_name = stem + '.colony-route.private.json', stem + '.world-map-hit-area.private.json'
            stage.update(verified_map_geometry(sealed(colony_name), sealed(hit_name), source, state))
            source.update(colony_source_sha256=files[colony_name]['sha256'], hit_area_source_sha256=files[hit_name]['sha256'])
        stages[stem] = stage
    require(direct[ACKNOWLEDGED] == direct[VERIFIED], 'Acknowledged and verified raw native worlds differ')
    entry, = [a for a in proof['original_actions'] if a['index'] == ACK['index']]
    action = {key: entry[key] for key in ACK}
    saves = []
    for expected in SAVES:
        turn = expected['completed_turns']
        edge = proof['sources_saves'][str(turn)]
        saved = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(sha256(saved).hexdigest() == receipt['sha256'] == edge['save']['sha256']
                and len(saved) == receipt['byte_count'] == edge['save']['bytes'], 'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in expected})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': [action], 'save_receipts': saves}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T680 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T680 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER
            and {s['world'] for s in route} == worlds.keys(), 'Unexpected T680 route or world inventory')
    require(doc['original_inputs'] == [ACK] and doc['save_receipts'] == SAVES, 'T680 input or save receipts differ')
    stages = {s['id']: s for s in route}
    require(stages[ACKNOWLEDGED]['world'] == stages[VERIFIED]['world']
            and stages[ACKNOWLEDGED]['source']['frame_sha256'] != stages[VERIFIED]['source']['frame_sha256'],
            'T680 verified map differs from its acknowledged native world or lacks a distinct frame')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        year = int(identity[2:]) if settled else 2781
        modal = identity == NOTICE
        keys = {'checkpoint_sha256', 'frame_sha256'}
        if settled or modal:
            keys.add('paint_source_sha256')
        if identity in (NOTICE, VERIFIED):
            keys.add('terminal_source_sha256')
        if identity == VERIFIED:
            keys.update(('colony_source_sha256', 'hit_area_source_sha256'))
        require(stage['year'] == year == native['turn'] + 2100
                and stage['native'] == {'turn': native['turn'], 'modal': int(modal),
                                        'base_count': len(native['bases']), 'unit_count': len(native['units'])}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA), 'Invalid T680 stage or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate T680 paint element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if settled:
            require({p['id'] for p in paint} <= {'mission-year', 'turn-complete'} and paint,
                    'Missing or invalid apparent settled HUD')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(player['id']) for player in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(player['id']): {
                    'acquired': sorted(set(player['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': player['research_target'],
                } for player, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players
        if year == 2781:
            city, = [b for b in native['bases'] if b['runtime_id'] == 45]
            player = native['players'][0]
            credits = world['relationships']['player:1']['energy']
            require((len(native['bases']), len(native['units'])) == (46, 168)
                    and (city['owner'], city['x'], city['y'], city['population']) == (1, 0, 38, 7)
                    and (credits, player['research_accumulated'], player['research_target'])
                    == ((270, 44, 30) if modal else (272, 46, 30)), 'Original MY2781 city, roster or readback differs')
    for year, acquired, target in ((2771, 33, 31), (2774, 31, 75), (2779, 75, 34)):
        change = stages[f'MY{year}']['research_changes']['2']
        require(change['acquired'] == [acquired] and change['target_after'] == target,
                'Observed Hive acquisition or target differs')
    require(stages[NOTICE]['paint'] == notice_paint({
        'frame_sha256': stages[NOTICE]['source']['frame_sha256'],
        'blocks': [[bounds, label] for bounds, label in NOTICE_LINES], 'measured_controls': [OK],
    }, stages[NOTICE]['source']['frame_sha256']), 'Sunspots paint differs')
    final = stages[VERIFIED]
    require(not stages[ACKNOWLEDGED]['paint'] and final['native_camera'] == CAMERA
            and final['active_selection'] == SELECTION and final['world_map_hit_area'] == HIT_AREA
            and final['paint'] == [MENU, row('world-map-current-frame', 'World map current frame',
                                            HIT_AREA['measured_white_current_frame'])],
            'Original verified map geometry differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T680 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T680 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
