#!/usr/bin/env python3
"""Normalize the original campaign's Solar Flares notice and stored city intakes."""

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
    ('pre-turn-map', 'my2665', 565, 41, 128, 0, None),
    ('flare-announcement', 'campaign-my2666-planetary-solar-flare-announcement', 566, 42, 128, 1, 1),
    ('acknowledged-map', 'my2666', 566, 42, 128, 0, None),
    ('first-following-map', 'my2667', 567, 42, 129, 0, 2),
    ('second-following-map', 'my2668', 568, 42, 129, 0, 0),
)
NOTICE = {
    'heading': ('CHIEF PLANETOLOGIST', [430, 266, 590, 276]),
    'line-1': ('SOLAR FLARES ON ALPHA PRIME! ALL BASES PRODUCE TRIPLE ENERGY NEXT', [389, 293, 849, 308]),
    'line-2': ('TURN!', [388, 313, 416, 325]),
    'ok': ('OK', [182, 422, 840, 442]),
}
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE = {'completed_turns': 560, 'native_turn': 561, 'year': 2661, 'byte_count': 234344,
        'sha256': '779dc908379d2efb798792f0803f14cdc1c4c8341dcff299666f02e37b593d1d'}
TREASURIES = ((283, 1050, 24, 110, 14, 17, 321), (297, 1045, 24, 110, 14, 17, 358), (303, 1055, 24, 110, 14, 17, 389))
SOURCES_DIGEST = '13b7d79d9b7a642c1f3b3426bad794ac81ee72c332c3c034a3d67dd5a21682c2'
INTAKES_DIGEST = 'ff59248a6f657de65f4bef3c7c3b4218e2d098f48b880cf3fd9d958e1396edfe'


def present_map(point):
    return [dict(id=e['id'], label=e['painted_label'], bounds=e['bounds'], measurement='glyph-pixels')
            for e in point['original_hud'] if e['agrees_with_expected']]


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    folder = root / 'campaign'
    session_path = folder / 'session.private.json'
    session = read(session_path)
    settled = root / 'post-retirement-follow-on-570.private.json'
    hud = {point['calendar']['year']: point for point in read(settled)['all_worlds']}
    worlds, route = {}, []
    for key, stem, turn, _, _, modal, flare_word in STAGES:
        checkpoint = folder / f'{stem}.private.json'
        frame = folder / (f'{stem}-map.png' if stem.startswith('my') else f'{stem}.png')
        record = read(checkpoint)
        state = record.get('state', record)
        source = dict(checkpoint_sha256=sha(checkpoint), frame_sha256=sha(frame))
        if modal:
            measurement = folder / f'{stem}.planetologist-elements.private.json'
            measured = read(measurement)
            require(measured['frame_sha256'] == source['frame_sha256'], 'Original notice measurement refers to another frame')
            source['paint_source_sha256'] = sha(measurement)
            paint = measured['elements']
        else:
            point = hud[turn + 2100]
            require(point['map_frame']['sha256'] == source['frame_sha256'] and point['native_world']['sha256'] == source['checkpoint_sha256'],
                    'Original HUD and native sources differ')
            source['paint_source_sha256'] = sha(settled)
            paint = present_map(point)
        observation = None
        if flare_word is not None:
            witness = folder / f'{stem}.solar-flare.private.json'
            observed = read(witness)
            require(observed['checkpoint_sha256'] == source['checkpoint_sha256'] and observed['frame_sha256'] == source['frame_sha256'],
                    'Original native intake witness refers to another checkpoint or frame')
            source['native_intake_source_sha256'] = sha(witness)
            observation = {field: observed[field] for field in ('stored_flare_word', 'native_treasuries', 'city_stored_intakes')}
        route.append(dict(id=key, checkpoint=stem, native_turn=state['native']['turn'], year=turn + 2100,
                          modal=state['all_faction_diplomacy']['modal'], source=source, world=append_world(worlds, state),
                          paint=paint, native_intake=observation))
    verified = read(folder / 'save-560.private.json')
    save = root / 'saves' / 'TRACE560.SAV'
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == verified['sha256'] and save.stat().st_size == verified['byte_count'],
            'Original private Save Game differs')
    journal = [json.loads(line) for line in (folder / 'actions.private.jsonl').read_text().splitlines()]
    return dict(version=1, mode='one consecutive original campaign', coordinates=COORDINATES,
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                source_save={key: verified[key] for key in SAVE}, worlds=worlds, route=route,
                original_acknowledgment=action_projection(folder, journal, 1667))


