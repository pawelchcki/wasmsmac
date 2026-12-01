#!/usr/bin/env python3
"""Normalize the original campaign's late rival settlements and city ownership."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, FACTIONS, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


YEARS = tuple(range(2431, 2452))
VIEWPORT = [1024, 768]
COUNTS = (8, 12, 15, 15, 18, 18) + (17,) * 15
ARRIVALS = (
    (2432, 4, (4, 76), 8, 1), (2432, 5, (28, 28), 9, 1), (2432, 6, (14, 24), 10, 1), (2432, 7, (12, 48), 11, 1),
    (2433, 2, (31, 1), 12, 2), (2433, 3, (17, 1), 13, 1), (2433, 5, (36, 70), 14, 1),
    (2435, 2, (35, 1), 15, 1), (2435, 4, (1, 53), 16, 1), (2435, 5, (36, 20), 17, 0),
)
TRANSFERS = (
    (2445, (1, 53), 15, 4, 7, 3, 2, 23),
    (2446, (1, 53), 15, 7, 4, 2, 2, 23),
    (2446, (12, 8), 2, 3, 5, 6, 5, 29),
)
TILES = {(19, 67), (13, 67), (12, 8)} | {tile for _, _, tile, _, _ in ARRIVALS}
TILE_COLUMNS = ('x', 'y', 'climate', 'contour', 'region', 'visibility_mask', 'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
SAVE = '389d096b7eec7b76d6e123c62294163428a8209b0cadc8a84223e949f8fa7255'


def native_targets(world):
    return {tuple(value[1:3]): value[1:] for value in world['world_tiles']['tiles'] if tuple(value[1:3]) in TILES}


def events(points, worlds):
    changes = {'new_sites': [], 'disappeared_cities': [], 'ownership_transfers': []}
    for before_stage, after_stage in zip(points, points[1:]):
        previous = worlds[before_stage['world']]['native']
        current = worlds[after_stage['world']]['native']
        before = {(base['x'], base['y']): base for base in previous['bases']}
        after = {(base['x'], base['y']): base for base in current['bases']}
        for tile in sorted(after.keys() - before.keys(), key=lambda key: after[key]['runtime_id']):
            city = after[tile]
            prior = [unit['runtime_id'] for unit in previous['units'] if unit['owner'] == city['owner'] and unit['prototype_id'] == 0
                     and (unit['x'], unit['y']) == tile]
            changes['new_sites'].append(dict(year=after_stage['year'], tile=list(tile), city_slot=city['runtime_id'],
                                              owner=city['owner'], population=city['population'], prior_same_owner_pod_slots=prior))
        for tile in sorted(before.keys() - after.keys()):
            city = before[tile]
            tiles_before, tiles_after = ({tuple(row[:2]): row for row in stage['site_tiles']} for stage in (before_stage, after_stage))
            nearby = [[unit['runtime_id'], unit['owner'], unit['prototype_id'], unit['x'], unit['y']] for unit in previous['units']
                      if max(abs(unit['x'] - tile[0]), abs(unit['y'] - tile[1])) <= 2]
            changes['disappeared_cities'].append(dict(year=after_stage['year'], tile=list(tile), city_slot_before=city['runtime_id'],
                                                       owner_before=city['owner'], population_before=city['population'],
                                                       tile_before=tiles_before[tile], tile_after=tiles_after[tile], nearby_actors_before=nearby))
        for tile in sorted(before.keys() & after.keys()):
            old, new = before[tile], after[tile]
            if old['owner'] == new['owner']:
                continue
            actors = [[unit['runtime_id'], unit['prototype_id'], unit['prototype_name']] for unit in current['units']
                      if unit['owner'] == new['owner'] and (unit['x'], unit['y']) == tile]
            changes['ownership_transfers'].append(dict(year=after_stage['year'], tile=list(tile), city_slot_before=old['runtime_id'],
                city_slot_after=new['runtime_id'], owner_before=old['owner'], owner_after=new['owner'],
                population_before=old['population'], population_after=new['population'], on_tile_new_owner_actors=actors))
    return changes


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    source = root / 'campaign'
    session_path = source / 'session.private.json'
    session = read(session_path)
    hud_path = source / 'hud-through-2451.private.json'
    hud = read(hud_path)
    hud_by_year = {frame['year']: frame for frame in hud['frames']}
    worlds, timeline = {}, []
    for year in YEARS:
        raw_path = source / f'my{year}.private.json'
        frame_path = source / f'my{year}-map.png'
        row = read(raw_path)
        world = row['state']
        painted = hud_by_year[year]
        require(painted['sha256'] == sha(frame_path), f'Original frame readback differs at MY{year}')
        coordinates = native_targets(world)
        timeline.append(dict(year=row['year'], native_turn=row['native_turn'], completed_turns=row['completed_turns'],
                             world=append_world(worlds, world), site_tiles=[coordinates[tile] for tile in sorted(coordinates)],
                             source={'checkpoint_sha256': sha(raw_path), 'frame_sha256': painted['sha256']},
                             paint=[dict(id=item['id'], role='text', label=item['painted_label'], bounds=item['bounds'])
                                    for item in painted['elements'] if item['agrees_with_expected']]))
    later_name_path = source / 'my2451-native-city-names.private.json'
    later_names = read(later_name_path)
    save = source / 'save-350.private.json'
    save_receipt = read(save)
    bytes_path = root / 'saves' / 'TRACE350.SAV'
    require(bytes_path.stat().st_mode & 0o077 == 0 and sha(bytes_path) == save_receipt['sha256'], 'Original private Save Game differs')
    return dict(version=1, mode='one consecutive original campaign',
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': VIEWPORT},
                terminal_save={key: save_receipt[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')},
                terrain_columns=list(TILE_COLUMNS), hud_receipt_sha256=sha(hud_path), worlds=worlds, timeline=timeline,
                changes=events(timeline, worlds), later_names=later_names | {'source_sha256': sha(later_name_path)})


def validate_native(world):
    native = world['native']
    players = native['players']
    require([row['id'] for row in players] == list(range(1, 8)) and tuple(row['faction_filename'] for row in players) == FACTIONS
            and [row['id'] for row in players if row['is_human']] == [1], 'Original seven faction identities differ')
    require(native['map'] == {'width': 40, 'height': 80} and SHA256.fullmatch(world['tile_grid_sha256']), 'Original terrain provenance differs')
    require(set(world['relationships']) == {f'player:{owner}' for owner in range(1, 8)}, 'Original directed relationships are incomplete')
    for domain in ('units', 'bases'):
        observed, locations = native[domain], world['entity_locations'][domain]
        require(len(observed) == len(locations), 'Original native actor location census differs')
        require([value['runtime_id'] for value in observed] == list(range(len(locations))), 'Original native actor slot order differs')
        for item, location in zip(observed, locations, strict=True):
            x, y = item['x'], item['y']
            require(location == dict(native_slot=item['runtime_id'], owner=item['owner'], tile=[x, y],
                                     tile_visibility_mask=location['tile_visibility_mask']) and 0 <= x < 40 and 0 <= y < 80
                    and 0 <= item['owner'] <= 7 and (x + y) % 2 == 0 and 0 <= location['tile_visibility_mask'] <= 255,
                    'Original native actor location differs')
    require(len({(base['x'], base['y']) for base in native['bases']}) == len(native['bases']) == len(world['queues']),
            'Original native city and queue coverage differs')
    for city, queue in zip(native['bases'], world['queues'], strict=True):
        require([queue['base_slot'], queue['tile'], queue['owner'], queue['project'], queue['minerals']]
                == [city['runtime_id'], [city['x'], city['y']], city['owner'], city['project_id'], city['raw_minerals']],
                'Original native queue fields differ')
    registry = world['prototype_registry']
    require(len({item['slot'] for item in registry}) == len(registry)
            and {unit['prototype_id'] for unit in native['units']} <= {item['slot'] for item in registry},
            'Original unit design registry differs')


def verify_timeline(timeline, worlds):
    require(tuple(point['year'] for point in timeline) == YEARS and set(worlds) == {point['world'] for point in timeline},
            'Original consecutive expansion calendar differs')
    for point, expected_count in zip(timeline, COUNTS, strict=True):
        year = point['year']
        world = worlds[point['world']]
        require(world['native']['turn'] == point['native_turn'] == year - 2100 and point['completed_turns'] == year - 2101
                and world_hash(world) == point['world'] and all(SHA256.fullmatch(value) for value in point['source'].values()),
                'Original expansion checkpoint world or date differs')
        validate_native(world)
        require(len(world['native']['bases']) == expected_count and [(base['x'], base['y']) for base in world['native']['bases']
                if base['owner'] == 1] == [(19, 67), (13, 67)], 'Original city census or persistent Gaian tiles differ')
        tiles = point['site_tiles']
        require([tuple(tile[:2]) for tile in tiles] == sorted(TILES) and all(len(tile) == len(TILE_COLUMNS) for tile in tiles),
                'Original scoped terrain coordinates are incomplete')
        rectangles(point['paint'])
        paint = {item['id']: (item['label'], item['bounds']) for item in point['paint']}
        require(paint.get('mission-year') in [(f'MISSION YEAR {year}', [789, 729, x, 738]) for x in (889, 890)]
                and paint.get('turn-complete') == ('TURN COMPLETE', [839, 579, 957, 589])
                and set(paint) == {'mission-year', 'turn-complete'}, 'Original mission-year or Turn Complete glyph differs')


def verify_events(changes):
    arrived = changes['new_sites']
    require(tuple((row['year'], row['owner'], tuple(row['tile']), row['city_slot'], len(row['prior_same_owner_pod_slots']))
                  for row in arrived) == ARRIVALS and all(row['population'] == 1 for row in arrived),
            'Original rival arrival sites or previous pod multiplicity differ')
    require(len(changes['disappeared_cities']) == 1, 'Original disappearing city count differs')
    lost, = changes['disappeared_cities']
    require((lost['year'], lost['tile'], lost['city_slot_before'], lost['owner_before'], lost['population_before'])
            == (2437, [36, 70], 14, 5, 1) and lost['nearby_actors_before'] == [[39, 0, 8, 34, 70]]
            and lost['tile_before'][6:9] == [5, 5, 537957377] and lost['tile_after'][6:9] == [4, 5, 537953280],
            'Original disappearing city or nearby native evidence differs')
    transfers = changes['ownership_transfers']
    require(all(len(row['on_tile_new_owner_actors']) == 1 for row in transfers),
            'Original new-owner actor census differs at transferred city')
    require(tuple((row['year'], tuple(row['tile']), row['city_slot_before'], row['owner_before'], row['owner_after'],
                   row['population_before'], row['population_after'], row['on_tile_new_owner_actors'][0][0]) for row in transfers) == TRANSFERS
            and all(row['city_slot_after'] == row['city_slot_before']
                    and row['on_tile_new_owner_actors'][0][2] == 'Chaos Squad' for row in transfers),
            'Original settled city ownership transfers differ')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': VIEWPORT}
            and document['terrain_columns'] == list(TILE_COLUMNS), 'Original observation scope differs')
    source = document['provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']) and SHA256.fullmatch(document['hud_receipt_sha256']),
            'Original campaign source provenance differs')
    anchor = document['terminal_save']
    require((anchor['native_turn'], anchor['year'], anchor['completed_turns'], anchor['sha256']) == (351, 2451, 350, SAVE)
            and anchor['byte_count'] == 222656, 'Original expansion Save Game provenance differs')
    points, worlds = document['timeline'], document['worlds']
    verify_timeline(points, worlds)
    changes = document['changes']
    require(changes == events(points, worlds), 'Original derived city and pod events differ from full worlds')
    verify_events(changes)
    names = document['later_names']
    final = points[-1]
    require(names['year'] == 2451 and names['native_turn'] == 351 and SHA256.fullmatch(names['source_sha256'])
            and (names['chronology_checkpoint_sha256'], names['settled_frame_sha256'])
            == (final['source']['checkpoint_sha256'], final['source']['frame_sha256']), 'Original late city name provenance differs')
    locations = [(row['native_slot'], row['owner'], row['tile']) for row in worlds[final['world']]['entity_locations']['bases']]
    require(locations == [(row['native_slot'], row['owner'], row['tile']) for row in names['locations']]
            and all(row['original_name'] for row in names['locations']), 'Original city names and native locations differ')
    confirmed = {tuple(row['tile']): row['original_name'] for row in names['locations']}
    require(confirmed[1, 53] == 'Morgan Collections' and confirmed[12, 8] == 'University Base', 'Original city transfer names differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    capture = commands.add_parser('extract')
    capture.add_argument('owner_only_root', type=Path)
    capture.add_argument('output', type=Path)
    audit = commands.add_parser('validate')
    audit.add_argument('record', type=Path)
    args = parser.parse_args()
    document = extract(args.owner_only_root) if args.command == 'extract' else read(args.record)
    validate(document)
    if args.command == 'extract':
        args.output.write_text(json.dumps(document, indent=2) + '\n')
    print('Validated original rival expansion, disappearance and ownership transfers')


if __name__ == '__main__':
    main()
