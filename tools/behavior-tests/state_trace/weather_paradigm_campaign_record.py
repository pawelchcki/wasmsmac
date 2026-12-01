#!/usr/bin/env python3
"""Normalize the original Weather Paradigm authorization, build and persistence."""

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
    ('before-authorization', 'my2456', 356, 17, 50, 0, 29, None),
    ('weather-authorized', 'campaign-my2457-lal-weather-authorization', 356, 17, 53, -72, 7, None),
    ('nearing-breakthrough', 'campaign-my2472-weather-nearing', 371, 21, 46, -72, 210, -1),
    ('weather-built', 'campaign-my2473-weather-completed', 372, 20, 46, -72, 6, 6),
    ('merchant-authorized', 'campaign-my2473-lal-merchant-authorization', 372, 20, 46, -73, 6, 6),
    ('settled-complete', 'my2473', 373, 20, 46, -73, 6, 6),
    ('persisted-next-year', 'my2474', 374, 20, 46, -73, 22, 6),
)
ACKNOWLEDGMENTS = ((1009, 2457, [511, 432]), (1052, 2472, [511, 432]), (1056, 2472, [511, 498]), (1058, 2473, [511, 432]))
NOTICES = {
    'weather-authorized': (
        ('heading', 'NETFLASH!', [473, 266, 547, 276]),
        ('line-1', 'BROTHER LAL OF THE PEACEKEEPERS HAS AUTHORIZED A SECRET PROJECT', [389, 293, 836, 308]),
        ('line-2', 'THE WEATHER PARADIGM', [389, 313, 645, 328]),
        ('ok', 'OK', [182, 422, 840, 442]),
    ),
    'nearing-breakthrough': (
        ('heading', 'SECURITY CHIEF', [454, 266, 569, 276]),
        ('line-1', 'THE WEATHER PARADIGM', [388, 293, 799, 308]),
        ('line-2', 'NEARING A MAJOR BREAKTHROUGH!', [389, 313, 593, 328]),
        ('ok', 'OK', [182, 422, 840, 442]),
    ),
    'weather-built': (
        ('heading', 'OPERATIONS DIRECTOR', [428, 212, 592, 222]),
        ('builds', 'U.N. HEADQUARTERS (PEACEKEEPER) BUILDS THE WEATHER PARADIGM.', [389, 459, 834, 474]),
        ('ok', 'OK', [182, 488, 840, 508]),
    ),
    'merchant-authorized': (
        ('heading', 'NETFLASH!', [473, 266, 547, 276]),
        ('line-1', 'BROTHER LAL OF THE PEACEKEEPERS HAS AUTHORIZED A SECRET PROJECT', [389, 293, 836, 308]),
        ('line-2', 'THE MERCHANT EXCHANGE', [389, 313, 654, 328]),
        ('ok', 'OK', [182, 422, 840, 442]),
    ),
}
SAVE = 'fd5fe109ec3c67278eda74f2e31ee785bdba1cc87e3c5008af055608421ac7cf'
STOCKS = [29, 7, 17, 28, 40, 52, 64, 77, 90, 105, 120, 135, 150, 165, 180, 195, 210, 6, 22]


def city_queue(payload):
    return next(row for row in payload['queues'] if row['tile'] == [14, 60])


