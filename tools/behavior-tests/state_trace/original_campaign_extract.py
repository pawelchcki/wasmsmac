#!/usr/bin/env python3
"""Extract inspectable original campaign observations with no private asset payload."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from original_locations import is_rectangle
from state_trace.original_campaign_verify import read, require, verify


SHA256 = re.compile(r'[0-9a-f]{64}')
ORIGINAL_SOURCE = Path(__file__).with_name('original_campaign_longitudinal.py')
CAMPAIGN_PROVENANCE = {
    'executable_sha256': '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf',
    'source_sha256': 'e372999aa1c884b152d8918722c6567108bc5b4ae923ac2bc6aec5107b2e662f',
    'assets_sha256': '5bbb71a4b2a36f54601d346b0c3d68a867d4a664b65d2cdc9cf4c433c6c2c76a',
    'map_sha256': '8019d86073c0bc370b110dc19524c8a567a47d628ab4f734c08d5d70e60f1c29',
    'engine_version': 'wine-11.20',
    'seed': 1,
    'custom_rules': ['directed-research'],
    'viewport': [1024, 768],
    'stock_factions': True,
}
FACTIONS = ('GAIANS', 'HIVE', 'UNIV', 'MORGAN', 'SPARTANS', 'BELIEVE', 'PEACE')
HUMAN_RECEIPTS = (
    ('directed-research-goals', 'directed-research-goals'),
    ('applied-physics-award', 'applied-physics-breakthrough'),
    ('post-physics-goals', 'post-physics-goals'),
    ('doctrine-mobility-award', 'mobility-breakthrough'),
    ('post-mobility-goals-or-prompt', 'post-mobility-goals'),
    ('industrial-base-award', 'industrial-base-breakthrough'),
    ('post-industry-goals', 'post-industry-goals'),
    ('pending-0134', 'social-psych-breakthrough'),
    ('post-social-psych-goals', 'post-social-psych-goals'),
    ('pending-0172', 'pending-0172'),
    ('post-industrial-economics-goals', 'post-industrial-economics-goals'),
    ('pending-0221', 'pending-0221'),
    ('post-doctrine-flexibility-goals', 'post-doctrine-flexibility-goals'),
    ('laser-applied', 'laser-applied'),
    ('campaign-production-picker', 'campaign-production-picker'),
    ('laser-production-gallery', 'laser-production-gallery'),
    ('laser-speeder-draft-settled', 'laser-speeder-draft-settled'),
    ('speeder-armor-picker', 'speeder-armor-picker'),
    ('rover-production-selected', 'rover-production-selected'),
    ('recon-rover-activation-picker', 'recon-rover-activation-picker'),
    ('campaign-fifty-map', 'campaign-fifty-map'),
)
HUMAN_CHECKPOINTS = ('industrial-base-selected', 'social-psych-selected', 'industrial-economics-selected',
                     'doctrine-flexibility-selected', 'ethical-calculus-selected', 'campaign-laser-queued',
                     'laser-deployment-before', 'laser-deployment-after', 'laser-speeder-applied',
                     'recon-rover-queued', 'recon-rover-deployment-before', 'recon-rover-deployment-one',
                     'recon-rover-deployment-two')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def world_hash(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':'), sort_keys=True).encode()).hexdigest()


def unit_counts(units):
    return dict(sorted(Counter(unit['prototype_id'] for unit in units).items()))


def faction_activity(current, previous):
    if previous is None:
        return None
    before_city = {tuple(base['tile']): base for base in previous['cities']}
    projects = []
    for city in current['cities']:
        old = before_city.get(tuple(city['tile']))
        if old is not None and (city['project'], city['waiting']) != (old['project'], old['waiting']):
            projects.append(dict(tile=city['tile'], project_before=old['project'], project_after=city['project'],
                                 minerals_before=old['minerals'], minerals_after=city['minerals'],
                                 waiting_before=old['waiting'], waiting_after=city['waiting']))
    acquired = sorted(set(current['owned_tech_ids']) - set(previous['owned_tech_ids']))
    before, after = unit_counts(previous['units']), unit_counts(current['units'])
    count_change = [[slot, before.get(slot, 0), after.get(slot, 0)] for slot in sorted(set(before) | set(after))
                    if before.get(slot, 0) != after.get(slot, 0)]
    return dict(acquired_technology_ids=acquired, research_target_before_after=[previous['research_target'],
                current['research_target']], project_changes=projects, settled_counts_by_design_before_after=count_change)


def project_turn(receipt, prior, provenance, paint):
    state = receipt['state']
    native = state['native']
    locations = {key: {row['native_slot']: row for row in state['entity_locations'][key]}
                 for key in ('units', 'bases')}
    queues = {queue['base_slot']: queue for queue in state['queues']}
    units = [row | {'tile': [row['x'], row['y']],
                    'tile_visibility_mask': locations['units'][row['runtime_id']]['tile_visibility_mask']}
             for row in native['units']]
    cities = [base | queues[base['runtime_id']]
              | {'tile_visibility_mask': locations['bases'][base['runtime_id']]['tile_visibility_mask']}
              for base in native['bases']]
    factions = []
    for player in native['players']:
        owner = player['id']
        relation = state['all_faction_diplomacy']['relationships'][f'player:{owner}']
        faction = dict(player, units=[unit for unit in units if unit['owner'] == owner],
                       cities=[city for city in cities if city['owner'] == owner],
                       local_prototype_slots=[row['slot'] for row in state['prototype_registry'] if row['slot'] // 64 == owner],
                       treasury_credits=relation['energy'], directed_relationships=relation['status'])
        faction['settled_activity'] = faction_activity(faction, prior[owner - 1] if prior is not None else None)
        factions.append(faction)
    return dict(year=receipt['year'], native_turn=receipt['native_turn'], completed_turns=receipt['completed_turns'],
                provenance=provenance, settled_hud=paint, all_factions=factions,
                neutral_units=[unit for unit in units if unit['owner'] == 0],
                world_tile_grid_sha256=world_hash(state['world_tiles']),
                prototype_registry_sha256=world_hash(state['prototype_registry']))


def checked_geometry(campaign, frame_id, geometry_id):
    frame = campaign / f'{frame_id}.png'
    evidence = campaign / f'{geometry_id}.elements.private.json'
    if not frame.is_file() or not evidence.is_file():
        return None
    return dict(checkpoint=frame_id, viewport_frame_sha256=sha(frame),
                measurement_receipt_sha256=sha(evidence), observed_elements=read(evidence))


def human_manual(campaign, through):
    rows = []
    for checkpoint in HUMAN_CHECKPOINTS:
        path = campaign / f'{checkpoint}.private.json'
        frame = campaign / f'{checkpoint}.png'
        if not path.is_file() or not frame.is_file():
            continue
        state = read(path)
        raw = state['native']
        year = 2100 + raw['turn']
        if year > through:
            continue
        player, = [player for player in raw['players'] if player['is_human']]
        rows.append(dict(checkpoint=checkpoint, native_turn=raw['turn'], year=year, checkpoint_sha256=sha(path),
                         viewport_frame_sha256=sha(frame), human_owned_technology_ids=player['owned_tech_ids'],
                         human_research_target=player['research_target'], selection=state['active_selection'],
                         human_queue=[queue for queue in state['queues'] if queue['owner'] == 1],
                         human_owned_units=[unit for unit in raw['units'] if unit['owner'] == 1],
                         human_design_rows=[design for design in state['prototype_registry'] if design['slot'] in (64, 65)]))
    return rows


def extract(campaign, saves, through):
    checked = verify(campaign, saves, through)
    session_file = campaign / 'session.private.json'
    session = read(session_file)
    hud_path = campaign / f'hud-through-{through}.private.json'
    hud = read(hud_path)
    require(hud['through'] == through and hud['size'] == session['viewport'], 'Original HUD receipt scope differs')
    relabelled_hud = {frame['year']: frame for frame in hud['frames']}
    registry = {}
    records = []
    prior = None
    journal_path = campaign / 'actions.private.jsonl'
    journal = [json.loads(line) for line in journal_path.read_bytes().splitlines()]
    settled_at = {row['year']: row['index'] for row in journal if row['action'] == 'settled' and row['year'] <= through}
    require(len(settled_at) == len(checked['years']), 'Original action journal does not cover the calendar')
    applied_actions = {row['year'] + 1: row for row in journal if row['action'] == 'turn-complete'
                       and 2102 < row['year'] + 1 <= through}
    first_action, = [row for row in journal if row['action'] == 'click' and row['point'] == [890, 584]
                     and row['native_year'] == 2102 and row['index'] == settled_at[2102] - 1]
    applied_actions[2102] = first_action
    require(sorted(applied_actions) == checked['years'][1:], 'Original Turn Complete journal does not cover the calendar')
    for year in checked['years']:
        checkpoint = campaign / f'my{year}.private.json'
        receipt = read(checkpoint)
        viewport = relabelled_hud[year]
        require(sha(campaign / f'my{year}-map.png') == viewport['sha256'], f'Original frame hash changed at MY{year}')
        evidence = dict(checkpoint_sha256=sha(checkpoint), viewport_frame_sha256=viewport['sha256'],
                        journal_settled_index=settled_at[year])
        if year > 2101:
            action = applied_actions[year]
            require(settled_at[year - 1] < action['index'] < settled_at[year], 'Original Turn Complete action order differs')
            evidence['turn_complete_action'] = dict(journal_index=action['index'], viewport_point=action['point'])
        projected = project_turn(receipt, prior, evidence, viewport['elements'])
        registry.setdefault(projected['prototype_registry_sha256'], receipt['state']['prototype_registry'])
        records.append(projected)
        prior = projected['all_factions']
    geometry = [measured for frame, receipt in HUMAN_RECEIPTS
                if (measured := checked_geometry(campaign, frame, receipt)) is not None]
    return dict(schema_version=1, observation_mode='one-consecutive-original-campaign', completed_turns=checked['completed_turns'],
                provenance={key: session[key] for key in ('executable_sha256', 'source_sha256', 'assets_sha256', 'map_sha256',
                            'engine_version', 'seed', 'custom_rules', 'viewport', 'stock_factions')}
                | {'session_receipt_sha256': sha(session_file), 'hud_receipt_sha256': sha(hud_path)},
                map_dimensions=read(campaign / 'my2101.private.json')['state']['native']['map'],
                save_receipts=checked['save_receipts'], settled_turns=records, prototype_registries_by_sha256=registry,
                human_measured_geometry=geometry, human_native_checkpoints=human_manual(campaign, through))


def require_actor_tile(record, owner, width, height, year):
    require(record['owner'] == owner and record.get('tile') == [record['x'], record['y']]
            and 0 <= record.get('tile_visibility_mask', -1) <= 255,
            f'Normalized original actor ownership or tile mismatch at MY{year}')
    x, y = record['tile']
    require(0 <= x < width and 0 <= y < height and (x + y) % 2 == 0,
            f'Normalized original actor tile outside source map at MY{year}')


def require_settled_hud(turn, viewport):
    year = turn['year']
    hud = turn['settled_hud']
    labels = {'mission-year': f'MISSION YEAR {year}', 'turn-complete': 'TURN COMPLETE'}
    require([item['id'] for item in hud] == list(labels), f'Original settled HUD rows differ at MY{year}')
    width, height = viewport
    for item in hud:
        bounds = item['bounds']
        label = item['painted_label']
        require(bounds is None or (is_rectangle(bounds) and 0 <= bounds[0] < bounds[2] <= width
                                   and 0 <= bounds[1] < bounds[3] <= height),
                f'Original settled HUD bounds outside the viewport at MY{year}')
        agrees = label == labels[item['id']] if label else None
        require((bounds is not None or label is None) and item['agrees_with_expected'] is agrees,
                f'Original settled HUD text agreement differs at MY{year}')


def validate(document):
    turns = document['settled_turns']
    complete = document['completed_turns']
    require(document['schema_version'] == 1 and complete >= 1
            and document['observation_mode'] == 'one-consecutive-original-campaign',
            'Expected one longitudinal original recording')
    manifest = document['provenance']
    require(all(manifest.get(key) == value for key, value in CAMPAIGN_PROVENANCE.items())
            and sha(ORIGINAL_SOURCE) == CAMPAIGN_PROVENANCE['source_sha256']
            and all(SHA256.fullmatch(manifest[field]) for field in ('session_receipt_sha256', 'hud_receipt_sha256')),
            'Normalized original campaign source provenance differs')
    require([turn['native_turn'] for turn in turns] == list(range(1, complete + 2)),
            'Normalized original campaign native turn sequence has a gap')
    registries = document['prototype_registries_by_sha256']
    for expected_hash, registry in registries.items():
        require(world_hash(registry) == expected_hash, 'Normalized original registry provenance differs')
    require(document['map_dimensions'] == {'width': 40, 'height': 80}, 'Normalized original campaign map dimensions differ')
    previous = None
    for turn in turns:
        year = turn['year']
        require(turn['native_turn'] + 2100 == year and turn['native_turn'] - 1 == turn['completed_turns'],
                'Normalized original campaign calendar mismatch')
        require_settled_hud(turn, manifest['viewport'])
        evidence = turn['provenance']
        require(all(SHA256.fullmatch(evidence[field]) for field in ('checkpoint_sha256', 'viewport_frame_sha256')),
                'Normalized original checkpoint provenance has an invalid digest')
        if previous is not None:
            action = evidence['turn_complete_action']
            require(action['viewport_point'] == [890, 584]
                    and previous['provenance']['journal_settled_index'] < action['journal_index'] < evidence['journal_settled_index'],
                    f'Normalized original Turn Complete order differs at MY{year}')
        require(turn['prototype_registry_sha256'] in registries and SHA256.fullmatch(turn['world_tile_grid_sha256']),
                'Normalized original campaign registry or map provenance missing')
        players = turn['all_factions']
        require([player['id'] for player in players] == list(range(1, 8))
                and tuple(player['faction_filename'] for player in players) == FACTIONS,
                'Normalized original faction roster mismatch')
        require([player['id'] for player in players if player['is_human']] == [1], 'Normalized original human seat mismatch')
        width, height = (document['map_dimensions'][key] for key in ('width', 'height'))
        units, cities = [], []
        for player in players:
            owner = player['id']
            for record in player['units'] + player['cities']:
                require_actor_tile(record, owner, width, height, year)
            units.extend(row['runtime_id'] for row in player['units'])
            cities.extend(row['runtime_id'] for row in player['cities'])
            prior_faction = previous['all_factions'][owner - 1] if previous else None
            require(player['settled_activity'] == faction_activity(player, prior_faction),
                    f'Normalized original faction activity differs at MY{year}')
        known_prototypes = {row['slot'] for row in registries[turn['prototype_registry_sha256']]}
        for unit in turn['neutral_units']:
            require_actor_tile(unit, 0, width, height, year)
            require(unit['prototype_id'] in known_prototypes,
                    f'Normalized original neutral actor readback differs at MY{year}')
            units.append(unit['runtime_id'])
        require(all(unit['prototype_id'] in known_prototypes for player in players for unit in player['units']),
                f'Normalized original faction actor prototype missing at MY{year}')
        require(len(units) == len(set(units)) and len(cities) == len(set(cities)), 'Normalized original actor slot is duplicated')
        previous = turn
    require([receipt['completed_turns'] for receipt in document['save_receipts']] == list(range(0, complete + 1, 10)),
            'Normalized original Save Game calendar differs')
    for receipt in document['save_receipts']:
        milestone = receipt['completed_turns']
        filename = 'TRACE.SAV' if milestone == 0 else f'TRACE{milestone:03d}.SAV'
        require(SHA256.fullmatch(receipt['sha256']) and receipt['native_turn'] == milestone + 1
                and receipt['year'] == receipt['native_turn'] + 2100 and receipt['byte_count'] > 0
                and receipt['filename'] == filename, 'Normalized original Save Game provenance differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    produce = commands.add_parser('extract')
    produce.add_argument('--campaign', type=Path, required=True)
    produce.add_argument('--saves', type=Path, required=True)
    produce.add_argument('--through', type=int, required=True)
    produce.add_argument('--out', type=Path, required=True)
    check = commands.add_parser('validate')
    check.add_argument('path', type=Path)
    args = parser.parse_args()
    if args.command == 'validate':
        document = read(args.path)
        validate(document)
    else:
        document = extract(args.campaign, args.saves, args.through)
        validate(document)
        args.out.write_text(json.dumps(document, indent=2) + '\n')
    print(f"Validated {document['completed_turns']} actual original completed turns")


if __name__ == '__main__':
    main()
