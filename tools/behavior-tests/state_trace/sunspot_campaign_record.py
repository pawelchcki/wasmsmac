#!/usr/bin/env python3
"""Normalize the original campaign's Sunspot notices and the repeated Lal contact input."""

import argparse
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require
from state_trace.rival_expansion_campaign_record import validate_native


STAGES = (
    ('disruption-notice', 'campaign-my2479-sunspot-notice', 379, 20, 46, 1, 0),
    ('affected-map', 'my2481', 381, 20, 47, 0, 0),
    ('affected-list', 'campaign-380-sunspot-commlink', 381, 20, 47, 0, 0),
    ('affected-first-hail', 'campaign-380-sunspot-lal-hail-result', 381, 20, 47, 0, 0),
    ('affected-second-hail', 'campaign-380-sunspot-second-lal-hail-result', 381, 20, 47, 0, 0),
    ('affected-list-closed', 'campaign-380-sunspot-returned-map', 381, 20, 47, 0, 0),
    ('restoration-notice', 'campaign-my2495-sunspot-restored', 395, 21, 53, 1, 0),
    ('restored-map', 'my2501', 401, 21, 55, 0, 0),
    ('restored-list', 'campaign-400-sunspot-restored-commlink', 401, 21, 55, 0, 0),
    ('restored-greeting', 'campaign-400-sunspot-restored-lal-hail-result', 401, 21, 55, 1, 1),
    ('restored-assistance-request', 'campaign-400-sunspot-restored-lal-next', 401, 21, 55, 1, 1),
    ('assistance-declined', 'campaign-400-sunspot-restored-lal-refused', 401, 21, 55, 1, 1),
    ('free-market-comment', 'campaign-400-sunspot-restored-lal-closed', 401, 21, 55, 1, 1),
    ('further-business', 'campaign-400-sunspot-restored-lal-further-business', 401, 21, 55, 1, 1),
    ('restored-call-closed', 'campaign-400-sunspot-restored-lal-returned-map', 401, 21, 55, 0, 0),
)
INPUTS = (
    (1072, 2479, [511, 432]), (1079, 2481, [957, 540]), (1080, 2481, [923, 444]), (1081, 2481, [909, 444]),
    (1082, 2481, [957, 540]), (1117, 2495, [511, 432]), (1133, 2501, [957, 540]), (1134, 2501, [923, 444]),
    (1135, 2501, [510, 515]), (1136, 2501, [510, 515]), (1137, 2501, [510, 515]), (1138, 2501, [510, 515]),
    (1139, 2501, [510, 515]),
)
SAVES = (
    (380, 223600, 'a9bf215f37327bc6f441c92495933f8566aa824420fd9844a16e822ac455c434'),
    (400, 224356, 'a5d278fc1d16495d641a3474fc124f7300ae76beae65f45f696f6fa3726c6b49'),
)
CHOICES = {'restored-assistance-request': ['Decline assistance', 'Accept assistance'],
           'further-business': ['End discussion', 'Make a proposal', 'Request end of Vendetta', 'Request Council vote', 'Demand territorial withdrawal']}
ORIGINAL_STATUS_BEFORE, ORIGINAL_STATUS_AFTER = 0xc800000a, 0xc880000a


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original inputs require owner-only storage')
    directory = root / 'campaign'
    session_path = directory / 'session.private.json'
    session = read(session_path)
    paint_path = directory / 'sunspot-campaign.elements.private.json'
    paint = read(paint_path)['checkpoints']
    worlds, route = {}, []
    for identity, stem, _, _, _, _, _ in STAGES:
        checkpoint = directory / (stem + '.private.json')
        frame = directory / (stem + ('-map.png' if stem.startswith('my') else '.png'))
        record = read(checkpoint)
        state = record.get('state', record)
        native, ui = state['native'], state['all_faction_diplomacy']
        measured = paint[stem]
        require(measured['frame_sha256'] == sha(frame), 'Original Sunspot geometry refers to another frame')
        route.append(dict(id=identity, checkpoint=stem, year=native['turn'] + 2100, native_turn=native['turn'],
                          source={'checkpoint_sha256': sha(checkpoint), 'frame_sha256': measured['frame_sha256']},
                          world=append_world(worlds, state), paint=measured['elements'],
                          original_ui={key: ui[key] for key in ('modal', 'session', 'commlink', 'peer_slot')}))
    saves = []
    for milestone, _, _ in SAVES:
        save = root / 'saves' / f'TRACE{milestone}.SAV'
        receipt = read(directory / f'save-{milestone}.private.json')
        require(save.stat().st_mode & 0o077 == 0 and sha(save) == receipt['sha256'], 'Original private Save Game differs')
        saves.append({key: receipt[key] for key in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')})
    journal = [json.loads(line) for line in (directory / 'actions.private.jsonl').read_text().splitlines()]
    return dict(version=1, mode='one consecutive original campaign',
                provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_path)},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
                route=route, worlds=worlds, source_saves=saves, paint_source_sha256=sha(paint_path),
                original_inputs=[action_projection(directory, journal, index) for index, _, _ in INPUTS])


