"""Asset-free checks for the original Oak production continuation."""
import re
from typing import TypedDict

from protocol import ProtocolError


class LocatedActor(TypedDict):
    runtime_id: int
    owner: int
    tile: list[int]


class FactionProjection(TypedDict):
    owner_slot: int
    alive: bool
    credits: int
    research_target: int
    research_accumulated: int
    owned_technology_ids: list[int]
    unit_count: int
    units: list[LocatedActor]
    cities: list[LocatedActor]


def require(condition, issue):
    if not condition:
        raise ProtocolError(f'Original Oak milestone {issue}')


def digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def map_tile(point):
    x, y = point
    return type(x) is int and type(y) is int and 0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0


def physical_bounds(box, viewport):
    left, top, right, bottom = box
    return all(type(value) is int for value in box) and 0 <= left < right <= viewport[0] and 0 <= top < bottom <= viewport[1]


def contains(box, point):
    left, top, right, bottom = box
    x, y = point
    return left <= x < right and top <= y < bottom


def validate_world(point):
    factions: list[FactionProjection] = point['all_factions']
    require([row['owner_slot'] for row in factions] == list(range(1,8)), 'omits a native faction')
    counts = point['world_counts']
    require(counts['tiles'] == 1600 and counts['factions'] == 7 and
            sum(len(row['cities']) for row in factions) == counts['cities'] and
            sum(row['unit_count'] for row in factions) + point['neutral_unit_count'] == counts['actors'],
            'does not reconcile all faction counts')
    for faction in factions:
        require(len(faction['units']) <= faction['unit_count'] and faction['research_accumulated'] >= 0 and
                faction['owned_technology_ids'] == sorted(set(faction['owned_technology_ids'])),
                'faction projection exceeds its original counts or research scope')
        for area in ('units','cities'):
            require(all(actor['owner'] == faction['owner_slot'] and map_tile(actor['tile']) for actor in faction[area]),
                    'actor does not lie in its native original faction or map')
    oak = point['oak']
    city, = [city for city in factions[0]['cities'] if city['tile'] == [4,38]]
    require((city['name'],city['runtime_id'],city['tile']) == (oak['name'],oak['native_slot'],oak['tile_xy']) ==
            ('Resplendent Oak',39,[4,38]) and oak['owner_slot'] == 1, 'Oak site identity differs')
    require((oak['project'],oak['waiting'],oak['minerals'],oak['surplus'],oak['treasury']) ==
            (72,[],1+2*(point['native_turn']-1031),2,0) and not oak['new_design_actors'] and
            len(oak['site_actors']) == 2, 'queue stock or actual actor boundary differs')
    require(set(oak['site_actors']) | set(oak['home_actors']) <=
            {actor['runtime_id'] for actor in factions[0]['units']}, 'omits a local or supported actor')


def validate(package):
    source = package['provenance']
    viewport = source['viewport']
    require(package['schema_version'] == 1 and package['observation_mode'] == 'one-consecutive-original-campaign' and
            viewport == [1024,768] and all(digest(value) for key,value in source.items() if key.endswith('_sha256')),
            'source provenance differs')
    require([(r['native_from'],r['native_through'],r['independent_native_matches'],r['input_save'],r['output_save'])
             for r in package['segments']] ==
            [(1031,1041,2,'TRACE1030.SAV','OAK010.SAV'),(1041,1051,1,'OAK010.SAV','OAK020.SAV')],
            'does not disclose the save/reload boundary and repeat scope')
    settled = package['settled_turns']
    require([point['native_turn'] for point in settled] == list(range(1031,1052)), 'omits an ordinary settled year')
    for point in settled:
        native = point['native_turn']
        require(point['year']==2100+native and point['batch'] == (1 if native<=1041 else 2) and
                all(digest(value) for value in point['provenance'].values()) and
                ('exact_independent_native_receipt_sha256' in point['provenance']) == (native<=1041),
                'point provenance differs')
        validate_world(point)
    require(settled[10]['world_counts']['actors']==1321 and settled[-1]['world_counts']['actors']==1363,
            'native milestone actor counts differ')
    turns = package['original_turn_inputs']
    require([(row['from_native'],row['to_native']) for row in turns] ==
            [(n,n+1) for n in range(1031,1051)], 'Turn Complete inputs do not account for both batches')
    require(all(row['viewport_point']==[890,584] and physical_bounds(row['painted_bounds'],viewport) and
                contains(row['painted_bounds'],row['viewport_point']) and digest(row['frame_sha256']) for row in turns),
            'original Turn Complete click falls outside its observed control')
    observed = {}
    for geometry in package['human_measured_geometry']:
        key = geometry['checkpoint']
        require(key not in observed and digest(geometry['viewport_frame_sha256']), 'duplicates a control frame')
        items = geometry['observed_elements']
        for item in items:
            require(physical_bounds(item['bounds'],viewport) and
                    ('input_xy' not in item or contains(item['bounds'],item['input_xy'])),
                    'measured control or actual click lies outside its viewport')
        observed[key] = items
    require(all(key in observed for key in ('pending-1039-1','pending-1046-3','pending-1046-4','pending-1047-1',
                                           'pending-1048-1','save-1041-named','save-1041-unsettled','load-selector',
                                           'load-summary','save-1051-named')), 'essential original dialogs are missing')
    research = package['research']
    require(research['awarded']['id']==20 and research['new_target']['id']==31 and
            [(r['native_turn'],r['modal'],r['target'],r['accumulated'],r['owns_award']) for r in research['samples']] ==
            [(1045,0,20,253,False),(1046,1,-1,258,True),(1046,1,-1,258,True),
             (1046,0,31,6,True),(1047,0,31,17,True)], 'original research award or subsequent choice differs')
    require(observed['pending-1046-4'][0]['label']=='SUPER TENSILE SOLIDS' and
            observed['pending-1046-4'][0]['input_xy']==[390,307], 'research choice is not bound to the observed control')
    rival=package['rival_project']
    require(rival['name']=='The Theory of Everything' and
            all((row['owner_slot'],row['native_slot'],row['tile'])==(2,3,[14,60]) for row in rival['samples']) and
            [(r['native_turn'],r['modal'],r['project'],r['minerals']) for r in rival['samples']] ==
            [(1046,0,131,3654),(1046,1,-88,3734),(1047,0,-88,3734),(1047,1,-88,3473),(1048,0,131,3473)],
            'original rival project boundaries differ')
    a,b=package['saved_milestones']
    shadow=package['isolation']
    require((a['name'],a['native_turn'],a['bytes'],b['name'],b['native_turn'],b['bytes']) ==
            ('OAK010.SAV',1041,296696,'OAK020.SAV',1051,298880) and
            a['transient_peer_slot_before_and_after']==[2,0] and all(a['original_reload_native_match'].values()) and
            a['prior_cross_runtime_save_path']=={'embedded_ansi_offset':1377,'same_host_destination':True,
                                               'second_attempt_overwrite_confirmed':False} and
            b['original_world_equal_before_and_after_save'] and b['primary_earlier_save_byte_exact'] and
            b['primary_new_filename_absent'], 'original save and load boundaries differ')
    require(digest(a['sha256']) and digest(b['sha256']) and shadow['host_before_and_after_sha256']==a['sha256'] and
            shadow['private_shadow_inode'] != shadow['primary_save_directory_inode'] and shadow['private_shadow_mode']=='0700' and
            shadow['primary_game_hidden'] and shadow['old_parked_game_hidden'] and 'rw' in shadow['mount'].split(',') and
            digest(shadow['actual_wine_sentinel_sha256']), 'writable shadow or primary protection proof differs')
