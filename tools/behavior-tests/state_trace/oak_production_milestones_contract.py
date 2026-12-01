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


def validate_world_locations(point):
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
    require((city['name'],city['runtime_id'],city['tile']) == (oak['name'],oak['native_slot'],oak['tile_xy']) and
            (city['name'],city['tile'],oak['owner_slot']) == ('Resplendent Oak',[4,38],1), 'Oak site identity differs')
    require(set(oak['site_actors']) | set(oak['home_actors']) <=
            {actor['runtime_id'] for actor in factions[0]['units']}, 'omits a local or supported actor')



def validate_world(point):
    validate_world_locations(point)
    oak = point['oak']
    require((oak['native_slot'],oak['project'],oak['waiting'],oak['minerals'],oak['surplus'],oak['treasury']) ==
            (39,72,[],1+2*(point['native_turn']-1031),2,0) and not oak['new_design_actors'] and
            len(oak['site_actors']) == 2, 'queue stock or actual actor boundary differs')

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


def validate_onward(package, previous):
    source = package['provenance']
    viewport = source['viewport']
    require(package['schema_version'] == 1 and package['observation_mode'] == 'one-consecutive-original-campaign' and
            {key:source[key] for key in ('executable_sha256','engine_version','viewport')} ==
            {key:previous['provenance'][key] for key in ('executable_sha256','engine_version','viewport')} and
            all(digest(value) for key,value in source.items() if key.endswith('_sha256')),
            'onward original source fingerprint differs')
    require([(r['native_from'],r['native_through'],r['independent_native_matches'],r['input_save'],r['output_save'])
             for r in package['segments']] ==
            [(1051,1061,1,'OAK020.SAV','OAK030.SAV'),(1061,1071,1,None,'OAK040.SAV')],
            'onward replay or same-process scope differs')

    settled = package['settled_turns']
    require([point['native_turn'] for point in settled] == list(range(1051,1072)), 'omits an onward settled year')
    baseline = previous['settled_turns'][-1]
    require(all(settled[0][field] == baseline[field] for field in ('all_factions','world_counts','oak')),
            'reloaded original native projection differs from OAK020')
    original_design = {'slot':72,'name':'Shard Rover','chassis':1,'weapon':8,'armor':6,'reactor':2,
                       'capacity':0,'cost':18,'abilities':0,'obsolete':0,'flags':1,'prototyped':False}
    for point in settled:
        native = point['native_turn']
        require(point['year'] == 2100+native and point['batch'] == (3 if native <= 1061 else 4) and
                point['design'] == original_design and all(digest(value) for value in point['provenance'].values()) and
                'exact_independent_native_receipt_sha256' not in point['provenance'],
                'onward source or recorded draft state differs')
        validate_world(point)
    require([settled[i]['world_counts']['actors'] for i in (0,10,20)] == [1363,1508,1650],
            'onward milestone actor counts differ')

    turns = package['original_turn_inputs']
    require([(row['from_native'],row['to_native']) for row in turns] ==
            [(n,n+1) for n in range(1051,1071)], 'onward inputs omit an ordinary year')
    for action, point in zip(turns, settled):
        label, = (element for element in point['settled_hud'] if element['id'] == 'turn-complete-label')
        require(action['viewport_point'] == [890,584] and action['painted_bounds'] == label['bounds'] and
                physical_bounds(label['bounds'],viewport) and contains(label['bounds'],action['viewport_point']) and
                action['frame_sha256'] == point['provenance']['frame_sha256'],
                'onward Turn Complete click lacks its original measured control')
    observed = {}
    for geometry in package['human_measured_geometry']:
        key = geometry['checkpoint']
        require(key not in observed and digest(geometry['viewport_frame_sha256']), 'duplicates an onward control frame')
        items = geometry['observed_elements']
        for item in items:
            require(physical_bounds(item['bounds'],viewport) and
                    ('label_bounds' not in item or physical_bounds(item['label_bounds'],viewport)) and
                    ('input_xy' not in item or contains(item['bounds'],item['input_xy'])),
                    'onward measured control or actual click lies outside its viewport')
        observed[key] = items
    require(all(key in observed for key in ('load-selector','load-summary','save-1061-named','save-1071-named',
                                            'pending-1070-2','pending-1070-4','pending-1070-5','pending-1071-1')),
            'onward original dialogs are missing')
    chooser = observed['pending-1070-5']
    require(chooser[0]['input_xy'] == [153,312] and chooser[0]['bounds'] == [40,206,271,587] and
            [(item['label'],item['focused']) for item in chooser if item['role'] == 'option'] ==
            [('FRICTIONLESS SURFACES',True),('SECRETS OF THE HUMAN BRAIN',False),
             ('PLANETARY ECONOMICS',False),('FIELD MODULATION',False)],
            'onward chooser does not bind focus and actual research choice')
    research = package['research']
    require(research['awarded']['id'] == 31 and research['new_target']['id'] == 14 and
            [(r['native_turn'],r['modal'],r['target'],r['accumulated'],r['owns_award']) for r in research['samples']] ==
            [(1069,0,31,259,False),(1070,1,-1,270,True),(1070,1,-1,270,True),(1070,0,14,0,True),(1071,0,14,11,True)],
            'onward research award or subsequent choice differs')
    rival = package['rival_project']
    require(rival['name'] == 'The Space Elevator' and rival['authorization_stage'] == 'pending-1071-1' and
            all(row['city'] == {'native_slot':1,'owner_slot':2,'name':'Sparta Command','tile_xy':[32,20]}
                for row in rival['samples']) and
            [(r['native_turn'],r['modal'],r['project'],r['minerals']) for r in rival['samples']] ==
            [(1070,0,181,92),(1070,1,-97,51),(1071,0,-97,60)], 'onward Space Elevator authorization differs')

    a,b = package['saved_milestones']
    source_save = previous['saved_milestones'][-1]
    require((a['name'],a['native_turn'],a['bytes'],b['name'],b['native_turn'],b['bytes']) ==
            ('OAK030.SAV',1061,306420,'OAK040.SAV',1071,313804) and
            a['preserved_earlier_saves'] == {'OAK020.SAV':source_save['sha256']} and
            b['preserved_earlier_saves'] == a['preserved_earlier_saves'] | {a['name']:a['sha256']} and
            all(save['original_world_equal_before_and_after_save'] and save['previous_save_sha256'] == source_save['sha256']
                and all(digest(save[key]) for key in ('receipt_sha256','native_world_sha256','sha256'))
                for save in (a,b)), 'onward original Save chain changes earlier bytes or native world')
    shadow = package['isolation']
    require(shadow['source_sha256'] == source_save['sha256'] and
            shadow['private_shadow_inode'] == previous['isolation']['private_shadow_inode'] and
            all(shadow[field] for field in ('primary_hidden','old_parked_hidden','previous_milestone_read_only')) and
            digest(shadow['write_proof_sha256']) and shadow['load_diplomacy_peer_slots'] == [2,0] and
            shadow['loaded_original_ground_fields'] ==
            ['native','queues','prototype_registry','world_tiles','entity_locations','active_selection'],
            'onward shadow and original load proof differs')


