#!/usr/bin/env python3
"""Normalize the original campaign's first Gaian Laser Penetrator and sortie."""

import argparse
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles, source_point
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import validate_native


COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE = {'completed_turns': 420, 'native_turn': 421, 'year': 2521, 'byte_count': 224992,
        'sha256': '61a56a3d9517022af874feb66b67a3e28e1b3ec01e5eef493b97ff6fd2cdf8f5'}
STAGES = (
    ('workshop', '420-air-workshop'), ('chassis-choice', '420-air-chassis-picker'),
    ('weapon-choice', '420-air-weapon-picker'), ('laser-draft', '420-air-laser-draft'), ('applied', '420-air-applied'),
    ('production-offer', '420-air-production-picker'), ('production-focus', '420-air-production-highlighted'),
    ('project-selected', '420-air-project-selected'), ('hurry-offer', '420-air-hurry-quote'), ('hurry-paid', '420-air-hurried'),
    ('first-gaian-air-notice', '421-air-milestone'), ('gallery', '421-air-after-back'),
    ('aircraft-present', '421-air-settled'), ('sortie-east', '421-air-sortie-east'), ('sortie-return', '421-air-sortie-return'),
)
INPUTS = {
    1196: 'u', 1197: [295, 215], 1198: [295, 312], 1199: [295, 315], 1200: [400, 216], 1201: [295, 499],
    1202: [295, 525], 1203: 'ctrl+b', 1204: [206, 301], 1205: [567, 354], 1206: [187, 724],
    1207: [377, 119], 1208: [561, 515], 1209: [187, 743], 1210: [510, 407], 1211: [510, 460],
    1212: 'Escape', 1215: [920, 758], 1216: [920, 758], 1218: 'KP_Right', 1219: 'KP_Left',
}
DRAFTS = {'workshop': (0, 4), 'weapon-choice': (5, 4), 'laser-draft': (5, 1), 'applied': (5, 1)}
DESIGN = {'slot': 66, 'name': 'Laser Penetrator', 'chassis': 5, 'weapon': 1, 'armor': 0, 'reactor': 1,
          'capacity': 0, 'cost': 2, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}