def verify_paint(row):
    identity = row['id']
    elements = row['paint']
    rectangles(elements)
    paint = {elt['id']: (elt['label'], elt['bounds']) for elt in elements}
    if identity in ('disruption-notice', 'restoration-notice'):
        require(paint.get('heading') == ('OPERATIONS DIRECTOR', [428, 266, 592, 276])
                and paint.get('ok') == ('OK', [182, 422, 840, 442]), 'Original Sunspot notice title or acknowledgment differs')
        if identity == 'disruption-notice':
            phrases = (('SUNSPOT ACTIVITY HAS DISRUPTED', [389, 293, 771, 308]),
                       ('DIPLOMATIC COMMLINKS MAY BE DISABLED FOR UP TO 20 TURNS', [389, 313, 816, 328]))
        else:
            phrases = (('SUNSPOT ACTIVITY HAS ENDED', [389, 293, 799, 308]), ('RESTORED.', [389, 313, 449, 325]))
        require(all(phrase in paint[f'line-{index}'][0] and rectangle == paint[f'line-{index}'][1]
                    for index, (phrase, rectangle) in enumerate(phrases, 1)), 'Original disruption or restoration message differs')
    elif row['original_ui']['session']:
        require(paint.get('heading') == ('PEACEKEEPERS - BELLIGERENT', [401, 116, 620, 126])
                and paint.get('ok') == ('OK', [211, 505, 811, 525]), 'Original restored greeting or acknowledgment differs')
        choices = [elt for elt in elements if elt['role'] == 'choice']
        require([elt['label'] for elt in choices] == CHOICES.get(identity, [])
                and [elt['selected'] for elt in choices] == ([True] + [False] * (len(choices) - 1) if choices else [])
                and [elt['bounds'] for elt in choices] == [[211, 305 + 22 * i, 808, 325 + 22 * i] for i in range(len(choices))],
                'Original restored dialogue choices or focus differ')
        if identity == 'restored-assistance-request':
            require('CEO MORGAN OF THE MORGANITES' in paint.get('request-target', ('', []))[0], 'Original restored request target differs')
    elif identity in ('affected-list', 'affected-first-hail', 'affected-second-hail', 'restored-list'):
        require(paint == {'lal-contact': ('5. LAL', [897, 441, 980, 448])}, 'Original shared Commlink row geometry differs')
    elif identity in ('affected-list-closed', 'restored-call-closed'):
        require(paint == {'commlink': ('COMMLINK', [923, 535, 1000, 545])}, 'Original closed Commlink map geometry differs')
    else:
        require(paint == {'mission-year': (f"MISSION YEAR {row['year']}", [789, 729, 889, 738]),
                          'turn-complete': ('TURN COMPLETE', [839, 579, 957, 589])}, 'Original settled map HUD differs')


def verify_phase_worlds(route, worlds):
    by_id = {row['id']: worlds[row['world']] for row in route}
    affected = by_id['affected-map']
    require(all(by_id[key] == affected for key in ('affected-list', 'affected-first-hail', 'affected-second-hail', 'affected-list-closed')),
            'Original affected clicks changed native world or diplomacy')
    before = by_id['restored-map']
    require(all(by_id[key] == before for key in ('restored-list', 'restored-greeting', 'restored-assistance-request')),
            'Original restored greeting or request changed native world before a reply')
    expected = copy.deepcopy(before)
    for owner, peer in ((1, 7), (7, 1)):
        original = expected['relationships'][f'player:{owner}']['status']
        require(original[peer] == ORIGINAL_STATUS_BEFORE, 'Original starting bilateral status differs')
        original[peer] = ORIGINAL_STATUS_AFTER
    require(all(by_id[key] == expected for key in ('assistance-declined', 'free-market-comment', 'further-business', 'restored-call-closed')),
            'Original refused assistance native bilateral status or remaining world differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'Original Sunspot observation scope differs')
    source = document['provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == source['source_sha256']
            and SHA256.fullmatch(source['session_receipt_sha256']) and SHA256.fullmatch(document['paint_source_sha256']),
            'Original Sunspot source provenance differs')
    expected_saves = [dict(completed_turns=completed, native_turn=completed + 1, year=2101 + completed, byte_count=size, sha256=digest)
                      for completed, size, digest in SAVES]
    require(document['source_saves'] == expected_saves, 'Original Sunspot Save Games differ')
    route, worlds = document['route'], document['worlds']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original Sunspot stage census differs')
    for identity, world in worlds.items():
        validate_native(world)
        require(identity == world_hash(world), 'Original Sunspot world fingerprint differs')
    for row, (identity, stem, turn, bases, units, modal, session) in zip(route, STAGES, strict=True):
        native = worlds[row['world']]['native']
        require((row['id'], row['checkpoint'], row['native_turn'], row['year'], native['turn']) == (identity, stem, turn, 2100 + turn, turn)
                and (len(native['bases']), len(native['units'])) == (bases, units)
                and all(SHA256.fullmatch(value) for value in row['source'].values()), 'Original Sunspot stage clock or source census differs')
        require(row['original_ui'] == {'modal': modal, 'session': session, 'commlink': 0, 'peer_slot': 7},
                'Original Commlink session or notice modality differs')
        verify_paint(row)
    require(tuple((row['index'], row['native_year'], row['point']) for row in document['original_inputs']) == INPUTS
            and all(row['action'] == 'click' and SHA256.fullmatch(row['frame_sha256']) for row in document['original_inputs']),
            'Original Sunspot and Commlink click timing differs')
    verify_phase_worlds(route, worlds)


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
    print('Validated original Sunspot disruption and recovered Commlink conversation')


if __name__ == '__main__':
    main()
