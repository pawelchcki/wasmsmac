#!/usr/bin/env python3
"""Preserve a single original asteroid, dust-cloud and abatement observation."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import validate_native


STAGES = (
    ('pre-strike-map', 'my2681', 581, 43, 139, 0),
    ('asteroid-notice', 'campaign-my2682-asteroid-strike-announcement', 582, 39, 122, 1),
    ('strike-acknowledged-map', 'my2682', 582, 39, 121, 0),
    ('first-following-map', 'my2683', 583, 39, 121, 0),
    ('pre-maritime-map', 'my2684', 584, 39, 117, 0),
    ('maritime-completion-notice', 'campaign-my2685-maritime-control-center-completion', 584, 39, 118, 1),
    ('maritime-acknowledged-map', 'my2685', 585, 39, 116, 0),
    ('pre-abatement-map', 'my2691', 591, 39, 124, 0),
    ('dust-abated-notice', 'campaign-my2692-asteroid-dust-abated', 592, 40, 124, 1),
    ('abatement-acknowledged-map', 'my2692', 592, 40, 124, 0),
)
DUST = {1: 10, 2: 10, 3: 9, 5: 8, 6: 7, 7: 1, 8: 0, 9: 0}
PROJECT = {0: ('campaign-my2681-t580-verified-map', -1, 8, -80, 338),
           5: (STAGES[5][1], 7, 7, -80, 6),
           6: ('campaign-my2685-maritime-settled-map', 7, 7, -11, 6)}
ACTIONS = ((1705, 2682, [511, 432]), (1713, 2685, [511, 498]), (1738, 2692, [511, 432]))
SAVES = [
    {'completed_turns': 580, 'native_turn': 581, 'year': 2681, 'byte_count': 235860,
     'sha256': '19f211ff26d8c5aea96e2df751187a7e2cdbd56e7b5b91365bdb73a180bb0b64'},
    {'completed_turns': 590, 'native_turn': 591, 'year': 2691, 'byte_count': 233880,
     'sha256': '1be7e667bd53414932ca79e33682b9314421b3531faff9444c41ed08e0dc5c74'},
]
HEADING = ('CHIEF PLANETOLOGIST', [430, 266, 590, 276])
OK = ('OK', [182, 422, 840, 442])
NOTICES = {
    'asteroid-notice': {
        'heading': HEADING,
        'line-1': ('MAJOR ASTEROID STRIKE NEAR UNIVERSITY BASE! MASSIVE CASUALTIES!', [389, 293, 825, 308]),
        'line-2': ('DUST CLOUDS WILL REDUCE GLOBAL ENERGY PRODUCTION FOR NEXT TEN', [389, 313, 810, 328]),
        'line-3': ('YEARS.', [388, 336, 429, 348]), 'ok': OK,
    },
    'maritime-completion-notice': {
        'line-1': ('MORGAN ANTIMATTER (PEACEKEEPER) BUILDS THE MARITIME CONTROL', [389, 439, 813, 454]),
        'line-2': ('CENTER.', [389, 459, 436, 471]), 'ok': ('OK', [182, 488, 840, 508]),
    },
    'dust-abated-notice': {
        'heading': HEADING, 'line-1': ('DUST CLOUDS HAVE ABATED; ENERGY PRODUCTION HAS RETURNED TO', [389, 293, 803, 308]),
        'line-2': ('NORMAL.', [389, 313, 437, 325]), 'ok': OK,
    },
}
LOST_CITIES = {(8, 8): (33, 2, 7), (12, 8): (2, 2, 10), (13, 13): (35, 2, 5), (15, 5): (30, 2, 8)}
TERRAIN_FIELDS = ('climate', 'contour', 'region', 'visibility_mask', 'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
CHANGE_COUNTS = (387, 23, 0, 0, 0, 13, 93, 49)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SOURCES_DIGEST = 'd5fe80395026c3a84dbe07f80515b20a36230bbc1a092c19ebdc424a64c912e5'
DUST_DIGEST = '4d974b6459e7bcd62f847b3d89bd0078eac49086957bf9324ce84e4d7737b5a9'
TERRAIN_DIGEST = '2bbcfd5c041d7bf7f40c068cf07bd45653e9b7743623b05473304aed5a093d0a'


def checkpoint(folder, stem):
    path = folder / f'{stem}.private.json'
    frame = folder / (f'{stem}-map.png' if stem.startswith('my') else f'{stem}.png')
    data = read(path)
    return data.get('state', data), sha(path), sha(frame)


def terrain_projection(states):
    table = [state['world_tiles'] for state in states]
    for grid in table:
        require(tuple(grid['tile_columns']) == ('address_offset_bytes', 'x', 'y', *TERRAIN_FIELDS)
                and len(grid['tiles']) == 1600, 'Original terrain grid or field names differ')
    maps = [{tuple(row[1:3]): row[3:] for row in grid['tiles']} for grid in table]
    first, strike = maps[:2]
    require(len(first) == 1600 and all(grid.keys() == first.keys() for grid in maps), 'Original terrain coordinates differ')
    changes = [dict(tile=list(tile), before=first[tile], pending=strike[tile]) for tile in sorted(first) if first[tile] != strike[tile]]
    contours = [row for row in changes if row['before'][1] != row['pending'][1]]
    return dict(columns=list(TERRAIN_FIELDS), impact_changes=changes,
                contour_checkpoints=[dict(tile=row['tile'], values=[grid[tuple(row['tile'])][1] for grid in maps]) for row in contours])


def measured_paint(folder, identity, stem, turn, source, hud):
    if identity in NOTICES:
        suffix = 'maritime-elements' if identity == 'maritime-completion-notice' else 'planetologist-elements'
        path = folder / f'{stem}.{suffix}.private.json'
        measured = read(path)
        require(measured['frame_sha256'] == source['frame_sha256'], 'Original notice measurement refers to another frame')
        elements = measured['elements']
        if identity == 'asteroid-notice':
            correction_path = folder / f'{stem}.punctuation-proof.private.json'
            proof = read(correction_path)
            glyphs = proof['glyph_comparison']
            require(proof['frame_sha256'] == source['frame_sha256'] and proof['raw_ocr_receipt_sha256'] == sha(path)
                    and proof['inferred_character'] == '!' and glyphs[0]['mask_sha256'] == glyphs[1]['mask_sha256']
                    and 'UNIVERSITY BASEL' in elements[1]['label'], 'Original strike punctuation calibration differs')
            source['punctuation_source_sha256'] = sha(correction_path)
            elements[1]['label'] = elements[1]['label'].replace('UNIVERSITY BASEL', 'UNIVERSITY BASE!')
    else:
        path, point = hud[turn + 2100]
        require(point['map_frame']['sha256'] == source['frame_sha256'] and point['native_world']['sha256'] == source['checkpoint_sha256'],
                'Original settled HUD and checkpoint refer to different sources')
        elements = [dict(id=e['id'], label=e['painted_label'], bounds=e['bounds'], measurement='glyph-pixels')
                    for e in point['original_hud'] if e['agrees_with_expected']]
    source['paint_source_sha256'] = sha(path)
    return elements


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    folder = root / 'campaign'
    session_path = folder / 'session.private.json'
    session = read(session_path)
    hud = {}
    for milestone in (590, 600):
        timeline = root / f'post-retirement-follow-on-{milestone}.private.json'
        for point in read(timeline)['all_worlds']:
            hud[point['calendar']['year']] = (timeline, point)
    worlds, route, states = {}, [], []
    for i, (identity, stem, turn, _, _, _) in enumerate(STAGES):
        state, source_sha, frame_sha = checkpoint(folder, stem)
        states.append(state)
        source = dict(checkpoint_sha256=source_sha, frame_sha256=frame_sha)
        paint = measured_paint(folder, identity, stem, turn, source, hud)
        dust = None
        if i in DUST:
            witness = folder / f'{stem}.dust-cloud.private.json'
            observed = read(witness)
            require((observed['checkpoint_sha256'], observed['frame_sha256']) == (source_sha, frame_sha),
                    'Original dust-cloud witness refers to another checkpoint or frame')
            source['dust_source_sha256'] = sha(witness)
            dust = {key: observed[key] for key in ('stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes')}
        project = None
        if i in PROJECT:
            project_stem = PROJECT[i][0]
            project_state, native_sha, native_frame = checkpoint(folder, project_stem)
            require(project_state == state, 'Original Maritime direct project world differs from the settled checkpoint')
            witness = folder / f'{project_stem}.maritime.private.json'
            observed = read(witness)
            require((observed['checkpoint_sha256'], observed['frame_sha256']) == (native_sha, native_frame)
                    and len(observed['raw_location_slots']) >= 11 and observed['raw_location_slots'][10] == observed['project_location_slot'],
                    'Original Maritime installed index witness differs')
            source['maritime_checkpoint_sha256'] = native_sha
            source['maritime_frame_sha256'] = native_frame
            source['maritime_source_sha256'] = sha(witness)
            project = {key: observed[key] for key in ('project_name', 'project_location_slot', 'project_city_queue')} | {'index': 10}
        route.append(dict(id=identity, checkpoint=stem, native_turn=state['native']['turn'], year=turn + 2100,
                          modal=state['all_faction_diplomacy']['modal'], source=source, world=append_world(worlds, state),
                          paint=paint, native_dust=dust, maritime=project))
    saves = []
    for expected in SAVES:
        milestone = expected['completed_turns']
        save = root / 'saves' / f'TRACE{milestone}.SAV'
        receipt = read(folder / f'save-{milestone}.private.json')
        require(save.stat().st_mode & 0o077 == 0 and sha(save) == receipt['sha256'] and save.stat().st_size == receipt['byte_count'],
                'Original private Save Game differs')
        saves.append({key: receipt[key] for key in expected})
    journal = [json.loads(line) for line in (folder / 'actions.private.jsonl').read_text().splitlines()]
    return dict(version=1, mode='one consecutive original campaign', coordinates=COORDINATES,
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                source_saves=saves, worlds=worlds, route=route, scoped_terrain=terrain_projection(states),
                original_acknowledgments=[action_projection(folder, journal, index) for index, _, _ in ACTIONS])


def verify_impact(worlds, terrain):
    before, struck, *after = [{(city['x'], city['y']): city for city in world['native']['bases']} for world in worlds]
    lost = {tile: (city['runtime_id'], city['owner'], city['population']) for tile, city in before.items() if tile not in struck}
    require(lost == LOST_CITIES and struck.keys() <= before.keys(), 'Original strike lost city identity, ownership, or pre-strike population differs')
    require(all((before[tile]['owner'], before[tile]['population']) == (city['owner'], city['population']) for tile, city in struck.items())
            and all(LOST_CITIES.keys().isdisjoint(cities) for cities in after), 'Original observed surviving or lost city trajectory differs')
    require(tuple(terrain['columns']) == TERRAIN_FIELDS, 'Original terrain context fields differ')
    rows = terrain['impact_changes']
    tiles = [tuple(row['tile']) for row in rows]
    require(len(rows) == 455 and tiles == sorted(set(tiles)) and all(0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0 for x, y in tiles),
            'Original impact terrain tile coverage differs')
    require(all(len(row['before']) == len(row['pending']) == len(TERRAIN_FIELDS) and row['before'] != row['pending'] for row in rows),
            'Original changed terrain native fields differ')
    counts = Counter(index for row in rows for index, (before, after) in enumerate(zip(row['before'], row['pending'], strict=True)) if before != after)
    require(tuple(counts[i] for i in range(len(TERRAIN_FIELDS))) == CHANGE_COUNTS, 'Original impact terrain field census differs')
    expected_contours = [dict(tile=row['tile'], values=[row['before'][1], *([row['pending'][1]] * (len(STAGES) - 1))])
                         for row in rows if row['before'][1] != row['pending'][1]]
    require(terrain['contour_checkpoints'] == expected_contours and dict((tuple(row['tile']), row['values']) for row in expected_contours)[(12, 8)] == [64] + [70] * (len(STAGES) - 1),
            'Original contour and epicenter persistence differ')


def verify_stage(index, row, world):
    identity, stem, turn, cities, units, modal = STAGES[index]
    native = world['native']
    require((row['id'], row['checkpoint'], row['native_turn'], row['year'], native['turn'], row['modal']) == (identity, stem, turn, 2100 + turn, turn, modal)
            and (len(native['bases']), len(native['units'])) == (cities, units), 'Original asteroid stage clock, modality or actor census differs')
    require(all(SHA256.fullmatch(value) for value in row['source'].values()), 'Original asteroid checkpoint provenance differs')
    rectangles(row['paint'])
    paint = {element['id']: (element['label'], element['bounds']) for element in row['paint']}
    if modal:
        require(paint == NOTICES[identity], 'Original asteroid or Maritime notice geometry differs')
    else:
        require(paint == {'mission-year': (f'MISSION YEAR {row["year"]}', [789, 729, 890 if turn == 584 else 889, 738]),
                          'turn-complete': ('TURN COMPLETE', [839, 579, 957, 589])}, 'Original asteroid settled HUD geometry differs')
    observed = row['native_dust']
    if index in DUST:
        require(observed['stored_dust_cloud_word'] == DUST[index], 'Original stored dust-cloud word differs')
        require(set(observed['native_treasuries']) == {f'player:{owner}' for owner in range(1, 8)}, 'Original dust observation treasury coverage differs')
        require([(row['slot'], row['owner'], row['tile']) for row in observed['city_stored_intakes']] ==
                [(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in native['bases']],
                'Original dust observation city intake coverage differs')
    else:
        require(observed is None, 'Original stage acquired unwitnessed dust data')
    project = row['maritime']
    if index in PROJECT:
        _, installed, slot, production, minerals = PROJECT[index]
        require((project['index'], project['project_name'], project['project_location_slot']) == (10, 'The Maritime Control Center', installed),
                'Original Maritime installed project witness differs')
        expected = dict(base_slot=slot, owner=7, tile=[4, 76], project=production, waiting=[], minerals=minerals)
        require(project['project_city_queue'] == expected and expected in world['queues'], 'Original Maritime city queue or location differs')
    else:
        require(project is None, 'Original stage acquired unwitnessed Maritime data')
    if identity == 'pre-maritime-map':
        require(dict(base_slot=7, owner=7, tile=[4, 76], project=-80, waiting=[], minerals=358) in world['queues'],
                'Original Maritime pre-completion mineral stock differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign' and document['coordinates'] == COORDINATES,
            'Original asteroid observation scope differs')
    provenance = document['provenance']
    require(all(provenance[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == provenance['source_sha256'] and SHA256.fullmatch(provenance['session_receipt_sha256']),
            'Original asteroid session provenance differs')
    require(document['source_saves'] == SAVES, 'Original asteroid Save Game receipts differ')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original asteroid stage census differs')
    for key, world in worlds.items():
        validate_native(world)
        require(key == world_hash(world), 'Original asteroid whole-world fingerprint differs')
    observed_worlds = [worlds[row['world']] for row in route]
    for i, (row, world) in enumerate(zip(route, observed_worlds, strict=True)):
        verify_stage(i, row, world)
    verify_impact(observed_worlds, document['scoped_terrain'])
    require(world_hash([dict(source=row['source'], world=row['world']) for row in route]) == SOURCES_DIGEST,
            'Original asteroid source and world fingerprints differ')
    require(world_hash([row['native_dust'] for row in route]) == DUST_DIGEST, 'Original dust witness fingerprint differs')
    require(world_hash(document['scoped_terrain']) == TERRAIN_DIGEST, 'Original terrain witness fingerprint differs')
    acknowledgments = document['original_acknowledgments']
    require(len(acknowledgments) == len(ACTIONS), 'Original asteroid acknowledgment count differs')
    for action, (index, year, point) in zip(acknowledgments, ACTIONS, strict=True):
        require(action == dict(index=index, action='click', native_year=year, point=point, frame_sha256=action['frame_sha256'])
                and SHA256.fullmatch(action['frame_sha256']), 'Original asteroid acknowledgment timing or point differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    record = commands.add_parser('extract')
    record.add_argument('owner_only_root', type=Path)
    record.add_argument('output', type=Path)
    verify = commands.add_parser('validate')
    verify.add_argument('observation', type=Path)
    args = parser.parse_args()
    document = extract(args.owner_only_root) if args.command == 'extract' else read(args.observation)
    validate(document)
    if args.command == 'extract':
        with args.output.open('x', encoding='utf-8') as output:
            output.write(json.dumps(document, indent=2, ensure_ascii=False) + '\n')
    print(f"Validated {len(document['route'])} original asteroid and dust-cloud stages")


if __name__ == '__main__':
    main()
