#!/usr/bin/env python3
"""Normalize the original campaign's Lal map barter, Treaty and later city readback."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_organic_council_record import validate_world
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


VIEWPORT = [1024, 768]
SOURCE_SAVE = '7034ab29826e48fbfe8c5d3fd14bdaf4d0f4c447d990c6a3f33f07c55a32c28b'
INITIAL_STATUS, TRADE_STATUS, TREATY_STATUS = 0xc801000c, 0xc901000c, 0xc900020e
# The private stems are the original observer's names. Stage identities use the observed content.
STAGES = (
    ('map-before', 'campaign-200-map', None, 0, None, ()),
    ('commlink', 'campaign-200-commlink', 600, 0, None, ()),
    ('greeting', 'campaign-200-lal-contact', 601, 1, None, ()),
    ('map-barter-offer', 'campaign-200-lal-after-greeting', 602, 1, 0, ('Decline barter', 'Accept barter')),
    ('map-barter-selected', 'campaign-200-lal-trade-selected', 603, 1, 1, ('Decline barter', 'Accept barter')),
    ('barter-confirmed-and-treaty-offered', 'campaign-200-lal-map-trade-result', 604, 1, 0, ('Accept Treaty', 'Decline Treaty')),
    ('treaty-confirmed', 'campaign-200-lal-treaty-accepted', 605, 1, None, ()),
    ('commerce-tutorial', 'campaign-200-lal-further-business', 606, 1, None, ()),
    ('free-market-comment', 'campaign-200-lal-after-commerce', 607, 1, None, ()),
    ('further-business', 'campaign-200-lal-after-free-market', 608, 1, 0,
     ('End discussion', 'Make a proposal', 'Ask for upcoming Council vote', 'Demand territorial withdrawal')),
    ('map-after', 'campaign-200-lal-closed', 610, 0, None, ()),
)
ACTIONS = {
    600: [957, 540], 601: [923, 462], 602: [510, 515], 603: [408, 337], 604: [510, 515],
    605: [510, 515], 606: [510, 515], 607: [510, 464], 608: [510, 515], 609: [390, 315], 610: [510, 515],
}
PROTOTYPE_FLAG_CHANGES = [[448, 133, 5], [453, 389, 261], [454, 453, 261], [455, 453, 261], [456, 453, 261]]
CAPITAL_PAINT = {
    'city-title': ("GAIA'S LANDING", [401, 590, 623, 613]),
    'commerce-heading': ('COMMERCE', [203, 263, 286, 273]),
    'peacekeeper-commerce': ('PEACEKEEPERS: +0', [183, 283, 284, 290]),
    'treaty-other-side': ('TREATY (THEY GET +1)', [187, 292, 282, 301]),
}
MAP_GLYPH = ('commlink', 'COMMLINK', [923, 535, 1000, 545])
BARTER_GLYPH = ('technology-payment', 'INDUSTRIAL ECONOMICS (B2)', [347, 243, 531, 258])
ROUTE_GLYPHS = {
    'map-before': MAP_GLYPH,
    'commlink': ('lal', '6. LAL', [897, 459, 922, 466]),
    'greeting': ('salutation-title', 'PEACEKEEPERS - COOPERATIVE', [400, 116, 621, 126]),
    'map-barter-offer': BARTER_GLYPH,
    'map-barter-selected': BARTER_GLYPH,
    'barter-confirmed-and-treaty-offered': ('treaty-offer', 'TREATY OF FRIENDSHIP', [527, 163, 664, 178]),
    'treaty-confirmed': ('acceptance-title', 'HUMANITARIAN INITIATIVES', [416, 116, 602, 126]),
    'commerce-tutorial': ('tutorial-treaty', 'OUR NEW TREATY WITH THE PEACEKEEPERS', [212, 305, 476, 320]),
    'free-market-comment': ('disposition-title', 'PEACEKEEPERS - SOLICITOUS', [407, 116, 613, 126]),
    'map-after': MAP_GLYPH,
}


def append_world(worlds, payload):
    native = payload['native']
    diplomacy = payload['all_faction_diplomacy']
    world = {key: payload[key] for key in ('native', 'queues', 'prototype_registry', 'entity_locations')}
    world['relationships'] = diplomacy['relationships']
    world['tile_grid_sha256'] = world_hash(payload['world_tiles'])
    identity = world_hash(world)
    worlds.setdefault(identity, world)
    return identity


def compact_diff(a, b):
    require(len(a) == len(b) == 1600, 'Original terrain grid is incomplete')
    result = []
    for before, after in zip(a, b, strict=True):
        require(before[:6] == after[:6] and before[7:] == after[7:], 'Original map barter changed other tile fields')
        if before[6] != after[6]:
            result.append([*before[1:3], before[6], after[6]])
    return result


def source_point(directory, stem):
    checkpoint = directory / (stem + '.private.json')
    frame = directory / (stem + '.png')
    return {'checkpoint_sha256': sha(checkpoint), 'frame_sha256': sha(frame)}, read(checkpoint)


def action_projection(directory, journal, index):
    action = journal[index]
    require(action['index'] == index and action['screen'] == f'action-{index:04d}', 'Original input journal index differs')
    fields = ('index', 'action', 'native_year', 'point') if action['action'] == 'click' else ('index', 'action', 'native_year', 'key')
    return {key: action[key] for key in fields} | {'frame_sha256': sha(directory / (action['screen'] + '-after.png'))}


def extract(owner_only_root):
    require(owner_only_root.stat().st_mode & 0o077 == 0, 'Original inputs must be kept in owner-only storage')
    source = owner_only_root / 'campaign'
    journal = [json.loads(line) for line in (source / 'actions.private.jsonl').read_text().splitlines()]
    session_path = source / 'session.private.json'
    evidence = owner_only_root / 'lal-barter-painted-elements.private.json'
    painted = read(evidence)
    states, worlds = {}, {}
    route = []
    for identity, stem, action, _, _, _ in STAGES:
        refs, payload = source_point(source, stem)
        states[identity] = payload
        opening = payload['all_faction_diplomacy']
        paint = painted[identity]
        require(paint['frame_sha256'] == refs['frame_sha256'], f'Original painted source differs at {identity}')
        route.append(dict(id=identity, checkpoint=stem, year=2301, native_turn=payload['native']['turn'],
                          action_index=action, source=refs, world=append_world(worlds, payload),
                          original_ui={key: opening[key] for key in ('modal', 'commlink', 'session', 'peer_slot')},
                          paint=paint['elements']))
    before = states['map-barter-selected']['world_tiles']['tiles']
    after = states['barter-confirmed-and-treaty-offered']['world_tiles']['tiles']
    stem = 'campaign-220-commerce-capital-open'
    capital_source, capital = source_point(source, stem)
    city = painted['later-capital-commerce']
    require(city['frame_sha256'] == capital_source['frame_sha256'], 'Original Commerce frame does not match the paint receipt')
    save = read(source / 'save-200.private.json')
    actual_save = owner_only_root / 'saves' / 'TRACE200.SAV'
    require(actual_save.stat().st_mode & 0o077 == 0 and sha(actual_save) == save['sha256'], 'Original turn 200 Save Game differs')
    next_turn_path = source / 'my2302.private.json'
    next_turn = read(next_turn_path)
    target_turn_path = source / 'my2305.private.json'
    target_turn = read(target_turn_path)
    session = read(session_path)
    return dict(version=1, mode='one consecutive original campaign',
                session_provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                source_save={key: save[key] for key in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': VIEWPORT},
                paint_receipt_sha256=sha(evidence),
                actions=[action_projection(source, journal, i) for i in ACTIONS], worlds=worlds, route=route,
                trade_visibility_changes=compact_diff(before, after),
                next_settled_acquisition={'year': next_turn['year'], 'native_turn': next_turn['native_turn'], 'owner': 7,
                                          'technology': next_turn['research_changes']['7'], 'source_sha256': sha(next_turn_path),
                                          'attribution': 'original barter in MY2301',
                                          'bilateral_status': pair_status({'relationships': next_turn['state']['all_faction_diplomacy']['relationships']})},
                later_owned_target={'year': target_turn['year'], 'native_turn': target_turn['native_turn'], 'owner': 7,
                                    'technology': target_turn['research_changes']['7'], 'source_sha256': sha(target_turn_path)},
                later_capital_commerce={'year': 2321, 'native_turn': capital['native']['turn'], 'base_slot': 0, 'tile': [19, 67],
                                        'world': append_world(worlds, capital), 'source': capital_source, 'paint': city['elements'],
                                        'open_action': action_projection(source, journal, 661),
                                        'close_action': action_projection(source, journal, 662)})


def rectangles(elements):
    for element in elements:
        x0, y0, x1, y1 = element['bounds']
        require(0 <= x0 < x1 <= VIEWPORT[0] and 0 <= y0 < y1 <= VIEWPORT[1], 'Original paint rectangle exceeds the viewport')
    require(len(elements) == len({row['id'] for row in elements}), 'Original paint IDs duplicate a control')


def validate_route(document):
    worlds = document['worlds']
    route = document['route']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route} | {document['later_capital_commerce']['world']},
            'Original barter and Treaty checkpoint census differs')
    for row, spec in zip(route, STAGES, strict=True):
        identity, stem, action, modal, selected, labels = spec
        require((row['id'], row['checkpoint'], row['action_index'], row['native_turn'], row['year']) == (identity, stem, action, 201, 2301)
                and row['original_ui'] == {'modal': modal, 'session': modal, 'commlink': 0, 'peer_slot': 7}
                and worlds[row['world']]['native']['turn'] == 201
                and all(SHA256.fullmatch(row['source'][key]) for key in ('checkpoint_sha256', 'frame_sha256')),
                f'Original route checkpoint provenance differs at {identity}')
        paint = row['paint']
        rectangles(paint)
        choices = [item for item in paint if item['role'] == 'choice']
        require([item['label'] for item in choices] == list(labels)
                and [item['bounds'] for item in choices] == [[211, 305 + 22 * i, 808, 325 + 22 * i] for i in range(len(labels))]
                and [i for i, item in enumerate(choices) if item['selected']] == ([] if selected is None else [selected]),
                f'Original choice or focus differs at {identity}')
        if modal:
            footer = [item for item in paint if item['id'] == 'ok']
            bounds = [211, 454, 811, 474] if identity == 'commerce-tutorial' else [211, 505, 811, 525]
            require(footer == [dict(id='ok', role='button', label='OK', bounds=bounds)], f'Original painted OK differs at {identity}')
        glyphs = [(item['id'], item['label'], item['bounds']) for item in paint if item['role'] == 'text']
        expected = [ROUTE_GLYPHS[identity]] if identity in ROUTE_GLYPHS else []
        require(glyphs == expected, f'Original painted text differs at {identity}')
    observed_actions = document['actions']
    require([row['index'] for row in observed_actions] == list(ACTIONS), 'Original route click order differs')
    for row in observed_actions:
        require(row['action'] == 'click' and row['native_year'] == 2301 and row['point'] == ACTIONS[row['index']]
                and SHA256.fullmatch(row['frame_sha256']), 'Original route click provenance differs')
    return [worlds[row['world']] for row in route]


def pair_status(world):
    relationships = world['relationships']
    return [relationships['player:1']['status'][7], relationships['player:7']['status'][1]]


def validate_trade(document, route):
    before_trade, paid = route[4:6]
    human = before_trade['native']['players'][0]
    require(45 in human['owned_tech_ids'], 'Original Gaian barter technology is missing')
    first_players = before_trade['native']['players']
    require(len(paid['native']['units']) == 44, 'Original same-year actor count differs')
    for index, world in enumerate(route):
        words = INITIAL_STATUS if index < 5 else TRADE_STATUS if index == 5 else TREATY_STATUS
        require(pair_status(world) == [words, words], 'Original bilateral status sequence differs')
        for before, actual in zip(first_players, world['native']['players'], strict=True):
            expected = before.copy()
            if index >= 5 and before['id'] == 7:
                expected['owned_tech_ids'] = sorted(set(before['owned_tech_ids']) | {45})
            require(actual == expected, 'Original same-year faction technology or research state differs')
        require(world['native']['units'] == paid['native']['units'] and world['native']['bases'] == paid['native']['bases']
                and world['queues'] == paid['queues'] and [row['energy'] for row in world['relationships'].values()]
                == [row['energy'] for row in paid['relationships'].values()], 'Original same-year actor, queue or treasury state differs')
    require(45 not in first_players[-1]['owned_tech_ids'] and first_players[-1]['research_target'] == 53
            and first_players[-1]['research_accumulated'] == 188, 'Original Lal barter and active research boundary differs')
    flags = []
    for before, after in zip(before_trade['prototype_registry'], paid['prototype_registry'], strict=True):
        if after == before:
            continue
        require(before | {'flags': after['flags']} == after, 'Original barter changed a unit design field other than raw flags')
        flags.append([after['slot'], before['flags'], after['flags']])
    require(flags == PROTOTYPE_FLAG_CHANGES
            and all(world['prototype_registry'] == paid['prototype_registry'] for world in route[5:]), 'Original raw prototype flag boundary differs')
    tiles = document['trade_visibility_changes']
    require(len(tiles) == len({(x, y) for x, y, _, _ in tiles}) == 1100, 'Original map barter visibility census differs')
    counts = {2: 0, 128: 0}
    for x, y, before_mask, after_mask in tiles:
        bit = before_mask ^ after_mask
        require(0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0 and 0 <= before_mask < after_mask <= 255
                and bit in counts and after_mask == before_mask | bit, 'Original map barter visibility or tile coordinate differs')
        counts[bit] += 1
    require(counts == {2: 1091, 128: 9}, 'Original human and Peacekeeper visibility difference differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': VIEWPORT},
            'Original record scope differs')
    provenance = document['session_provenance']
    require(all(provenance[key] == value for key, value in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == provenance['source_sha256'] and SHA256.fullmatch(provenance['session_receipt_sha256'])
            and SHA256.fullmatch(document['paint_receipt_sha256']), 'Pinned original source provenance differs')
    require(document['source_save'] == dict(completed_turns=200, native_turn=201, year=2301, byte_count=219564, sha256=SOURCE_SAVE),
            'Pinned original Save Game provenance differs')
    for identity, world in document['worlds'].items():
        validate_world(world)
        require(identity == world_hash(world), 'Original normalized world fingerprint differs')
    route = validate_route(document)
    validate_trade(document, route)
    next_turn = document['next_settled_acquisition']
    require(next_turn['owner'] == 7 and (next_turn['year'], next_turn['native_turn']) == (2302, 202)
            and next_turn['attribution'] == 'original barter in MY2301'
            and next_turn['technology'] == {'acquired': [45], 'target_before': 53, 'target_after': 53}
            and next_turn['bilateral_status'] == [0xc900000e, 0xc900000e]
            and SHA256.fullmatch(next_turn['source_sha256']), 'Original barter attribution differs from settled acquisition')
    later = document['later_owned_target']
    require(later['owner'] == 7 and (later['year'], later['native_turn']) == (2305, 205)
            and later['technology'] == {'acquired': [53], 'target_before': 53, 'target_after': 22}
            and SHA256.fullmatch(later['source_sha256']), 'Original later research target ownership differs')
    city = document['later_capital_commerce']
    world = document['worlds'][city['world']]
    require((city['year'], city['native_turn'], city['base_slot'], city['tile']) == (2321, 221, 0, [19, 67])
            and world['native']['turn'] == 221 and world['entity_locations']['bases'][0]['tile'] == city['tile']
            and world['entity_locations']['bases'][0]['owner'] == 1 and pair_status(world) == [0xc900000e, 0xc900000e]
            and all(SHA256.fullmatch(city['source'][key]) for key in ('checkpoint_sha256', 'frame_sha256')),
            'Original later capital provenance or location differs')
    rectangles(city['paint'])
    require({item['id']: (item['label'], item['bounds']) for item in city['paint']} == CAPITAL_PAINT,
            'Original later Commerce display differs')
    enter, close = city['open_action'], city['close_action']
    require((enter['index'], enter['native_year'], enter['point'], close['index'], close['native_year'], close['key'])
            == (661, 2321, [567, 354], 662, 2321, 'Escape')
            and all(SHA256.fullmatch(row['frame_sha256']) for row in (enter, close)), 'Original later capital open/close input differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    reference = commands.add_parser('extract')
    reference.add_argument('owner_only_root', type=Path)
    reference.add_argument('output', type=Path)
    audit = commands.add_parser('validate')
    audit.add_argument('record', type=Path)
    args = parser.parse_args()
    if args.command == 'extract':
        document = extract(args.owner_only_root)
        validate(document)
        args.output.write_text(json.dumps(document, indent=2) + '\n')
    else:
        validate(read(args.record))
    print('Validated original Lal barter, Treaty and later painted Commerce readback')


if __name__ == '__main__':
    main()