def validate_sixty(package, previous):
    source = package['provenance']
    viewport = source['viewport']
    require(package['schema_version'] == 1 and package['observation_mode'] == 'one-consecutive-original-campaign' and
            {key:source[key] for key in ('executable_sha256','engine_version','viewport')} ==
            {key:previous['provenance'][key] for key in ('executable_sha256','engine_version','viewport')} and
            all(digest(value) for key,value in source.items() if key.endswith('_sha256')),
            'original OAK050–OAK060 fingerprint differs')
    require([(r['native_from'],r['native_through'],r['input_save'],r['output_save']) for r in package['segments']] ==
            [(1071,1081,None,'OAK050.SAV'),(1081,1091,'OAK050.SAV','OAK060.SAV')],
            'original OAK050–OAK060 run or reload boundaries differ')
    settled = package['settled_turns']
    require([point['native_turn'] for point in settled] == list(range(1071,1092)),
            'original OAK050–OAK060 record omits a settled year')
    baseline = previous['settled_turns'][-1]
    require(all(settled[0][field] == baseline[field] for field in ('all_factions','world_counts','oak','design')),
            'original OAK050–OAK060 starts outside the prior native baseline')
    for point in settled:
        native = point['native_turn']
        require(point['year'] == 2100+native and point['batch'] == (5 if native <= 1081 else 6) and
                point['design'] == baseline['design'] and all(digest(value) for value in point['provenance'].values()),
                'original OAK050–OAK060 year or design differs')
        validate_world(point)

    paired = package['original_reload_comparison']
    require([row['native_turn'] for row in paired] == list(range(1081,1090)) and
            paired[0]['equal_world_fields'] ==
              ['active_selection','entity_locations','native','prototype_registry','queues','world_tiles'] and
            all(row['first_oak_project_and_stock'] == row['reload_oak_project_and_stock'] ==
                [72,1+2*(row['native_turn']-1031)] for row in paired) and
            any(row['first_actor_count'] != row['reload_actor_count'] for row in paired[1:]) and
            all(digest(value) for row in paired for receipt in ('first_world_receipt','reload_world_receipt')
                for value in row[receipt].values()),
            'original reload comparison does not account for both independent native variants')
    actions = package['original_turn_inputs']
    require([(row['from_native'],row['to_native']) for row in actions] == [(n,n+1) for n in range(1071,1091)],
            'original OAK050–OAK060 turn inputs omit a year')
    for action, point in zip(actions,settled):
        button, = (element for element in point['settled_hud'] if element['id'] == 'turn-complete-label')
        frame = paired[0]['reload_world_receipt'] if point['native_turn'] == 1081 else point['provenance']
        require(action['viewport_point'] == [890,584] and action['painted_bounds'] == button['bounds'] and
                physical_bounds(button['bounds'],viewport) and contains(button['bounds'],action['viewport_point']) and
                action['frame_sha256'] == frame['frame_sha256'],
                'original OAK050–OAK060 input is outside its measured control or comes from an unrelated frame')
    observed = {}
    for geometry in package['human_measured_geometry']:
        key = geometry['checkpoint']
        require(key not in observed and digest(geometry['viewport_frame_sha256']), 'duplicates an onward control frame')
        items = geometry['observed_elements']
        for item in items:
            require(physical_bounds(item['bounds'],viewport) and
                    ('input_xy' not in item or contains(item['bounds'],item['input_xy'])),
                    'original OAK050–OAK060 measured control or actual click lies outside its viewport')
        observed[key] = items
    require(all(key in observed for key in ('load-selector','load-summary','save-1081-named','save-1091-named','pending-1074-1')) and
            observed['pending-1074-1'][0]['bounds'] == [182,462,840,482] and
            observed['pending-1074-1'][0]['input_xy'] == [511,472], 'original build and save controls differ')
    rival = package['rival_project']
    require(rival['name'] == 'The Space Elevator' and rival['build_notice_stage'] == 'pending-1074-1' and
            all(row['city'] == {'native_slot':1,'owner_slot':2,'name':'Sparta Command','tile_xy':[32,20]}
                for row in rival['samples']) and
            [(r['native_turn'],r['modal'],r['project'],r['minerals']) for r in rival['samples']] ==
            [(1073,0,-97,393),(1073,1,-97,52),(1074,0,181,52)], 'original Space Elevator build notice or native queue differs')
    a,b = package['saved_milestones']
    published = previous['saved_milestones']
    prior_saves = published[0]['preserved_earlier_saves'] | {item['name']:item['sha256'] for item in published}
    require((a['name'],a['native_turn'],a['bytes'],b['name'],b['native_turn']) ==
            ('OAK050.SAV',1081,321916,'OAK060.SAV',1091) and
            a['preserved_earlier_saves'] == prior_saves and
            b['preserved_earlier_saves'] == prior_saves | {a['name']:a['sha256']} and
            all(save['original_world_equal_before_and_after_save'] and save['bytes'] > 0 and
                all(digest(save[key]) for key in ('receipt_sha256','native_world_sha256','sha256'))
                for save in (a,b)), 'original OAK050–OAK060 save chain changes earlier bytes or native world')
    shadow = package['isolation']
    require(shadow['source_sha256'] == a['sha256'] and shadow['read_only_prior_save_sha256'] == b['preserved_earlier_saves'] and
            shadow['private_shadow_inode'] == previous['isolation']['private_shadow_inode'] and
            all(shadow[field] for field in ('primary_hidden','old_parked_hidden','previous_milestone_read_only')) and
            digest(shadow['write_proof_sha256']) and shadow['load_diplomacy_peer_slots'] == [2,0] and
            shadow['loaded_original_ground_fields'] ==
            ['native','queues','prototype_registry','world_tiles','entity_locations','active_selection'],
            'original OAK050–OAK060 isolated source or load proof differs')


