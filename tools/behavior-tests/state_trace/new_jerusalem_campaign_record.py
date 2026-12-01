#!/usr/bin/env python3
"""Normalize original rival production, specialists and installed city facilities."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import append_world
from state_trace.lal_organic_council_record import validate_world
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


YEARS = tuple(range(2372, 2413))
WORLD_YEARS = (2372, 2374, 2377, 2378, 2385, 2386, 2387, 2388, 2391, 2393, 2396, 2397, 2400, 2401, 2404, 2409, 2410, 2412)
MEASURED_YEARS = tuple(range(2404, 2413))
SAVES = {
    2391: (290, 219616, '3563c3460329ec8e37f2add5a82f78d09771a3b09b47f9fa71d740eed4efc34f', [1, 4, 6, 11, 27]),
    2401: (300, 219460, '294ca17cd27e40b2a7977e081b5d64fc369b79b8ac6a7625fb341e4413e8a669', [1, 4, 6, 11, 24, 27]),
}
LOCATION = {'native_slot': 5, 'owner': 6, 'tile': [9, 13]}
FACILITY_NAMES = {'17': 'Research Hospital', '24': 'Hab Complex'}


def project(directory, years, worlds):
    rows = []
    for year in years:
        source = directory / f'my{year}.private.json'
        frame = directory / f'my{year}-map.png'
        observed = read(source)
        state = observed['state']
        rows.append(dict(year=observed['year'], native_turn=observed['native_turn'], completed_turns=observed['completed_turns'],
                         city=state['native']['bases'][5], queue=state['queues'][5], location=state['entity_locations']['bases'][5],
                         faction=state['native']['players'][5], treasury=state['all_faction_diplomacy']['relationships']['player:6']['energy'],
                         world=append_world(worlds, state) if year in WORLD_YEARS else None,
                         checkpoint_sha256=sha(source), frame_sha256=sha(frame)))
    return rows


def normalize_reload(root, year, milestone):
    directory = root / f'reload-{milestone}-facilities'
    capture = directory / 'reloaded-facilities.private.json'
    reload = directory / 'reload-receipt.private.json'
    settled = root / 'campaign' / f'my{year}.private.json'
    saved = root / 'campaign' / f'save-{milestone}.private.json'
    names = ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')
    source_save = read(saved)
    actual_save = root / 'saves' / f'TRACE{milestone}.SAV'
    require(actual_save.stat().st_mode & 0o077 == 0 and sha(actual_save) == source_save['sha256'], 'Original private Save Game differs')
    state = read(capture)
    fresh = read(reload)
    require(state['complete_native_world_sha256'] == sha(directory / 'reloaded-world.private.json')
            and state['load_frame_sha256'] == sha(directory / 'reloaded-map.png')
            and state['facility_names'] == FACILITY_NAMES, 'Original reread facility provenance differs')
    authority = {key: fresh[key] for key in ('fresh_process', 'fresh_native_turn', 'original_summary_year', 'save_sha256',
                                              'exact_native_fields', 'exact_extended_fields', 'exact_diplomacy_fields',
                                              'dialog_peer_slot_before_after', 'load_controls', 'summary_controls')}
    return dict(year=year, source_save={key: source_save[key] for key in names}, primary_world_sha256=sha(settled),
                facility_source_sha256=sha(capture), reload_source_sha256=sha(reload), frame_sha256=state['load_frame_sha256'],
                facilities=state['installed_by_city'], native_reload=authority)


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    campaign = root / 'campaign'
    session_path = campaign / 'session.private.json'
    worlds = {}
    primary = project(campaign, YEARS, worlds)
    measurements = []
    for year in MEASURED_YEARS:
        source = root / 'native-city-facility-workforce' / f'my{year}-native-facilities.private.json'
        point = read(source)
        require(point['facility_names'] == FACILITY_NAMES and point['new_jerusalem_workers'] == primary[year - YEARS[0]]['city'],
                'Original live city installation state does not match the settled census')
        measurements.append(dict(year=year, checkpoint_sha256=point['source_sha256'], frame_sha256=point['frame_sha256'],
                                 facility_source_sha256=sha(source), facilities=point['facilities']))
    reloads = [normalize_reload(root, year, fields[0]) for year, fields in SAVES.items()]
    session = read(session_path)
    return dict(version=1, mode='one consecutive original campaign with two separate original save reloads',
                session_provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                coordinate_space='original-map-tile', viewport={'space': 'viewport-pixels-top-left', 'size': [1024, 768]},
                city='New Jerusalem', location=LOCATION, facility_names=FACILITY_NAMES,
                primary=primary, worlds=worlds, facility_live_readbacks=measurements, facility_save_readbacks=reloads)


def verify_world_point(row, world):
    native = world['native']
    require(native['turn'] == row['native_turn'] and native['bases'][5] == row['city'] and world['queues'][5] == row['queue']
            and native['players'][5] == row['faction'] and world['entity_locations']['bases'][5] == row['location']
            and world['relationships']['player:6']['energy'] == row['treasury'], 'Original scoped city disagrees with all-player native world')


def validate_primary(document):
    points = document['primary']
    require(tuple(row['year'] for row in points) == YEARS, 'Original New Jerusalem calendar is incomplete')
    worlds = document['worlds']
    for identity, world in worlds.items():
        validate_world(world)
        require(identity == world_hash(world), 'Original all-player world fingerprint differs')
    require(set(worlds) == {row['world'] for row in points if row['world'] is not None}, 'Original all-player world coverage differs')
    for row in points:
        year, city = row['year'], row['city']
        require(row['native_turn'] == year - 2100 and row['completed_turns'] == year - 2101
                and all(SHA256.fullmatch(row[field]) for field in ('checkpoint_sha256', 'frame_sha256')), 'Original date or raw source provenance differs')
        require(row['location'].items() >= LOCATION.items() and city['owner'] == row['faction']['id'] == 6
                and city['runtime_id'] == 5 and [city['x'], city['y']] == [9, 13]
                and city['workers'] + city['specialists'] == city['population']
                and len(city['doctor_codes']) == city['specialists'] and all(job == 1 for job in city['doctor_codes']),
                'Original city location or workforce differs')
        require(row['queue'] == dict(base_slot=5, owner=6, tile=[9, 13], project=city['project_id'],
                                     waiting=[], minerals=city['raw_minerals']), 'Original city queue disagrees with native project and stock')
        if year in WORLD_YEARS:
            require(row['world'] in worlds, 'Original required checkpoint lacks all-player world')
            verify_world_point(row, worlds[row['world']])
        else:
            require(row['world'] is None, 'Original unregistered checkpoint has an unexpected world')
    return {row['year']: row for row in points}


def installed(point, world, expected):
    rows = point['facilities']
    require(len(rows) == 8 and tuple(rows[5]['installed_ids']) == tuple(expected), 'Original installed New Jerusalem facilities differ')
    for actual, location in zip(rows, world['entity_locations']['bases'], strict=True):
        ids = actual['installed_ids']
        require([actual['slot'], actual['owner'], actual['tile']] == [location['native_slot'], location['owner'], location['tile']]
                and ids == sorted(set(ids)) and all(0 <= identity < 70 for identity in ids), 'Original installed facility city ownership differs')


def validate_installation(document, primary):
    live = document['facility_live_readbacks']
    require(tuple(row['year'] for row in live) == MEASURED_YEARS, 'Original live facility dates differ')
    anchors = document['worlds']
    for point in live:
        year = point['year']
        stage = primary[year]
        require(point['checkpoint_sha256'] == stage['checkpoint_sha256'] and point['frame_sha256'] == stage['frame_sha256']
                and SHA256.fullmatch(point['facility_source_sha256']), 'Original settled/facility readback provenance differs')
        expected = [1, 4, 6, 11, 24] if year <= 2409 else [1, 4, 6, 24]
        # The city roster stays fixed across this observation window.
        installed(point, anchors[primary[2404]['world']], expected)
    reload = document['facility_save_readbacks']
    require(tuple(row['year'] for row in reload) == tuple(SAVES), 'Original paired reload scope differs')
    for point in reload:
        year = point['year']
        milestone, byte_count, digest, expected = SAVES[year]
        require(point['source_save'] == dict(native_turn=milestone + 1, year=year, completed_turns=milestone,
                                             byte_count=byte_count, sha256=digest)
                and point['primary_world_sha256'] == primary[year]['checkpoint_sha256']
                and all(SHA256.fullmatch(point[key]) for key in ('facility_source_sha256', 'reload_source_sha256', 'frame_sha256')),
                'Original paired Save Game provenance differs')
        actual = point['native_reload']
        require(actual['fresh_process'] and actual['fresh_native_turn'] == 1 and actual['original_summary_year'] == f'MISSION YEAR {year}'
                and actual['save_sha256'] == digest and actual['dialog_peer_slot_before_after'] == [7, 0]
                and actual['exact_native_fields'] == dict(turn=True, map=True, players=True, units=True, bases=True)
                and actual['exact_extended_fields'] == dict(queues=True, prototype_registry=True, world_tiles=True,
                                                             entity_locations=True, all_faction_diplomacy=False)
                and actual['exact_diplomacy_fields'] == dict(modal=True, commlink=True, session=True, peer_slot=False, relationships=True),
                'Original fresh save equality or peer reset differs')
        for kind, expected_areas in (('load_controls', {'ok': [364, 502, 510, 522], 'cancel': [513, 502, 660, 522]}),
                                     ('summary_controls', {'ok': [206, 459, 508, 479], 'cancel': [514, 459, 816, 479]})):
            require({entry['id']: entry['bounds'] for entry in actual[kind] if entry['role'] == 'button'} == expected_areas,
                    'Original fresh save painted controls differ')
        installed(point, anchors[primary[year]['world']], expected)


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign with two separate original save reloads'
            and document['coordinate_space'] == 'original-map-tile' and document['city'] == 'New Jerusalem'
            and document['viewport'] == {'space': 'viewport-pixels-top-left', 'size': [1024, 768]}
            and document['location'] == LOCATION and document['facility_names'] == FACILITY_NAMES, 'Original New Jerusalem scope differs')
    source = document['session_provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']), 'Original campaign source provenance differs')
    primary = validate_primary(document)
    validate_installation(document, primary)
    observed = [([-17, -24][index % 2], [6, 7][index % 2], 27 + 7 * (index // 2)) for index in range(9)]
    require(observed == [(primary[year]['queue']['project'], primary[year]['city']['workers'], primary[year]['queue']['minerals'])
                         for year in range(2377, 2386)], 'Original early facility/workforce alternation differs')
    require([primary[year]['queue']['project'] for year in (2385, 2386, 2387)] == [-17, -17, -17]
            and [primary[year]['city']['workers'] for year in (2385, 2386, 2387)] == [6, 7, 6],
            'Original late workforce-only oscillation differs')
    require([(primary[year]['queue']['project'], primary[year]['queue']['minerals'], primary[year]['city']['population'])
             for year in (2396, 2397, 2399, 2400)] == [(-24, 77, 7), (386, 4, 7), (386, 18, 7), (386, 25, 8)]
            and [primary[year]['city']['doctor_codes'] for year in (2409, 2410)] == [[1, 1, 1, 1], []],
            'Original observed project turnover, growth or workforce reversal differs')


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
    print('Validated original New Jerusalem queue, workforce, growth and installed facility observations')


if __name__ == '__main__':
    main()
