"""Validate the bounded original TRACE780 production and first interruption."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'gaian-fungicidal-formers-replay.json'
ROUTE = (*(f'MY{y}' for y in range(2881, 2887)), 'epidemic-notice', 'after-epidemic', 'MY2887')


def cities(point):
    return {row['native_slot']: row for row in point['cities']}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2881),
            'Original TRACE780 load or viewport differs')
    trace = output['trace']
    require(output['end'] == 'epidemic' and [point['id'] for point in trace] == list(ROUTE),
            'Original TRACE780 first-interruption route differs')
    baseline = {row['native_slot']: (row['name'], row['owner_slot'], row['tile_xy']) for row in trace[0]['cities']}
    focus, design = fixture['city'], fixture['design']
    slot = focus['native_slot']
    owners = {str(owner) for owner in range(1, 8)}
    stocks = [22, 24, 26, 28, 30, 0, 0, 2, 2]
    for index, (point, minerals) in enumerate(zip(trace, stocks, strict=True)):
        clock = int(point['id'][2:]) - 2100 if point['id'].startswith('MY') else 787
        require((point['native_turn'], point['modal']) == (clock, int(point['id'] == 'epidemic-notice')),
                'Original TRACE780 native clock or modal differs')
        require([row['owner_slot'] for row in point['faction_research']] == list(range(1, 8)) and
                [row['owner_slot'] for row in point['faction_research'] if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{owner}' for owner in owners} and
                set(point['playable_actor_counts']) == owners, 'Original TRACE780 faction scope differs')
        roster = cities(point)
        require(len(roster) == len(point['cities']) == 46 and
                {i: (row['name'], row['owner_slot'], row['tile_xy']) for i, row in roster.items()} == baseline,
                'Original TRACE780 has missing or moved city sites')
        require(point['origin'] == roster[slot] and all(point['origin'][key] == value for key, value in focus.items()) and
                point['origin_queue'] == {'project': design['prototype_id'], 'minerals': minerals, 'waiting': []},
                'Original TRACE780 production identity, queue or stock differs')
        require(len(point['formers']) == int(index >= 5), 'Original TRACE780 completed Formers count differs')
    born, notice, after, final = trace[5:]
    actor, = born['formers']
    require(actor == {'native_slot': actor['native_slot'], 'owner_slot': 1, 'tile_xy': focus['tile_xy'],
                     'design_id': design['prototype_id'], 'name': design['name'], 'home_base_slot': slot,
                     'order': 0, 'movement_spent': 0} and
            born['selection'] == {'mode': 1, 'selected_native_slot': actor['native_slot']} and
            born['hold_command'] == {'key': 'h', 'actor': actor, 'new_order': 2},
            'Original TRACE780 birth, selection or genuine Hold differs')
    require(all(point['formers'] == [{**actor, 'order': 2}] for point in (notice, after, final)),
            'Original TRACE780 produced Formers did not remain held')
    for point in trace[:6]:
        require(point['turn_input'] == {'control': 'turn-complete', 'click_viewport_point': fixture['end_turn_click'],
                                       'toward_native_turn': point['native_turn'] + 1},
                'Original TRACE780 lacks the measured Turn Complete input')
    require(notice['epidemic_origin'] == cities(notice)[39] and
            (notice['epidemic_origin']['name'], notice['epidemic_origin']['tile_xy']) == ('Great Clustering', [33, 13]) and
            notice['painted_radius_squares'] == 2 and notice['camera']['target_tile_xy'] == [33, 13] and
            notice['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 432]},
            'Original TRACE780 epidemic origin, camera, radius or acknowledgment differs')
    require(notice['cities'] == after['cities'] == final['cities'], 'Original TRACE780 later city census differs')
    return output
