"""Integrity checks for the original MY2733 Doctor assignment and continuation."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared, ai_late_hab_complex_contract as hab


CASES = Path(__file__).with_name('cases') / 'ai-late-riot-remedy.json'
PREFIX = CASES.parents[1] / 'observations/smacx-gog-2.0-ai-late-hab-complex.json'
WATCHED_TILE = [5, 29]
STAGES = ('before-worker', 'jobs', 'doctor-selected', 'doctor-confirmed', 'doctor-return-map',
          'MY2734', 'MY2735', 'MY2736', 'MY2737')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Doctor viewport differs')
    require(output['prefix'] == {'checkpoint_count': len(hab.STAGES), 'sha256': fixture['prior_observation_sha256']},
            'Original Hab Complex replay prefix differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(STAGES), 'Original Doctor checkpoints differ')
    turns = [633] * 5 + [634, 635, 636, 637]
    for point, turn in zip(trace, turns, strict=True):
        require(point['native_turn'] == turn and
                [slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original Doctor native year or faction roster differs')
        require(point['watched_tile']['tile_xy'] == WATCHED_TILE, 'Original watched tile differs')
    before, jobs, focus, confirmed = trace[:4]
    require([point['modal'] for point in (before, jobs, focus, confirmed)] == [0, 1, 1, 0],
            'Original citizen chooser lifecycle differs')
    for point, workers, mask, codes in ((before, 8, 511, []), (jobs, 8, 511, []), (focus, 8, 511, []),
                                         (confirmed, 7, 255, [1])):
        capital, = (city for city in point['gaian_cities'] if city['tile_xy'] == hab.TILE)
        require((capital['population'], capital['workers'], capital['worked_mask'], capital['doctor_codes']) ==
                (8, workers, mask, codes) and hab.FACILITY_ID in capital['facilities'],
                'Original Doctor assignment did not preserve the observed city or specialist state')
    return output