AIRCRAFT = {'runtime_id': 55, 'owner': 1, 'x': 19, 'y': 67, 'prototype_id': 66, 'prototype_name': 'Laser Penetrator',
            'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0}
CAPITAL = {'native_city_slot': 0, 'owner': 1, 'tile': [19, 67], 'painted_name': "GAIA'S LANDING"}
CITY_PAINT = {'change': ('CHANGE', [139, 714, 237, 734]), 'hurry': ('HURRY', [139, 736, 237, 756]),
              'capital': ("GAIA'S LANDING", [401, 590, 623, 614])}
PRODUCTION_PAINT = {'production-card': ('Laser Penetrator', [311, 69, 443, 174]),
                    'production-card-label': ('Laser Penetrator', [329, 76, 425, 85]),
                    'production-ok': ('OK', [512, 505, 612, 525])}
HUD_PAINT = {'aircraft': ('LASER PENETRATOR', [24, 642, 120, 651]), 'home-base': ("GAIA'S LANDING", [15, 684, 96, 695]),
             'fuel-label': ('FUEL:', [15, 712, 40, 721]), 'orders': ('NO ORDERS', [15, 726, 70, 735])}
NOTICE = ('Gaian engineers build their first air unit. Colonel Santiago of the Spartans already founded '
          'the first atmospheric corps in M.Y. 2473.')
PAINT = {
    'workshop': {'chassis': ('Chassis', [243, 172, 348, 263])},
    'chassis-choice': {'picker-frame': ('Chassis picker', [239, 168, 784, 546]),
                       'cell-1-0': ('NEEDLEJET', [243, 266, 348, 357]), 'cell-1-0-label': ('NEEDLEJET', [267, 270, 326, 277])},
    'weapon-choice': {'weapon-picker': ('Weapon picker', [243, 172, 780, 545]),
                      'weapon-0-1': ('LASER', [351, 172, 456, 263]), 'weapon-0-1-label-0': ('LASER', [387, 176, 419, 183])},
    'laser-draft': {'apply': ('APPLY', [243, 489, 348, 509])}, 'applied': {'done': ('DONE', [243, 515, 348, 535])},
    'production-offer': PRODUCTION_PAINT,
    'production-focus': PRODUCTION_PAINT | {'card-focus': ('Laser Penetrator', [312, 70, 442, 173])},
    'project-selected': CITY_PAINT, 'hurry-paid': CITY_PAINT,
    'hurry-offer': {'hurry-keep': ('NEVER MIND.', [212, 376, 809, 396]),
                    'hurry-full': ('SPEND 88 ENERGY CREDITS.', [212, 398, 809, 418]),
                    'hurry-partial': ('MAKE PARTIAL PAYMENT.', [212, 420, 809, 440]), 'hurry-ok': ('OK', [212, 450, 809, 470])},
    'first-gaian-air-notice': {'air-notice': (NOTICE, [256, 132, 761, 157]),
                              'gallery-action': ('BACK', [824, 747, 1024, 768]), 'gallery-action-label': ('BACK', [905, 753, 942, 763])},
    'gallery': {'gallery-action': ('CLOSE', [824, 747, 1024, 768]), 'gallery-action-label': ('CLOSE', [901, 753, 946, 763])},
}
SORTIE = {'aircraft-present': (19, 0, 10, '20/20'), 'sortie-east': (21, 3, 9, '19/20'), 'sortie-return': (19, 6, 8, '18/20')}


def require_hashes(value, fields):
    require(set(value) == set(fields) and all(SHA256.fullmatch(digest) for digest in value.values()),
            'Original stage source hashes are incomplete')


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    folder = root / 'campaign'
    session_path = folder / 'session.private.json'
    session = read(session_path)
    paint_path = folder / 'campaign-air-paint.elements.private.json'
    measured = read(paint_path)
    worlds, route = {}, []
    for key, suffix in STAGES:
        stem = f'campaign-{suffix}'
        sources, native = source_point(folder, stem)
        visual = measured[stem]
        require(sources['frame_sha256'] == visual['frame_sha256'], f'Original frame differs at {key}')
        ui = native['all_faction_diplomacy']
        turn = native['native']['turn']
        stage = dict(id=key, checkpoint=stem, native_turn=turn, year=2100 + turn, source=sources,
                     world=append_world(worlds, native), modal=ui['modal'], selection=native['active_selection'], paint=visual['elements'])
        if key in DRAFTS:
            path = folder / (stem + '.workshop.private.json')
            draft = read(path)
            require(draft['native_source_sha256'] == sources['checkpoint_sha256'] and draft['frame_sha256'] == sources['frame_sha256'],
                    'Original Workshop measurements refer to a different checkpoint')
            stage['draft'] = draft['draft']
            sources['draft_sha256'] = sha(path)
        route.append(stage)
    picker_path = folder / 'campaign-420-air-production-picker.native-picker.private.json'
    picker = read(picker_path)
    picker_stage = next(row for row in route if row['id'] == 'production-offer')
    require(all(picker[key] == picker_stage['source'][key] for key in ('checkpoint_sha256', 'frame_sha256')),
            'Original production catalogue refers to a different checkpoint')
    funding_path = folder / 'campaign-420-air-hurried.energy.private.json'
    funding = read(funding_path)
    require(funding['native_source_sha256'] == route[9]['source']['checkpoint_sha256'], 'Original energy readback refers to a different checkpoint')
    later_home_path = folder / 'my2531.air-home.private.json'
    later_home = read(later_home_path)
    require(later_home['native_source_sha256'] == sha(folder / 'my2531.private.json'), 'Later original home refers to a different checkpoint')
    save = root / 'saves' / 'TRACE420.SAV'
    save_record = read(folder / 'save-420.private.json')
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == save_record['sha256'] and save.stat().st_size == save_record['byte_count'],
            'Original private Save Game differs')
    journal = [json.loads(line) for line in (folder / 'actions.private.jsonl').read_text().splitlines()]
    turn_action, settlement = journal[1213], journal[1217]
    require(turn_action['action'] == 'turn-complete' and settlement['action'] == 'settled', 'Original sortie turn sequence differs')
    quote = measured['campaign-420-air-hurry-quote']
    return dict(version=1, mode='one consecutive original campaign', coordinates=COORDINATES,
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                source_save={key: save_record[key] for key in SAVE}, paint_source_sha256=sha(paint_path), route=route, worlds=worlds,
                original_inputs=[action_projection(folder, journal, index) for index in INPUTS],
                ordinary_turn=dict(point=turn_action['point'], before_year=turn_action['year'], settled_year=settlement['year'],
                                   completed_turns=settlement['completed'], frame_sha256=sha(folder / Path(turn_action['frame']).name)),
                native_catalogue={key: picker[key] for key in ('native_index', 'selected_index', 'original_total', 'chosen')} | {'source_sha256': sha(picker_path)},
                payment=dict(quote_painted=quote['quote_painted'], reserve_painted=quote['reserve_painted'],
                             after_native_balances=funding['credits'], source_sha256=sha(funding_path)),
                sortie_home=CAPITAL,
                later_home=later_home | {'source_sha256': sha(later_home_path)})


