"""Project and verify the original uninterrupted and reloaded Believer worlds."""

from pathlib import Path

from protocol import ProtocolError, fingerprint


CASES = Path(__file__).with_name('cases') / 'ai-believer-reload-oscillation.json'
SAVE_CONTROLS = ('ok', 'ok-label', 'cancel', 'cancel-label')


def require(condition, detail):
    if not condition:
        raise ProtocolError(detail)


def comparable_world(state):
    return {
        'native': state['native'],
        'queues': state['queues'],
        'diplomacy': state['all_faction_diplomacy'],
        'selection': state['active_selection'],
        'prototypes': {'count': len(state['prototype_registry']), 'sha256': fingerprint(state['prototype_registry'])},
        'tiles': {'count': len(state['world_tiles']['tiles']), 'sha256': fingerprint(state['world_tiles'])},
        'entity_locations_sha256': fingerprint(state['entity_locations']),
    }


def slots(group, key):
    return {row[key]: row for row in group}


def changed_slots(primary, replay, key):
    a, b = slots(primary, key), slots(replay, key)
    return {'changed': sorted(slot for slot in a.keys() & b.keys() if a[slot] != b[slot]),
            'uninterrupted_only': sorted(a.keys() - b.keys()), 'replay_only': sorted(b.keys() - a.keys())}


def comparison(primary, replay):
    pa, pb = primary['native'], replay['native']
    da, db = primary['diplomacy'], replay['diplomacy']
    return {
        'native_exact': {key: pa[key] == pb[key] for key in pa},
        'diplomacy_exact': {key: da[key] == db[key] for key in da},
        'other_exact': {key: primary[key] == replay[key]
                        for key in ('queues', 'selection', 'prototypes', 'tiles', 'entity_locations_sha256')},
        'units': changed_slots(pa['units'], pb['units'], 'runtime_id'),
        'bases': changed_slots(pa['bases'], pb['bases'], 'runtime_id'),
        'players': changed_slots(pa['players'], pb['players'], 'id'),
        'queues': changed_slots(primary['queues'], replay['queues'], 'base_slot'),
    }


def changed_tiles(primary, replay):
    columns = primary['tile_columns']
    require(replay['tile_columns'] == columns, 'Original map tile layouts differ')
    output = []
    for first, second in zip(primary['tiles'], replay['tiles'], strict=True):
        require(first[:3] == second[:3], 'Original map tile indexing changed')
        if first != second:
            output.append({'tile_xy': first[1:3], 'fields': {column: [a, b] for column, a, b in
                                                           zip(columns, first, second, strict=True) if a != b}})
    return output


def target(world, identity):
    slot, owner = identity['native_slot'], identity['owner']
    row = slots(world['native']['bases'], 'runtime_id')[slot]
    queue = slots(world['queues'], 'base_slot')[slot]
    require((row['owner'], [row['x'], row['y']], queue['owner'], queue['tile']) ==
            (owner, identity['tile'], owner, identity['tile']), 'Original New Jerusalem owner or location differs')
    require((row['project_id'], row['raw_minerals']) == (queue['project'], queue['minerals']),
            'Original New Jerusalem project or minerals disagree with the queue')
    return {'project': row['project_id'], 'minerals': row['raw_minerals'], 'workers': row['workers'],
            'specialists': row['specialists'], 'specialist_codes': row['doctor_codes'], 'waiting': queue['waiting']}


def capture_year(year, reference, replay, hud, target_identity):
    primary, fresh = comparable_world(reference), comparable_world(replay)
    return {'id': f'MY{year}', 'year': year, 'uninterrupted': primary, 'replay': fresh,
            'comparison': comparison(primary, fresh), 'changed_tiles': changed_tiles(reference['world_tiles'], replay['world_tiles']),
            'new_jerusalem': {'uninterrupted': target(primary, target_identity), 'replay': target(fresh, target_identity)},
            'hud': hud}


def validate_world(world, year, fixture):
    native = world['native']
    width, height = (fixture['campaign'][name] for name in ('width', 'height'))
    require(native['turn'] == year - 2100 and native['map'] == {'width': width, 'height': height},
            'Original replay calendar or map bounds differ')
    require([row['id'] for row in native['players']] == list(range(1, 8)) and
            [row['id'] for row in native['players'] if row['is_human']] == [1],
            'Original replay is missing a faction or the Gaian seat')
    require(set(world['diplomacy']['relationships']) == {f'player:{slot}' for slot in range(1, 8)},
            'Original replay is missing faction diplomacy')
    for group in ('units', 'bases'):
        rows = native[group]
        require(len(slots(rows, 'runtime_id')) == len(rows), 'Original replay actor slots are duplicated')
        for row in rows:
            x, y = row['x'], row['y']
            require(0 <= x < width and 0 <= y < height and (x + y) % 2 == 0 and 0 <= row['owner'] <= 7,
                    'Original replay actor is outside the native map or roster')
    bases, queues = slots(native['bases'], 'runtime_id'), slots(world['queues'], 'base_slot')
    require(len(queues) == len(world['queues']) and queues.keys() == bases.keys(),
            'Original replay is missing a native base queue')
    for index, row in bases.items():
        queue = queues[index]
        require((queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (row['owner'], [row['x'], row['y']], row['project_id'], row['raw_minerals']),
                'Original replay queue is not bound to its native city')
    require(world['tiles']['count'] == width * height // 2, 'Original replay tile coverage is incomplete')


def validate(output, fixture):
    require(output['size'] == fixture['campaign']['viewport'] and output['space'] == 'viewport-pixels-top-left',
            'Original replay requires its recorded viewport')
    require(output['target'] == fixture['target'], 'Original replay target provenance differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original replay source is not an independent Load Game')
    require([row['id'] for row in output['original_save']['controls']] == list(SAVE_CONTROLS),
            'Original save receipt controls are incomplete')
    require([row['year'] for row in output['trace']] == fixture['years'], 'Original replay year sequence is incomplete')
    for point in output['trace']:
        for source in ('uninterrupted', 'replay'):
            validate_world(point[source], point['year'], fixture)
            require(point['new_jerusalem'][source] == target(point[source], fixture['target']),
                    'Original New Jerusalem trace differs from its guarded native world')
        require(point['comparison'] == comparison(point['uninterrupted'], point['replay']),
                'Original replay comparison differs from its two native records')
        require(bool(point['changed_tiles']) != point['comparison']['other_exact']['tiles'],
                'Original replay changed tiles are inconsistent with the full grid comparison')
        require(any(row['label'] == f'MISSION YEAR {point["year"]}' for row in point['hud']['elements']),
                'Original replay HUD year does not match the native world')
    load = output['trace'][0]['comparison']
    require(all(load['native_exact'].values()) and all(load['other_exact'].values()) and
            [key for key, same in load['diplomacy_exact'].items() if not same] == ['peer_slot'],
            'Original fresh-load boundary differs from the independently recorded native equality')
    return output
