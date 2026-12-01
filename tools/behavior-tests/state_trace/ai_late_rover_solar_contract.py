"""Validate the original MY2641–MY2644 Solar Collector construction."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-rover-solar.json'
START = [21, 67]
TARGET = [23, 67]
SOLAR_MASK = 0x40
STAGES = ('loaded', 'selected', 'moved-east', 'root-menu', 'terraform-menu', 'issued',
          'MY2642', 'MY2643', 'MY2644')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Solar Collector viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2641,
            'Original Solar Collector replay needs a fresh Load')
    trace = output['trace']
    require([point['id'] for point in trace] == list(STAGES), 'Original Solar Collector checkpoints differ')
    expected = (
        (541, START, 2, 0, 0, False, 0, 536904704),
        (541, START, 0, 0, 0, True, 0, 536904704),
        (541, TARGET, 0, 0, 3, True, 0, 537953282),
        (541, TARGET, 0, 0, 3, True, 0, 537953282),
        (541, TARGET, 0, 0, 3, True, 1, 537953282),
        (541, TARGET, 7, 2, 6, False, 0, 537953282),
        (542, TARGET, 7, 4, 6, False, 0, 537953282),
        (543, TARGET, 7, 6, 6, False, 0, 537953282),
        (544, TARGET, 0, 0, 6, False, 0, 537953346),
    )
    for point, want in zip(trace, expected, strict=True):
        actor, tile = (point[key] for key in ('former', 'target_tile'))
        require((actor['design_id'], actor['owner_slot'], actor['home_base_slot'], actor['damage']) == (67, 1, 0, 0)
                and tile['tile_xy'] == TARGET, 'Original tracked Rover Formers or terrain tile differs')
        got = (point['native_turn'], actor['tile_xy'], actor['order'], actor['work'], actor['movement_spent'],
               actor['active_selection'], point['modal'], tile['items'])
        require(got == want, f"Original Solar Collector state differs at {point['id']}")
    require(trace[-2]['target_tile']['items'] ^ trace[-1]['target_tile']['items'] == SOLAR_MASK,
            'Original Solar Collector completion changed a different tile item')
    return output
