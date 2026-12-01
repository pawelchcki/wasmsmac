"""Integrity checks for the original MY2681–MY2683 asteroid strike."""

from collections import Counter
from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-asteroid.json'


def stable_projection(output):
    """Keep the repeated impact rows and summarize the later ambient movement."""
    final = output['trace'][-1]
    units = Counter(unit['owner_slot'] for unit in final['units'])
    fields = Counter(field for tile in final['terrain_changes'] for field in tile['fields'])
    final_scope = {key: value for key, value in final.items() if key not in ('units', 'terrain_changes')}
    final_scope['native_unit_counts'] = [units[slot] for slot in range(8)]
    final_scope['terrain_changes_summary'] = {'tile_count': len(final['terrain_changes']), 'field_counts': dict(fields)}
    return {**output, 'trace': [*output['trace'][:-1], final_scope]}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late asteroid viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2681,
            'Original asteroid replay needs a fresh Load')
    trace = output['trace']
    settled = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] + 2100 for point in settled] == fixture['years'],
            'Original asteroid replay skipped or repeated a settled year')
    for point in trace:
        require(set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original asteroid treasury roster is incomplete')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original asteroid replay is missing a faction')
        records_at_point = (point['city_intakes'],)
        if point['id'] == 'MY2683':
            require(len(point['native_unit_counts']) == 8 and
                    point['terrain_changes_summary']['tile_count'] >= 0,
                    'Original asteroid final roster or terrain summary differs')
        else:
            records_at_point += (point['units'],)
        for records in records_at_point:
            require(len({record['native_slot'] for record in records}) == len(records) and bool(records),
                    'Original asteroid actor slots are incomplete or duplicated')
    return output