def stage_paint(stage):
    key = stage['id']
    expected = PAINT.get(key)
    if key in SORTIE:
        _, _, moves, fuel = SORTIE[key]
        expected = HUD_PAINT | {'moves': (f'MOVES: {moves}', [15, 698, 69 if moves == 10 else 61, 707]),
                                'fuel-value': (fuel, [45, 712, 75, 721])}
    rectangles(stage['paint'])
    observed = {elt['id']: (elt['label'], elt['bounds']) for elt in stage['paint']}
    require(observed == expected, 'Original Workshop, gallery or flight HUD differs')
    if key in ('production-offer', 'production-focus'):
        card = next(elt for elt in stage['paint'] if elt['id'] == 'production-card')
        require(card['selected'] is (key == 'production-focus'), 'Original production card focus differs')


def city(world):
    capital, = [row for row in world['native']['bases'] if row['runtime_id'] == CAPITAL['native_city_slot']]
    require((capital['owner'], capital['x'], capital['y']) == (1, 19, 67), 'Original Gaia’s Landing location differs')
    return capital


def design(world):
    return next((row for row in world['prototype_registry'] if row['slot'] == 66), None)


def unit(world):
    candidates = [row for row in world['native']['units'] if row['owner'] == 1 and row['prototype_id'] == 66]
    require(len(candidates) <= 1, 'Original observed Laser Penetrator actor is ambiguous')
    return next(iter(candidates), None)


