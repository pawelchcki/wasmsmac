"""Integrity checks for the original MY2731–MY2733 Hab Complex and first growth."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-hab-complex.json'
TILE = [19, 67]
FACILITY_ID = 24
STAGES = ('loaded', 'locator', 'locator-selected', 'city-initial', 'picker', 'hab-highlighted',
          'hab-queued', 'hurry-quote', 'hurry-selected', 'hurry-paid', 'before-turn',
          'build-notice', 'installed', 'growth-before-turn', 'growth-riot', 'grown')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Hab Complex viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2731,
            'Original late Hab Complex replay needs a fresh Load')
    trace = output['trace']
    require([point['id'] for point in trace] == list(STAGES), 'Original Hab Complex checkpoints differ')
    turns = [631] * 11 + [632] * 3 + [633] * 2
    for point, turn in zip(trace, turns, strict=True):
        city = point['city']
        require(point['native_turn'] == turn and
                (city['native_slot'], city['owner_slot'], city['tile_xy']) == (0, 1, TILE),
                'Original Hab Complex year or city identity differs')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original Hab Complex replay is missing a faction')
        require((FACILITY_ID in point['facilities']) == (turn >= 632),
                'Original Hab Complex installation was observed at the wrong checkpoint')
        require(city['population'] == (8 if turn == 633 else 7),
                'Original Hab Complex observed population differs')
    notice, installed, _, riot, grown = trace[-5:]
    require([point['modal'] for point in (notice, installed, riot, grown)] == [1, 0, 1, 0],
            'Original Hab Complex build or growth notice lifecycle differs')
    return output
