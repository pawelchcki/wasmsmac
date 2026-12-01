"""Validate the original TRACE980 two-city catalogue and distinct armour draft scope."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't980-tachyon-field.json'
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
STEPS = ('MY3081', 'oak-before-located', 'oak-before', 'city-picker', 'city-picker-home', 'city-returned',
         'oak-to-map', 'capital-located', 'capital-before', 'capital-picker', 'capital-picker-home',
         'capital-tachyon-focused', 'capital-returned', 'workshop-scope-start', 'workshop-open',
         'workshop-armor-picker', 'workshop-armor-draft', 'workshop-returned-map')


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
        require(control in shape and control not in ('apply', 'done', 'ok', 'turn-complete-label'),
                'input is outside the bounded comparison and draft scope')
        left, top, right, bottom = shape[control]['bounds']
        x, y = pointer['click_viewport_point']
        require(left <= x < right and top <= y < bottom, 'pointer target misses measured original control')


def validate_catalogue(points, label, count, initial_focus, expected):
    opening, home = (points[label + '-picker'], points[label + '-picker-home'])
    require(opening['modal'] == home['modal'] == 1 and opening['target_indices'] == home['target_indices'] == expected,
            'catalogue eligibility or modal state differs')
    a, b = opening['catalogue'], home['catalogue']
    require(a['options'] == b['options'] and len(a['options']) == count and
            [a['first_index'], a['selected_index'], b['first_index'], b['selected_index']] == [5, initial_focus, 0, 0],
            'actual opening or Home page positions differ')
    visible = {int(item['id'].removeprefix('option-')) for p in (opening, home) for item in elements(p).values()
               if item['role'] == 'option'}
    require(visible == set(range(count)) and opening['key_input'] == {'key': 'Home'},
            'two painted pages do not cover the whole measured catalogue')


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            load['requested_year'] == 3081 and load['fresh_native_turn'] == 1 and
            output['end'] == 'sealed-city-and-armour-draft', 'replay scope differs')
    require(tuple(point['id'] for point in output['trace']) == STEPS, 'checkpoint order differs')
    points = {point['id']: point for point in output['trace']}
    base = points['MY3081']
    require(base['native_counts'] == {'factions': 7, 'cities': 40, 'actors': 571, 'tiles': 1600} and
            29 in base['research'][0]['owned_tech_ids'] and base['faction_credits']['player:1'] == 0,
            'source world, reserves or Probability Mechanics ownership differs')
    stable_fields = ('city', 'capital', 'nearby_actors', 'gaian_cities', 'faction_credits',
                     'headquarters', 'market_slots', 'research', 'native_counts')
    for point in points.values():
        validate_locations(point, output['size'])
        require(point['native_turn'] == 981 and set(point['faction_credits']) == set(point['market_slots']) == ROSTER and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                re.fullmatch(r'[0-9a-f]{64}', point['world_sha256']), 'checkpoint lacks native data for all seven factions')
        require(all(point[key] == base[key] for key in stable_fields), 'a sampled world or city quantity changed')
    for label, slot, stock, bits in (('city', 39, 1, [3, 6, 11, 19, 24]),
                                      ('capital', 38, 0, [1, 3, 4, 6, 7, 24, 29])):
        row = base[label]
        require((row['native_slot'], row['tile_xy'], row['project'], row['minerals'], row['waiting'], row['facilities']) ==
                (slot, fixture[label]['tile_xy'], -69, stock, [], bits), 'Gaian city project or installed bits differ')
    validate_catalogue(points, 'city', 24, 22, [])
    validate_catalogue(points, 'capital', 25, 23, [10])
    capital = points['capital-tachyon-focused']
    target = capital['catalogue']['options'][10]
    require(target == {'native_id': 5, 'label': 'Tachyon Field', 'details': ['-No Minerals-', 'All Defense +100%']} and
            capital['catalogue']['selected_index'] == 10 and elements(capital)['option-10']['selected'] is True and
            capital['pointer_input']['control'] == 'cancel' and points['city-picker-home']['pointer_input']['control'] == 'cancel',
            'Tachyon observation did not focus and cancel the original capital card')
    for key in ('oak-before', 'city-returned', 'capital-before', 'capital-returned',
                'workshop-scope-start', 'workshop-returned-map'):
        require(points[key]['modal'] == 0 and points[key]['world_sha256'] == base['world_sha256'],
                'Cancel or Workshop exit changed the complete native world')
    opened, picker, draft = (points[k] for k in ('workshop-open', 'workshop-armor-picker', 'workshop-armor-draft'))
    require([p['modal'] for p in (opened, picker, draft)] == [1, 2, 1] and
            all(p['scope'] == 'workshop-armour-draft' for p in (opened, picker, draft)) and
            opened['workshop_draft'] == picker['workshop_draft'] and
            draft['workshop_draft'] == {**opened['workshop_draft'], 'armor_id': 5} and
            opened['draft_armor'] == {'id': 1, 'name': 'Synthmetal Armor', 'rating': 2} and
            draft['draft_armor'] == {'id': 5, 'name': 'Probability Sheath', 'rating': 6} and
            opened['world_sha256'] == draft['world_sha256'] and draft['key_input'] == {'key': 'Escape'},
            'the separate Workshop draft changed more than native shielding')
    require(elements(picker)['cell-1-0']['label'] == 'PROBABILITY SHEATH' and
            elements(picker)['cell-1-0-value']['label'] == '6' and
            picker['pointer_input']['control'] == 'cell-1-0' and
            [p['workshop_preview'] for p in (opened, draft)] ==
            [{'preview_name': 'SHARD ROVER', 'cost_minerals': cost, 'quote_red': True} for cost in (72, 120)],
            'Probability Sheath or the actual draft quote differs')
