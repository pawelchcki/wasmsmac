#!/usr/bin/env python3
"""Verify private original campaign turn continuity and actual Save Game receipts."""

import argparse
import hashlib
import json
from pathlib import Path
import re


TURN_FILE = re.compile(r'my(\d{4})\.private\.json')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def verify(campaign, saves, through=None):
    require(not campaign.stat().st_mode & 0o077 and not saves.stat().st_mode & 0o077,
            'Original campaign must remain in owner-only directories')
    turns = {}
    for path in sorted(campaign.iterdir()):
        match = TURN_FILE.fullmatch(path.name)
        if match and (through is None or int(match[1]) <= through):
            turns[int(match[1])] = read(path)
    require(bool(turns), 'Original campaign has no settled checkpoints')
    require(list(turns) == list(range(2101, max(turns) + 1)), 'Original campaign missed a native year')
    require(through is None or max(turns) == through, 'Original campaign has not reached the requested native year')
    receipts, research, queue_changes, location_changes = [], [], [], []
    previous = None
    for year, entry in turns.items():
        native_turn = year - 2100
        completed = native_turn - 1
        require((entry['year'], entry['native_turn'], entry['completed_turns']) == (year, native_turn, completed),
                f'Original campaign receipt metadata differs at MY{year}')
        state = entry['state']
        native = state['native']
        players = native['players']
        require(native['turn'] == native_turn and [row['id'] for row in players] == list(range(1, 8))
                and [row['id'] for row in players if row['is_human']] == [1], f'Original faction projection differs at MY{year}')
        grid = state['world_tiles']['tiles']
        require(len(grid) == 1600 and len({tuple(row[1:3]) for row in grid}) == 1600,
                f'Original campaign grid is incomplete at MY{year}')
        by_xy = {tuple(row[1:3]): row for row in grid}
        lookup = {design['slot'] for design in state['prototype_registry']}
        require(len(lookup) == len(state['prototype_registry']), f'Duplicate original prototype slot at MY{year}')
        for domain in ('units', 'bases'):
            actors = native[domain]
            attached = state['entity_locations'][domain]
            expected = [{'native_slot': row['runtime_id'], 'owner': row['owner'], 'tile': [row['x'], row['y']],
                         'tile_visibility_mask': by_xy[row['x'], row['y']][6]} for row in actors]
            require(expected == attached and len({row['runtime_id'] for row in actors}) == len(actors),
                    f'Original actor-location readback differs at MY{year}')
        require(all(row['prototype_id'] in lookup for row in native['units']), f'Original actor design is missing at MY{year}')
        queues = state['queues']
        require(len(queues) == len(native['bases']), f'Original production queue roster differs at MY{year}')
        for city, queue in zip(native['bases'], queues, strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) == (
                city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'], city['raw_minerals']),
                f'Original production queue and base record differ at MY{year}')
        if previous is not None:
            acquired = {str(row['id']): sorted(set(row['owned_tech_ids']) - set(prior['owned_tech_ids']))
                        for row, prior in zip(players, previous['native']['players'], strict=True)}
            expected_decisions = {str(row['id']): {'acquired': acquired[str(row['id'])],
                                                  'target_before': prior['research_target'],
                                                  'target_after': row['research_target']}
                                  for row, prior in zip(players, previous['native']['players'], strict=True)}
            require(expected_decisions == entry['research_changes'], f'Original research projection differs at MY{year}')
            research.extend(dict(year=year, owner=int(owner), technology_ids=ids) for owner, ids in acquired.items() if ids)
            old_queues = {tuple(queue['tile']): queue for queue in previous['queues']}
            for queue in queues:
                old = old_queues.get(tuple(queue['tile']))
                if old is not None and (queue['owner'], queue['project'], queue['waiting']) != (
                        old['owner'], old['project'], old['waiting']):
                    queue_changes.append(dict(year=year, before=old, after=queue))
            for player in players:
                owner = player['id']
                before = [row for row in previous['native']['units'] if row['owner'] == owner]
                after = [row for row in native['units'] if row['owner'] == owner]
                if len(before) != len(after):
                    location_changes.append(dict(year=year, owner=owner, before=before, after=after))
        else:
            require(not entry['research_changes'], 'Original opening must have no prior research projection')
        previous = state
        if completed % 10 == 0:
            receipt = read(campaign / f'save-{completed:03d}.private.json')
            saved = Path(receipt['path']).resolve()
            require(saved.parent == saves.resolve() and saved.is_file() and not saved.stat().st_mode & 0o077,
                    f'Original save at MY{year} is missing or outside private storage')
            require((receipt['native_turn'], receipt['year'], receipt['completed_turns']) == (native_turn, year, completed),
                    f'Original Save Game metadata differs at MY{year}')
            require(saved.stat().st_size == receipt['byte_count'] > 0
                    and hashlib.sha256(saved.read_bytes()).hexdigest() == receipt['sha256'],
                    f'Original Save Game bytes differ at MY{year}')
            receipts.append({key: receipt[key] for key in ('native_turn', 'year', 'completed_turns', 'byte_count', 'sha256')}
                            | {'filename': saved.name})
    require(len({row['filename'] for row in receipts}) == len(receipts), 'Original save milestone filenames are duplicated')
    end = turns[max(turns)]['state']['native']
    return {'native_clock': [turns[year]['native_turn'] for year in turns], 'years': list(turns),
            'completed_turns': max(turns) - 2101, 'faction_slots': len(end['players']), 'actor_count': len(end['units']),
            'base_count': len(end['bases']), 'acquisitions': research, 'save_receipts': receipts,
            'settled_queue_changes': queue_changes, 'faction_rosters_when_unit_count_changes': location_changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--saves', type=Path, required=True)
    parser.add_argument('--through', type=int)
    args = parser.parse_args()
    print(json.dumps(verify(args.campaign, args.saves, args.through), indent=2))


if __name__ == '__main__':
    main()
