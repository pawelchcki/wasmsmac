#!/usr/bin/env python3
"""Validate the primary original Garden riot and a separate save continuation."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, FACTIONS, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


SOURCE_SAVE = '09ad36d79388cc3c2483f54a3a65b9eed6051db73aa460e8a556ea7d77960a78'
ENDED = 'THE DRONE RIOTS AT GARDEN OF PARADISE HAVE ENDED.'
PRIMARY = (
    ('before-growth', 'my2251', 151, None),
    ('riot-notice', 'garden-drone-riot-modal', 152, 'garden-drone-riot-notice'),
    ('zoom-to-city', 'garden-riot-city-open', 152, None),
    ('city-ready', 'garden-riot-city-ready', 152, None),
    ('citizen-jobs', 'garden-riot-job-options', 152, 'garden-riot-job-options'),
    ('doctor-selected', 'garden-riot-doctor-selected', 152, None),
    ('doctor-confirmed', 'garden-doctor-confirmed', 152, None),
    ('map-after-confirmation', 'my2252', 152, None),
    ('riots-ended', 'my2253', 153, None),
    ('production-resumes', 'my2254', 154, None),
    ('before-rover-birth', 'my2257', 157, None),
    ('rover-born', 'my2258', 158, None),
    ('rover-home-readback', 'campaign-160-map', 161, 'campaign-160-map'),
)
REPLAY = (
    ('source-reloaded', 'thy150-ready', 151, 0),
    ('riot-notice', 'thy151-riot-notice', 152, 1),
    ('doctor-confirmed', 'thy151-doctor', 152, 6),
    ('map-after-confirmation', 'thy151-map-after-doctor', 152, 7),
    ('riots-ended', 'thy152-next-map', 153, 8),
)


def stage(folder, checkpoint, identity, turn, worlds, paint_id=None):
    source = folder / (checkpoint + '.private.json')
    frame = folder / (checkpoint + ('-map.png' if checkpoint.startswith('my') else '.png'))
    data = read(source)
    state = data.get('state', data)
    content = {name: state[name] for name in ('native', 'queues', 'prototype_registry', 'entity_locations')}
    content['directed_relationships'] = state['all_faction_diplomacy']['relationships']
    content['tile_grid_sha256'] = world_hash(state['world_tiles'])
    key = world_hash(content)
    worlds.setdefault(key, content)
    paint = None
    if paint_id is not None:
        measured = folder / (paint_id + '.elements.private.json')
        paint = dict(sha256=sha(measured), observed=read(measured))
    require(state['native']['turn'] == turn, f'Observed native turn changed for {identity}')
    return dict(id=identity, checkpoint=checkpoint, native_turn=turn, year=2100 + turn, world=key,
                checkpoint_sha256=sha(source), viewport_sha256=sha(frame),
                original_modal=state['all_faction_diplomacy']['modal'], paint=paint)


def garden(world):
    found = [base for base in world['native']['bases'] if base['runtime_id'] == 7 and base['owner'] == 1]
    require(len(found) == 1, 'Original Garden city record is missing or duplicated')
    return found[0]


def rival_changes(lhs, rhs):
    left = {unit['runtime_id']: unit for unit in lhs['native']['units'] if unit['owner'] != 1}
    right = {unit['runtime_id']: unit for unit in rhs['native']['units'] if unit['owner'] != 1}
    return [dict(slot=slot, primary=left.get(slot), replay=right.get(slot))
            for slot in sorted(set(left) | set(right)) if left.get(slot) != right.get(slot)]


def extract(owner_only_root):
    require(owner_only_root.stat().st_mode & 0o077 == 0, 'Original inputs must be kept in owner-only storage')
    campaign = owner_only_root / 'campaign'
    replay_folder = owner_only_root / 'replay-garden-camera-from-150-v2'
    session_file = campaign / 'session.private.json'
    session = read(session_file)
    worlds = {}
    primary = [stage(campaign, checkpoint, identity, turn, worlds, paint) for identity, checkpoint, turn, paint in PRIMARY]
    replay = [stage(replay_folder, checkpoint, identity, turn, worlds) for identity, checkpoint, turn, _ in REPLAY]
    replay_receipt = replay_folder / 'next-turn-camera-replay.private.json'
    camera = read(replay_receipt)
    proof_file = campaign / 'garden-riot-ended-primary-and-replay.elements.private.json'
    proof = read(proof_file)
    proof['measurement_sha256'] = sha(proof_file)
    save_receipt = read(campaign / 'save-150.private.json')
    actual_save = owner_only_root / 'saves' / 'TRACE150.SAV'
    require(actual_save.stat().st_mode & 0o077 == 0 and sha(actual_save) == save_receipt['sha256'],
            'Source original Save Game bytes differ')
    home_receipt = owner_only_root / 't160-native-unit-homes-and-facilities.private.json'
    homes = read(home_receipt)
    rover, = [unit for unit in homes['units'] if unit['owner'] == 1 and unit['prototype_id'] == 65]
    comparisons = []
    for (identity, _, _, primary_index), current in zip(REPLAY, replay, strict=True):
        baseline = worlds[primary[primary_index]['world']]
        restored = worlds[current['world']]
        comparisons.append(dict(id=identity, exact_world=baseline == restored, exact_garden=garden(baseline) == garden(restored),
                                differing_rival_units=rival_changes(baseline, restored)))
    return dict(version=1, session_provenance={key: session[key] for key in CAMPAIGN_PROVENANCE}
                | {'session_receipt_sha256': sha(session_file)},
                native_coordinate_space='staggered tile x,y', viewport_coordinate_space='top-left half-open client pixels',
                source_save={key: save_receipt[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')},
                worlds=worlds, primary=primary, painted_ended=proof,
                primary_rover_home=dict(observed=rover, native_turn=homes['native_turn'], receipt_sha256=sha(home_receipt)),
                separate_save_replay=dict(stages=replay, comparisons=comparisons,
                    native_camera=camera['measured_next_turn']['camera'], viewport_sha256=camera['source_frame_sha256'],
                    camera_receipt_sha256=sha(replay_receipt), source_save_sha256=camera['source_save_sha256']))


def validate_world(world):
    native = world['native']
    players = native['players']
    expected = list(range(1, 8))
    require([player['id'] for player in players] == expected
            and tuple(row['faction_filename'] for row in players) == FACTIONS, 'Original faction roster differs')
    require([player['id'] for player in players if player['is_human']] == [1], 'Original human seat differs')
    require(set(world['directed_relationships']) == {f'player:{owner}' for owner in expected},
            'Original faction relationship readback is incomplete')
    require(native['map'] == {'width': 40, 'height': 80}, 'Original world dimensions differ')
    require(SHA256.fullmatch(world['tile_grid_sha256']), 'Original terrain provenance differs')
    for domain in ('bases', 'units'):
        records = native[domain]
        observed = world['entity_locations'][domain]
        require(len(records) == len(observed) == len({row['runtime_id'] for row in records}),
                'Original native actor location census differs')
        for entity, location in zip(records, observed, strict=True):
            x, y = entity['x'], entity['y']
            require(location.get('tile') == [x, y] and 0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0
                    and location['owner'] == entity['owner'] and location['native_slot'] == entity['runtime_id']
                    and 0 <= location['tile_visibility_mask'] <= 255, 'Original actor location readback differs')
    city = garden(world)
    require([city['x'], city['y']] == [13, 67], 'Original Garden city tile differs')
    require(len(world['queues']) == len(native['bases']), 'Original city queue census differs')
    for base, queue in zip(native['bases'], world['queues'], strict=True):
        require([queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']]
                == [base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals']],
                'Original native city and queue fields differ')
    designs = {row['slot'] for row in world['prototype_registry']}
    require(len(designs) == len(world['prototype_registry'])
            and all(unit['prototype_id'] in designs for unit in native['units']), 'Original prototype registry differs')


def validate_stage(row, expected, worlds, primary):
    identity, checkpoint, turn, paint_id = expected
    require((row['id'], row['checkpoint'], row['native_turn'], row['year']) == (identity, checkpoint, turn, turn + 2100)
            and row['world'] in worlds and worlds[row['world']]['native']['turn'] == turn, 'Original stage calendar differs')
    require(all(SHA256.fullmatch(row[field]) for field in ('checkpoint_sha256', 'viewport_sha256')),
            'Original stage provenance differs')
    require('native_camera' not in row, 'A saved replay camera cannot be added to a primary stage')
    if primary:
        require(bool(row['paint']) == bool(paint_id), 'Original primary painted stage scope differs')
        if row['paint'] is not None:
            require(SHA256.fullmatch(row['paint']['sha256']), 'Original painted observation provenance differs')
    else:
        require(row['paint'] is None, 'Original replay geometry has separate provenance')


def validate_paint(primary, end):
    warning = primary[1]['paint']['observed']
    require(warning['caption'] == {'text': 'PSYCH CHAPLAIN', 'bounds': [451, 266, 570, 276]}
            and warning['body'][0]['text'] == 'DRONE RIOTS AT GARDEN OF PARADISE! NON-ESSENTIAL BASE FUNCTIONS'
            and warning['body'][1]['text'] == 'SUSPENDED.'
            and [choice['text'] for choice in warning['choices']] == ['ZOOM TO BASE CONTROL', 'PROCEED']
            and [choice['control_bounds'] for choice in warning['choices']] == [[183, 420, 838, 440], [183, 442, 838, 462]],
            'Original riot painted notice geometry differs')
    jobs = primary[4]['paint']['observed']
    require([row['primary']['text'].strip(': ') for row in jobs['rows']] == ['WORKER', 'TECHNICIAN', 'DOCTOR', 'LIBRARIAN']
            and [row['control_bounds'] for row in jobs['rows']] ==
            [[212, 339, 809, 359], [212, 361, 809, 381], [212, 383, 809, 403], [212, 405, 809, 425]]
            and jobs['buttons']['ok']['control_bounds'] == [213, 441, 508, 461]
            and jobs['rows'][2]['reported_effect']['label'] == '+2 PSYCH'
            and jobs['measured_psych_bonuses'] == {'garden-riot-city-ready': 0, 'garden-doctor-confirmed': 2},
            'Original citizen job paint or geometry differs')
    require(SHA256.fullmatch(end['measurement_sha256']) and end['map_frame_region'] == [0, 0, 1024, 520]
            and end['differing_map_pixels'] == 120690, 'Original primary and replay frame comparison differs')
    for identity in ('primary', 'fresh-save-replay'):
        require(end[identity]['year'] == 2253 and end[identity]['notice'] == {'text': ENDED, 'bounds': [293, 589, 575, 598]},
                'Original riots-ended glyph geometry differs')
    observed = primary[-1]['paint']['observed']
    require(observed['native_turn'] == 161 and observed['frame_sha256'] == primary[-1]['viewport_sha256']
            and observed['camera']['target_tile'] == [19, 67] and observed['camera']['top_left_tile'] == [8, 54]
            and observed['camera']['pixels_per_tile'] == [96, 48], 'Original MY2261 measured primary camera differs')


def validate(document):
    require(document['version'] == 1 and document['native_coordinate_space'] == 'staggered tile x,y'
            and document['viewport_coordinate_space'] == 'top-left half-open client pixels', 'Original record frame differs')
    source = document['session_provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']), 'Pinned original source provenance differs')
    require(document['source_save'] == dict(native_turn=151, year=2251, completed_turns=150, byte_count=219044,
                                            sha256=SOURCE_SAVE), 'Pinned original Save Game provenance differs')
    worlds = document['worlds']
    for key, content in worlds.items():
        validate_world(content)
        require(world_hash(content) == key, 'Original normalized world fingerprint differs')
    primary = document['primary']
    require(len(primary) == len(PRIMARY), 'Original primary stage count differs')
    for row, expected in zip(primary, PRIMARY, strict=True):
        validate_stage(row, expected, worlds, True)
    cities = [garden(worlds[row['world']]) for row in primary]
    require([r['population'] for r in cities] == [6] + [7] * 12
            and [r['workers'] for r in cities] == [6] + [7] * 5 + [6] * 7
            and [r['doctor_codes'] for r in cities] == [[]] * 6 + [[1]] * 7
            and [r['specialists'] for r in cities] == [0] * 6 + [1] * 7
            and [r['worked_mask'] for r in cities] == [127] + [255] * 5 + [127] * 7,
            'Original Garden population or Doctor state differs')
    require([r['raw_minerals'] for r in cities] == [26] + [27] * 8 + [28, 31, 0, 3]
            and all(r['project_id'] == 65 for r in cities), 'Original Garden production timeline differs')
    birth = [row for row in worlds[primary[-2]['world']]['native']['units'] if row['owner'] == 1 and row['prototype_id'] == 65]
    home = document['primary_rover_home']
    require(len(birth) == 1 and [birth[0]['runtime_id'], birth[0]['x'], birth[0]['y']] == [34, 13, 67]
            and home['native_turn'] == 161 and home['observed']['runtime_id'] == 34
            and home['observed']['home_base_id'] == 7 and SHA256.fullmatch(home['receipt_sha256']),
            'Original Garden Rover birth or home differs')
    end = document['painted_ended']
    validate_paint(primary, end)
    replay = document['separate_save_replay']
    require(len(replay['stages']) == len(REPLAY) and len(replay['comparisons']) == len(REPLAY), 'Original replay stage count differs')
    for index, (row, expected, comparison) in enumerate(zip(replay['stages'], REPLAY, replay['comparisons'], strict=True)):
        validate_stage(row, expected[:3] + (None,), worlds, False)
        baseline, alternate = (worlds[k] for k in (primary[expected[3]]['world'], row['world']))
        require(comparison == dict(id=row['id'], exact_world=baseline == alternate, exact_garden=garden(baseline) == garden(alternate),
                    differing_rival_units=rival_changes(baseline, alternate))
                and comparison['exact_world'] == (index == 0) and comparison['exact_garden'],
                'Original replay world comparison differs')
    require(replay['native_camera'] == {'zoom_factor': 0, 'target_tile': [17, 63], 'top_left_tile': [6, 50],
                                       'pixel_origin': [0, 0], 'pixels_per_tile': [96, 48], 'pixels_per_half_tile': [48, 24]}
            and replay['source_save_sha256'] == SOURCE_SAVE and SHA256.fullmatch(replay['camera_receipt_sha256'])
            and replay['viewport_sha256'] == replay['stages'][-1]['viewport_sha256'] == end['fresh-save-replay']['viewport_frame_sha256']
            and end['primary']['viewport_frame_sha256'] == primary[8]['viewport_sha256'],
            'Original separately measured replay camera or viewport provenance differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    extract_command = commands.add_parser('extract')
    extract_command.add_argument('owner_only_root', type=Path)
    extract_command.add_argument('output', type=Path)
    validate_command = commands.add_parser('validate')
    validate_command.add_argument('record', type=Path)
    arguments = parser.parse_args()
    if arguments.command == 'extract':
        document = extract(arguments.owner_only_root)
        validate(document)
        arguments.output.write_text(json.dumps(document, indent=2) + '\n')
    else:
        validate(read(arguments.record))
    print('Validated 13 primary original stages and 5 separate Save Game continuation stages')


if __name__ == '__main__':
    main()
