#!/usr/bin/env python3
"""Normalize the original campaign's scheduled ending and observed continuation."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import validate_native


SEALS = {
    'retirement-pre-choice-seal': '51313b7d142c160bf8f8c255091bfa8186e241252e123a98e13cc3acd4c31026',
    'retirement-continuation-seal': 'a51fdb2881c2632b17955bdbf9f3d9ef6fb11177dd1104f2834f6ecfa4531566',
}
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
PRIMARY = {'first_native_turn': 1, 'last_settled_native_turn': 499, 'last_settled_year': 2599,
           'ordinary_completed_turns': 498, 'retirement_native_turn': 500, 'retirement_year': 2600}
CONTINUATION = {'resumed_native_turn': 500, 'resumed_year': 2600, 'resumed_completed_turns': 499,
                'post_retirement_turn_count': 1, 'saved_native_turn': 501, 'saved_year': 2601, 'saved_completed_turns': 500}
STAGES = (
    ('warning', 480, 1, 29, 69), ('warning-return', 480, 0, 29, 68), ('last-ordinary', 499, 0, 30, 82),
    ('retirement', 500, 1, 30, 83), ('score', 500, 1, 30, 83), ('archives', 500, 1, 30, 83), ('highest-score', 500, 1, 30, 83),
    ('replay-early', None, None, None, None), ('replay-final', 500, 1, 30, 83), ('game-over-before-choice', 500, 1, 30, 83),
    ('choose-wait', 500, 1, 30, 83), ('map-resumed', 500, 0, 30, 83), ('one-extra-turn-saved', 501, 0, 30, 83),
)
SAVES = (
    (480, 227900, 'a48e626afa0e294826d1387fb2786e19ab7b4b881f776daf965337acea8351d5'),
    (490, 228684, '9d3ab0938c1c1eff65ee55ca3bcb175907a284dd442ec8a462a8236e3097004e'),
    (500, 228840, 'f425a3e85360be58a4a847c244639d6dd70c343925287d4ce16a66e7f15bf0bc'),
)
INPUTS = (
    (1386, 'click', 2580, [511, 412]), (1443, 'turn-complete', 2599, [890, 584]),
    (1445, 'click', 2600, [511, 452]), (1446, 'click', 2600, [636, 520]),
    (1447, 'click', 2600, [827, 659]), (1448, 'click', 2600, [512, 671]),
    (1449, 'click', 2600, [350, 452]), (1450, 'click', 2600, [511, 482]), (1452, 'turn-complete', 2600, [890, 584]),
)
NOTICES = {
    'warning': [('END OF GAME', [463, 266, 560, 276]), ('MANDATORY RETIREMENT YEAR!', [391, 313, 626, 325]),
                ('GAME WILL END IN M.Y. 2600', [406, 353, 613, 365]), ('OK', [181, 402, 841, 422])],
    'retirement': [('END OF GAME', [463, 266, 560, 276]), ('MANDATORY RETIREMENT YEAR!', [391, 313, 626, 325]),
                   ('M.Y. 2600', [477, 353, 544, 365]), ('END OF GAME', [460, 393, 561, 405]), ('OK', [181, 442, 841, 462])],
}
SCORE = [('POPULATION', '+14'), ('COMMERCE', '+2'), ('TECHNOLOGY', '+22'), ('RARE LIFE FORMS -25%', '-9'), ('ALPHA CENTAURI SCORE', '29')]
GAME_OVER = ('GAME OVER, MAN!', 'SO THIS GAME IS, LIKE, OVER. NO FURTHER SCORE WILL BE ENTERED.',
             "GOOD! I'M DONE! NOW GO AWAY!", 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...')
WITHOUT_WORLD = {'replay-early', 'replay-final'}
PRIMARY_VALIDATION = 'a0d5c5d8f9d3948ad2db44abd7f470a630f714ced7d7dd325e6b4b2d5ae09564'


def sealed(folder):
    require(folder.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only sealed storage')
    manifest_path = folder / 'manifest.private.json'
    receipt = read(manifest_path)
    require(sha(manifest_path) == SEALS[folder.name], 'Original sealed manifest differs')
    for name, metadata in receipt['files'].items():
        path = folder / name
        require(path.is_file() and path.stat().st_mode & 0o077 == 0 and path.stat().st_size == metadata['bytes']
                and sha(path) == metadata['sha256'], f'Original sealed evidence differs at {name}')
    return receipt


def glyph(identifier, record, label=None, role='text', **fields):
    return dict(id=identifier, role=role, label=record['label'] if label is None else label,
                bounds=record.get('glyph_bounds', record.get('bounds')), **fields)


def button(identifier, record, **fields):
    return dict(id=identifier, role='button', label=record['label'], bounds=record['bounds'], **fields)


def paint_rows(identity, data):
    if identity in NOTICES:
        notices = {'MANDATORY RETIREMENT YEARI': 'MANDATORY RETIREMENT YEAR!', 'M.¥. 2600': 'M.Y. 2600'}
        return [dict(id=f'notice-{index}', role='button' if label == 'OK' else 'text', label=notices.get(label, label), bounds=bounds)
                for index, (bounds, label) in enumerate(data['paint'])]
    if identity == 'score':
        rows = [glyph('heading', data['title']), glyph('hud-caption', data['hud_caption'])]
        for idx, pair in enumerate(data['rows']):
            value = pair['value']
            rows.extend([glyph(f'row-{idx}', pair['label']), glyph(f'value-{idx}', value, value['label'].replace(' ', ''))])
        return [*rows, *(button(row['label'].lower(), row) for row in data['controls'])]
    if identity == 'archives':
        return [*(glyph(f'archive-title-{idx}', row) for idx, row in enumerate(data['title'])),
                glyph('rating', data['rating']), button('close', data['close'])]
    if identity == 'highest-score':
        return [glyph('heading', data['title']), *(glyph(f'rank-{idx}', row, row['label'].replace('¥', 'Y'))
                for idx, row in enumerate(data['ranks'])), button('close', data['close'])]
    if identity in WITHOUT_WORLD:
        return [glyph('replay-year', data['title']), button('close', data['close'])]
    if identity in ('game-over-before-choice', 'choose-wait'):
        rows = [glyph('heading', data['title']), dict(id='message', role='text', label=GAME_OVER[1], bounds=data['message_glyph_bounds'])]
        for i, choice in enumerate(data['choices']):
            rows.append(dict(id=f'choice-{i}', role='option', label=GAME_OVER[i + 2], bounds=choice['bounds'], selected=choice['selected']))
        return [*rows, button('ok', data['ok'])]
    return [dict(id=row['id'], role='text', label=row.get('label', row.get('painted_label')), bounds=row['bounds']) for row in data['elements']]


def collect(folder, receipt, stages, worlds):
    route = []
    for identity, files in receipt['measured_stage_files'].items():
        expected = stages[identity]
        frame = files[0]
        sources = {name: receipt['files'][name]['sha256'] for name in files}
        native_name = next((name for name in files if name.endswith('.terminal.private.json')), None)
        context, world, data = None, None, None
        if native_name is not None:
            snapshot = read(folder / native_name)
            context = snapshot['context']
            payload = snapshot['world']
            if payload is not None:
                world = append_world(worlds, payload)
        if identity == 'warning-return':
            snapshot = read(folder / files[1])
            payload = snapshot['state']
            world = append_world(worlds, payload)
            context = dict(turn=payload['native']['turn'], modal_flag=payload['all_faction_diplomacy']['modal'],
                           base_count=len(payload['native']['bases']), unit_count=len(payload['native']['units']))
            data = snapshot['hud']
        if identity == 'last-ordinary':
            proof = 'my2599.private.json'
            data = read(folder / proof)['hud']
            companions = (proof, 'my2599-map.png')
            sources.update({name: receipt['files'][name]['sha256'] for name in companions})
        if data is None:
            data = read(folder / files[2 if native_name is not None else 1])
            require(data['frame_sha256'] == sources[frame], 'Original panel geometry refers to another frame')
        if identity == 'game-over-before-choice':
            visible = read(folder / files[3])
            require(visible['frame_sha256'] == sources[frame] and visible['paint'][1][1] == GAME_OVER[1], 'Original Game Over body is not verified')
        if identity == 'choose-wait':
            require(any(GAME_OVER[3] in text for text in data['painted_choice_text'][1]['readings']), 'Original continuation text is not verified')
        points = paint_rows(identity, data)
        stage = dict(id=identity, native=context, world=world, source_frame=frame, source_sha256=sources, paint=points)
        if identity in WITHOUT_WORLD:
            stage['replay'] = dict(year=data['title']['year'], layers=data['layers'],
                                   campaign_world_projection='unavailable while original Replay is open')
            if native_name is not None:
                require(snapshot['world_observation_boundary'] == 'unknown base population', 'Original replay readback boundary differs')
                stage['replay']['native_reader_diagnostic'] = snapshot['world_observation_boundary']
        require((None if context is None else context['turn']) == expected[1], 'Original source stage clock differs')
        route.append(stage)
    return route


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original research root is owner-only')
    pre, post = (root / dirname for dirname in SEALS)
    before, after = sealed(pre), sealed(post)
    require(after['terminal_pre_choice_manifest_sha256'] == SEALS[pre.name], 'Original continuation references a different ending seal')
    stages = {row[0]: row for row in STAGES}
    worlds = {}
    route = collect(pre, before, stages, worlds) + collect(post, after, stages, worlds)
    session_file = pre / 'session.private.json'
    session = read(session_file)
    saves = []
    for milestone, _, _ in SAVES:
        folder = pre if milestone < 500 else post
        save = read(folder / f'save-{milestone}.private.json')
        require(sha(folder / f'TRACE{milestone}.SAV') == save['sha256'], 'Original private Save Game differs')
        saves.append({key: save[key] for key in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    records = {}
    for journal in (pre / 'actions.private.jsonl', post / 'continuation-actions.private.jsonl'):
        records.update({entry['index']: entry for entry in map(json.loads, journal.read_text().splitlines())})
    actions = [dict(index=row['index'], action=row['action'], native_year=row.get('native_year', row.get('year')), point=row['point'])
               for index, _, _, _ in INPUTS if (row := records.get(index)) is not None]
    require(records[1451]['action'] == records[1453]['action'] == 'settled' and records[1451]['completed'] == 499
            and records[1453]['completed'] == 500 and records[1454]['action'] == 'saved', 'Original scoped continuation journal differs')
    return dict(version=1, mode='one consecutive original campaign', coordinates=COORDINATES,
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_file), 'sealed_manifest_sha256': SEALS},
                primary_calendar=PRIMARY, continuation_calendar=CONTINUATION,
                pre_retirement_validation_sha256=sha(pre / 'validated-milestone-498.private.json'),
                worlds=worlds, route=route, source_saves=saves, original_inputs=actions)


def painted(stage):
    rows = stage['paint']
    rectangles(rows)
    return {row['id']: row for row in rows}


def verify_paint(stage):
    key = stage['id']
    paint = painted(stage)
    if key in NOTICES:
        require([(row['label'], row['bounds']) for row in stage['paint']] == NOTICES[key], 'Original mandatory retirement notice differs')
    elif key == 'score':
        require([(paint[f'row-{i}']['label'], paint[f'value-{i}']['label']) for i in range(len(SCORE))] == SCORE
                and paint['value-4']['bounds'] == [814, 107, 826, 116]
                and paint['hud-caption']['label'] == 'GAIAN ALPHA CENTAURI SCORE, M.Y. 2600'
                and paint['close']['bounds'] == [513, 510, 759, 530] and paint['datalinks']['bounds'] == [265, 510, 511, 530],
                'Original retirement score rows, year or controls differ')
    elif key == 'archives':
        require(paint['archive-title-1']['label'] == 'PLANETARY ARCHIVES' and paint['rating']['label'] == 'ALPHA CENTAURI RATING: 1%'
                and paint['rating']['bounds'] == [483, 652, 681, 670] and paint['close']['bounds'] == [768, 649, 888, 669],
                'Original retirement Archives rating or control differs')
    elif key == 'highest-score':
        require([paint[f'rank-{i}']['label'] for i in range(3)] == ['LADY DEIRDRE', 'GAIANS', '1% M.Y.2600']
                and paint['close']['bounds'] == [667, 632, 885, 664], 'Original highest score entry or control differs')
    elif key in WITHOUT_WORLD:
        year = 2458 if key == 'replay-early' else 2599
        replay = stage['replay']
        require(replay['year'] == year and paint['replay-year']['label'] == f'REPLAY: {year}'
                and len(replay['layers']) == (7 if year == 2458 else 4) and paint['close']['bounds'] == [115, 661, 909, 681]
                and (key == 'replay-early' or replay['native_reader_diagnostic'] == 'unknown base population'), 'Original Replay paint or readback boundary differs')
    elif key in ('game-over-before-choice', 'choose-wait'):
        require([paint[k]['label'] for k in ('heading', 'message', 'choice-0', 'choice-1')] == list(GAME_OVER)
                and [(paint[f'choice-{i}']['bounds'], paint[f'choice-{i}']['selected']) for i in range(2)]
                == [([183, 420, 838, 440], key == 'game-over-before-choice'), ([183, 442, 838, 462], key == 'choose-wait')]
                and paint['ok']['bounds'] == [183, 472, 838, 492], 'Original Game Over continuation focus or controls differ')
    else:
        require(paint['turn-complete']['bounds'] == [839, 579, 957, 589], 'Original settled map Turn Complete glyph differs')
        if key in ('map-resumed', 'one-extra-turn-saved'):
            year = 2100 + stage['native']['turn']
            require(paint['mission-year']['label'] == f'MISSION YEAR {year}'
                    and paint['mission-year']['bounds'] == [789, 729, 890 if year == 2600 else 889, 738], 'Original continuation year glyph differs')


def verify_stage(stage, specification, worlds):
    key, turn, modal, bases, units = specification
    require(stage['id'] == key and stage['source_frame'] in stage['source_sha256']
            and all(SHA256.fullmatch(value) for value in stage['source_sha256'].values()), 'Original retirement stage source differs')
    context = stage['native']
    if context is None:
        require(key == 'replay-early', 'Original stage lacks its native context')
    else:
        prefix = dict(turn=turn, modal_flag=modal, base_count=bases, unit_count=units)
        require(context == (prefix if key == 'warning-return' else prefix | dict(human_mask=2, alive_mask=135)),
                'Original retirement stage clock, native modal or census differs')
    if key in WITHOUT_WORLD:
        require(stage['world'] is None, 'Original replay is not a settled campaign world')
    else:
        native = worlds[stage['world']]['native']
        require((native['turn'], len(native['bases']), len(native['units'])) == (turn, bases, units)
                and [row['id'] for row in native['players'] if row['alive']] == [1, 2, 7], 'Original terminal map or active faction roster differs')
    verify_paint(stage)


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign' and document['coordinates'] == COORDINATES,
            'Original retirement observation scope differs')
    source = document['provenance']
    require(all(source[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and source['sealed_manifest_sha256'] == SEALS and SHA256.fullmatch(source['session_receipt_sha256'])
            and document['pre_retirement_validation_sha256'] == PRIMARY_VALIDATION, 'Original retirement source provenance differs')
    require(document['primary_calendar'] == PRIMARY and document['continuation_calendar'] == CONTINUATION,
            'Original pre-retirement and continuation calendars differ')
    saves = [dict(completed_turns=turn, native_turn=turn+1, year=2101+turn, byte_count=size, sha256=proof) for turn, size, proof in SAVES]
    require(document['source_saves'] == saves, 'Original retirement Save Game receipts differ')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route if row['world'] is not None},
            'Original retirement stage census differs')
    for key, world in worlds.items():
        validate_native(world)
        require(world_hash(world) == key, 'Original retirement native world fingerprint differs')
    for stage, expected in zip(route, STAGES, strict=True):
        verify_stage(stage, expected, worlds)
    indexed = {row['id']: row for row in route}
    end = indexed['retirement']['world']
    require(all(indexed[key]['world'] == end for key in ('score', 'archives', 'highest-score', 'game-over-before-choice', 'choose-wait', 'map-resumed')),
            'Original retirement and resumed map must preserve the same world')
    native = worlds[end]['native']
    counts = [(owner, sum(row['owner'] == owner for row in native['bases']), sum(row['owner'] == owner for row in native['units']))
              for owner in range(8)]
    require(counts == [(0, 0, 4), (1, 2, 7), (2, 22, 58), (3, 0, 0), (4, 0, 0), (5, 0, 0), (6, 0, 0), (7, 6, 14)],
            'Original terminal native owner census differs')
    require(tuple((row['index'], row['action'], row['native_year'], row['point']) for row in document['original_inputs']) == INPUTS,
            'Original ending or single continuation input sequence differs')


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
    print(f"Validated {len(document['route'])} original retirement and continuation stages")


if __name__ == '__main__':
    main()
