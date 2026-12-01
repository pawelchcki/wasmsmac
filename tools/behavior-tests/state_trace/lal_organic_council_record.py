#!/usr/bin/env python3
"""Extract and validate the original campaign's naturally called Lal election."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, FACTIONS, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


MOTION = 'ELECT PLANETARY GOVERNOR'
WEIGHTS = [14, 7, 7, 4, 7, 7, 18]
OPEN_VOTES = [0, -3, 7, -3, 1, -3, 7]
FINAL_VOTES = [1, -3, 7, -3, 1, -3, 7]
BALLOT_SEATS = [[154 + 103 * index, 189, 252 + 103 * index, 471] for index in range(7)]
RESULT_SEATS = [[152, 213, 250, 495], [252, 205, 350, 487], [352, 197, 450, 479], [452, 189, 572, 511],
                [574, 197, 672, 479], [674, 205, 772, 487], [774, 213, 872, 495]]
SOURCE_SAVE = '34a93b39b4f69cd8be4bbdea5e9391b341d3bec2ea4dd08adc2513373c39170e'
STAGES = (
    ('lal-convenes', 'campaign-lal-convenes', 'elements', 174, 1),
    ('ballot', 'campaign-lal-first-ballot', 'council', 174, 1),
    ('candidate-picker', 'campaign-lal-candidates', 'elements', 174, 2),
    ('deirdre-selected', 'campaign-lal-deirdre-selected', 'elements', 174, 2),
    ('election-result', 'campaign-lal-election-result', 'council', 174, 1),
    ('map-after-ok', 'campaign-lal-confirmed', 'council', 175, 0),
)
LATER = ('governor-retained', 'campaign-190-map', 'council', 191, 0)
KEYS = ('native', 'queues', 'prototype_registry', 'entity_locations')


def stage(path, spec, worlds):
    identity, stem, proof, turn, modal = spec
    native_path = path / (stem + '.private.json')
    frame_path = path / (stem + '.png')
    proof_path = path / (stem + '.' + proof + '.private.json')
    observed = read(native_path)
    native = observed['native']
    diplomacy = observed['all_faction_diplomacy']
    require((native['turn'], diplomacy['modal']) == (turn, modal), f'Original stage differs at {identity}')
    world = {key: observed[key] for key in KEYS}
    world['relationships'] = diplomacy['relationships']
    world['tile_grid_sha256'] = world_hash(observed['world_tiles'])
    folded = world_hash(world)
    worlds.setdefault(folded, world)
    return dict(id=identity, checkpoint=stem, year=turn + 2100, native_turn=turn, original_modal=modal, world=folded,
                world_checkpoint_sha256=sha(native_path), viewport_frame_sha256=sha(frame_path),
                original_observation_sha256=sha(proof_path), observed=read(proof_path))


def extract(owner_only_root):
    require(owner_only_root.stat().st_mode & 0o077 == 0, 'Original inputs must be kept in owner-only storage')
    path = owner_only_root / 'campaign'
    session_file = path / 'session.private.json'
    session = read(session_file)
    world_pool = {}
    primary = [stage(path, spec, world_pool) for spec in STAGES]
    followup = stage(path, LATER, world_pool)
    save_receipt = read(path / 'save-170.private.json')
    actual_save = owner_only_root / 'saves' / 'TRACE170.SAV'
    require(actual_save.stat().st_mode & 0o077 == 0 and sha(actual_save) == save_receipt['sha256'],
            'Source original Save Game bytes differ')
    return dict(version=1, session_provenance={key: session[key] for key in CAMPAIGN_PROVENANCE}
                | {'session_receipt_sha256': sha(session_file)},
                source_save={key: save_receipt[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')},
                mode='one native original campaign', native_coordinates='staggered tile x,y',
                viewport_coordinates='top-left half-open client pixels', worlds=world_pool, primary=primary,
                later_governor_readback=followup)


def validate_world(world):
    native = world['native']
    players = native['players']
    require([row['id'] for row in players] == list(range(1, 8))
            and tuple(row['faction_filename'] for row in players) == FACTIONS, 'Original seven faction census differs')
    require([row['id'] for row in players if row['is_human']] == [1], 'Original human player differs')
    require(set(world['relationships']) == {f'player:{owner}' for owner in range(1, 8)},
            'Original directed relationships are incomplete')
    require(native['map'] == {'width': 40, 'height': 80}
            and SHA256.fullmatch(world['tile_grid_sha256']), 'Original map or terrain provenance differs')
    require(len(native['bases']) == len(world['queues']) == 8, 'Original native city census differs')
    for domain in ('units', 'bases'):
        expected = native[domain]
        locations = world['entity_locations'][domain]
        require(len(expected) == len(locations) == len({row['runtime_id'] for row in expected}), 'Original entity location roster differs')
        for obs, readback in zip(expected, locations, strict=True):
            x, y = obs['x'], obs['y']
            require(readback.get('tile') == [x, y] and 0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0
                    and readback['owner'] == obs['owner'] and readback['native_slot'] == obs['runtime_id']
                    and 0 <= readback['tile_visibility_mask'] <= 255, 'Original actor tile or ownership differs')
    for base, queue in zip(native['bases'], world['queues'], strict=True):
        require([queue['base_slot'], queue['tile'], queue['owner'], queue['project'], queue['minerals']]
                == [base['runtime_id'], [base['x'], base['y']], base['owner'], base['project_id'], base['raw_minerals']],
                'Original native queue fields differ')
    slots = {row['slot'] for row in world['prototype_registry']}
    require(len(slots) == len(world['prototype_registry'])
            and all(unit['prototype_id'] in slots for unit in native['units']), 'Original unit design registry differs')


def validate_stage(row, spec, worlds):
    identity, stem, proof, turn, modal = spec
    require((row['id'], row['checkpoint'], row['native_turn'], row['year'], row['original_modal']) ==
            (identity, stem, turn, turn + 2100, modal) and worlds[row['world']]['native']['turn'] == turn,
            'Original Council stage calendar or modality differs')
    require(all(SHA256.fullmatch(row[field]) for field in ('world_checkpoint_sha256', 'viewport_frame_sha256', 'original_observation_sha256')),
            'Original Council stage provenance differs')
    if proof == 'council':
        received = row['observed']
        require(received['native_turn'] == turn and received['world_sha256'] == row['world_checkpoint_sha256']
                and received['frame_sha256'] == row['viewport_frame_sha256'], 'Original native Council report provenance differs')


def validate_ballot(snapshot, result):
    paint = snapshot['paint']
    result_name = 'result' if result else 'ballot'
    require(snapshot['native_window']['subtree_visible'] and paint['view'] == result_name
            and paint['motion'] == {'text': MOTION, 'glyph_bounds': [412, 606, 612, 617]}
            and paint['footer'] == [269, 656, 756, 676], 'Original Council ballot control geometry differs')
    seats = paint['seats']
    require(len(seats) == 7, 'Original Council painted seat count differs')
    require([entry['seat_index'] for entry in seats] == list(range(7))
            and [entry['bounds'] for entry in seats] == (RESULT_SEATS if result else BALLOT_SEATS),
            'Original Council painted seat geometry differs')
    actual = snapshot['actual_session']
    require(actual['proposal_code'] == 0 and actual['candidate_slot'] == 7 and actual['previous_governor'] == -1
            and actual['vote_weights'] == WEIGHTS and actual['faction_votes'] == (FINAL_VOTES if result else OPEN_VOTES)
            and (actual['governor'], actual['outcome_code']) == ((7, 1) if result else (-1, 0)),
            'Original direct Governor vote register differs')
    for slot, leader, glyph_bounds in ((1, 'deirdre', [269, 639, 331 if result else 325, 650]), (7, 'lal', [718, 639, 755, 650])):
        total = sum(weight for vote, weight in zip(actual['faction_votes'], actual['vote_weights'], strict=True) if vote == slot)
        require(paint[leader] == {'text': f'{leader.upper()}: {total}', 'bounds': glyph_bounds}, 'Original native and painted Governor tally differs')
    if result:
        require(paint['result_lal'] == {'text': 'LAL ELECTED', 'bounds': [454, 519, 573, 534]},
                'Original Governor outcome glyph differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one native original campaign'
            and document['native_coordinates'] == 'staggered tile x,y'
            and document['viewport_coordinates'] == 'top-left half-open client pixels', 'Original record scope differs')
    source = document['session_provenance']
    require(all(source[key] == value for key, value in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == source['source_sha256'] and SHA256.fullmatch(source['session_receipt_sha256']),
            'Pinned original source provenance differs')
    require(document['source_save'] == dict(native_turn=171, year=2271, completed_turns=170, byte_count=219304,
                                            sha256=SOURCE_SAVE), 'Pinned original Save Game provenance differs')
    worlds = document['worlds']
    for identity, world in worlds.items():
        validate_world(world)
        require(identity == world_hash(world), 'Original normalized world fingerprint differs')
    primary = document['primary']
    require(len(primary) == len(STAGES), 'Original Council stage count differs')
    for row, spec in zip(primary, STAGES, strict=True):
        validate_stage(row, spec, worlds)
    require(all(worlds[row['world']]['native'] == worlds[primary[0]['world']]['native'] for row in primary[:5]),
            'Original settled actor or faction world changed while voting')
    notice = primary[0]['observed']
    require(notice['caption'] == {'text': 'PROTOCOL DIRECTOR', 'bounds': [434, 266, 586, 276]}
            and notice['body1']['text'].startswith('BROTHER LAL CONVENES THE PLANETARY COUNCIL')
            and notice['agenda'] == {'text': MOTION, 'bounds': [530, 373, 702, 388]}
            and notice['ok']['control_bounds'] == [182, 422, 840, 442], 'Original Lal convening notice geometry differs')
    validate_ballot(primary[1]['observed'], False)
    validate_ballot(primary[4]['observed'], True)
    for stage_index, focus in ((2, 0), (3, 1)):
        paint = primary[stage_index]['observed']
        options = paint['rows']
        require(paint['title'] == {'text': 'ELIGIBLE CANDIDATES', 'glyph_bounds': [432, 262, 585, 272]}
                and [item['label'] for item in options] == ['ABSTAIN', 'DEIRDRE', 'LAL']
                and [item['bounds'] for item in options] == [[183, 410, 838, 430], [183, 432, 838, 452], [183, 454, 838, 474]]
                and [i for i, item in enumerate(options) if item['highlighted']] == [focus]
                and paint['buttons'] == {'ok': [184, 490, 508, 510], 'cancel': [514, 490, 838, 510]},
                'Original candidate selection or geometry differs')
    latest = document['later_governor_readback']
    validate_stage(latest, LATER, worlds)
    for point in (primary[-1], latest):
        require(point['observed']['actual_session']['governor'] == 7
                and point['observed']['native_window']['subtree_visible'] is False, 'Original Lal Governor or closed window readback differs')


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
    print('Validated six original Lal Council stages and the later Governor readback')


if __name__ == '__main__':
    main()
