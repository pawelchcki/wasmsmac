#!/usr/bin/env python3
"""Normalize the original campaign's measured University elimination notice and native states."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import TILE_COLUMNS, validate_native


STAGES = (
    ('before-turn', 'my2460', 'my2460-map', 360, 49, 0, 7),
    ('security-chief', 'campaign-my2461-university-eradication', 'campaign-my2461-university-eradication', 360, 47, 1, 5),
    ('settled-after-ok', 'my2461', 'my2461-map', 361, 45, 0, 7),
)
NOTICE = (
    ('heading', 'SECURITY CHIEF', 'text', [454, 266, 569, 276]),
    ('line-1', 'THE SPARTANS HAVE ERADICATED THE UNIVERSITY! PROVOST ZAKHAROV', 'text', [388, 293, 822, 308]),
    ('line-2', 'HAS BEEN CAPTURED AND INTERROGATED.', 'text', [389, 313, 638, 328]),
    ('ok', 'OK', 'button', [182, 422, 840, 442]),
)
SAVE = '8f1682d810706be160e85e27d4ad7bb1b8c308a7b74fc36717af4bbe8e7e8316'


def stage(directory, spec, worlds):
    identity, stem, frame, _, _, _, _ = spec
    checkpoint = directory / (stem + '.private.json')
    summary = read(checkpoint)
    observed = summary.get('state', summary)
    turn = observed['native']['turn']
    source = {'checkpoint_sha256': sha(checkpoint), 'frame_sha256': sha(directory / (frame + '.png'))}
    diplomacy = observed['all_faction_diplomacy']
    terrain = [tile[1:] for tile in observed['world_tiles']['tiles'] if tile[1:3] in ([12, 8], [17, 1])]
    return dict(id=identity, checkpoint=stem, native_turn=turn, year=turn + 2100, source=source, terrain=terrain,
                original_ui={key: diplomacy[key] for key in ('modal', 'session', 'commlink', 'peer_slot')},
                world=append_world(worlds, observed), paint=[])


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    directory = root / 'campaign'
    session_path = directory / 'session.private.json'
    session = read(session_path)
    worlds = {}
    route = [stage(directory, spec, worlds) for spec in STAGES]
    notice_path = directory / (STAGES[1][1] + '.elements.private.json')
    notice = read(notice_path)
    require(notice['frame_sha256'] == route[1]['source']['frame_sha256'], 'Original notice proof is for another frame')
    route[1]['paint'] = notice['elements']
    route[1]['source']['paint_sha256'] = sha(notice_path)
    hud_path = directory / 'hud-through-2461.private.json'
    hud = {frame['year']: frame for frame in read(hud_path)['frames']}
    for row in (route[0], route[-1]):
        frame = hud[row['year']]
        require(frame['sha256'] == row['source']['frame_sha256'], 'Original settled HUD proof is for another frame')
        row['paint'] = [{'id': item['id'], 'label': item['painted_label'], 'role': 'text', 'bounds': item['bounds']}
                        for item in frame['elements'] if item['agrees_with_expected']]
        row['source']['paint_sha256'] = sha(hud_path)
    journal = [json.loads(line) for line in (directory / 'actions.private.jsonl').read_text().splitlines()]
    end_turn, waiting, _, settled = journal[1022:1026]
    require((end_turn['action'], waiting['action'], settled['action']) == ('turn-complete', 'decision-required', 'settled'),
            'Original elimination turn journal differs')
    source_save = read(directory / 'save-360.private.json')
    save = root / 'saves' / 'TRACE360.SAV'
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == source_save['sha256'], 'Original private Save Game differs')
    return dict(version=1, mode='one consecutive original campaign',
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
                terrain_columns=list(TILE_COLUMNS), worlds=worlds, route=route,
                observed_turn=dict(before=end_turn['year'], clicked=end_turn['point'], settled=settled['year'],
                                   completed_turns=settled['completed'], turn_frame_sha256=sha(directory / Path(end_turn['frame']).name),
                                   pending_screen_sha256=sha(directory / Path(waiting['frame']).name),
                                   acknowledgment=action_projection(directory, journal, 1024)),
                terminal_save={key: source_save[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')})


def verify_route(route, worlds):
    for row, spec in zip(route, STAGES, strict=True):
        identity, stem, frame, turn, units, modal, peer = spec
        world = worlds[row['world']]
        require((row['id'], row['checkpoint'], row['native_turn'], row['year']) == (identity, stem, turn, turn + 2100)
                and (world['native']['turn'], len(world['native']['units']), len(world['native']['bases'])) == (turn, units, 19)
                and row['original_ui'] == {'modal': modal, 'session': 0, 'commlink': 0, 'peer_slot': peer}
                and all(SHA256.fullmatch(value) for value in row['source'].values()), 'Original eliminated faction stage, census or modality differs')
        require([tile[:2] for tile in row['terrain']] == [[17, 1], [12, 8]] and len(row['terrain'][0]) == len(TILE_COLUMNS),
                'Original last university site terrain provenance differs')
        rectangles(row['paint'])
        if modal:
            require(tuple((item['id'], item['label'], item['role'], item['bounds']) for item in row['paint']) == NOTICE,
                    'Original Security Chief notice paint differs')
        else:
            paint = {item['id']: (item['label'], item['bounds']) for item in row['paint']}
            require(paint.get('mission-year') in [(f'MISSION YEAR {turn + 2100}', [789, 729, x, 738]) for x in (889, 890)]
                    and paint.get('turn-complete') == ('TURN COMPLETE', [839, 579, 957, 589]), 'Original settled map HUD differs')


def university_state(route, worlds):
    expected_actors = [[(25, 204, [31, 9]), (36, 195, [17, 1])], [], []]
    for index, row in enumerate(route):
        world = worlds[row['world']]
        native = world['native']
        alive = [faction['id'] for faction in native['players'] if faction['alive']]
        expected_alive = list(range(1, 8)) if index == 0 else [1, 2, 4, 5, 6, 7]
        require(alive == expected_alive, 'Original University alive flag differs')
        university = native['players'][2]
        require(university['research_target'] == 17 and university['research_accumulated'] == (206 if index == 0 else 209),
                'Original eliminated faction research projection differs')
        owned = [(unit['runtime_id'], unit['prototype_id'], [unit['x'], unit['y']]) for unit in native['units'] if unit['owner'] == 3]
        require(owned == expected_actors[index], 'Original University surviving actors differ')
        city = native['bases'][13]
        require((city['runtime_id'], [city['x'], city['y']], city['owner'], city['population'], city['workers'],
                 city['doctor_codes'], city['project_id']) == ((13, [17, 1], 3, 2, 0, [1, 1], -6) if index == 0
                                                               else (13, [17, 1], 5, 1, 1, [], 322))
                and [item['runtime_id'] for item in native['bases'] if item['owner'] == 3] == ([13] if index == 0 else [])
                and native['bases'][2]['owner'] == 5 and [native['bases'][2]['x'], native['bases'][2]['y']] == [12, 8],
                'Original final University city or former capital ownership differs')
        have = [(unit['runtime_id'], unit['owner'], unit['prototype_id']) for unit in native['units'] if [unit['x'], unit['y']] == [17, 1]]
        require(have == [[(36, 3, 195)], [(25, 5, 321)], [(24, 5, 321)]][index], 'Original final city tile unit slots differ')
        expected_tile = [17, 1, 96, 64, 1, 44, 3, 3, 537957379, 4194304]
        if index:
            expected_tile[6:8] = [5, 5]
        require(row['terrain'][0] == expected_tile, 'Original last University city terrain fields differ')
    before, during, after = [worlds[row['world']]['native']['players'][2]['owned_tech_ids'] for row in route]
    require(before == during == after, 'Original inactive University retained technology ownership differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
            and document['terrain_columns'] == list(TILE_COLUMNS), 'Original elimination observation scope differs')
    source = document['provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']), 'Original campaign source provenance differs')
    worlds, route = document['worlds'], document['route']
    require(len(route) == len(worlds) == 3 and set(worlds) == {row['world'] for row in route}, 'Original three-stage census differs')
    for identity, world in worlds.items():
        validate_native(world)
        require(identity == world_hash(world), 'Original pre/pending/post native world fingerprint differs')
    verify_route(route, worlds)
    university_state(route, worlds)
    observed = document['observed_turn']
    confirm = observed['acknowledgment']
    require((observed['before'], observed['clicked'], observed['settled'], observed['completed_turns']) == (2460, [890, 584], 2461, 360)
            and (confirm['index'], confirm['action'], confirm['native_year'], confirm['point']) == (1024, 'click', 2461, [511, 432])
            and all(SHA256.fullmatch(value) for value in (observed['turn_frame_sha256'], observed['pending_screen_sha256'], confirm['frame_sha256'])),
            'Original elimination round or acknowledgment provenance differs')
    save = document['terminal_save']
    require((save['native_turn'], save['year'], save['completed_turns'], save['sha256']) == (361, 2461, 360, SAVE)
            and save['byte_count'] > 0, 'Original elimination Save Game provenance differs')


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
    print('Validated original University elimination and measured Security Chief announcement')


if __name__ == '__main__':
    main()