def validate_eighty(package, previous):
    source = package['provenance']
    viewport = source['viewport']
    require(package['schema_version'] == 1 and package['observation_mode'] == 'one-consecutive-original-campaign' and
            {key:source[key] for key in ('executable_sha256','engine_version','viewport')} ==
            {key:previous['provenance'][key] for key in ('executable_sha256','engine_version','viewport')} and
            all(digest(value) for key,value in source.items() if key.endswith('_sha256')),
            'original OAK070–OAK080 fingerprint differs')
    require([(r['native_from'],r['native_through'],r['input_save'],r['output_save']) for r in package['segments']] ==
            [(1091,1101,None,'OAK070.SAV'),(1101,1111,None,'OAK080.SAV')],
            'original OAK070–OAK080 same-process boundaries differ')
    settled = package['settled_turns']
    require([point['native_turn'] for point in settled] == list(range(1091,1112)),
            'original Shard Rover lifetime record omits a settled year')
    baseline = previous['settled_turns'][-1]
    require(all(settled[0][field] == baseline[field] for field in ('all_factions','world_counts','oak','design')),
            'original OAK070–OAK080 starts outside the prior native baseline')
    for point in settled:
        validate_world_locations(point)
        native = point['native_turn']
        born = native >= 1103
        oak = point['oak']
        design = baseline['design'] | ({'flags':5,'prototyped':True} if born else {})
        require(point['year'] == 2100+native and point['batch'] == (7 if native <= 1101 else 8) and
                point['design'] == design and all(digest(value) for value in point['provenance'].values()) and
                oak['native_slot'] == (39 if native < 1098 else 36) and
                point['world_counts']['cities'] == (40 if native < 1098 else 37) and
                (oak['project'],oak['waiting'],oak['minerals'],oak['surplus'],oak['treasury']) ==
                (72,[],native-1102 if born else 1+2*(native-1031),1 if born else 2,0) and
                len(oak['site_actors']) == 2+born and len(oak['new_design_actors']) == born and
                set(oak['new_design_actors']) <= set(oak['site_actors']) & set(oak['home_actors']),
                'a measured original city, design or actor state differs')

    observed = {}
    for geometry in package['human_measured_geometry']:
        key = geometry['checkpoint']
        require(key not in observed and digest(geometry['viewport_frame_sha256']), 'duplicates an original control frame')
        items = geometry['observed_elements']
        for item in items:
            require(physical_bounds(item['bounds'],viewport) and
                    ('label_bounds' not in item or physical_bounds(item['label_bounds'],viewport)) and
                    ('input_xy' not in item or contains(item['bounds'],item['input_xy'])),
                    'original OAK070–OAK080 measured control lies outside its viewport')
        observed[key] = geometry
    actions = package['original_turn_inputs']
    require([(row['from_native'],row['to_native']) for row in actions] == [(n,n+1) for n in range(1091,1111)],
            'original OAK070–OAK080 turn inputs omit a year')
    for action, point in zip(actions,settled):
        if point['native_turn'] == 1103:
            frame = observed['MY3203-held-map']
            elements = frame['observed_elements']
            frame_sha = frame['viewport_frame_sha256']
        else:
            elements = point['settled_hud']
            frame_sha = point['provenance']['frame_sha256']
        label, = (element for element in elements if element['id'] == 'turn-complete-label')
        require(action['viewport_point'] == [890,584] and action['painted_bounds'] == label['bounds'] and
                physical_bounds(label['bounds'],viewport) and contains(label['bounds'],action['viewport_point']) and
                action['frame_sha256'] == frame_sha, 'an onward original turn input lacks its measured control')

    research = package['research']
    chosen = observed['pending-1095-4']['observed_elements'][0]
    require(chosen['label'] == 'SECRETS OF THE HUMAN BRAIN' and chosen['bounds'] == [343,143,679,651] and
            chosen['input_xy'] == [511,312] and research['awarded']['id'] == 14 and research['new_target']['id'] == 48 and
            [(r['native_turn'],r['modal'],r['target'],r['accumulated'],r['owns_award']) for r in research['samples']] ==
            [(1094,0,14,264,False),(1095,1,-1,275,True),(1095,1,-1,275,True),(1095,0,48,0,True),(1096,0,48,11,True)],
            'actual Frictionless Surfaces award or original follow-up choice differs')

    asteroid = package['asteroid']
    samples = asteroid['source_receipts']
    require([(r['native_turn'],r['modal'],r['world_counts']['actors'],r['world_counts']['cities'],
              r['oak']['native_slot'],r['oak']['minerals']) for r in samples] ==
            [(1097,0,2048,40,39,133),(1097,1,2048,40,39,133),
             (1098,1,1676,37,36,133),(1098,0,1676,37,36,135)] and
            [r['faction_actor_counts'][:3] for r in samples] == [[1,13,2034],[1,13,2034],[0,13,1663],[0,13,1663]] and
            all(r['oak']['tile_xy'] == [4,38] and r['oak']['project'] == 72 for r in samples),
            'actual asteroid boundary city or actor projection differs')
    require([(r['name'],r['owner_slot'],r['tile_xy']) for r in asteroid['removed_city_records']] ==
            [('Proletarian Knot',2,[31,1]),('Unification Cavern',2,[35,1]),('The Colony',2,[27,1])] and
            asteroid['changed_tile_count'] == 789 and
            asteroid['changed_fields_count'] == {'items':550,'landmarks':34,'climate':374,'contour':18,'occupant_slot':8} and
            len({tuple(row['tile']) for row in asteroid['contour_changes']}) == len(asteroid['contour_changes']) == 18 and
            all(map_tile(row['tile']) and row['before'] == 64 and row['after'] != 64 for row in asteroid['contour_changes']),
            'actual asteroid event sites or terrain projection differs')
    for key in (asteroid['notice_stage'],asteroid['dust_abates_notice_stage']):
        control = observed[key]['observed_elements'][0]
        require(control['label'] == 'OK' and control['bounds'] == [182,422,840,442] and
                control['input_xy'] == [511,432], 'actual asteroid or dust abatement acknowledgment differs')

    born = package['first_birth']
    sampled = born['original_frames']
    require(born['prototype_slots_changed_from_before_through_birth'] == [72] and
            born['same_process_hold_observed'] and not born['separate_completion_popup_observed'] and
            [(r['native_turn'],r['modal'],r['oak']['minerals'],len(r['new_design_actors'])) for r in sampled] ==
            [(1102,0,143,0),(1102,1,143,0),(1103,1,143,0),(1103,1,143,0),
             (1103,0,1,1),(1103,0,1,1),(1104,0,2,1)] and
            all(r['oak']['project'] == 72 and r['oak']['waiting'] == [] for r in sampled),
            'original before, pending, first birth or held native stage differs')
    initial = sampled[4]['new_design_actors'][0]
    held = sampled[5]['new_design_actors'][0]
    require(initial == {'runtime_id':1787,'owner':1,'x':4,'y':38,'prototype_id':72,'prototype_name':'Shard Rover',
                        'damage':0,'order_code':0,'movement_spent':0,'work':0,'home_base_id':36} and
            held == initial | {'order_code':2} and sampled[4]['selection'] == {'mode':1,'selected_native_slot':1787} and
            sampled[5]['selection'] == {'mode':0,'selected_native_slot':-1},
            'new original Shard Rover selection, home, tile or Hold state differs')
    hud = observed['MY3203-first-Shard-Rover-selection']
    require(hud['viewport_frame_sha256'] == sampled[4]['frame_sha256'] and
            [(item['label'],item['bounds']) for item in hud['observed_elements']] ==
            [('SHARD ROVER',[36,642,106,651]),('MOVES: 2',[15,698,61,707])], 'birth HUD differs')

    a,b = package['saved_milestones']
    published = previous['saved_milestones']
    prior_saves = published[0]['preserved_earlier_saves'] | {item['name']:item['sha256'] for item in published}
    require((a['name'],a['native_turn'],a['bytes'],b['name'],b['native_turn'],b['bytes']) ==
            ('OAK070.SAV',1101,317220,'OAK080.SAV',1111,326736) and
            a['preserved_earlier_saves'] == prior_saves and
            b['preserved_earlier_saves'] == prior_saves | {a['name']:a['sha256']} and
            all(save['original_world_equal_before_and_after_save'] and
                all(digest(save[key]) for key in ('receipt_sha256','native_world_sha256','sha256'))
                for save in (a,b)), 'original OAK070–OAK080 save chain changes earlier bytes or native world')
    reload = package['verified_read_only_reload']
    restored, = reload['reloaded_actor_details']
    require(reload['ground_fields_match'] == ['native','queues','prototype_registry','world_tiles','entity_locations','active_selection'] and
            reload['native_raw_match'] and reload['exact_actor_scope'] and reload['safe_read_only_shadow'] and
            reload['source_sha256'] == b['sha256'] and reload['source_size'] == b['bytes'] and
            reload['original_save_actions'] == reload['original_turn_advance_actions'] == 0 and
            reload['saved_actor_details'] == reload['reloaded_actor_details'] == [held | {'runtime_id':1786}] and
            reload['world_counts'] == settled[-1]['world_counts'] and reload['reloaded_design'] == settled[-1]['design'] and
            (reload['measured_city']['native_slot'],reload['measured_city']['project'],reload['measured_city']['minerals']) ==
            (restored['home_base_id'],72,9), 'genuine read-only OAK080 Load differs')
