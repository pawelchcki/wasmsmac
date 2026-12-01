#!/usr/bin/env python3
"""Normalize one original Prometheus Virus notice and observed city populations."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import validate_native


STAGES = (
    ('pre-turn-map', 'my2533', 433, 62, 0),
    ('outbreak-notice', 'campaign-my2534-prometheus-epidemic', 434, 64, 1),
    ('acknowledged-map', 'my2534', 434, 63, 0),
    ('next-year-map', 'my2535', 435, 65, 0),
)
NOTICE = {
    'heading': ('OPERATIONS DIRECTOR', [428, 266, 592, 276]),
    'line-1': ('PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT NEW JERUSALEM! ALL', [389, 293, 810, 308]),
    'line-2': ('BASES WITHIN 4 SQUARES OF NEW JERUSALEM AFFECTED, EXCEPT THOSE', [389, 313, 833, 328]),
    'line-3': ('WITH HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES! (RADIUS OF', [388, 333, 814, 348]),
    'line-4': ('EFFECT EQUALS HALF BASE’S POPULATION).', [389, 353, 642, 368]),
    'ok': ('OK', [182, 422, 840, 442]),
}
CITIES = ((5, 5, (9, 13), (8, 4, 4, 5)), (2, 2, (12, 8), (4, 2, 2, 2)))
SAVE = {'completed_turns': 430, 'native_turn': 431, 'year': 2531, 'byte_count': 225688,
        'sha256': '2075c3ea1cb59037700b2e487b277d03d2a8bcdd354157e5ae9da110715ed580'}
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    folder = root / 'campaign'
    session_path = folder / 'session.private.json'
    session = read(session_path)
    paint_path = folder / 'prometheus-epidemic.elements.private.json'
    measured = read(paint_path)
    worlds, route = {}, []
    for key, stem, _, _, _ in STAGES:
        checkpoint = folder / (stem + '.private.json')
        frame = folder / (stem + ('-map.png' if stem.startswith('my') else '.png'))
        record = read(checkpoint)
        state = record.get('state', record)
        turn = state['native']['turn']
        paint = measured[stem]
        require(paint['frame_sha256'] == sha(frame), f'Original epidemic measurement refers to another frame at {key}')
        route.append(dict(id=key, checkpoint=stem, native_turn=turn, year=2100 + turn, modal=state['all_faction_diplomacy']['modal'],
                          source={'checkpoint_sha256': sha(checkpoint), 'frame_sha256': paint['frame_sha256']},
                          world=append_world(worlds, state), paint=paint['elements']))
    save = root / 'saves' / 'TRACE430.SAV'
    verified = read(folder / 'save-430.private.json')
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == verified['sha256'] and save.stat().st_size == verified['byte_count'],
            'Original private Save Game differs')
    journal = [json.loads(line) for line in (folder / 'actions.private.jsonl').read_text().splitlines()]
    return dict(version=1, mode='one consecutive original campaign', coordinates=COORDINATES,
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                source_save={key: verified[key] for key in SAVE}, paint_source_sha256=sha(paint_path), worlds=worlds, route=route,
                original_acknowledgment=action_projection(folder, journal, 1251))


def observed_cities(world):
    return {(row['x'], row['y']): row for row in world['native']['bases']}


def verify_populations(route_worlds):
    cities = [observed_cities(world) for world in route_worlds]
    first, pending, *later = cities
    require(first.keys() == pending.keys() and all(first.keys() == current.keys() for current in later),
            'Original outbreak excerpt city coordinates differ')
    decreased = {tile for tile, before in first.items() if pending[tile]['population'] < before['population']}
    require(decreased == {key[2] for key in CITIES}, 'Original outbreak observed city reductions differ')
    for slot, owner, tile, populations in CITIES:
        for stage, population in zip(cities, populations, strict=True):
            city = stage[tile]
            require((city['runtime_id'], city['owner'], city['population']) == (slot, owner, population),
                    'Original affected city slot, owner or population differs')


def verify_paint(rows):
    for row in rows:
        rectangles(row['paint'])
        actual = {element['id']: (element['label'], element['bounds']) for element in row['paint']}
        if row['id'] == 'outbreak-notice':
            require(actual == NOTICE, 'Original Prometheus notice or measured acknowledgment differs')
        else:
            year = row['year']
            expected = {'mission-year': (f'MISSION YEAR {year}', [789, 729, 890 if year == 2534 else 889, 738]),
                        'turn-complete': ('TURN COMPLETE', [839, 579, 957, 589])}
            require(actual == expected, 'Original outbreak map HUD differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign' and document['coordinates'] == COORDINATES,
            'Original epidemic observation scope differs')
    source = document['provenance']
    require(all(source[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']) and SHA256.fullmatch(document['paint_source_sha256']),
            'Original epidemic session source differs')
    require(document['source_save'] == SAVE, 'Original epidemic Save Game receipt differs')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original epidemic stage census differs')
    for key, world in worlds.items():
        validate_native(world)
        require(key == world_hash(world), 'Original epidemic whole-world fingerprint differs')
    for row, (identity, stem, turn, units, modal) in zip(route, STAGES, strict=True):
        native = worlds[row['world']]['native']
        require((row['id'], row['checkpoint'], row['native_turn'], row['year'], native['turn'], row['modal']) == (identity, stem, turn, 2100 + turn, turn, modal)
                and (len(native['bases']), len(native['units'])) == (24, units)
                and set(row['source']) == {'checkpoint_sha256', 'frame_sha256'} and all(SHA256.fullmatch(val) for val in row['source'].values()),
                'Original epidemic checkpoint calendar, modality or provenance differs')
    verify_paint(route)
    verify_populations([worlds[row['world']] for row in route])
    ack = document['original_acknowledgment']
    require(ack == dict(index=1251, action='click', native_year=2534, point=[511, 432], frame_sha256=ack['frame_sha256'])
            and SHA256.fullmatch(ack['frame_sha256']), 'Original epidemic acknowledgment timing or point differs')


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
        args.output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + '\n')
    print(f"Validated {len(document['route'])} original Prometheus Virus stages")


if __name__ == '__main__':
    main()