def verify_intakes(projected):
    baseline, first, second = projected
    require(baseline.keys() == first.keys() == second.keys(), 'Original flare city identities or locations differ')
    for tile, sequence in {(19, 67): (5, 15, 5), (13, 67): (1, 3, 1)}.items():
        require(tuple(stage[(1, tile)] for stage in projected) == sequence, 'Original Gaian energy intake transition differs')
    hive = {key: value for key, value in baseline.items() if key[0] == 2}
    require(len(hive) == 34 and sum(hive.values()) == 98 and all(
        value > 0 and first[key] == value and second[key] == 3 * value for key, value in hive.items()),
        'Original Hive stored city intake phase differs')
    lal = [tuple(stage[key] for key in baseline if key[0] == 7) for stage in projected]
    require(len(lal[0]) == 6 and lal[0] == lal[1] and [sum(values) for values in lal] == [104, 104, 323]
            and sum(c == 3 * a for a, c in zip(lal[0], lal[2], strict=True)) == 1,
            'Original Peacekeeper stored city intake phase differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign' and document['coordinates'] == COORDINATES,
            'Original flare observation scope differs')
    provenance = document['provenance']
    require(all(provenance[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == provenance['source_sha256'] and SHA256.fullmatch(provenance['session_receipt_sha256']),
            'Original flare session provenance differs')
    require(document['source_save'] == SAVE, 'Original flare Save Game receipt differs')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original flare stage census differs')
    for key, world in worlds.items():
        validate_native(world)
        require(key == world_hash(world), 'Original flare whole-world fingerprint differs')
    projected = []
    for row, (identity, stem, turn, bases, units, modal, flare_word) in zip(route, STAGES, strict=True):
        native = worlds[row['world']]['native']
        require((row['id'], row['checkpoint'], row['native_turn'], row['year'], native['turn'], row['modal']) == (identity, stem, turn, 2100 + turn, turn, modal)
                and (len(native['bases']), len(native['units'])) == (bases, units), 'Original flare stage time, modality or actor census differs')
        expected_sources = {'checkpoint_sha256', 'frame_sha256', 'paint_source_sha256'}
        if flare_word is not None:
            expected_sources.add('native_intake_source_sha256')
        require(set(row['source']) == expected_sources and all(SHA256.fullmatch(value) for value in row['source'].values()),
                'Original flare checkpoint provenance differs')
        rectangles(row['paint'])
        paint = {element['id']: (element['label'], element['bounds']) for element in row['paint']}
        if modal:
            require(paint == NOTICE, 'Original flare notice or confirmation geometry differs')
        else:
            require(set(paint) == {'mission-year', 'turn-complete'} and paint['mission-year'][0] == f"MISSION YEAR {row['year']}"
                    and paint['mission-year'][1] == [789, 729, 889, 738]
                    and paint['turn-complete'] == ('TURN COMPLETE', [839, 579, 957, 589]), 'Original flare map HUD differs')
        observed = row['native_intake']
        if flare_word is None:
            require(observed is None, 'Original flare stage acquired unwitnessed city intake data')
            continue
        require(observed['stored_flare_word'] == flare_word, 'Original stored flare word differs')
        treasuries = observed['native_treasuries']
        slots = [f'player:{owner}' for owner in range(1, 8)]
        require(set(treasuries) == set(slots) and tuple(treasuries[slot] for slot in slots) == TREASURIES[len(projected)],
                'Original flare faction treasuries differ')
        cities = observed['city_stored_intakes']
        require([(row['slot'], row['owner'], row['tile']) for row in cities] ==
                [(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in native['bases']],
                'Original flare native city intake coverage differs')
        require(all(set(row['intake']) == {'nutrients', 'minerals', 'energy'} and all(type(value) is int for value in row['intake'].values())
                    for row in cities), 'Original native city intake fields differ')
        projected.append({(city['owner'], tuple(city['tile'])): city['intake']['energy'] for city in cities})
    verify_intakes(projected)
    require(world_hash([dict(source=row['source'], world=row['world']) for row in route]) == SOURCES_DIGEST,
            'Original flare source and world fingerprints differ')
    require(world_hash([row['native_intake'] for row in route]) == INTAKES_DIGEST, 'Original intake witness fingerprint differs')
    ack = document['original_acknowledgment']
    require(ack == dict(index=1667, action='click', native_year=2666, point=[511, 432], frame_sha256=ack['frame_sha256'])
            and SHA256.fullmatch(ack['frame_sha256']), 'Original flare acknowledgment timing or measured point differs')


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
    print(f"Validated {len(document['route'])} original Solar Flares stages")


if __name__ == '__main__':
    main()