def validate_world_route(worlds):
    initial = worlds['workshop']
    require(39 in initial['native']['players'][0]['owned_tech_ids'], 'Original Doctrine: Air Power is absent')
    require(worlds['chassis-choice'] == initial == worlds['weapon-choice'] == worlds['laser-draft']
            and design(initial) is None, 'Original draft edited the existing registry before Apply')
    applied = worlds['applied']
    require(design(applied) == DESIGN and applied | {'prototype_registry': initial['prototype_registry']} == initial
            and [row for row in applied['prototype_registry'] if row['slot'] != 66] == initial['prototype_registry'],
            'Original Apply design changed the wrong native state')
    require(worlds['production-offer'] == worlds['production-focus'] == applied,
            'Original production highlight changed the settled world before confirmation')
    require(worlds['project-selected'] == worlds['hurry-offer'], 'Original Hurry offer changed the settled world before payment')
    for key, project, minerals in [('production-focus', 127, 0), ('project-selected', 66, 0), ('hurry-paid', 66, 16)]:
        capital = city(worlds[key])
        require((capital['project_id'], capital['raw_minerals']) == (project, minerals) and unit(worlds[key]) is None,
                'Original city queue, mineral stock or pre-production actor differs')
    require(worlds['first-gaian-air-notice'] == worlds['gallery'], 'Original first air gallery changed its pending native state')
    for key in ('first-gaian-air-notice', 'gallery', *SORTIE):
        world = worlds[key]
        require(design(world) == DESIGN | {'flags': 5, 'prototyped': True} and city(world)['project_id'] == 66,
                'Original built prototype or retained city project differs')
        x, spent, _, _ = SORTIE.get(key, (19, 0, 10, '20/20'))
        require(unit(world) == AIRCRAFT | {'x': x, 'movement_spent': spent}, 'Original aircraft identity, tile or spent movement differs')
    previous = worlds['aircraft-present']
    for key in ('sortie-east', 'sortie-return'):
        world = worlds[key]
        expected = copy.deepcopy(previous)
        changed = unit(expected)
        location, = [row for row in expected['entity_locations']['units'] if row['native_slot'] == AIRCRAFT['runtime_id']]
        x, spent, _, _ = SORTIE[key]
        changed.update(x=x, movement_spent=spent)
        location['tile'][0] = x
        require(world == expected, 'Original sortie changed other world or actor state')
        previous = world


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign' and document['coordinates'] == COORDINATES,
            'Original sortie observation scope differs')
    source = document['provenance']
    require(all(source[key] == digest for key, digest in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']) and SHA256.fullmatch(document['paint_source_sha256']),
            'Original sortie session source differs')
    require(document['source_save'] == SAVE, 'Original turn 420 Save Game receipt differs')
    route, pool = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(pool) == {row['world'] for row in route}, 'Original sortie stage census differs')
    for identity, world in pool.items():
        validate_native(world)
        require(world_hash(world) == identity, 'Original sortie native world fingerprint differs')
    projected = {}
    for stage, (key, suffix) in zip(route, STAGES, strict=True):
        world = pool[stage['world']]
        projected[key] = world
        year = int(suffix[:3]) + 2101
        turn = year - 2100
        require((stage['id'], stage['checkpoint'], stage['native_turn'], stage['year'], world['native']['turn']) == (key, f'campaign-{suffix}', turn, year, turn)
                and (len(world['native']['bases']), len(world['native']['units'])) == (23, 54 if turn == 421 else 56),
                'Original sortie stage clock or all-player census differs')
        expected_modal = {'chassis-choice': 2, 'weapon-choice': 2, 'project-selected': 0, 'hurry-paid': 0}.get(key, int(key not in SORTIE))
        require((stage['modal'], stage['selection']) == (expected_modal, {'mode': int(key in SORTIE), 'selected_native_slot': 55 if key in SORTIE else -1}),
                'Original sortie native modality or selection differs')
        fields = ('checkpoint_sha256', 'frame_sha256')
        if key in DRAFTS:
            chassis, weapon = DRAFTS[key]
            fields += ('draft_sha256',)
            require(stage['draft'] == dict(slot=66, chassis_id=chassis, weapon_id=weapon, armor_id=0, reactor_id=1,
                                          ability_flags=0, custom_name=''), 'Original Workshop component choice differs')
        require_hashes(stage['source'], fields)
        stage_paint(stage)
    validate_world_route(projected)
    actions = document['original_inputs']
    require(len(actions) == len(INPUTS), 'Original sortie input sequence length differs')
    for row, (idx, value) in zip(actions, INPUTS.items(), strict=True):
        field = 'key' if isinstance(value, str) else 'point'
        require((row['index'], row['native_year'], row[field], row['action']) == (idx, 2521 if idx < 1213 else 2522, value, 'key' if field == 'key' else 'click')
                and SHA256.fullmatch(row['frame_sha256']), 'Original sortie input or chronology differs')
    turn = document['ordinary_turn']
    require(turn == dict(point=[890, 584], before_year=2521, settled_year=2522, completed_turns=421, frame_sha256=turn['frame_sha256'])
            and SHA256.fullmatch(turn['frame_sha256']), 'Original ordinary turn receipt differs')
    picker = document['native_catalogue']
    require(picker == {'native_index': 1, 'selected_index': 7, 'original_total': 23,
                       'chosen': {'id': 66, 'label': 'Laser Penetrator', 'details': ['-No Minerals-', '2-1-10']},
                       'source_sha256': picker['source_sha256']} and SHA256.fullmatch(picker['source_sha256']),
            'Original native production catalogue differs')
    payment = document['payment']
    require(payment == dict(quote_painted=88, reserve_painted=426, after_native_balances={'player:1': 338, 'player:2': 67,
            'player:3': 24, 'player:4': 167, 'player:5': 102, 'player:6': 16, 'player:7': 410}, source_sha256=payment['source_sha256'])
            and SHA256.fullmatch(payment['source_sha256']), 'Original payment or faction balances differ')
    require(document['sortie_home'] == CAPITAL, 'Original displayed home-base location differs')
    later = document['later_home']
    require(later['native_turn'] == 431 and later['actors'] == [AIRCRAFT | {'runtime_id': 47, 'order_code': 2, 'home_base_id': 0}]
            and all(SHA256.fullmatch(later[key]) for key in ('source_sha256', 'native_source_sha256')),
            'Original later unique design home-base readback differs')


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
    print(f"Validated {len(document['route'])} original Workshop and Laser Penetrator stages")


if __name__ == '__main__':
    main()
