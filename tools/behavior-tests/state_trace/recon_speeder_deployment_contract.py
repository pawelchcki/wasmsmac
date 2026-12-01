"""Validate the bounded original TRACE710 Recon Speeder deployment."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'recon-speeder-deployment.json'
ROUTE = ('loaded', 'context', 'activated', 'east')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2811),
            'Original TRACE710 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original Recon Speeder checkpoints differ')
    before = trace[0]
    for i, point in enumerate(trace):
        require((point['native_turn'], point['modal']) == (711, int(i == 1)),
                'Original TRACE710 altered the year or omitted the real context menu')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original TRACE710 does not account for all faction slots and treasuries')
        require(point['market'] == before['market'] and point['faction_credits'] == before['faction_credits'],
                'Original movement altered a recorded market or treasury field')
        require(all(point['origin_city'][key] == value for key, value in fixture['origin_city'].items()),
                'Original Resplendent Oak identity, project or stock differs')
        actor = point['actor']
        require(all(actor[key] == value for key, value in fixture['actor'].items()),
                'Original Recon Speeder actor or home identity differs')
        require((actor['tile_xy'], actor['order'], actor['movement_spent']) ==
                ([6, 38] if i == 3 else [4, 38], 2 if i < 2 else 0, 3 if i == 3 else 0),
                'Original activation or movement readback differs')
        require(point['selection'] == {'mode': int(i >= 2), 'selected_native_slot': 94 if i >= 2 else -1},
                'Original Recon Speeder selection lifecycle differs')
    require(output['changed_fields'] == {'native_units': [94], 'native_bases': [], 'terrain_tiles': [[4, 38], [6, 38]]},
            'Original TRACE710 actor or terrain changes differ')
    return output
