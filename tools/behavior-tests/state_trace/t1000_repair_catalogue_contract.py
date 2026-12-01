"""Validate the bounded original TRACE1000 Repair Fusion Transport city catalogues."""

from pathlib import Path

from protocol import ProtocolError
from state_trace.t1000_repair_bay_contract import REGISTERED, elements, validate_locations

CASES = Path(__file__).with_name('cases') / 't1000-repair-catalogue.json'
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
STAGES = ['production-map-start', 'capital-located', 'capital-open', 'capital-choose', 'capital-choose-home',
          'capital-choose-canceled', 'capital-map-restored', 'oak-open-located', 'oak-open', 'oak-choose',
          'oak-choose-home', 'oak-choose-canceled', 'oak-map-restored']


def require(condition, message):
    if not condition:
        raise ProtocolError(f'Original TRACE1000 production {message}')


def validate(output, fixture, prefix):
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            output['workshop_prefix_count'] == len(prefix['trace']) == 15 and
            output['registered_design'] == REGISTERED, 'does not preserve the checked original Workshop prefix')
    points = {}
    for point in output['trace']:
        validate_locations(point, output['size'])
        require(point['id'] not in points, 'duplicates a measured point')
        points[point['id']] = point
    require(list(points) == STAGES, 'lifecycle differs')
    base = points['production-map-start']
    require(base['world_sha256'] == prefix['trace'][-1]['world_sha256'] and
            base['faction_credits']['player:1'] == base['painted_gaian_credits'] == 0 and
            base['native_counts'] == {'actors': 633, 'cities': 40, 'factions': 7, 'tiles': 1600},
            'saved reserves or original world differs')
    for point in points.values():
        stable = ('native_counts', 'capital', 'city', 'nearby_actors', 'faction_credits', 'headquarters', 'market_slots',
                  'research', 'facility_maintenance', 'gaian_cities', 'faction_counts')
        require(point['native_turn'] == 1001 and all(point[k] == base[k] for k in stable) and
                set(point['faction_credits']) == set(point['market_slots']) == ROSTER and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)), 'changed the guarded all-faction world')
    scope = output['terrain']
    require((scope['native_tile_count'], scope['observed_contour_min'], scope['observed_regions']) == (1600, 60, [1, 63]),
            'does not retain the directly observed fixture terrain bounds')
    require(output['availability'] == {'capital': [], 'city': []}, 'does not retain the actual unavailable design')
    for key, name, stock, count, thumb in (('capital', 'capital', 0, 25, 228), ('city', 'oak', 1, 24, 285)):
        initial, home, canceled, restored = (points[f'{name}-{phase}'] for phase in
                                              ('choose', 'choose-home', 'choose-canceled', 'map-restored'))
        native = home['catalogue']
        site, neighbors = (scope[key][k] for k in ('site', 'neighbors'))
        tile = fixture[key]['tile_xy']
        require(site == {'tile_xy': tile, 'contour': 64, 'region': 1} and len(neighbors) == 8 and
                len({tuple(p['tile_xy']) for p in neighbors}) == 8 and all(p['contour'] == 64 and p['region'] == 1 for p in neighbors),
                'does not retain the measured city and its adjacent terrain')
        require(home['scoped_city'] == key and home['target_indices'] == initial['target_indices'] == [] and
                all(option['native_id'] != 72 and option['label'] != REGISTERED['name'] for option in native['options']) and
                native['options'] == initial['catalogue']['options'], 'changes the complete native unavailable-design observation')
        visible = {int(option['id'].removeprefix('option-')) for stage in (initial, home)
                   for option in stage['locations']['elements'] if option['role'] == 'option'}
        first = initial['catalogue']
        require(len(native['options']) == count and visible == set(range(count)) and
                (first['first_index'], first['selected_index'], native['selected_index']) == (5, count - 2, 0) and
                first['options'][first['selected_index']]['label'] == 'Stockpile Energy' and
                native['options'][0]['label'] == 'Recon Tank' and first['scrollbar_visible'] and native['scrollbar_visible'],
                'does not retain the complete original menu pages and focus')
        initial_items, home_items = elements(initial), elements(home)
        require(initial_items['scroll-thumb']['bounds'] == [867, thumb, 885, thumb + 18] and
                home_items['scroll-thumb']['bounds'] == [867, 114, 885, 132] and
                home_items['cancel']['bounds'] == [615, 505, 715, 525], 'does not retain original scroll or Cancel geometry')
        require(initial['key_input'] == {'key': 'Home'} and native['first_index'] == 0 and
                home['pointer_input']['control'] == 'cancel' and elements(home)['cancel']['role'] == 'button',
                'does not retain real page navigation and Cancel')
        require((base[key]['project'], base[key]['waiting'], base[key]['minerals']) == (-69, [], stock) and
                canceled['world_sha256'] == points[f'{name}-open']['world_sha256'] and
                restored['world_sha256'] == base['world_sha256'] and restored['modal'] == 0,
                'changed the native queue, stock, or settled world at Cancel')
