"""Validate the original MY2621 capital project, Hurry and native installation."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-recycling-tanks.json'
TILE = [19, 67]
STAGES = ('loaded', 'locator', 'locator-selected', 'city-initial', 'picker', 'tanks-highlighted',
          'tanks-queued', 'hurry-quote', 'hurry-selected', 'hurry-paid', 'before-turn', 'build-notice', 'installed')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late capital viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2621,
            'Original late capital must begin with a fresh Load')
    trace = output['trace']
    require([point['id'] for point in trace] == list(STAGES), 'Original late capital stages differ')
    expected = (
        *((521, 66, 0, 569, [1]) for _ in range(6)),
        *((521, -3, 0, 569, [1]) for _ in range(3)),
        (521, -3, 32, 441, [1]), (521, -3, 32, 441, [1]),
        (522, -3, 0, 441, [1, 3]), (522, -69, 0, 445, [1, 3]),
    )
    for stage, values in zip(trace, expected, strict=True):
        city = stage['city']
        require((city['native_slot'], city['owner_slot'], city['tile_xy'], city['population']) == (0, 1, TILE, 7),
                'Original observed Gaia’s Landing identity differs')
        require((stage['native_turn'], city['project'], city['minerals'], stage['gaian_credits'],
                 stage['installed_facilities']) == values, 'Original purchase, payment or build differs')
    for point in trace[7:9]:
        require(point['quote'] == {'cost': 128, 'reserve': 569}, 'Original full Hurry quote differs')
    before, after = trace[3]['mineral_yields'], trace[-1]['mineral_yields']
    require(before == {'intake': 0, 'adjusted_intake': 0, 'surplus': 0} and
            after == {'intake': 1, 'adjusted_intake': 1, 'surplus': 1}, 'Original Recycling Tanks local yields differ')
    return output