def project_proof(root, stem, source):
    if stem.startswith('my'):
        project_path = root / 'native-secret-project-locations' / (stem + '-native-projects.private.json')
        document = read(project_path)
        captured = document['source_sha256'], document['weather_native_location_slot'], document['peacekeepers_capital_queue']
    else:
        project_path = root / 'campaign' / (stem + '.project.private.json')
        document = read(project_path)
        require(document['frame_sha256'] == source['frame_sha256'], 'Original native project proof refers to another input frame')
        captured = document['checkpoint_sha256'], document['weather_location_slot'], document['capital_queue']
    digest, location, queue = captured
    require(digest == source['checkpoint_sha256'] and document['weather_name'] == 'The Weather Paradigm',
            'Original native project proof refers to another source world')
    return dict(native_turn=document['native_turn'], project_index=2, weather_location_slot=location, raw_location_slots=document['raw_location_slots'],
                capital_queue=queue, source_sha256=sha(project_path))


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    directory = root / 'campaign'
    session_path = directory / 'session.private.json'
    session = read(session_path)
    paint_path = directory / 'weather-paradigm-campaign.elements.private.json'
    paint = read(paint_path)
    journal = [json.loads(line) for line in (directory / 'actions.private.jsonl').read_text().splitlines()]
    route, worlds, progress = [], {}, []
    for identity, stem, _, _, _, _, _, location in STAGES:
        frame = stem + ('-map.png' if stem.startswith('my') else '.png')
        checkpoint = directory / (stem + '.private.json')
        record = read(checkpoint)
        payload = record.get('state', record)
        source = {'checkpoint_sha256': sha(checkpoint), 'frame_sha256': sha(directory / frame)}
        require(paint[stem]['frame_sha256'] == source['frame_sha256'], 'Original Weather presentation proof refers to a different frame')
        proof = project_proof(root, stem, source) if location is not None else None
        native, diplomacy = payload['native'], payload['all_faction_diplomacy']
        route.append(dict(id=identity, checkpoint=stem, year=native['turn'] + 2100, native_turn=native['turn'],
                          source=source, world=append_world(worlds, payload), paint=paint[stem]['elements'], project_measurement=proof,
                          original_ui={key: diplomacy[key] for key in ('modal', 'session', 'commlink', 'peer_slot')}))
    for year in range(2456, 2475):
        checkpoint = directory / f'my{year}.private.json'
        entry = read(checkpoint)
        witness = root / 'native-secret-project-locations' / f'my{year}-native-projects.private.json'
        readback = None
        if 2461 <= year <= 2474:
            data = read(witness)
            require(data['source_sha256'] == sha(checkpoint) and data['peacekeepers_capital_queue'] == city_queue(entry['state']),
                    'Original settled project location does not match the queue checkpoint')
            readback = {'actual_slot': data['weather_native_location_slot'], 'source_sha256': sha(witness)}
        progress.append(dict(year=entry['year'], native_turn=entry['native_turn'], queue=city_queue(entry['state']),
                             checkpoint_sha256=sha(checkpoint), weather_readback=readback))
    current = read(directory / 'save-370.private.json')
    save = root / 'saves' / 'TRACE370.SAV'
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == current['sha256'], 'Original private Save Game differs')
    return dict(version=1, mode='one consecutive original campaign',
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
                worlds=worlds, route=route, queue_progress=progress, paint_source_sha256=sha(paint_path),
                acknowledgment=[action_projection(directory, journal, index) for index, _, _ in ACKNOWLEDGMENTS],
                source_save={key: current[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')})


def verify_paint(row):
    identity = row['id']
    elements = row['paint']
    rectangles(elements)
    if identity in NOTICES:
        expected = NOTICES[identity]
        require(len(elements) == len(expected) and all(elt['id'] == name and phrase in elt['label'] and elt['bounds'] == rectangle
                for elt, (name, phrase, rectangle) in zip(elements, expected, strict=True)), 'Original project announcement or measured OK differs')
    else:
        paint = {elt['id']: (elt['label'], elt['bounds']) for elt in elements}
        require(paint.get('mission-year') in [(f"MISSION YEAR {row['year']}", [789, 729, x, 738]) for x in (889, 890)]
                and paint.get('turn-complete') == ('TURN COMPLETE', [839, 579, 957, 589]), 'Original project map HUD differs')


def verify_stage(row, spec, world):
    identity, stem, turn, bases, units, project, minerals, location = spec
    native = world['native']
    require((row['id'], row['checkpoint'], row['native_turn'], row['year'], native['turn']) == (identity, stem, turn, 2100 + turn, turn)
            and (len(native['bases']), len(native['units'])) == (bases, units)
            and all(SHA256.fullmatch(value) for value in row['source'].values()), 'Original project stage date, source or all-world census differs')
    modal = int(identity in NOTICES)
    require(row['original_ui'] == {'modal': modal, 'session': 0, 'commlink': 0, 'peer_slot': 6 if modal else 7},
            'Original project notice modal differs')
    queue = city_queue(world)
    require(queue == dict(base_slot=6, owner=7, tile=[14, 60], project=project, waiting=[], minerals=minerals),
            'Original capital project or mineral chain differs')
    proof = row['project_measurement']
    if location is None:
        require(proof is None, 'Original unmeasured project slot was assigned a value')
    else:
        require((proof['native_turn'], proof['project_index'], proof['weather_location_slot'], proof['capital_queue'])
                == (turn, 2, location, queue) and len(proof['raw_location_slots']) == 64
                and proof['raw_location_slots'][2] == location and SHA256.fullmatch(proof['source_sha256']),
                'Original native Weather Paradigm completion location differs')
    verify_paint(row)


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'Original Weather observation scope differs')
    source = document['provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']) and SHA256.fullmatch(document['paint_source_sha256']),
            'Original Weather source provenance differs')
    save = document['source_save']
    require(save == dict(native_turn=371, year=2471, completed_turns=370, byte_count=223628, sha256=SAVE),
            'Original Weather Save Game provenance differs')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(worlds) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original Weather stage census differs')
    for identity, world in worlds.items():
        validate_native(world)
        require(identity == world_hash(world), 'Original Weather world fingerprint differs')
    for row, spec in zip(route, STAGES, strict=True):
        verify_stage(row, spec, worlds[row['world']])
    progress = document['queue_progress']
    require([row['year'] for row in progress] == list(range(2456, 2475)), 'Original Weather settled queue history is incomplete')
    for row, stock in zip(progress, STOCKS, strict=True):
        year = row['year']
        project = 0 if year == 2456 else -72 if year <= 2472 else -73
        expect_queue = dict(base_slot=6, owner=7, tile=[14, 60], project=project, waiting=[], minerals=stock)
        require(row['native_turn'] == year - 2100 and row['queue'] == expect_queue and SHA256.fullmatch(row['checkpoint_sha256']),
                'Original Weather observed capital mineral history differs')
        readback = row['weather_readback']
        if year < 2461:
            require(readback is None, 'Original unmeasured settled project location was assigned a value')
        else:
            require(readback['actual_slot'] == (-1 if year <= 2472 else 6) and SHA256.fullmatch(readback['source_sha256']),
                    'Original settled Weather installation provenance differs')
    require(tuple((row['index'], row['native_year'], row['point']) for row in document['acknowledgment']) == ACKNOWLEDGMENTS
            and all(row['action'] == 'click' and SHA256.fullmatch(row['frame_sha256']) for row in document['acknowledgment']),
            'Original project acknowledgment input or native timing differs')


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
    print('Validated original Weather Paradigm authorization, completion and native persistence')


if __name__ == '__main__':
    main()
