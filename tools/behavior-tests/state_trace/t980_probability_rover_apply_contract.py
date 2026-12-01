"""Validate the original TRACE980 applied Shard Rover, Oak queue, and zero-reserve Hurry."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't980-probability-rover-apply.json'
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
NEW_DESIGN = {'slot': 72, 'name': 'Shard Rover', 'chassis': 1, 'weapon': 8, 'armor': 5, 'reactor': 2,
              'capacity': 0, 'cost': 15, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}


def require(condition, message):
    if not condition:
        raise ProtocolError(f'Original TRACE980 {message}')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate_locations(point, dimensions):
    shape = elements(point)
    require(len(shape) == len(point['locations']['elements']), 'measured elements are duplicated')
    for item in shape.values():
        left, top, right, bottom = item['bounds']
        require(0 <= left < right <= dimensions[0] and 0 <= top < bottom <= dimensions[1],
                'measured element falls outside the original viewport')
    if (pointer := point.get('pointer_input')) and 'control' in pointer:
        control = pointer['control']
        require(control in shape and control != 'turn-complete-label', 'input leaves the same-year scope')
        left, top, right, bottom = shape[control]['bounds']
        x, y = pointer['click_viewport_point']
        require(left <= x < right and top <= y < bottom, 'pointer target misses measured original control')


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            load['requested_year'] == 3081 and load['fresh_native_turn'] == 1, 'independent loaded replay scope differs')
    points = {}
    for point in output['trace']:
        validate_locations(point, output['size'])
        require(point['id'] not in points, 'duplicate measured point')
        points[point['id']] = point
    base = points['MY3081']
    require(base['native_counts'] == {'factions': 7, 'cities': 40, 'actors': 571, 'tiles': 1600} and
            base['faction_credits']['player:1'] == 0 and 29 in base['research'][0]['owned_tech_ids'],
            'sealed source reserves or tech discovery differs')
    for point in points.values():
        require(point['native_turn'] == 981 and set(point['faction_credits']) == set(point['market_slots']) == ROSTER and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                re.fullmatch(r'[0-9a-f]{64}', point['world_sha256']), 'checkpoint lacks native data for all seven factions')
        stable = ('native_counts', 'capital', 'nearby_actors', 'faction_credits', 'headquarters',
                  'market_slots', 'research', 'facility_maintenance')
        require(all(point[k] == base[k] for k in stable), 'other faction or city quantities changed')
        before, oak = (base['city'], point['city'])
        city_energy = [dict(row) for row in base['gaian_cities']]
        oak_energy, = (row for row in city_energy if row['native_slot'] == before['native_slot'])
        require(oak_energy['economy_total'] == 6, 'saved Oak economy differs')
        if oak['project'] == 72:
            oak_energy['economy_total'] = 5
        require(point['gaian_cities'] == city_energy, 'the sampled Oak economy or other city energy fields differ')
        require({k: v for k, v in oak.items() if k not in ('project', 'project_name')} ==
                {k: v for k, v in before.items() if k not in ('project', 'project_name')},
                'Oak stock, facilities, waiting, or assigned support changed')
    before, applied = (points[k] for k in ('workshop-armor-draft', 'workshop-after-apply'))
    require(before['workshop_draft'] == applied['workshop_draft'] and
            before['workshop_draft']['slot'] == 72 and before['draft_armor']['name'] == 'Probability Sheath' and
            before['workshop_preview'] == applied['workshop_preview'] ==
            {'preview_name': 'SHARD ROVER', 'cost_minerals': 120, 'quote_red': True} and
            applied['registry_delta'] == {'added': [NEW_DESIGN], 'removed': [], 'changed': []} and
            applied['prototype_quote_minerals'] == 120,
            'Apply did not register the exact observed draft')
    require(before['pointer_input']['control'] == 'apply' and applied['pointer_input']['control'] == 'done',
            'Apply and Done were not the measured original actions')
    opening, home, focused = (points[k] for k in ('oak-picker', 'oak-picker-home', 'oak-applied-design-focused'))
    require(opening['key_input'] == {'key': 'Home'} and opening['catalogue']['first_index'] == 5 and
            all(p['applied_design_indices'] == [0] and p['catalogue']['options'] == opening['catalogue']['options']
                for p in (opening, home, focused)) and
            opening['catalogue']['options'][0] ==
            {'native_id': 72, 'label': 'Shard Rover', 'details': ['60 turns', '13-6-2*2']},
            'native Oak choice is missing the exact applied design')
    require(home['catalogue']['first_index'] == home['catalogue']['selected_index'] ==
            focused['catalogue']['selected_index'] == 0 and elements(focused)['option-0']['selected'] is True and
            focused['pointer_input']['control'] == 'ok', 'Home or confirmation did not focus Shard Rover')
    queued = points['oak-applied-design-queued']
    require(points['oak-before-change']['city']['project'] == -69 and
            (queued['city']['project'], queued['city']['waiting'], queued['city']['minerals']) == (72, [], 1) and
            elements(queued)['active-design']['label'] == 'SHARD ROVER', 'confirmed Oak queue differs')
    initial, focused = (points[k] for k in ('oak-hurry-prompt', 'oak-hurry-partial-focus'))
    for point, focus in ((initial, 'never-mind'), (focused, 'partial')):
        require(point['quote'] == {'cost': 1892, 'reserve': 0} and point['quote_focus'] == focus and
                point['quote_options'] == ['never-mind', 'partial'] and
                not any(e['label'].startswith('SPEND') for e in elements(point).values() if e['label']),
                'genuine zero-reserve quote or offered options differ')
    partial, canceled = (points[k] for k in ('oak-hurry-partial-result', 'oak-hurry-canceled'))
    require(output['end'] == 'design-queued-and-zero-partial-canceled' and len(points) == 16 and
            initial['pointer_input']['control'] == 'partial' and focused['pointer_input']['control'] == 'ok' and
            (partial['payment_range'], partial['payment_value']) == ([0, 0], 0) and
            elements(partial)['input-selection']['selected'] is True and partial['pointer_input']['control'] == 'cancel',
            'original zero-only partial payment did not use the measured Cancel route')
    require(canceled['modal'] == queued['modal'] == 0 and canceled['world_sha256'] == queued['world_sha256'] and
            canceled['city'] == queued['city'], 'original payment cancel altered the native queue or world')
