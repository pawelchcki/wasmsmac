"""Index native locations and measured paint from original campaign routes."""

from collections import Counter
from hashlib import sha256
import json
import re
from itertools import chain
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, MAP_TILE, actors, camera_points, pointer, rectangle
from ui.spatial import VIEWPORT_SPACE


LAL_SOURCE = Path('state_trace/lal-barter-campaign-observations/citizen-gaian-lal-barter.json')
PROBE_SOURCE = Path('state_trace/workshop-probe-campaign-observations/citizen-gaian-workshop-probe.json')
EXPANSION_SOURCE = Path('state_trace/rival-expansion-campaign-observations/citizen-gaian-rival-cities.json')
ELIMINATION_SOURCE = Path('state_trace/university-elimination-campaign-observations/citizen-gaian-university-elimination.json')
WEATHER_SOURCE = Path('state_trace/weather-paradigm-campaign-observations/citizen-gaian-weather-paradigm.json')
SUNSPOT_SOURCE = Path('state_trace/sunspot-campaign-observations/citizen-gaian-sunspot-commlink.json')
AIR_SOURCE = Path('state_trace/workshop-air-campaign-observations/citizen-gaian-first-air-sortie.json')
PROMETHEUS_SOURCE = Path('state_trace/prometheus-campaign-observations/citizen-gaian-my2534.json')
RETIREMENT_SOURCE = Path('state_trace/retirement-campaign-observations/citizen-gaian-my2600.json')
FOLLOW_ON_DIRECTORY = Path('state_trace/post-retirement-campaign-observations')
RECOVERED_CAMPAIGN_SOURCE = Path('state_trace/recovered-campaign-observations/citizen-gaian-my3311.json')
RECOVERED_CAMPAIGN_GEOMETRY = RECOVERED_CAMPAIGN_SOURCE.with_name('citizen-gaian-my3311-geometry.json')
RECOVERED_SAVE_SOURCE = RECOVERED_CAMPAIGN_SOURCE.with_name('citizen-gaian-my3321.json')
RECOVERED_SAVE_GEOMETRY = RECOVERED_SAVE_SOURCE.with_name('citizen-gaian-my3321-geometry.json')
RECOVERED_RESERVE_SOURCE = RECOVERED_SAVE_SOURCE.with_name('citizen-gaian-my3331.json')
RECOVERED_RESEARCH_SOURCE = RECOVERED_RESERVE_SOURCE.with_name('citizen-gaian-my3341.json')
DUAL_WORKSHOP_SOURCE = RECOVERED_RESEARCH_SOURCE.with_name('citizen-gaian-my3341-dual-workshop-and-oak.json')
RECOVERED_OAK_ROLLOVER_SOURCE = RECOVERED_RESEARCH_SOURCE.with_name('citizen-gaian-my3351.json')
RECOVERED_FIELD_MODULATION_SOURCE = RECOVERED_OAK_ROLLOVER_SOURCE.with_name('citizen-gaian-my3361.json')
RECOVERED_ARMOR_CANCEL_SOURCE = RECOVERED_FIELD_MODULATION_SOURCE.with_name('citizen-gaian-my3371.json')
RECOVERED_SUNSPOT_SOURCE = RECOVERED_ARMOR_CANCEL_SOURCE.with_name('citizen-gaian-my3381.json')
RECOVERED_BIO_ENGINEERING_SOURCE = RECOVERED_SUNSPOT_SOURCE.with_name('citizen-gaian-my3391.json')
RECOVERED_VACCINE_SOURCE = RECOVERED_BIO_ENGINEERING_SOURCE.with_name('citizen-gaian-my3401.json')
RECOVERED_NETWORK_OVERLOAD_SOURCE = RECOVERED_VACCINE_SOURCE.with_name('citizen-gaian-my3411.json')
RECOVERED_NETWORK_NODE_SOURCE = RECOVERED_NETWORK_OVERLOAD_SOURCE.with_name('citizen-gaian-my3421.json')
RECOVERED_HAIL_SOURCE = RECOVERED_NETWORK_NODE_SOURCE.with_name('citizen-gaian-my3431.json')
RECOVERED_MMI_SOURCE = RECOVERED_HAIL_SOURCE.with_name('citizen-gaian-my3441.json')
RECOVERED_BOOM_EXPIRY_SOURCE = RECOVERED_MMI_SOURCE.with_name('citizen-gaian-my3451.json')
RECOVERED_OAK_STOCK_SOURCE = RECOVERED_BOOM_EXPIRY_SOURCE.with_name('citizen-gaian-my3461.json')
RECOVERED_DIGITAL_SENTIENCE_SOURCE = RECOVERED_OAK_STOCK_SOURCE.with_name('citizen-gaian-my3471.json')
RECOVERED_CYBERNETIC_SOURCE = RECOVERED_DIGITAL_SENTIENCE_SOURCE.with_name('citizen-gaian-my3481.json')
RECOVERED_HERCULES_RECESSION_SOURCE = RECOVERED_CYBERNETIC_SOURCE.with_name('citizen-gaian-my3491.json')
RECOVERED_NESSUS_ASTEROID_SOURCE = RECOVERED_HERCULES_RECESSION_SOURCE.with_name('citizen-gaian-my3501.json')
RECOVERED_GRAVSHIP_SOURCE = RECOVERED_NESSUS_ASTEROID_SOURCE.with_name('citizen-gaian-my3511.json')
RECOVERED_OAK_GRAVSHIP_SOURCE = RECOVERED_GRAVSHIP_SOURCE.with_name('citizen-gaian-my3521.json')
RECOVERED_APPLIED_GRAVITONICS_SOURCE = RECOVERED_OAK_GRAVSHIP_SOURCE.with_name('citizen-gaian-my3531.json')
RECOVERED_REPEAT_SUNSPOT_SOURCE = RECOVERED_APPLIED_GRAVITONICS_SOURCE.with_name('citizen-gaian-my3541.json')
RECOVERED_OAK_THRESHOLD_SOURCE = RECOVERED_REPEAT_SUNSPOT_SOURCE.with_name('citizen-gaian-my3551.json')
RECOVERED_SENTIENT_ECONOMETRICS_SOURCE = RECOVERED_OAK_THRESHOLD_SOURCE.with_name('citizen-gaian-my3561.json')
RECOVERED_HERCULES_MARKET_SOURCE = RECOVERED_SENTIENT_ECONOMETRICS_SOURCE.with_name('citizen-gaian-my3571.json')
RECOVERED_MARKET_DEADLINES_SOURCE = RECOVERED_HERCULES_MARKET_SOURCE.with_name('citizen-gaian-my3581.json')
RECOVERED_CENTAURI_EMPATHY_SOURCE = RECOVERED_MARKET_DEADLINES_SOURCE.with_name('citizen-gaian-my3591.json')
RECOVERED_CAPITAL_HAZE_SOURCE = RECOVERED_CENTAURI_EMPATHY_SOURCE.with_name('citizen-gaian-my3601.json')
RECOVERED_CROPS_SOURCE = RECOVERED_CAPITAL_HAZE_SOURCE.with_name('citizen-gaian-my3611.json')
RECOVERED_XENOEMPATHY_SOURCE = RECOVERED_CROPS_SOURCE.with_name('citizen-gaian-my3621.json')
RECOVERED_STASIS_GARRISON_SOURCE = RECOVERED_XENOEMPATHY_SOURCE.with_name('citizen-gaian-my3631.json')
RECOVERED_LATE_MARKET_SOURCE = RECOVERED_STASIS_GARRISON_SOURCE.with_name('citizen-gaian-my3641.json')
RECOVERED_EPIDEMIC_SOURCE = RECOVERED_LATE_MARKET_SOURCE.with_name('citizen-gaian-my3651.json')
RECOVERED_GAIAN_GROWTH_SOURCES = tuple(RECOVERED_EPIDEMIC_SOURCE.with_name(f'citizen-gaian-my{year}.json')
                                      for year in (3661, 3671, 3681, 3691, 3701, 3711, 3721, 3731, 3741))
RECOVERED_PHOLUS_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3681.json')
RECOVERED_FOURTH_OAK_RESET_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3701.json')
RECOVERED_SOLAR_STORM_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3711.json')
RECOVERED_ORBITAL_REBUILD_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3721.json')
RECOVERED_REPEAT_SOLAR_STORM_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3731.json')
RECOVERED_MORGAN_ANTIMATTER_SOURCE = RECOVERED_EPIDEMIC_SOURCE.with_name('citizen-gaian-my3741.json')
SOLAR_FLARE_SOURCE = Path('state_trace/solar-flare-campaign-observations/citizen-gaian-my2666.json')
ASTEROID_SOURCE = Path('state_trace/asteroid-campaign-observations/citizen-gaian-my2682.json')
COMMAND_NEXUS_SOURCE = Path('state_trace/command-nexus-campaign-observations/citizen-gaian-command-nexus.json')
PERIHELION_SOURCE = Path('state_trace/perihelion-campaign-observations/citizen-gaian-hercules-perihelion.json')
GAIAN_RELOCATION_DIRECTORY = Path('state_trace/gaian-relocation-campaign-observations')
GAIAN_RELOCATION_ACTIONS = {
    'citizen-gaian-my2737-relocation.json': {
        'last-two-gaian-cities': (1862, 'Turn Complete'),
        'recovery-save-confirmed': (1865, 'Save confirmation'),
        'original-name-dialog': (1867, 'OK'),
        'original-founding-notice': (1868, 'OK'),
    },
    'citizen-gaian-my2742-relocation.json': {
        'last-chiron-preserve-map': (1888, 'Turn Complete'),
        'recovery-save-confirmed': (1891, 'Save confirmation'),
        'original-name-dialog': (1893, 'OK'),
        'original-founding-notice': (1894, 'OK'),
    },
}
PACT_BREAK_SOURCE = Path('state_trace/pact-break-campaign-observations/citizen-gaian-my2738-pact-break.json')
DATALINKS_CAPTURE_SOURCE = Path('state_trace/datalinks-capture-campaign-observations/citizen-gaian-my2746-datalinks-and-capture.json')
TRADE_CHECKPOINT = 'barter-confirmed-and-treaty-offered'


def route_document(source, provenance_key='session_provenance'):
    document = json.loads(source.read_text())
    provenance = document[provenance_key]
    viewport = provenance['viewport']
    if (document['version'] != 1 or document['mode'] != 'one consecutive original campaign'
            or provenance['executable_sha256'] != EXECUTABLE or viewport != [1024, 768]
            or document['coordinates'] != {'world': MAP_TILE, 'paint': VIEWPORT_SPACE, 'viewport_size': viewport}):
        raise ValueError(f'Unsupported original campaign location schema at {source.name}')
    return document


def stage_metadata(source, path, stage):
    return dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                case=source.stem, observation_mode='one-consecutive-original-campaign',
                checkpoint=stage['id'], checkpoint_pointer=pointer(path),
                viewport_sha256=stage['source']['frame_sha256'])


def stage_locations(source, document, path, stage, kinds):
    metadata = stage_metadata(source, path, stage)
    if 'point' in kinds and 'world' in stage:
        yield from actors(document, stage, metadata)
    if 'rectangle' in kinds:
        viewport = document['coordinates']['viewport_size']
        if save_proof := stage['source'].get('save_named_proof_sha256'):
            metadata['source_receipt_sha256'] = save_proof
        for index, control in enumerate(stage['paint']):
            flags = {key: control[key] for key in ('selected', 'focused', 'visually_focused') if key in control}
            state = {'element_state': flags} if flags else {}
            if role := control.get('role'):
                state['role'] = role
            if measurement := control.get('measurement'):
                state['measurement'] = measurement
            for field in ('owner_slot', 'column', 'original_ocr'):
                if field in control:
                    state[field] = control[field]
            if crop_hash := control.get('crop_rgb_sha256'):
                source_frames = stage['source']
                measurement = (source_frames['control_frame_sha256'] if 'control_frame_sha256' in source_frames
                               else source_frames['paint_frame_sha256'])
                state.update(crop_rgb_sha256=crop_hash, measurement_frame_sha256=measurement)
            yield rectangle(metadata, (*path, 'paint', index, 'bounds'), control['label'], control['bounds'],
                            viewport_size=viewport, **state)
        for index, witness in enumerate(stage.get('paint_witnesses', ())):
            source = witness['source']
            receipt = source.get('ocr-lines_sha256') or source['save_receipt_sha256']
            witness_metadata = dict(metadata, viewport_sha256=source['frame_sha256'], source_receipt_sha256=receipt)
            if 'save_receipt_sha256' in source:
                witness_metadata['witness_checkpoint'] = witness['id']
            for position, line in enumerate(witness['paint']):
                yield rectangle(witness_metadata, (*path, 'paint_witnesses', index, 'paint', position, 'bounds'),
                                line['label'], line['bounds'], viewport_size=witness['viewport_size'])


def widget_bound_locations(widget, stem, metadata, viewport):
    label = f"{widget['id']} {widget['kind']}"
    state = {key: widget[key] for key in ('local_visible', 'subtree_visible')}
    if 'selection_word' in widget:
        state['selected'] = widget['selection_word'] == 1
    observed = dict(metadata, geometry_source='original-native-widget', element_state=state)
    yield rectangle(observed, (*stem, 'viewport_bounds'), label, widget['viewport_bounds'], viewport_size=viewport)
    yield dict(observed, pointer=pointer((*stem, 'local_bounds')), kind='rectangle',
               space='original-element-local', label=label, bounds=widget['local_bounds'])


def registered_widget_locations(stage, stage_path, metadata, viewport):
    observed = dict(metadata, source_receipt_sha256=stage['source']['registered-widgets_sha256'])
    for root, widgets in stage['native_widgets'].items():
        for position, widget in enumerate(widgets):
            stem = (*stage_path, 'native_widgets', root, position)
            yield from widget_bound_locations(widget, stem, observed, viewport)


def social_allocation_locations(stage, stage_path, metadata, viewport, kinds):
    witness = stage['social_witness']
    stem = (*stage_path, 'social_witness')
    observed = dict(metadata, source_receipt_sha256=stage['source']['allocation-reading_sha256'])
    if 'rectangle' in kinds and (registered := witness['registered']):
        for group in ('widgets', 'allocation_widgets'):
            for position, widget in enumerate(registered[group]):
                path = (*stem, 'registered', group, position)
                yield from widget_bound_locations(widget, path, observed, viewport)
    if 'point' in kinds:
        for position, city in enumerate(witness['original_gaian_city_energy_fields']):
            yield dict(observed, pointer=pointer((*stem, 'original_gaian_city_energy_fields', position, 'tile')),
                       kind='point', space=MAP_TILE, label='Stored city Labs', point=city['tile'],
                       labs=city['labs'], actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})


def workshop_locations(stage, stage_path, metadata, viewport):
    workshop = stage.get('workshop')
    receipt = stage['source'].get('workshop_sha256')
    if not workshop or not receipt:
        return
    observed = dict(metadata, geometry_source='original-native-workshop', source_receipt_sha256=receipt)
    stem = (*stage_path, 'workshop')
    window = workshop['native_window']
    yield rectangle(observed, (*stem, 'native_window', 'client_bounds'), 'Workshop window',
                    window['client_bounds'], viewport_size=viewport)
    yield dict(observed, pointer=pointer((*stem, 'native_window', 'local_surface')), kind='rectangle',
               space='original-element-local', label='Workshop surface', bounds=window['local_surface'])
    for control, bounds in workshop['native_card_bounds'].items():
        yield dict(observed, pointer=pointer((*stem, 'native_card_bounds', control)), kind='rectangle',
                   space='original-element-local', label=control, bounds=bounds)
    for control, measured in (workshop.get('measured_controls') or {}).items():
        yield rectangle(observed, (*stem, 'measured_controls', control, 'client_bounds'), control,
                        measured['client_bounds'], viewport_size=viewport)


def terraform_separator_locations(stage, stage_path, metadata, viewport):
    receipt = stage['source'].get('mag-tube-menu_sha256')
    child = stage.get('terraform_menu', {}).get('child')
    if not receipt or not child:
        return
    observed = dict(metadata, source_receipt_sha256=receipt)
    for index, row in enumerate(child['rows']):
        if row.get('separator') is True:
            yield rectangle(observed, (*stage_path, 'terraform_menu', 'child', 'rows', index, 'bounds'),
                            'Terraform menu separator', row['bounds'], viewport_size=viewport)


def hovertank_title_location(document, stage, metadata, viewport):
    receipt = stage['source'].get('hover-option_sha256')
    tank = document.get('audit', {}).get('tank', {})
    title = tank.get('workshop', {}).get('chassis')
    if (not receipt or not title
            or tank.get('source_digests', {}).get(f"{stage['id']}.hover-option.private.json") != receipt
            or not any(p['id'] == 'hovertank' and (p['label'], p['bounds']) == (title['label'], title['box'])
                       for p in stage['paint'])):
        return
    yield rectangle(metadata, ('audit', 'tank', 'workshop', 'chassis', 'ink'), title['label'], title['ink'],
                    viewport_size=viewport, source_receipt_sha256=receipt)


def lal_barter_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / LAL_SOURCE
    if not source.is_file():
        return
    document = route_document(source)
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        yield from stage_locations(LAL_SOURCE, document, path, stage, kinds)
        if 'point' in kinds and stage['id'] == TRADE_CHECKPOINT:
            metadata = stage_metadata(LAL_SOURCE, path, stage)
            for i, (x, y, before, after) in enumerate(document['trade_visibility_changes']):
                yield dict(metadata, pointer=pointer(('trade_visibility_changes', i)),
                           kind='point', space=MAP_TILE, label=f'Tile ({x},{y})', fields=[0, 1],
                           point=[x, y], visibility_mask_before=before, visibility_mask_after=after)
    capital = dict(document['later_capital_commerce'], id='later-capital-commerce')
    yield from stage_locations(LAL_SOURCE, document, ('later_capital_commerce',), capital, kinds)


def workshop_probe_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / PROBE_SOURCE
    if not source.is_file():
        return
    document = route_document(source)
    for index, stage in enumerate(document['route']):
        yield from stage_locations(PROBE_SOURCE, document, ('route', index), stage, kinds)


def stage_tile_locations(source, path, stage, field, columns):
    metadata = stage_metadata(source, path, stage)
    x_index, y_index = columns['x'], columns['y']
    for index, tile in enumerate(stage[field]):
        x, y = tile[x_index], tile[y_index]
        yield dict(metadata, pointer=pointer((*path, field, index)), kind='point', space=MAP_TILE,
                   label=f'Tile ({x},{y})', fields=[x_index, y_index], point=[x, y],
                   visibility_mask=tile[columns['visibility_mask']], territory_owner_slot=tile[columns['territory_owner_slot']])


def rival_expansion_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / EXPANSION_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    columns = {key: index for index, key in enumerate(document['terrain_columns'])}
    for index, row in enumerate(document['timeline']):
        stage = dict(row, id=f"MY{row['year']}")
        path = ('timeline', index)
        yield from stage_locations(EXPANSION_SOURCE, document, path, stage, kinds)
        if 'point' in kinds:
            yield from stage_tile_locations(EXPANSION_SOURCE, path, stage, 'site_tiles', columns)
    if 'point' in kinds:
        names = document['later_names']
        path = ('later_names',)
        stage = {'id': f"MY{names['year']}-city-names", 'source': {'frame_sha256': names['settled_frame_sha256']}}
        metadata = stage_metadata(EXPANSION_SOURCE, path, stage)
        for index, row in enumerate(names['locations']):
            yield dict(metadata, pointer=pointer((*path, 'locations', index, 'tile')), kind='point', space=MAP_TILE,
                       label=row['original_name'], point=row['tile'], actor={
                           'kind': 'base', 'owner_slot': row['owner'], 'native_slot': row['native_slot'],
                       })


def university_elimination_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / ELIMINATION_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    columns = {key: index for index, key in enumerate(document['terrain_columns'])}
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        yield from stage_locations(ELIMINATION_SOURCE, document, path, stage, kinds)
        if 'point' in kinds:
            yield from stage_tile_locations(ELIMINATION_SOURCE, path, stage, 'terrain', columns)


def weather_paradigm_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / WEATHER_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    for index, stage in enumerate(document['route']):
        yield from stage_locations(WEATHER_SOURCE, document, ('route', index), stage, kinds)
    if 'point' in kinds:
        for index, row in enumerate(document['queue_progress']):
            path = ('queue_progress', index)
            queue = row['queue']
            entry = dict(source=WEATHER_SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                         case=source.stem, observation_mode='one-consecutive-original-campaign',
                         checkpoint=f"MY{row['year']}-capital-queue", checkpoint_pointer=pointer(path),
                         checkpoint_sha256=row['checkpoint_sha256'], pointer=pointer((*path, 'queue', 'tile')),
                         kind='point', point=queue['tile'], space=MAP_TILE, label='U.N. Headquarters',
                         actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
            if readback := row['weather_readback']:
                entry['project_location_slot'] = readback['actual_slot']
            yield entry


def campaign_journal_clicks(source, document):
    """Use the original journal checkpoint and its own frame receipt."""
    viewport = document['coordinates']['viewport_size']
    for index, row in enumerate(document['original_inputs']):
        if row.get('action') != 'click':
            continue
        point, frame = row.get('point'), row.get('frame_sha256')
        if (not isinstance(point, list) or len(point) != 2
                or not all(type(pixel) is int and 0 <= pixel < extent
                           for pixel, extent in zip(point, viewport, strict=True))
                or type(row.get('index')) is not int or type(row.get('native_year')) is not int
                or not isinstance(frame, str) or not re.fullmatch(r'[0-9a-f]{64}', frame)):
            continue
        path = ('original_inputs', index)
        yield dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                   case=source.stem, observation_mode='one-consecutive-original-campaign',
                   checkpoint=f"input-{row['index']}", checkpoint_pointer=pointer(path),
                   viewport_sha256=frame, viewport_size=viewport, native_year=row['native_year'],
                   pointer=pointer((*path, 'point')), kind='point', space=VIEWPORT_SPACE,
                   label='Original pointer input', point=point)


def sunspot_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / SUNSPOT_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    for index, stage in enumerate(document['route']):
        yield from stage_locations(SUNSPOT_SOURCE, document, ('route', index), stage, kinds)
    if 'point' in kinds:
        yield from campaign_journal_clicks(SUNSPOT_SOURCE, document)


def workshop_air_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / AIR_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    for index, stage in enumerate(document['route']):
        yield from stage_locations(AIR_SOURCE, document, ('route', index), stage, kinds)
    if 'point' in kinds:
        yield from campaign_journal_clicks(AIR_SOURCE, document)
        later = document['later_home']
        for index, actor in enumerate(later['actors']):
            yield dict(source=AIR_SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                       case=source.stem, observation_mode='one-consecutive-original-campaign',
                       checkpoint=f"MY{2100 + later['native_turn']}-separate-home-readback",
                       checkpoint_pointer=pointer(('later_home',)), checkpoint_sha256=later['native_source_sha256'],
                       pointer=pointer(('later_home', 'actors', index)), kind='point', space=MAP_TILE,
                       label=actor['prototype_name'], point=[actor['x'], actor['y']], fields=['x', 'y'],
                       actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['runtime_id'],
                              'prototype_name': actor['prototype_name']})


def prometheus_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / PROMETHEUS_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    for index, stage in enumerate(document['route']):
        yield from stage_locations(PROMETHEUS_SOURCE, document, ('route', index), stage, kinds)


def retirement_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / RETIREMENT_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    viewport = document['coordinates']['viewport_size']
    inputs = {
        1386: ('warning', 'OK'),
        1443: ('last-ordinary', 'TURN COMPLETE'),
        1445: ('retirement', 'OK'),
        1446: ('score', 'CLOSE'),
        1447: ('archives', 'CLOSE'),
        1448: ('replay-final', 'CLOSE'),
        1449: ('game-over-before-choice', 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...'),
        1450: ('choose-wait', 'OK'),
        1452: ('map-resumed', 'TURN COMPLETE'),
    }
    stage_inputs = {}
    for index, row in enumerate(document['original_inputs']):
        checkpoint, label = inputs[row['index']]
        stage_inputs[checkpoint] = (index, row['point'], label)
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        frame_sha = stage['source_sha256'][stage['source_frame']]
        frame_stage = dict(stage, source={'frame_sha256': frame_sha})
        available = kinds if stage['world'] is not None else tuple(kind for kind in kinds if kind != 'point')
        yield from stage_locations(RETIREMENT_SOURCE, document, path, frame_stage, available)
        metadata = stage_metadata(RETIREMENT_SOURCE, path, frame_stage)
        if 'rectangle' in kinds:
            for layer_index, layer in enumerate(stage.get('replay', {}).get('layers', ())):
                colour = ', '.join(map(str, layer['color']))
                yield rectangle(metadata, (*path, 'replay', 'layers', layer_index, 'bounds'),
                                f'Replay RGB {colour}', layer['bounds'], viewport_size=viewport)
        if 'point' in kinds and (action := stage_inputs.get(stage['id'])):
            input_index, point, label = action
            yield dict(metadata, pointer=pointer(('original_inputs', input_index, 'point')),
                       kind='point', space=VIEWPORT_SPACE, label=label, point=point, viewport_size=viewport)



def project_readback_locations(project, stage_path, metadata, selected_project=None, *, queue_receipt=None):
    labels = project['original_catalogue_labels']
    label_counts = Counter(label.strip().casefold() for label in labels.values() if isinstance(label, str))

    def named_facilities(queue):
        facilities = queue.get('installed_facilities')
        if not isinstance(facilities, list):
            return
        for index, facility in enumerate(facilities):
            if type(facility) is not int or facility < 1 or facilities.count(facility) != 1:
                continue
            label = labels.get(str(facility))
            if isinstance(label, str) and label.strip() and label_counts[label.strip().casefold()] == 1:
                yield index, facility, label

    slot = project['project_location_slot']
    for position, queue in enumerate(project['city_queues_and_names']):
        installed = slot == queue['base_slot']
        active_id = -queue['project']
        active = labels.get(str(active_id))
        selected = selected_project is not None and active_id == selected_project['id']
        if selected:
            active = selected_project['label']
        unnamed = not (installed or active)
        if unnamed and (not queue_receipt or any(named_facilities(queue))):
            continue
        if installed:
            label = labels[str(project['project_id'])]
        elif active:
            label = f'{active} production'
        else:
            label = queue['city_name']
        entry = dict(metadata, pointer=pointer((*stage_path, 'project_readback', 'city_queues_and_names', position, 'tile')),
                     kind='point', space=MAP_TILE, label=label, point=queue['tile'], city_name=queue['city_name'],
                     production_project=queue['project'], production_minerals=queue['minerals'],
                     actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
        if installed or queue['project'] == -project['project_id']:
            entry['project_location_slot'] = slot
        if selected and not installed:
            entry['production_label_pointer'] = '/audit/selected_original_entry/option/label'
        if unnamed:
            entry['source_receipt_sha256'] = queue_receipt
        yield entry

    for position, queue in enumerate(project['city_queues_and_names']):
        stem = (*stage_path, 'project_readback', 'city_queues_and_names', position)
        for index, facility, label in named_facilities(queue):
            yield dict(metadata, pointer=pointer((*stem, 'tile')), kind='point', space=MAP_TILE,
                       label=label, point=queue['tile'], city_name=queue['city_name'],
                       facility_id=facility, installed=True,
                       installed_facility_pointer=pointer((*stem, 'installed_facilities', index)),
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def named_project_locations(project, stage_path, metadata):
    label = project['original_catalogue_label']
    installed = project['installed_at']
    stem = (*stage_path, 'named_project_readback')
    observed = [(installed['state'], (*stem, 'installed_at', 'state'), True)] if installed else []
    observed.extend((city, (*stem, 'all_queued_sites', i), False)
                    for i, city in enumerate(project['all_queued_sites']))
    for city, path, is_installed in observed:
        detail = {'city_name': installed['name']} if is_installed else {}
        yield dict(metadata, pointer=pointer(path), kind='point', space=MAP_TILE, fields=['x', 'y'],
                   label=label if is_installed else f'{label} production', point=[city['x'], city['y']],
                   project_id=project['original_catalogue_id'], installed=is_installed,
                   production_project=city['project_id'], production_minerals=city['raw_minerals'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']}, **detail)


def city_facility_locations(city, path, metadata, indexed_facilities=()):
    base = city['base']
    labels = city.get('labels')
    for position, facility in enumerate(city['installed_facility_ids']):
        label = f'Installed facility {facility}' if labels is None else labels.get(str(facility))
        if (base['runtime_id'], facility) not in indexed_facilities and label:
            yield dict(metadata, pointer=pointer((*path, 'base')), kind='point', fields=['x', 'y'],
                       space=MAP_TILE, label=label, point=[base['x'], base['y']], facility_id=facility,
                       installed=True, installed_facility_pointer=pointer((*path, 'installed_facility_ids', position)),
                       actor={'kind': 'base', 'owner_slot': base['owner'], 'native_slot': base['runtime_id']})


def historical_hercules_locations(source, document, kinds):
    audit = document.get('audit', {}).get('hercules', {})
    if observed := audit.get('historical_observation'):
        if observed['activation_frame_matches_measured_regions'] is not True:
            raise ValueError('Historical original Hercules control regions differ')
        path = ('audit', 'hercules', 'historical_observation')
        action = observed['activation']
        viewport = document['coordinates']['viewport_size']
        metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                        case=source.stem, observation_mode='one-consecutive-original-campaign',
                        checkpoint=observed['native']['name'].removesuffix('.private.json'),
                        checkpoint_pointer=pointer(path), viewport_sha256=action['actual_paint']['sha256'],
                        source_receipt_sha256=observed['native']['sha256'], native_year=action['native_year_after_input'],
                        historical_reference=True, original_action_index=action['index'])
        if 'rectangle' in kinds:
            for i, glyph in enumerate(observed['glyphs']):
                yield rectangle(metadata, (*path, 'glyphs', i, 'bounds'), glyph['text'], glyph['bounds'],
                                viewport_size=viewport, role='text', measurement='glyph-pixels')
            yield rectangle(metadata, (*path, 'bounds'), 'OK', observed['bounds'], viewport_size=viewport,
                            role='button', measurement='painted-control')
        if 'point' in kinds:
            yield dict(metadata, pointer=pointer((*path, 'activation', 'point')), kind='point',
                       space=VIEWPORT_SPACE, label='OK', point=action['point'], viewport_size=viewport,
                       control_pointer=pointer((*path, 'bounds')))
        return
    notices = audit.get('notices')
    if not notices:
        return
    notice = notices[0]
    path = ('audit', 'hercules', 'notices', 0)
    checkpoint = notice['all_seven_world']['name'].removesuffix('.private.json')
    viewport = document['coordinates']['viewport_size']
    metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                    case=source.stem, observation_mode='one-consecutive-original-campaign',
                    checkpoint=checkpoint, checkpoint_pointer=pointer(path), viewport_sha256=notice['frame']['sha256'],
                    source_receipt_sha256=audit['source_sha256'], native_year=notice['mission_year'])
    if 'rectangle' in kinds:
        for index, line in enumerate(notice['painted_lines']):
            yield rectangle(metadata, (*path, 'painted_lines', index, 'bounds'), line['text'], line['bounds'],
                            viewport_size=viewport)
        yield rectangle(metadata, (*path, 'original_ok'), 'OK', notice['original_ok'], viewport_size=viewport)
    if 'point' in kinds:
        action = notice['original_acknowledgment']['action']
        yield dict(metadata, pointer=pointer((*path, 'original_acknowledgment', 'action', 'point')),
                   kind='point', space=VIEWPORT_SPACE, label='OK', point=action['point'], viewport_size=viewport,
                   control_pointer=pointer((*path, 'original_ok')))


def epidemic_audit_locations(source, document, stage_lookup):
    audit = document['audit']['epidemic']
    refusals = audit['strict_refusals']
    for index, refusal in enumerate(refusals):
        (path, stage), = (row for row in stage_lookup.values()
                          if row[1]['source']['frame_sha256'] == refusal['frame_sha256'])
        metadata = stage_metadata(source, path, stage)
        for sample_index, sample in enumerate(refusal['samples']):
            for city_index, city in enumerate(sample):
                field = ('audit', 'epidemic', 'strict_refusals', index, 'samples', sample_index, city_index, 'tile')
                yield dict(metadata, pointer=pointer(field), kind='point', space=MAP_TILE,
                           label=city['native_label'], point=city['tile'], population=city['population'],
                           specialists=city['specialists'], worked_mask=city['worked_mask'],
                           source_receipt_sha256=refusal['source_sha256'], raw_record_sha256=city['raw_record_sha256'],
                           actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})

    first = refusals[0]
    (path, stage), = (row for row in stage_lookup.values() if row[1]['source']['frame_sha256'] == first['frame_sha256'])
    metadata = dict(stage_metadata(source, path, stage), source_receipt_sha256=audit['source_sha256'])
    names = {(city['owner'], *city['tile']): city['native_label'] for city in first['samples'][0]}
    bases = document['worlds'][stage['world']]['native']['bases']
    native_slots = {(city['owner'], city['x'], city['y']): city['runtime_id'] for city in bases}
    for key in ('exact_affected_native_rows', 'observed_population_deltas'):
        for index, city in enumerate(audit[key]):
            site = (city['owner'], *city['tile'])
            population = {'population_before': city['before'], 'population_pending': city['pending']} if 'before' in city else {}
            yield dict(metadata, pointer=pointer(('audit', 'epidemic', key, index, 'tile')),
                       kind='point', space=MAP_TILE, label=names.get(site, 'Observed city population change'),
                       point=city['tile'], actor={'kind': 'base', 'owner_slot': city['owner'],
                                                 'native_slot': native_slots[site]}, **population)


def worked_city_locations(source, document, stage_lookup):
    audit = document.get('audit', {})
    for domain in ('growth', 'assembly'):
        evidence = audit.get(domain, {})
        for index, observed in enumerate(evidence.get('worked_tiles', ())):
            stage_path, stage = stage_lookup[observed['stage']]
            metadata = stage_metadata(source, stage_path, stage)
            city = observed['native_city']
            for position, tile in enumerate(observed['worked']):
                stem = ('audit', domain, 'worked_tiles', index, 'worked', position)
                yield dict(metadata, pointer=pointer((*stem, 'tile')), kind='point', space=MAP_TILE,
                           label='Worked city tile', point=tile['tile'], worked_tile_bit=tile['bit'],
                           worked_base_slot=city['runtime_id'], owner_slot=city['owner'],
                           terrain_pointer=pointer((*stem, 'terrain')),
                           source_receipt_sha256=(evidence.get('worked_source_sha256') or evidence['source_sha256']))


def original_city_phase_locations(source, document, stage_lookup):
    audit = document.get('audit', {})
    for index, phase in enumerate(audit.get('observer', {}).get('phases', ())):
        evidence = audit['observer']
        identity = phase['source']
        stage_path, stage = stage_lookup[identity.upper() if identity.startswith('my') else identity]
        metadata = stage_metadata(source, stage_path, stage)
        city = phase['raw_city']
        yield dict(metadata, pointer=pointer(('audit', 'observer', 'phases', index, 'raw_city')),
                   kind='point', space=MAP_TILE, fields=['x', 'y'],
                   label=evidence['samples'][0]['native_label'], point=[city['x'], city['y']],
                   population=city['population'], specialists=city['specialists'], workers=city['workers'],
                   source_receipt_sha256=evidence['source_sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
    for index, phase in enumerate(audit.get('absence', {}).get('phases', ())):
        evidence = audit['absence']
        identity = phase['source']
        stage_path, stage = stage_lookup[identity.upper() if identity.startswith('my') else identity]
        metadata = stage_metadata(source, stage_path, stage)
        tile = phase['tile']
        yield dict(metadata, pointer=pointer(('audit', 'absence', 'phases', index, 'tile')),
                   kind='point', space=MAP_TILE, fields=['x', 'y'],
                   label=evidence['city_name'], point=[tile['x'], tile['y']], city_present=bool(phase['city']),
                   source_receipt_sha256=evidence['source_sha256'])


def recovered_input_location(source, document, stage_lookup):
    action = document['recovered_input']
    stage_path, stage = stage_lookup[action['before']]
    (control_index, control), = [(i, row) for i, row in enumerate(stage['paint'])
                                if row['id'] == 'ok' and row['bounds'] == action['control_bounds']]
    metadata = stage_metadata(source, stage_path, stage)
    return dict(metadata, pointer='/recovered_input/point', kind='point', space=VIEWPORT_SPACE,
                label=control['label'], point=action['point'], viewport_size=document['coordinates']['viewport_size'],
                control_pointer=pointer((*stage_path, 'paint', control_index, 'bounds')),
                after_checkpoint=action['after'],
                source_receipt_sha256=(action.get('receipt_sha256') or action['source']['sha256']))


def linked_route_input(source, stage_lookup, link):
    stage_path, stage = stage_lookup[link['stage']]
    (control_index, control), = ((i, row) for i, row in enumerate(stage['paint']) if row['id'] == link['element'])
    metadata = stage_metadata(source, stage_path, stage)
    metadata['control_pointer'] = pointer((*stage_path, 'paint', control_index, 'bounds'))
    before_frame = link.get('before_frame')
    input_frame = before_frame.get('sha256') if isinstance(before_frame, dict) else None
    if not input_frame and link['element'] == 'ok':
        input_frame = stage['source'].get('ack_before_frame_sha256')
    if input_frame and input_frame != metadata['viewport_sha256']:
        metadata['control_viewport_sha256'] = metadata['viewport_sha256']
        metadata['viewport_sha256'] = input_frame
        if region := link.get('region_rgb_sha256'):
            if (stage['source'].get('control_frame_sha256'), control.get('crop_rgb_sha256')) != (input_frame, region):
                raise ValueError('Original input control region differs from its verified pre-click frame')
            metadata.update(control_region_rgb_sha256=region, control_measurement_frame_sha256=input_frame)
    return metadata, control['label']


def save_seam_input(source, stage_lookup, seam):
    stage_path, stage = stage_lookup[seam['stage']]
    (witness_index, witness), = ((i, row) for i, row in enumerate(stage['paint_witnesses'])
                                if row['id'] == seam['paint_witness'])
    (control_index, control), = ((i, row) for i, row in enumerate(witness['paint'])
                                 if row['id'] == seam['element'])
    metadata = stage_metadata(source, stage_path, stage)
    metadata.update(witness_checkpoint=witness['id'], viewport_sha256=witness['source']['frame_sha256'],
                    source_receipt_sha256=witness['source']['save_receipt_sha256'],
                    control_pointer=pointer((*stage_path, 'paint_witnesses', witness_index,
                                             'paint', control_index, 'bounds')))
    return metadata, control['label']


def campaign_save_and_budget_inputs(source, document, stage_lookup):
    viewport = document['coordinates']['viewport_size']
    if save := document.get('manual_save_input'):
        metadata, label = linked_route_input(source, stage_lookup, save)
        yield dict(metadata, pointer='/manual_save_input/point', kind='point', space=VIEWPORT_SPACE,
                   label=label, point=save['point'], native_year=save['native_year'], viewport_size=viewport,
                   source_receipt_sha256=save['source_sha256'])
    for budget_index, budget in enumerate(document.get('audit', {}).get('budget', ())):
        links = {link['index']: link for link in budget.get('input_control_links', ())}
        for index, action in enumerate(budget.get('original_actions', ())):
            path = ('audit', 'budget', budget_index, 'original_actions', index)
            if link := links.get(action['index']):
                metadata, label = linked_route_input(source, stage_lookup, link)
            else:
                label = 'Original budget pointer input'
                metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                                case=source.stem, observation_mode='one-consecutive-original-campaign',
                                checkpoint=f"input-{action['index']}", checkpoint_pointer=pointer(path))
            yield dict(metadata, pointer=pointer((*path, 'point')), kind='point', space=VIEWPORT_SPACE,
                       label=label, point=action['point'], native_year=action['native_year'], viewport_size=viewport,
                       source_receipt_sha256=budget['source_sha256'])


def keyboard_movement_locations(source, document, stage_lookup):
    moves = document.get('movement_inputs', ())
    if not moves:
        return
    inputs = {action['index']: (i, action) for i, action in enumerate(document['original_inputs'])}
    for i, motion in enumerate(moves):
        action_index, action = inputs[motion['index']]
        for boundary, tile, spent, label in (
            ('before', 'start_tile', 'spent_before', 'Original keyboard movement origin'),
            ('after', 'end_tile', 'spent_after', 'Original keyboard movement destination'),
        ):
            path, stage = stage_lookup[motion[boundary]]
            metadata = stage_metadata(source, path, stage)
            yield dict(metadata, pointer=pointer(('movement_inputs', i, tile)), kind='point',
                       space=MAP_TILE, label=label, point=motion[tile], original_key=action['key'],
                       input_pointer=pointer(('original_inputs', action_index, 'key')),
                       movement_spent=motion[spent], actor={'kind': 'unit', 'owner_slot': motion['owner_slot'],
                                                           'native_slot': motion['native_slot']})


def environmental_change_locations(source, document, stage_lookup):
    audit = document.get('audit', {})
    if 'terrain_boundaries' not in audit or 'environmental_notice' not in audit:
        return
    boundaries, observed = audit['terrain_boundaries'], audit['environmental_notice']
    before, after = boundaries['before'], boundaries['after']
    after_path, after_stage = stage_lookup[after]
    metadata = stage_metadata(source, after_path, after_stage)
    stem = ('audit', 'environmental_notice')
    for index, tile in enumerate(observed['changed_contour_tiles']):
        yield dict(metadata, pointer=pointer((*stem, 'changed_contour_tiles', index, 'tile')),
                   kind='point', space=MAP_TILE, label='Changed native contour', point=tile['tile'],
                   previous_checkpoint=before, contour_word_before=tile['contour_word_before'],
                   contour_word_after=tile['contour_word_after'])
    before_path, before_stage = stage_lookup[before]
    metadata = stage_metadata(source, before_path, before_stage)
    for index, city in enumerate(observed['removed_sites']):
        base = city['native_before']
        yield dict(metadata, pointer=pointer((*stem, 'removed_sites', index, 'native_before')),
                   kind='point', space=MAP_TILE, label=city['historical_name_my2741'], fields=['x', 'y'],
                   point=[base['x'], base['y']], historical_name_year=2741, absent_at_checkpoint=after,
                   actor={'kind': 'base', 'owner_slot': base['owner'], 'native_slot': base['runtime_id']})


def haze_city_locations(source, document, stage_lookup):
    haze = document.get('audit', {}).get('haze', {})
    if 'radius_tiles' not in haze:
        return
    stem = ('audit', 'haze')
    for i, sample in enumerate(haze['annual']):
        path, stage = stage_lookup[f"MY{2100 + sample['native_turn']}"]
        metadata = stage_metadata(source, path, stage)
        metadata['source_receipt_sha256'] = sample['original_haze_observation']['sha256']
        for j, city in enumerate(sample['gaian_cities']):
            yield dict(metadata, pointer=pointer((*stem, 'annual', i, 'gaian_cities', j, 'tile')),
                       kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['native_slot']})
    settled = haze['annual'][-1]
    path, stage = stage_lookup[f"MY{2100 + settled['native_turn']}"]
    metadata = stage_metadata(source, path, stage)
    metadata['source_receipt_sha256'] = settled['original_haze_observation']['sha256']
    for i, city in enumerate(haze['radius_tiles']):
        for j, tile in enumerate(city['tiles']):
            yield dict(metadata, pointer=pointer((*stem, 'radius_tiles', i, 'tiles', j)),
                       fields=[1, 2], kind='point', space=MAP_TILE,
                       label=f"{city['name']} radius tile", point=tile[1:3])
    path, stage = stage_lookup[haze['pending_stage']]
    metadata = stage_metadata(source, path, stage)
    metadata['source_receipt_sha256'] = stage['source']['pending_haze_sha256']
    for i, city in enumerate(haze['pending']['original_cities']):
        yield dict(metadata, pointer=pointer((*stem, 'pending', 'original_cities', i, 'tile')),
                   kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                   actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})


def hive_census_locations(source, document, stage_lookup):
    census = document.get('audit', {}).get('census')
    if not isinstance(census, dict):
        return
    stem = ('audit', 'census', 'recorded_turns')
    for i, sample in enumerate(census['recorded_turns']):
        path, stage = stage_lookup[f"MY{2100 + sample['native_turn']}"]
        metadata = stage_metadata(source, path, stage)
        design = sample['original_hive_unit_design_131']
        for j, site in enumerate(sample['original_hive_queue_sites_for_131']):
            yield dict(metadata, pointer=pointer((*stem, i, 'original_hive_queue_sites_for_131', j, 'tile')),
                       kind='point', space=MAP_TILE, label=f"{design['name']} production",
                       point=site['tile'], production_project=site['project'], production_minerals=site['minerals'],
                       source_receipt_sha256=census['source_sha256'],
                       actor={'kind': 'base', 'owner_slot': 2, 'native_slot': site['base_slot']})
        for j, city in enumerate(sample['original_gaian_cities']):
            yield dict(metadata, pointer=pointer((*stem, i, 'original_gaian_cities', j, 'tile')),
                       kind='point', space=MAP_TILE, label=city['city_name'], point=city['tile'],
                       intake=dict(zip(('nutrients', 'minerals', 'energy'), city['stored_intakes'], strict=True)),
                       source_receipt_sha256=sample['original_city_readback']['sha256'],
                       actor={'kind': 'base', 'owner_slot': city['native_city']['owner'],
                              'native_slot': city['native_city']['runtime_id']})


def survey_pod_facility_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('survey_pods')
    if not audit:
        return
    path, stage = stage_lookup[audit['terminal_stage']]
    metadata = stage_metadata(source, path, stage)
    metadata['source_receipt_sha256'] = audit['installed_facilities_source']['sha256']
    for i, observation in enumerate(audit['observations']):
        city = observation['terminal_city']
        name = city['city_name']
        stem = ('audit', 'survey_pods', 'observations', i)
        yield from city_facility_locations(city, (*stem, 'terminal_city'), dict(metadata, city_name=name))
        if 'production_queues' not in observation:
            continue
        for j, (identity, queue) in enumerate(zip(observation['stages'], observation['production_queues'], strict=True)):
            queue_path, queue_stage = stage_lookup[identity]
            yield dict(stage_metadata(source, queue_path, queue_stage),
                       pointer=pointer((*stem, 'production_queues', j, 'tile')),
                       kind='point', space=MAP_TILE, label=name, point=queue['tile'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       source_receipt_sha256=queue_stage['source']['checkpoint_sha256'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def population_boundary_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('population_boundary')
    if not audit:
        return
    stem = ('audit', 'population_boundary')
    for i, sample in enumerate(audit['native_city_boundaries']):
        path, stage = stage_lookup[sample['stage']]
        metadata = stage_metadata(source, path, stage)
        city = sample['city']
        yield dict(metadata, pointer=pointer((*stem, 'native_city_boundaries', i, 'city')),
                   kind='point', fields=['x', 'y'], space=MAP_TILE, label=audit['terminal_city']['city_name'],
                   point=[city['x'], city['y']], population=city['population'],
                   source_receipt_sha256=audit['source_sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
    path, stage = stage_lookup[audit['terminal_stage']]
    metadata = stage_metadata(source, path, stage)
    checked = audit['terminal_city']
    city = checked['base']
    for facility, installed in checked['installed_facility_bits'].items():
        yield dict(metadata, pointer=pointer((*stem, 'terminal_city', 'base')), kind='point',
                   fields=['x', 'y'], space=MAP_TILE, label=checked['labels'][facility], point=[city['x'], city['y']],
                   facility_id=int(facility), installed=installed, source_receipt_sha256=audit['facility_source']['sha256'],
                   installed_facility_pointer=pointer((*stem, 'terminal_city', 'installed_facility_bits', facility)),
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})


def theory_queue_locations(source, document, stage_lookup):
    theory = document.get('audit', {}).get('theory_of_everything')
    if not theory:
        return
    name = theory['readings'][0]['status']['named_queue_site']
    for i, sample in enumerate(theory['ordinary_native_site_queue']):
        path, stage = stage_lookup[f"MY{2100 + sample['native_turn']}"]
        metadata = stage_metadata(source, path, stage)
        city = sample['queue']
        yield dict(metadata, pointer=pointer(('audit', 'theory_of_everything', 'ordinary_native_site_queue',
                                              i, 'queue', 'tile')),
                   kind='point', space=MAP_TILE, label=name, point=city['tile'], city_name=name,
                   production_project=city['project'], production_minerals=city['minerals'],
                   source_receipt_sha256=theory['source_sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['base_slot']})


def recovery_riot_locations(source, document, kinds):
    audit = document.get('audit', {}).get('recovery', {})
    controls = {entry['message']: (i, entry) for i, entry in enumerate(audit.get('transport_controls', ()))}
    viewport = document['coordinates']['viewport_size']
    for i, view in enumerate(audit.get('riot_views', ())):
        stem = ('audit', 'recovery', 'riot_views', i, 'paint')
        frame = view['frame']
        metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                        case=source.stem, observation_mode='one-consecutive-original-campaign',
                        checkpoint=frame['name'].removesuffix('.png'), viewport_sha256=frame['sha256'])
        if 'rectangle' in kinds:
            for j, element in enumerate(view['paint']):
                state = {'selected': element['selected']} if 'selected' in element else {}
                yield rectangle(metadata, (*stem, j, 'bounds'), element['label'] or 'Notice image', element['bounds'],
                                viewport_size=viewport, role=element['role'], measurement=element['measurement'], **state)
        if 'point' in kinds:
            position, control = controls[view['transport_message']]
            j, = [j for j, element in enumerate(view['paint']) if element['id'] == view['control']]
            yield dict(metadata, pointer=pointer(('audit', 'recovery', 'transport_controls', position, 'point')),
                       kind='point', space=VIEWPORT_SPACE, label=view['paint'][j]['label'], point=control['point'],
                       viewport_size=viewport, control_pointer=pointer((*stem, j, 'bounds')),
                       source_receipt_sha256=control['source']['sha256'], transport_message=control['message'])


def dust_intake_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('dust', {})
    for i, phase in enumerate(audit.get('settled_weather', ())):
        path, stage = stage_lookup[f"MY{2100 + phase['native_turn']}"]
        metadata = stage_metadata(source, path, stage)
        for j, (name, tile, intake, slot) in enumerate(phase['observed_intake_rows']):
            yield dict(metadata, pointer=pointer(('audit', 'dust', 'settled_weather', i, 'observed_intake_rows', j, 1)),
                       kind='point', space=MAP_TILE, label=name, point=tile, intake=intake,
                       stored_global_dust=phase['stored_global_dust'],
                       source_receipt_sha256=phase['native_observation']['sha256'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': slot})


def asteroid_boundary_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('asteroid', {})
    if 'original_named_removed_site' not in audit:
        return
    stem = ('audit', 'asteroid')
    notice = audit['notice']['stage']
    prior = audit['native_points'][1]['world']
    before = prior['name'].removesuffix('.private.json')
    path, stage = stage_lookup[before]
    metadata = stage_metadata(source, path, stage)
    observed = audit['original_named_removed_site']
    for i, record in enumerate(audit['missing_city_records']):
        city = record['native_before']
        identity = {}
        label = f"Hive city slot {city['runtime_id']}"
        if city['runtime_id'] == observed['native_slot']:
            label = observed['city_name']
            identity['original_name_receipt_sha256'] = observed['observed_previous_name_source']['sha256']
        yield dict(metadata, pointer=pointer((*stem, 'missing_city_records', i, 'tile')),
                   kind='point', space=MAP_TILE, label=label, point=record['tile'], absent_at_checkpoint=notice,
                   source_receipt_sha256=prior['sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']}, **identity)
    path, stage = stage_lookup[notice]
    metadata = stage_metadata(source, path, stage)
    contour = audit['tile_columns'].index('contour')
    for i, tile in enumerate(audit['contour_changes']):
        yield dict(metadata, pointer=pointer((*stem, 'contour_changes', i, 'tile')),
                   kind='point', space=MAP_TILE, label='Changed native contour', point=tile['tile'],
                   previous_checkpoint=before, contour_word_before=tile['previous'][contour],
                   contour_word_after=tile['appearing'][contour], source_receipt_sha256=audit['source_sha256'])
    for i, phase in enumerate(audit['weather']):
        path, stage = stage_lookup[f"MY{2100 + phase['native_turn']}"]
        metadata = stage_metadata(source, path, stage)
        for j, (name, tile, intake, slot) in enumerate(phase['observed_city_rows']):
            yield dict(metadata, pointer=pointer((*stem, 'weather', i, 'observed_city_rows', j, 1)),
                       kind='point', space=MAP_TILE, label=name, point=tile, intake=intake,
                       stored_global_dust=phase['stored_global_dust'], source_receipt_sha256=phase['receipt']['sha256'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': slot})


def hail_radius_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('hail', {})
    if 'radius_tiles' not in audit:
        return
    stem = ('audit', 'hail')
    name = audit['city_name']
    items_column = audit['tile_columns'].index('items')
    for i, removed in enumerate(audit['exact_removed_solar_rows']):
        samples = removed['solar_item_present']
        after = next(j for j in range(1, len(samples)) if samples[j - 1] and not samples[j])
        before_phase, after_phase = audit['ordered_sources'][after - 1:after + 1]
        path, stage = stage_lookup[after_phase['stage']]
        yield dict(stage_metadata(source, path, stage),
                   pointer=pointer((*stem, 'exact_removed_solar_rows', i, 'tile')),
                   kind='point', space=MAP_TILE, label='Observed Solar Collector loss', point=removed['tile'],
                   previous_checkpoint=before_phase['stage'],
                   source_receipt_sha256=audit['source_sha256'])
    for i, phase in enumerate(audit['ordered_sources']):
        path, stage = stage_lookup[phase['stage']]
        metadata = stage_metadata(source, path, stage)
        city = phase['city']
        yield dict(metadata, pointer=pointer((*stem, 'ordered_sources', i, 'city')),
                   kind='point', space=MAP_TILE, label=name, point=[city['x'], city['y']], fields=['x', 'y'],
                   source_receipt_sha256=phase['world']['sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
        if 'hail_site_sha256' in stage['source']:
            for j, tile in enumerate(audit['radius_tiles']):
                yield dict(metadata, pointer=pointer((*stem, 'radius_tiles', j)),
                           kind='point', space=MAP_TILE, label=f'{name} radius tile', point=tile,
                           source_receipt_sha256=audit['native_radius_source']['sha256'])
        for j, tile in enumerate(phase['radius_rows']):
            yield dict(metadata, pointer=pointer((*stem, 'ordered_sources', i, 'radius_rows', j)),
                       kind='point', space=MAP_TILE, label=f'{name} observed radius tile', point=tile[1:3], fields=[1, 2],
                       items=tile[items_column], source_receipt_sha256=phase['world']['sha256'])


def named_project_queue_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('events', {})
    for i, reading in enumerate(audit.get('elevator_readings', ())):
        if reading['stage'] not in stage_lookup:
            continue
        path, stage = stage_lookup[reading['stage']]
        status = reading['status']
        queue = status['actual_queue']
        yield dict(stage_metadata(source, path, stage),
                   pointer=pointer(('audit', 'events', 'elevator_readings', i, 'status', 'actual_queue', 'tile')),
                   kind='point', space=MAP_TILE, label=status['named_queue_site'], point=queue['tile'],
                   project_id=status['project_catalogue_id'], project_location_slot=status['project_location_slot'],
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   source_receipt_sha256=reading['receipt']['sha256'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def society_grid_queue_locations(source, stages, observations, stem):
    for i, observation in enumerate(observations):
        _, builder = stages[observation['stage']]
        name = builder['original_builders']['current_original_cities'][0]['city_name']
        for j, (identity, queue) in enumerate(zip(observation['stages'], observation['native_queues'], strict=True)):
            path, stage = stages[identity]
            yield dict(stage_metadata(source, path, stage),
                       pointer=pointer((*stem, i, 'native_queues', j, 'tile')),
                       kind='point', space=MAP_TILE, label=name, point=queue['tile'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       source_receipt_sha256=observation['original_checkpoints'][j]['sha256'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def original_event_queue_locations(source, document, stage_lookup):
    audits = document.get('audit', {})
    if current := audits.get('society_grid'):
        yield from society_grid_queue_locations(source, stage_lookup, current['observations'],
                                                ('audit', 'society_grid', 'observations'))
    audit = audits.get('events', {})
    if 'society_grid' not in audit:
        return
    stem = ('audit', 'events')
    yield from society_grid_queue_locations(source, stage_lookup, audit['society_grid'], (*stem, 'society_grid'))
    observation = audit['discipline_tubes']
    _, builder = stage_lookup[observation['stage']]
    name = builder['original_builders']['current_original_cities'][0]['city_name']
    for i, sample in enumerate(observation['native_queue_samples']):
        path, stage = stage_lookup[sample['stage']]
        queue = sample['queue']
        yield dict(stage_metadata(source, path, stage),
                   pointer=pointer((*stem, 'discipline_tubes', 'native_queue_samples', i, 'queue', 'tile')),
                   kind='point', space=MAP_TILE, label=name, point=queue['tile'],
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   source_receipt_sha256=sample['checkpoint_sha256'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def capital_nutrient_locations(source, document, stage_lookup):
    audit = document.get('audit', {}).get('capital_nutrient')
    if not audit:
        return
    stem = ('audit', 'capital_nutrient')
    previous, pending = audit['stages'][:2]
    metadata = stage_metadata(source, *stage_lookup[previous])
    columns = audit['tile_columns']
    xy = [columns.index(axis) for axis in ('x', 'y')]
    items = columns.index('items')
    for i, site in enumerate(audit['previous_radius_rows']):
        native = site['row']
        yield dict(metadata, pointer=pointer((*stem, 'previous_radius_rows', i, 'row')),
                   kind='point', space=MAP_TILE, label='Children of Earth native radius',
                   point=[native[j] for j in xy], fields=xy, worked=site['worked'], workforce_bit=site['bit'],
                   items=native[items], source_receipt_sha256=audit['native_radius_source']['sha256'])
    metadata = stage_metadata(source, *stage_lookup[pending])
    for i, site in enumerate(audit['lost_bit_1024_sites_in_radius']):
        yield dict(metadata, pointer=pointer((*stem, 'lost_bit_1024_sites_in_radius', i)),
                   kind='point', space=MAP_TILE, label='Observed nutrient resource loss',
                   point=site, previous_checkpoint=previous, lost_item_bit=1024,
                   source_receipt_sha256=audit['source_sha256'])
    intakes = {entry['native_turn']: entry for entry in audit['settled_intakes']}
    for i, (identity, sample) in enumerate(zip(audit['stages'], audit['observed_worlds_and_site_rows'], strict=True)):
        path, stage = stage_lookup[identity]
        native = sample['tile']
        intake = intakes[stage['native']['turn']] if identity.startswith('MY') else None
        fields = ({'intake': intake['actual_intake']['Children of Earth'],
                   'intake_source_receipt_sha256': intake['source']['sha256']} if intake else {})
        yield dict(stage_metadata(source, path, stage),
                   pointer=pointer((*stem, 'observed_worlds_and_site_rows', i, 'tile')),
                   kind='point', space=MAP_TILE, label='Children of Earth center',
                   point=[native[j] for j in xy], fields=xy, items=native[items],
                   source_receipt_sha256=sample['world']['sha256'], **fields)


def compact_orbital_metadata(source, path, notice):
    return dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                case=source.stem, observation_mode='one-consecutive-original-campaign',
                checkpoint=notice['id'], checkpoint_pointer=pointer(path),
                viewport_sha256=notice['source']['frame_sha256'],
                source_receipt_sha256=notice['measured_control']['sha256'])


def late_orbital_locations(source, document, stage_lookup, kinds):
    for i, notice in enumerate(document.get('audit', {}).get('orbital', ())):
        path = ('audit', 'orbital', i)
        if 'stage' not in notice:
            if 'rectangle' in kinds:
                metadata = compact_orbital_metadata(source, path, notice)
                for j, element in enumerate(notice['paint']):
                    yield rectangle(metadata, (*path, 'paint', j, 'bounds'),
                                    element.get('label', 'Notice image'), element['bounds'],
                                    viewport_size=document['coordinates']['viewport_size'],
                                    role=element.get('role', 'text'), measurement=element['measurement'])
            continue
        if 'point' not in kinds:
            continue
        _, stage = stage_lookup[notice['stage']]
        city, = stage['original_builders']['current_original_cities']
        phases = (
            (f"MY{notice['year'] - 1}", (*path, 'prior_queue'), notice['prior_queue']),
            (notice['stage'], (*path, 'current_queue'), notice['current_queue']),
            (notice['first_settled']['stage'], (*path, 'first_settled', 'same_site_queue'),
             notice['first_settled']['same_site_queue']),
        )
        for identity, queue_path, queue in phases:
            if queue is None:
                continue
            stage_path, sample = stage_lookup[identity]
            yield dict(stage_metadata(source, stage_path, sample), pointer=pointer((*queue_path, 'tile')),
                       kind='point', space=MAP_TILE, label=city['city_name'], point=queue['tile'],
                       source_receipt_sha256=sample['source']['checkpoint_sha256'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def orbital_notice_input(source, stages, index, notice):
    if 'stage' in notice:
        return linked_route_input(source, stages,
                                  {'stage': notice['stage'], 'element': 'ok', 'before_frame': notice['input']['before_frame']})
    path = ('audit', 'orbital', index)
    metadata = compact_orbital_metadata(source, path, notice)
    button, = [j for j, element in enumerate(notice['paint']) if element['id'] == 'ok']
    metadata.update(control_pointer=pointer((*path, 'paint', button, 'bounds')),
                    measured_pending_journal_index=notice['measured_pending_journal_index'])
    return metadata, 'OK'


def storm_intake_locations(source, document, stage_lookup):
    audit = document['audit']['storm']
    for i, city in enumerate(audit['paused_gaian_intakes']):
        yield dict(stage_metadata(source, *stage_lookup[audit['stage']]),
                   pointer=pointer(('audit', 'storm', 'paused_gaian_intakes', i, 'tile')),
                   kind='point', space=MAP_TILE, label='Paused Gaian city intake', point=city['tile'],
                   intake=city['intake'], source_receipt_sha256=audit['paused_native_city_read']['sha256'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
    for i, sample in enumerate(audit['settled']):
        stage_path, stage = stage_lookup[f"MY{sample['year']}"]
        world = document['worlds'][stage['world']]['native']['bases']
        seen = {(city['x'], city['y']): city for city in world if city['owner'] == 1}
        for j, (name, tile, intake) in enumerate(zip(sample['city_names'], sample['city_tiles'],
                                                    sample['intake_nutrient_mineral_energy'], strict=True)):
            yield dict(stage_metadata(source, stage_path, stage),
                       pointer=pointer(('audit', 'storm', 'settled', i, 'city_tiles', j)),
                       kind='point', space=MAP_TILE, label=name, point=tile, intake=intake,
                       source_receipt_sha256=sample['source']['sha256'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': seen[tuple(tile)]['runtime_id']})


def oak_collapse_locations(source, document, stage_lookup):
    audit = document['audit']['collapse']
    stem = ('audit', 'collapse')
    actor = {'kind': 'base', 'owner_slot': 1, 'native_slot': audit['native_city_slot']}
    for i, sample in enumerate(audit['observations']):
        identity = sample.get('stage')
        metadata = stage_metadata(source, *stage_lookup[identity]) if identity else dict(
            source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
            case=source.stem, observation_mode='one-consecutive-original-campaign',
            checkpoint=sample['source']['name'].removesuffix('.private.json'),
            viewport_sha256=sample['frame_sha256'])
        yield dict(metadata, pointer=pointer((*stem, 'observations', i, 'city')),
                   kind='point', fields=['x', 'y'], space=MAP_TILE, label='Resplendent Oak',
                   point=[sample['city']['x'], sample['city']['y']], native_turn=sample['native_turn'],
                   phase=sample['phase'], intake=sample['stored_intake'],
                   observed_byte_at_offset_292=sample['observed_byte_at_offset_292'],
                   source_receipt_sha256=sample['source']['sha256'], actor=actor)
    first = audit['observations'][0]
    for i, row in enumerate(audit['equal_radius_rows']):
        native = row['row']
        yield dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                   case=source.stem, observation_mode='one-consecutive-original-campaign',
                   checkpoint=first['source']['name'].removesuffix('.private.json'),
                   viewport_sha256=first['frame_sha256'], pointer=pointer((*stem, 'equal_radius_rows', i, 'row')),
                   kind='point', space=MAP_TILE, label='Resplendent Oak radius', point=native[1:3], fields=[1, 2],
                   workforce_bit=row['bit'], source_receipt_sha256=first['source']['sha256'])


def creche_protest_location(source, document, stage_lookup):
    audit = document['audit']['creche']
    queue = audit['same_site_queue']
    return dict(stage_metadata(source, *stage_lookup[audit['stage']]),
                pointer=pointer(('audit', 'creche', 'same_site_queue', 'tile')),
                kind='point', space=MAP_TILE, label="Children's Creche at Resplendent Oak", point=queue['tile'],
                facility_id=audit['facility_id'], installed_at_site=audit['installed_at_oak'],
                production_project=queue['project'], production_minerals=queue['minerals'],
                source_receipt_sha256=audit['pending_city_source']['sha256'],
                facility_definition_sha256=audit['native_definition_source']['sha256'],
                actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def morgan_queue_locations(source, document, stage_lookup):
    for i, notice in enumerate(document['audit']['orbital']):
        for stage_field, queue_field in (('prior_stage', 'prior_queue'), ('stage', 'pending_queue'),
                                         ('settled_stage', 'settled_queue')):
            path, stage = stage_lookup[notice[stage_field]]
            queue = notice[queue_field]
            yield dict(stage_metadata(source, path, stage), pointer=pointer(('audit', 'orbital', i, queue_field, 'tile')),
                       kind='point', space=MAP_TILE, label='Morgan Collections', point=queue['tile'],
                       source_receipt_sha256=stage['source']['checkpoint_sha256'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def measured_save_confirmation(directory, source, document):
    case = source.stem
    if case not in ('citizen-gaian-my3231', 'citizen-gaian-my3241', 'citizen-gaian-my3251',
                    'citizen-gaian-my3261', 'citizen-gaian-my3271', 'citizen-gaian-my3281',
                    'citizen-gaian-my3291', 'citizen-gaian-my3301'):
        return
    audit = document['audit']
    save = audit['save_game']
    index = save['confirmed_ordinal']
    original, = [item['before_frame'] for item in audit['click_frames'] if item['index'] == index]
    if case == 'citizen-gaian-my3231':
        relative = Path('state_trace/post-retirement-location-evidence/citizen-gaian-my3231-save-confirmation.json')
        path = directory / relative
        if not path.is_file():
            return
        layout = json.loads(path.read_text())
        if layout['source_action_index'] != index or layout['viewport_size'] != document['coordinates']['viewport_size']:
            raise ValueError('Supplemental original Save confirmation scope differs')
        paint_path = ('paint',)
    else:
        layout = save['confirmation_layout']
        relative = source
        paint_path = ('audit', 'save_game', 'confirmation_layout', 'paint')
    if layout['before_frame'] != original:
        raise ValueError('Measured original Save confirmation frame differs')
    metadata = dict(source=relative.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                    case=case, observation_mode='one-consecutive-original-campaign',
                    checkpoint=original['name'].removesuffix('.png'), viewport_sha256=original['sha256'],
                    frame_purposes=['pre-action'], original_action_index=index, save_confirmation=True)
    for i, element in enumerate(layout['paint']):
        yield rectangle(metadata, (*paint_path, i, 'bounds'), element['label'], element['bounds'],
                        viewport_size=document['coordinates']['viewport_size'], role=element['role'],
                        measurement=element['measurement'])


def additional_notice_layouts(directory, source, document):
    from state_trace.post_retirement_t1120_notice_layouts import CASE, RECORD, validate

    path = directory / RECORD
    if source.stem != CASE or not path.is_file():
        return None
    record = json.loads(path.read_text())
    validate(record, document)
    return record


def supplemental_notice_locations(source, record):
    from state_trace.post_retirement_t1120_notice_layouts import RECORD

    for i, notice in enumerate(record['notices']):
        for j, frame in enumerate(notice['frames']):
            metadata = dict(source=RECORD.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                            case=source.stem, observation_mode='one-consecutive-original-campaign',
                            checkpoint=notice['stage'], viewport_sha256=frame['sha256'],
                            frame_purposes=frame['purposes'], original_action_index=notice['action_index'])
            for k, element in enumerate(frame['paint']):
                yield rectangle(metadata, ('notices', i, 'frames', j, 'paint', k, 'bounds'),
                                element.get('label', 'Notice image'), element['bounds'],
                                viewport_size=record['viewport_size'], role=element['role'], measurement=element['measurement'])


def t1150_riot_locations(directory, source, document):
    from state_trace.post_retirement_t1150_riot_layouts import CASE, RECORD, activated_control, validate

    path = directory / RECORD
    if source.stem != CASE or not path.is_file():
        return
    record = json.loads(path.read_text())
    validate(record, document)
    for i, layout in enumerate(record['layouts']):
        checkpoint = layout['stage']
        metadata = dict(source=RECORD.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                        case=source.stem, observation_mode='one-consecutive-original-campaign',
                        checkpoint=checkpoint, viewport_sha256=layout['before_frame']['sha256'],
                        frame_purposes=['pre-action'], original_action_index=layout['original_action_index'])
        for j, element in enumerate(layout['paint']):
            state = {'selected': element['selected']} if 'selected' in element else {}
            yield rectangle(metadata, ('layouts', i, 'paint', j, 'bounds'), element['label'], element['bounds'],
                            viewport_size=record['viewport_size'], role=element['role'], measurement=element['measurement'],
                            element_state=state, crop_rgb_sha256=element['region_rgb_sha256'],
                            originally_activated=element['id'] == activated_control(checkpoint))


def oak_rollover_site_locations(source, stage_lookup, path, rollovers):
    for i, original in enumerate(rollovers):
        scope = original['native_scope']
        stage = stage_metadata(source, *stage_lookup[original['settled_stage']])
        evidence = dict(stage, source_receipt_sha256=original['direct_source']['sha256'])
        for j, tile in enumerate(scope['route_terrain_and_occupants']):
            yield dict(evidence, pointer=pointer((*path, i, 'native_scope',
                                                 'route_terrain_and_occupants', j, 'tile')),
                       kind='point', space=MAP_TILE, label='Original Oak production-site tile', point=tile['tile'],
                       occupant_slot=tile['native_terrain']['occupant_slot'])

def t1160_production_locations(source, document, stage_lookup):
    audit = document['audit']
    workshop = audit['workshop']
    for i, sample in enumerate(workshop['settled_build']):
        queue = sample['native_oak']
        yield dict(stage_metadata(source, *stage_lookup[f"MY{sample['year']}"]),
                   pointer=pointer(('audit', 'workshop', 'settled_build', i, 'native_oak', 'tile')),
                   kind='point', space=MAP_TILE, label='Resplendent Oak', point=queue['tile'],
                   source_receipt_sha256=sample['world']['sha256'], production_project=queue['project'],
                   production_minerals=queue['minerals'], scoped_actor_count=sample['scoped_actor_count'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    yield from oak_rollover_site_locations(source, stage_lookup, ('audit', 'workshop', 'rollovers'), workshop['rollovers'])
    for i, sample in enumerate(audit['ascetic_virtues']['stages']):
        queue = sample['queue']
        yield dict(stage_metadata(source, *stage_lookup[sample['stage']]),
                   pointer=pointer(('audit', 'ascetic_virtues', 'stages', i, 'queue', 'tile')),
                   kind='point', space=MAP_TILE, label=queue['city_name'], point=queue['tile'],
                   source_receipt_sha256=sample['source']['sha256'], production_project=queue['project'],
                   production_minerals=queue['minerals'], original_project_registry_slot=sample['registry'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def t1170_production_locations(source, document, stage_lookup):
    oak = document['audit']['oak_trance']
    path = ('audit', 'oak_trance')
    for i, sample in enumerate(oak['settlements']):
        queue = sample['native_oak']
        yield dict(stage_metadata(source, *stage_lookup[f"MY{sample['year']}"]),
                   pointer=pointer((*path, 'settlements', i, 'native_oak', 'tile')),
                   kind='point', space=MAP_TILE, label='Resplendent Oak', point=queue['tile'],
                   source_receipt_sha256=sample['world']['sha256'], production_project=queue['project'],
                   production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    yield from oak_rollover_site_locations(source, stage_lookup, (*path, 'rollovers'), oak['rollovers'])


def sunspot_pre_action_locations(source, document):
    if source.stem not in ('citizen-gaian-my3281', 'citizen-gaian-my3291'):
        return
    observed = document['audit']['sunspot']
    layout = observed['ack_layout']
    action = observed['ack']['real_action'] if source.stem == 'citizen-gaian-my3281' else observed['restored']['action']['actual']
    metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                    case=source.stem, observation_mode='one-consecutive-original-campaign',
                    checkpoint=observed['stage'], viewport_sha256=layout['before_frame']['sha256'],
                    frame_purposes=['pre-action'], original_action_index=action['index'])
    for i, element in enumerate(layout['paint']):
        yield rectangle(metadata, ('audit', 'sunspot', 'ack_layout', 'paint', i, 'bounds'),
                        element['label'], element['bounds'], viewport_size=document['coordinates']['viewport_size'],
                        role='button' if element['id'] == 'ok' else 'text',
                        measurement='painted-control' if element['id'] == 'ok' else 'glyph-pixels',
                        crop_rgb_sha256=element['region_rgb_sha256'], originally_activated=element['id'] == 'ok')


def t1190_commlink_toggle_locations(source, document):
    if source.stem != 'citizen-gaian-my3291':
        return
    for i, original in enumerate(document['audit']['commlink']['comparisons']):
        for j, measurement in enumerate(original['toggle_paint']):
            element = measurement['paint']
            metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                            case=source.stem, observation_mode='one-consecutive-original-campaign',
                            checkpoint=original['stages'][j]['stage'], viewport_sha256=measurement['before_frame']['sha256'],
                            frame_purposes=['pre-action'], original_action_index=measurement['index'])
            yield rectangle(metadata, ('audit', 'commlink', 'comparisons', i, 'toggle_paint', j, 'paint', 'bounds'),
                            element['label'], element['bounds'], viewport_size=document['coordinates']['viewport_size'],
                            role=element['role'], measurement=element['measurement'],
                            crop_rgb_sha256=element['region_rgb_sha256'], originally_activated=True)


def late_trance_production_locations(source, document, stage_lookup):
    oak = document['audit']['oak_trance']
    path = ('audit', 'oak_trance')
    for i, sample in enumerate(oak['settled']):
        queue = sample['queue']
        yield dict(stage_metadata(source, *stage_lookup[sample['stage']]),
                   pointer=pointer((*path, 'settled', i, 'queue', 'tile')), kind='point', space=MAP_TILE,
                   label='Resplendent Oak', point=queue['tile'], source_receipt_sha256=sample['source']['sha256'],
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   scoped_actor_count=sample['gaian_slot72_count'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    if 'rollovers' in oak:
        yield from oak_rollover_site_locations(source, stage_lookup, (*path, 'rollovers'), oak['rollovers'])
    else:
        sites = ({'settled_stage': row['stage'], 'direct_source': row['source'], 'native_scope': row['native_scope']}
                 for row in oak['native_home_observations'])
        yield from oak_rollover_site_locations(source, stage_lookup, (*path, 'native_home_observations'), sites)



def t1200_oak_rollover_witnesses(source, document, stage_lookup):
    prefix = ('audit', 'oak_trance', 'rollovers')
    for i, rollover in enumerate(document['audit']['oak_trance']['rollovers']):
        for j, pending in enumerate(rollover['pending']):
            queue = pending['queue']
            yield dict(stage_metadata(source, *stage_lookup[pending['stage']]),
                       pointer=pointer((*prefix, i, 'pending', j, 'queue', 'tile')),
                       kind='point', space=MAP_TILE, label='Resplendent Oak pending production', point=queue['tile'],
                       source_receipt_sha256=pending['source']['sha256'], production_project=queue['project'],
                       production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
        metadata = stage_metadata(source, *stage_lookup[rollover['settled_stage']])
        for j, tile in enumerate(rollover['native_scope']['route_terrain_and_occupants']):
            yield dict(metadata, pointer=pointer((*prefix, i, 'native_scope', 'route_terrain_and_occupants',
                                                  j, 'calculated_canvas_center')),
                       kind='point', space=VIEWPORT_SPACE, label='Oak tile canvas projection',
                       point=tile['calculated_canvas_center'], native_tile=tile['tile'],
                       viewport_size=document['coordinates']['viewport_size'],
                       geometry_source='original-native-map-projection',
                       source_receipt_sha256=rollover['direct_source']['sha256'])


def post_retirement_campaign_locations(directory, kinds=('rectangle',)):
    inputs = {
        1459: ('optical-computers-award', 'OK'),
        1460: ('research-picker', 'Advanced Military Algorithms'),
        1492: ('gaia-industrial-collapse', 'OK'),
        1494: ('gaia-colony-pod-support', 'PROCEED'),
        1495: ('gaia-colony-pod-support', 'OK'),
        1497: ('gaia-laser-penatrator-support', 'PROCEED'),
        1498: ('gaia-laser-penatrator-support', 'OK'),
        1512: ('campaign-520-collapse-capital-locator', 'Gaia’s Landing'),
        1513: ('campaign-520-collapse-capital-locator', 'Open capital'),
        1514: ('campaign-520-collapse-capital-before', 'CHANGE'),
        1515: ('campaign-520-collapse-production-picker', 'Recycling Tanks'),
        1516: ('campaign-520-collapse-tanks-highlighted', 'Confirm production'),
        1517: ('campaign-520-collapse-tanks-queued', 'HURRY'),
        1518: ('campaign-520-collapse-tanks-hurry-quote', 'Full payment'),
        1519: ('campaign-520-collapse-tanks-hurry-selected', 'OK'),
        1521: ('campaign-520-collapse-tanks-before-turn', 'TURN COMPLETE'),
        1523: ('campaign-my2622-tanks-build-notice', 'OK'),
        1536: ('campaign-my2627-gaia-creche-protest', 'OK'),
        1538: ('campaign-my2627-gaia-drone-riots', 'PROCEED'),
        1539: ('campaign-my2627-gaia-drone-riots', 'OK'),
        1558: ('campaign-530-supply-workshop', 'CHASSIS'),
        1559: ('campaign-530-supply-chassis-picker', 'Speeder'),
        1561: ('campaign-530-supply-weapon-picker', 'Terraforming Unit'),
        1562: ('campaign-530-former-speeder-draft', 'APPLY'),
        1563: ('campaign-530-former-speeder-applied', 'DONE'),
        1569: ('campaign-530-former-production-first-page', 'Rover Formers'),
        1570: ('campaign-530-former-production-highlighted', 'Confirm production'),
        1572: ('campaign-530-former-hurry-quote', 'Full payment'),
        1573: ('campaign-530-former-hurry-selected', 'OK'),
        1575: ('campaign-530-former-before-turn', 'TURN COMPLETE'),
        1577: ('campaign-my2632-advanced-military-algorithms-breakthrough', 'OK'),
        1578: ('campaign-my2632-technology-chooser', 'Superconductor'),
        1582: ('campaign-my2632-rover-formers-root-menu', 'Terraform'),
        1583: ('campaign-my2632-rover-formers-terraform-menu', 'Build Road'),
        1584: ('campaign-my2632-rover-formers-road-ordered', 'TURN COMPLETE'),
        1605: ('MY2641', 'Rover Formers'),
        1608: ('campaign-my2641-rover-solar-map-menu', 'Terraform'),
        1609: ('campaign-my2641-rover-solar-terraform-menu', 'Construct Solar Collector'),
        1646: ('campaign-my2658-superconductor-breakthrough', 'OK'),
        1647: ('campaign-my2658-research-chooser', 'Doctrine: Loyalty'),
        1797: ('campaign-my2717-intellectual-integrity-breakthrough', 'OK'),
        1798: ('campaign-my2717-research-chooser', 'Cyberethics'),
        1935: ('campaign-my2751-relocated-stack-activation', 'Activate stack'),
        1936: ('campaign-my2751-relocated-stack-click', 'First Colony Pod'),
        1937: ('campaign-my2751-relocated-pod-highlighted', 'OK'),
        1939: ('campaign-my2751-defensive-resettlement-base-name', 'OK'),
        1940: ('campaign-my2751-children-of-earth-founded', 'OK'),
        1942: ('campaign-my2751-frontier-defense-picker', 'Perimeter Defense'),
        1943: ('campaign-my2751-frontier-defense-highlighted', 'OK'),
        1944: ('campaign-my2751-frontier-defense-project', 'Hurry'),
        1945: ('campaign-my2751-frontier-defense-hurry-quote', 'Full payment'),
        1946: ('campaign-my2751-frontier-defense-spend-highlighted', 'OK'),
        1948: ('campaign-my2751-frontier-defense-before-turn', 'Turn Complete'),
        1950: ('campaign-my2752-frontier-defense-completion', 'Zoom to Base Control'),
        1951: ('campaign-my2752-frontier-defense-completion', 'OK'),
        1961: ('campaign-my2755-yang-second-pact-termination', 'OK'),
        1962: ('campaign-my2755-yang-second-pact-acknowledged', 'OK'),
        1976: ('campaign-my2761-third-solar-flare-announcement', 'OK'),
        1978: ('campaign-my2761-superstring-theory-breakthrough', 'OK'),
        1979: ('campaign-my2761-superstring-theory-research-chooser', 'Pre-Sentient Algorithms'),
        2000: ('campaign-my2770-second-hercules-perihelion-receded', 'OK'),
        2025: ('campaign-my2781-sunspots-disrupt-communications', 'OK'),
        2028: ('campaign-my2781-t680-verified-map', 'World Map'),
        2029: ('campaign-my2781-second-city-route-located', 'Open Children of Earth'),
        '2030-secondary': ('campaign-my2781-second-city-route-map-return', 'Map context menu'),
        2031: ('campaign-my2781-second-city-route-context-menu', 'Activate Units Here'),
        2032: ('campaign-my2781-second-city-route-activation', 'First Colony Pod'),
        2033: ('campaign-my2781-second-city-route-activation', 'OK'),
        2035: ('MY2781', 'Turn Complete'),
        2038: ('MY2782', 'Turn Complete'),
        2041: ('campaign-my2783-second-city-route-founding-prompt', 'OK'),
        2042: ('campaign-my2783-second-city-route-founded', 'OK'),
        2044: ('campaign-my2783-second-city-route-returned-map', 'Turn Complete'),
        2046: ('campaign-my2784-second-city-route-first-turn-research-breakthrough', 'OK'),
        2047: ('campaign-my2784-second-city-route-research-chooser', 'Fusion Power'),
        2066: ('campaign-my2792-house-of-martyrs-epidemic', 'OK'),
        2074: ('campaign-my2795-hive-hunter-seeker-completion', 'OK'),
        2076: ('campaign-my2795-hive-hunter-seeker-acknowledged', 'OK'),
        2090: ('campaign-my2801-sunspots-communications-restored', 'OK'),
        2101: ('campaign-my2805-recon-speeder-free-upgrade-proposal', 'Yes To All'),
        2102: ('campaign-my2805-recon-speeder-free-upgrade-proposal', 'OK'),
        2103: ('campaign-my2805-recon-speeder-free-upgrade-accepted', 'No'),
        2104: ('campaign-my2805-recon-speeder-free-upgrade-accepted', 'OK'),
        2105: ('campaign-my2805-recon-speeder-paid-upgrade-declined', 'OK'),
        2106: ('campaign-my2805-fusion-reactor-notice-acknowledged', 'OK'),
        2107: ('campaign-my2805-fusion-power-research-chooser', 'Advanced Subatomic Theory'),
        2113: ('campaign-my2807-hive-economic-countdown-notice', 'OK'),
        '2123-secondary': ('campaign-my2811-recon-speeder-deployment-context', 'Resplendent Oak context menu'),
        2124: ('campaign-my2811-recon-speeder-deployment-context', 'Activate Unit Here'),
        2136: ('campaign-my2816-children-of-earth-heat-wave', 'OK'),
        2140: ('campaign-my2817-advanced-subatomic-theory-breakthrough', 'OK'),
        2141: ('campaign-my2817-advanced-subatomic-theory-research-chooser', 'Applied Relativity'),
        2162: ('campaign-my2826-applied-relativity-breakthrough', 'OK'),
        2163: ('campaign-my2826-applied-relativity-research-chooser', 'Advanced Ecological Engineering'),
        2169: ('campaign-my2828-hive-supercollider-authorization', 'OK'),
        2175: ('campaign-my2830-hive-secrets-of-alpha-centauri', 'OK'),
        2177: ('campaign-my2830-hive-secrets-of-alpha-centauri-acknowledged', 'OK'),
        2186: ('campaign-my2833-hive-secrets-of-creation', 'OK'),
        2202: ('campaign-my2840-advanced-ecological-engineering-breakthrough', 'OK'),
        2203: ('campaign-my2840-advanced-ecological-engineering-research-chooser', 'Progenitor Psych'),
        2214: ('campaign-my2843-hive-secrets-of-the-manifolds', 'OK'),
        2218: ('campaign-my2844-hive-supercollider-completion', 'OK'),
        2232: ('campaign-my2850-third-hercules-perihelion-receded', 'OK'),
        2251: ('campaign-my2858-progenitor-psych-breakthrough', 'OK'),
        2252: ('campaign-my2858-progenitor-psych-research-chooser', 'Organic Superlubricant'),
        2279: ('campaign-my2870-manufacturing-warrens-epidemic', 'OK'),
    }
    for path in sorted((directory / FOLLOW_ON_DIRECTORY).glob('*.json')):
        source = path.relative_to(directory)
        document = route_document(path, 'provenance')
        notice_controls = {}
        if supplemental := additional_notice_layouts(directory, source, document):
            for entry in supplemental_notice_locations(source, supplemental):
                if entry['label'] == 'OK' and entry['role'] == 'button' and 'pre-action' in entry['frame_purposes']:
                    notice_controls[entry['original_action_index']] = {
                        field: entry[field] for field in ('source', 'pointer', 'viewport_sha256')
                    }
                if 'rectangle' in kinds:
                    yield entry
        for entry in chain(t1150_riot_locations(directory, source, document), sunspot_pre_action_locations(source, document),
                           t1190_commlink_toggle_locations(source, document)):
            if entry['originally_activated']:
                notice_controls[entry['original_action_index']] = {
                    field: entry[field] for field in ('source', 'pointer', 'viewport_sha256', 'label')
                }
            if 'rectangle' in kinds:
                yield entry
        for entry in measured_save_confirmation(directory, source, document):
            if entry['label'] == 'OK' and entry['role'] == 'button':
                notice_controls[entry['original_action_index']] = {
                    field: entry[field] for field in ('source', 'pointer', 'viewport_sha256')
                }
            if 'rectangle' in kinds:
                yield entry
        yield from historical_hercules_locations(source, document, kinds)
        yield from recovery_riot_locations(source, document, kinds)
        selected_project = document.get('audit', {}).get('selected_original_entry', {}).get('option')
        stage_lookup = {}
        for index, stage in enumerate(document['route']):
            stage_path = ('route', index)
            stage_lookup[stage['id']] = (stage_path, stage)
            yield from stage_locations(source, document, stage_path, stage, kinds)
            metadata = stage_metadata(source, stage_path, stage)
            if 'social_witness' in stage:
                yield from social_allocation_locations(stage, stage_path, metadata,
                                                       document['coordinates']['viewport_size'], kinds)
            if 'rectangle' in kinds:
                viewport = document['coordinates']['viewport_size']
                yield from workshop_locations(stage, stage_path, metadata, viewport)
                yield from terraform_separator_locations(stage, stage_path, metadata, viewport)
                yield from hovertank_title_location(document, stage, metadata, viewport)
                if 'native_widgets' in stage:
                    yield from registered_widget_locations(stage, stage_path, metadata,
                                                           document['coordinates']['viewport_size'])
                if map_widget := stage.get('world_map_hit_area'):
                    yield rectangle(metadata, (*stage_path, 'world_map_hit_area', 'native_hit_area'),
                                    'World Map hit area', map_widget['native_hit_area'],
                                    viewport_size=document['coordinates']['viewport_size'],
                                    geometry_source='original-native-widget')
                for position, widget in enumerate(stage.get('native_widget_projections', ())):
                    space = widget['coordinate_space']
                    entry = dict(metadata, pointer=pointer((*stage_path, 'native_widget_projections', position, 'bounds')),
                                 kind='rectangle', space=space, label=widget['label'], bounds=widget['bounds'],
                                 geometry_source='original-native-widget',
                                 source_receipt_sha256=widget['source_receipt_sha256'])
                    if space == VIEWPORT_SPACE:
                        entry['viewport_size'] = document['coordinates']['viewport_size']
                    flags = {key: widget[key] for key in ('local_visible', 'subtree_visible', 'selected', 'focused')
                             if key in widget}
                    if flags:
                        entry['element_state'] = flags
                    yield entry
            if 'point' in kinds:
                if camera := stage.get('native_camera'):
                    yield from camera_points(camera, (*stage_path, 'native_camera'), metadata)
                if market := stage.get('market_witness'):
                    for position, city in enumerate(market['original_installed_headquarters']):
                        yield dict(metadata, pointer=pointer((*stage_path, 'market_witness',
                                                              'original_installed_headquarters', position, 'tile')),
                                   kind='point', space=MAP_TILE, label=f"{city['name']} Headquarters",
                                   point=city['tile'], source_receipt_sha256=stage['source']['market-campaign_sha256'],
                                   actor={'kind': 'base', 'owner_slot': city['owner'],
                                          'native_slot': city['native_base_slot']})
                if speeder := stage.get('recon_speeder_home', stage.get('recon_speeder')):
                    yield dict(metadata, pointer=pointer((*stage_path, 'recon_speeder_home' if 'recon_speeder_home' in stage else 'recon_speeder')),
                               fields=['x', 'y'],
                               kind='point', space=MAP_TILE, label=speeder['prototype_name'],
                               point=[speeder['x'], speeder['y']], home_base_id=speeder['home_base_id'],
                               actor={'kind': 'unit', 'owner_slot': speeder['owner'], 'native_slot': speeder['runtime_id']})
                for field in ('recon_speeders', 'fungicidal_formers', 'probe_home_witness'):
                    for position, unit in enumerate(stage.get(field, ())):
                        yield dict(metadata, pointer=pointer((*stage_path, field, position)), fields=['x', 'y'],
                                   kind='point', space=MAP_TILE, label=unit['prototype_name'],
                                   point=[unit['x'], unit['y']], home_base_id=unit['home_base_id'],
                                   actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})
                if mouse := stage.get('secondary_mouse'):
                    position = dict(metadata, pointer=pointer((*stage_path, 'secondary_mouse', 'viewport_point')),
                                    kind='point', space=VIEWPORT_SPACE, label='Map context menu',
                                    point=mouse['viewport_point'], viewport_size=document['coordinates']['viewport_size'])
                    if receipt := stage['source'].get('secondary-mouse_sha256'):
                        position['source_receipt_sha256'] = receipt
                    yield position
                if center := stage.get('site_canvas_center'):
                    yield dict(metadata, pointer=pointer((*stage_path, 'site_canvas_center')), kind='point',
                               space=VIEWPORT_SPACE, label='Terrain work site projection', point=center,
                               viewport_size=document['coordinates']['viewport_size'],
                               geometry_source='original-native-map-projection')
                for i, projected in enumerate(stage.get('pair_canvas_centers', ())):
                    yield dict(metadata, pointer=pointer((*stage_path, 'pair_canvas_centers', i, 'site_canvas_center')),
                               kind='point', space=VIEWPORT_SPACE, label='Terrain work site projection',
                               point=projected['site_canvas_center'], native_tile=projected['tile'],
                               viewport_size=document['coordinates']['viewport_size'],
                               geometry_source='original-native-map-projection')
                if builders := stage.get('original_builders'):
                    builder_metadata = dict(metadata)
                    source_fields = stage['source']
                    if receipt := (source_fields.get('original-builders_sha256') or source_fields.get('survey_pod_audit_sha256')
                                   or source_fields.get('original_events_audit_sha256') or source_fields.get('hail_site_sha256')):
                        builder_metadata['source_receipt_sha256'] = receipt
                    for i, record in enumerate(builders['current_original_cities']):
                        city = record['city']
                        yield dict(builder_metadata, pointer=pointer((*stage_path, 'original_builders', 'current_original_cities',
                                                             i, 'city')), kind='point', fields=['x', 'y'], space=MAP_TILE,
                                   label=record['city_name'], point=[city['x'], city['y']],
                                   production_project=city['project_id'], production_minerals=city['raw_minerals'],
                                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
                for field in ('fungicidal_former', 'recon_tank'):
                    if unit := stage.get(field):
                        yield dict(metadata, pointer=pointer((*stage_path, field)), fields=['x', 'y'],
                                   kind='point', space=MAP_TILE, label=unit['prototype_name'],
                                   point=[unit['x'], unit['y']], home_base_id=unit['home_base_id'],
                                   actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})
                if survey := stage.get('fungus_survey'):
                    for position, (distance, tile) in enumerate(survey['nearest_fungus']):
                        yield dict(metadata, pointer=pointer((*stage_path, 'fungus_survey', 'nearest_fungus', position, 1)),
                                   kind='point', space=MAP_TILE, label='Nearest surveyed fungus', fields=['x', 'y'],
                                   point=[tile['x'], tile['y']], territory_owner_slot=tile['territory_owner_slot'],
                                   distance=distance)
                for position, city in enumerate(stage.get('city_population_changes', ())):
                    yield dict(metadata, pointer=pointer((*stage_path, 'city_population_changes', position, 'tile')),
                               kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                               population_before=city['population_before'], population_after=city['population_after'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['native_slot']})
                for position, city in enumerate(stage.get('city_context', ())):
                    base, prior = city['native_base'], city['previous_settled_base']
                    yield dict(metadata, pointer=pointer((*stage_path, 'city_context', position, 'native_base')),
                               kind='point', space=MAP_TILE, label=city['original_name'], fields=['x', 'y'],
                               point=[base['x'], base['y']], population_before=prior['population'],
                               population_after=base['population'], actor={'kind': 'base', 'owner_slot': base['owner'],
                                                                           'native_slot': base['runtime_id']})
                for field, name in (('project_registry', 'project_name'), ('secret_project', 'native_name')):
                    if project := stage.get(field):
                        for position, queue in enumerate(project['project_city_queues']):
                            installed_here = project['project_location_slot'] == queue['base_slot']
                            label = project[name] if installed_here else f"{project[name]} production"
                            yield dict(metadata, pointer=pointer((*stage_path, field, 'project_city_queues', position, 'tile')),
                                       kind='point', space=MAP_TILE, label=label, point=queue['tile'],
                                       project_location_slot=project['project_location_slot'],
                                       production_project=queue['project'], production_minerals=queue['minerals'],
                                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
                indexed_facilities = set()
                if readback := stage.get('project_readback'):
                    queue_receipt = stage['source'].get('living-refinery-and-aerospace_sha256')
                    for location in project_readback_locations(readback, stage_path, metadata, selected_project,
                                                               queue_receipt=queue_receipt):
                        if facility_id := location.get('facility_id'):
                            indexed_facilities.add((location['actor']['native_slot'], facility_id))
                        yield location
                if project := stage.get('named_project_readback'):
                    sources = stage['source']
                    receipt = (sources.get('theory_of_everything_sha256') or sources.get('space_elevator_project_sha256')
                               or sources.get('ascetic-virtues_sha256') or sources['named-project_sha256'])
                    yield from named_project_locations(project, stage_path, dict(metadata, source_receipt_sha256=receipt))
                for position, city in enumerate(stage.get('original_city_names', ())):
                    yield dict(metadata, pointer=pointer((*stage_path, 'original_city_names', position, 'tile')),
                               kind='point', space=MAP_TILE, label=city['original_name'], point=city['tile'],
                               source_receipt_sha256=stage['source']['native-city-names_sha256'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['native_slot']})
                if city := stage.get('city_witness'):
                    city_path = (*stage_path, 'city_witness')
                    if 'installed_facility_ids' in city:
                        yield from city_facility_locations(city, city_path, metadata, indexed_facilities)
                    else:
                        base = city['base']
                        yield dict(metadata, pointer=pointer((*city_path, 'base')), kind='point', fields=['x', 'y'],
                                   space=MAP_TILE, label='Original city reading', point=[base['x'], base['y']],
                                   actor={'kind': 'base', 'owner_slot': base['owner'], 'native_slot': base['runtime_id']})
                for position, city in enumerate(stage.get('city_facility_witnesses', ())):
                    receipts = stage['source']
                    receipt = receipts.get('facility_comparison_sha256') or receipts['facility_stability_sha256']
                    facility_metadata = dict(metadata, city_name=city['city_name'], source_receipt_sha256=receipt)
                    yield from city_facility_locations(city, (*stage_path, 'city_facility_witnesses', position),
                                                       facility_metadata)
                if budget := stage.get('budget_witness'):
                    city = budget['native_city']
                    yield dict(metadata, pointer=pointer((*stage_path, 'budget_witness', 'city_budget', 'tile')),
                               kind='point', space=MAP_TILE, label='Energy Banks city', point=budget['city_budget']['tile'],
                               source_receipt_sha256=stage['source']['budget_audit_sha256'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
                if tile := stage.get('newly_worked_tile'):
                    stem = (*stage_path, 'newly_worked_tile')
                    yield dict(metadata, pointer=pointer((*stem, 'tile')), kind='point', space=MAP_TILE,
                               label='Newly worked city tile', point=tile['tile'], worked_tile_bit=tile['bit'],
                               terrain_pointer=pointer((*stem, 'terrain')),
                               source_receipt_sha256=stage['source']['worked_tiles_sha256'])
                for field in ('intake_witness', 'dust_cloud'):
                    if intake := stage.get(field):
                        for position, city in enumerate(intake['city_stored_intakes']):
                            yield dict(metadata, pointer=pointer((*stage_path, field, 'city_stored_intakes', position, 'tile')),
                                       kind='point', space=MAP_TILE, label='Stored city intake', point=city['tile'],
                                       intake=city['intake'], actor={'kind': 'base', 'owner_slot': city['owner'],
                                                                    'native_slot': city['slot']})
                scoped_metadata = dict(metadata)
                tile_label = 'Deployment tile'
                for receipt_key, label in (('hail_audit_sha256', 'Observed Solar Collector loss'),
                                           ('hercules_audit_sha256', 'Observed perihelion tile')):
                    if receipt := stage['source'].get(receipt_key):
                        scoped_metadata['source_receipt_sha256'] = receipt
                        tile_label = label
                        break
                for field, label in (('expansion_tiles', 'Colony route tile'), ('scoped_tiles', tile_label)):
                    tile_metadata = scoped_metadata if field == 'scoped_tiles' else metadata
                    for position, tile in enumerate(stage.get(field, ())):
                        yield dict(tile_metadata, pointer=pointer((*stage_path, field, position)), kind='point',
                                   fields=['x', 'y'], space=MAP_TILE, label=label, point=[tile['x'], tile['y']],
                                   visibility_mask=tile['visibility_mask'], occupant_slot=tile['occupant_slot'],
                                   territory_owner_slot=tile['territory_owner_slot'])
                for position, tile in enumerate(stage.get('pact_tiles', ())):
                    yield dict(metadata, pointer=pointer((*stage_path, 'pact_tiles', position)), kind='point',
                               space=MAP_TILE, label='Pact relocation tile', fields=[1, 2], point=tile[1:3])
                for field, label in (('road_target', 'Road target'), ('solar_target', 'Solar Collector target')):
                    if field in stage:
                        yield dict(metadata, pointer=pointer((*stage_path, field)), fields=[1, 2],
                                   kind='point', space=MAP_TILE, label=label, point=stage[field][1:3])
        late_campaign = source.stem in ('citizen-gaian-my3231', 'citizen-gaian-my3251',
                                        'citizen-gaian-my3271', 'citizen-gaian-my3291')
        if late_campaign:
            yield from late_orbital_locations(source, document, stage_lookup, kinds)
            if 'point' in kinds and 'storm' in document['audit']:
                yield from storm_intake_locations(source, document, stage_lookup)
        if 'point' in kinds:
            if source.stem == 'citizen-gaian-my3261':
                yield from t1160_production_locations(source, document, stage_lookup)
            if source.stem == 'citizen-gaian-my3271':
                yield from t1170_production_locations(source, document, stage_lookup)
            if source.stem in ('citizen-gaian-my3281', 'citizen-gaian-my3291', 'citizen-gaian-my3301'):
                yield from late_trance_production_locations(source, document, stage_lookup)
            if source.stem == 'citizen-gaian-my3301':
                yield from t1200_oak_rollover_witnesses(source, document, stage_lookup)
            if source.stem == 'citizen-gaian-my3241':
                yield from oak_collapse_locations(source, document, stage_lookup)
                yield from morgan_queue_locations(source, document, stage_lookup)
                yield creche_protest_location(source, document, stage_lookup)
            yield from environmental_change_locations(source, document, stage_lookup)
            yield from haze_city_locations(source, document, stage_lookup)
            yield from hive_census_locations(source, document, stage_lookup)
            yield from survey_pod_facility_locations(source, document, stage_lookup)
            yield from population_boundary_locations(source, document, stage_lookup)
            yield from theory_queue_locations(source, document, stage_lookup)
            yield from original_event_queue_locations(source, document, stage_lookup)
            yield from named_project_queue_locations(source, document, stage_lookup)
            yield from hail_radius_locations(source, document, stage_lookup)
            yield from asteroid_boundary_locations(source, document, stage_lookup)
            yield from dust_intake_locations(source, document, stage_lookup)
            yield from capital_nutrient_locations(source, document, stage_lookup)
            yield from keyboard_movement_locations(source, document, stage_lookup)
            yield from worked_city_locations(source, document, stage_lookup)
            yield from original_city_phase_locations(source, document, stage_lookup)
            if 'recovered_input' in document:
                yield recovered_input_location(source, document, stage_lookup)
            if document.get('audit', {}).get('epidemic', {}).get('strict_refusals'):
                yield from epidemic_audit_locations(source, document, stage_lookup)
            yield from campaign_save_and_budget_inputs(source, document, stage_lookup)
            transports = {witness['before']: witness for witness in document.get('journal_transport_witnesses', ())}
            linked_inputs = {link['index']: link for link in document.get('input_control_links', ())}
            transitions = {link['index']: link for link in document.get('transition_inputs', ())}
            research = document.get('audit', {}).get('research', {})
            audit = document.get('audit', {})
            seam = audit.get('seam_input', {})
            extension = audit.get('same_year_extension')
            original_late_audit = audit if late_campaign or source.stem in (
                'citizen-gaian-my3241', 'citizen-gaian-my3261', 'citizen-gaian-my3281', 'citizen-gaian-my3301') else {}
            orbital_inputs = {item['input']['index']: (i, item)
                              for i, item in enumerate(audit.get('orbital', ()) if late_campaign else ())}
            click_frames = {item['index']: item['before_frame']['sha256']
                            for item in original_late_audit.get('click_frames', ())}
            driver_receipts = {item['journal_index']: item['sha256']
                               for item in original_late_audit.get('transport', ())}
            sidecar_inputs = {}
            if extension:
                from state_trace.habitation_dome_availability import original_locations as extension_locations

                sidecar_inputs = {r['original_action_index']: r for r in extension_locations(directory, ('point',))
                                  if r.get('original_action_index') in extension['original_input_indices']}
            for index, action in enumerate(document['original_inputs']):
                if 'point' not in action:
                    continue
                target = inputs.get(action['index'])
                if link := linked_inputs.get(action['index']):
                    metadata, label = linked_route_input(source, stage_lookup, link)
                    if (witness := transports.get(link['stage'])) and witness['point'] == action['point']:
                        metadata.update(after_checkpoint=witness['after'], source_receipt_sha256=witness['source']['sha256'])
                elif orbital := orbital_inputs.get(action['index']):
                    metadata, label = orbital_notice_input(source, stage_lookup, *orbital)
                elif transition := transitions.get(action['index']):
                    stage_path, stage = stage_lookup[transition['before']]
                    label = 'Original pointer input'
                    metadata = stage_metadata(source, stage_path, stage)
                    metadata.update(transition_role=transition['role'], after_checkpoint=transition['after'])
                elif action['index'] == seam.get('index'):
                    metadata, label = save_seam_input(source, stage_lookup, seam)
                elif action == research.get('selection_input'):
                    stage_path, stage = stage_lookup[research['selection_stage']]
                    label = 'Original research selection'
                    metadata = stage_metadata(source, stage_path, stage)
                    metadata['source_receipt_sha256'] = research['source_sha256']
                elif target is None:
                    label = 'Original pointer input'
                    metadata = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                                    case=source.stem, observation_mode='one-consecutive-original-campaign',
                                    checkpoint=f"input-{action['index']}", checkpoint_pointer=pointer(('original_inputs', index)))
                else:
                    checkpoint, label = target
                    stage_path, stage = stage_lookup[checkpoint]
                    metadata = stage_metadata(source, stage_path, stage)
                    if action['action'] == 'secondary-click' and (prior := stage.get('secondary_source')):
                        metadata['viewport_sha256'] = prior['source_frame_sha256']
                if related := sidecar_inputs.get(action['index']):
                    if (related['point'], related['source_receipt_sha256']) != (action['point'], extension['source']['sha256']):
                        raise ValueError('Original input differs from its verified same-year sidecar')
                    metadata.update(viewport_sha256=related['viewport_sha256'],
                                    source_receipt_sha256=related['source_receipt_sha256'],
                                    related_input={k: related[k] for k in ('source', 'case', 'pointer')})
                    label = related['label']
                if supplemental_control := notice_controls.get(action['index']):
                    known_frame = click_frames.get(action['index'], metadata.get('viewport_sha256'))
                    if supplemental_control['viewport_sha256'] != known_frame:
                        raise ValueError('Supplemental original control frame differs from the original action')
                    metadata['related_control'] = {field: supplemental_control[field]
                                                   for field in ('source', 'pointer', 'viewport_sha256')}
                    label = supplemental_control.get('label', label)
                if receipt := driver_receipts.get(action['index']):
                    metadata['transport_receipt_sha256'] = receipt
                if before_frame := click_frames.get(action['index']):
                    prior_frame = metadata.get('viewport_sha256')
                    if prior_frame and prior_frame != before_frame:
                        metadata.setdefault('control_viewport_sha256', prior_frame)
                    metadata['viewport_sha256'] = before_frame
                if 'native_year' in action:
                    metadata['native_year'] = action['native_year']
                yield dict(metadata, pointer=pointer(('original_inputs', index, 'point')),
                           kind='point', space=VIEWPORT_SPACE, label=label, point=action['point'],
                           viewport_size=document['coordinates']['viewport_size'])



def recovered_campaign_locations(directory, kinds=('rectangle',)):
    source = RECOVERED_CAMPAIGN_SOURCE
    path = directory / source
    if not path.is_file():
        return
    raw = path.read_bytes()
    document = json.loads(raw)
    provenance = document['provenance']
    viewport = document['coordinates']['viewport_size']
    if (document['version'] != 1 or document['mode'] != 'original campaign with authenticated restart'
            or provenance['executable_sha256'] != EXECUTABLE or viewport != [1024, 768]):
        raise ValueError(f'Unsupported original campaign location schema at {source.name}')
    common = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                  case=source.stem, observation_mode=document['mode'])
    audit = document['audit']
    save = audit['save_game']
    save_bounds = ('audit', 'save_game', 'original_controls')
    ok, = [index for index, control in enumerate(save['original_controls']) if control['id'] == 'ok']
    controls = {}
    geometry = json.loads((directory / RECOVERED_CAMPAIGN_GEOMETRY).read_bytes())
    if (geometry['version'], geometry['case'], geometry['campaign_sha256']) != (1, source.stem, sha256(raw).hexdigest()):
        raise ValueError('Measured original geometry belongs to a different campaign')
    for i, stage in enumerate(geometry['research_paint']):
        meta = dict(common, source=RECOVERED_CAMPAIGN_GEOMETRY.as_posix(), original_epoch=stage['epoch'],
                    checkpoint=stage['checkpoint'], original_action_index=stage['input_index'],
                    viewport_sha256=stage['frame_sha256'])
        for j, element in enumerate(stage['paint']):
            record = rectangle(meta, ('research_paint', i, 'paint', j, 'bounds'), element['label'], element['bounds'],
                               viewport_size=viewport, role=element['role'], measurement=element['measurement'],
                               crop_rgb_sha256=element['crop_rgb_sha256'])
            if element['id'] == stage['activated_control']:
                controls[stage['epoch'], stage['input_index']] = record
            if 'rectangle' in kinds:
                yield record
    matches = {(r['epoch'], r['input_index']): r for r in geometry['actual_control_matches']}
    notice_controls = {}
    for i, notice in enumerate(audit['recovery_notices']):
        ok_index, = [j for j, item in enumerate(notice['paint']) if item['id'] == 'ok']
        notice_controls[notice['id']] = (pointer(('audit', 'recovery_notices', i, 'paint', ok_index, 'bounds')),
                                         notice.get('original_frame_sha256') or notice['current_frame_sha256'])
    for i, stage in enumerate(document['route']):
        for entry in stage_locations(source, document, ('route', i), stage, kinds):
            yield dict(entry, observation_mode=document['mode'], original_epoch=stage['epoch'],
                       source_receipt_sha256=stage['source']['checkpoint_sha256'])
    if 'rectangle' in kinds:
        for i, load in enumerate(audit['seam']['loads']):
            for geometry, frame, name in (('original_load_controls', 'original_load_selector', 'load-selector'),
                                          ('original_summary_controls', 'original_load_summary', 'load-summary')):
                metadata = dict(common, original_epoch=load['epoch'], checkpoint=name,
                                viewport_sha256=load[frame]['sha256'], source_receipt_sha256=load['receipt']['sha256'])
                for j, element in enumerate(load[geometry]):
                    yield rectangle(metadata, ('audit', 'seam', 'loads', i, geometry, j, 'bounds'),
                                    element['label'], element['bounds'], viewport_size=viewport,
                                    role=element['role'], measurement=element['measurement'])
        for i, notice in enumerate(audit['recovery_notices']):
            frame = notice.get('original_frame_sha256') or notice['current_frame_sha256']
            metadata = dict(common, original_epoch=notice['epoch'], checkpoint=notice['id'], viewport_sha256=frame,
                            source_receipt_sha256=notice['source']['sha256'])
            for j, element in enumerate(notice['paint']):
                yield rectangle(metadata, ('audit', 'recovery_notices', i, 'paint', j, 'bounds'),
                                element['label'], element['bounds'], viewport_size=viewport)
        metadata = dict(common, original_epoch=save['epoch'], checkpoint='save-name-verified',
                        viewport_sha256=save['original_named_frame']['sha256'],
                        source_receipt_sha256=save['receipt']['sha256'])
        for i, element in enumerate(save['original_controls']):
            yield rectangle(metadata, (*save_bounds, i, 'bounds'), element['label'], element['bounds'],
                            viewport_size=viewport, role=element['role'], measurement=element['measurement'])
    if 'point' in kinds:
        for i, action in enumerate(document['original_inputs']):
            if 'point' not in action:
                continue
            epoch, index = action['epoch'], action['index']
            metadata = dict(common, original_epoch=epoch, checkpoint=f'{epoch}:input-{index}',
                            original_action_index=index, native_year=action.get('native_year', action.get('year')),
                            source_receipt_sha256=audit['journal_sources'][epoch]['sha256'])
            label = 'Turn Complete' if action['action'] == 'turn-complete' else 'Original pointer input'
            if before := action.get('before_frame'):
                metadata['viewport_sha256'] = before['sha256']
            if control := controls.get((epoch, index)):
                if metadata['viewport_sha256'] != control['viewport_sha256']:
                    raise ValueError('Measured original research control frame differs')
                label = control['label']
                metadata['related_control'] = {key: control[key] for key in ('source', 'pointer', 'viewport_sha256')}
            if matched := matches.get((epoch, index)):
                if matched['checkpoint'] == 'save-name-verified':
                    label = 'Save confirmation'
                    control_path = pointer((*save_bounds, ok, 'bounds'))
                    named_frame = save['original_named_frame']['sha256']
                    metadata['transport_receipt_sha256'] = save['save_transport']['sha256']
                else:
                    label = 'Hercules announcement OK'
                    control_path, named_frame = notice_controls[matched['checkpoint']]
                if (metadata['viewport_sha256'], named_frame) != (matched['actual_before_frame_sha256'],
                                                                 matched['named_frame_sha256']):
                    raise ValueError('Matched original control crop source frames differ')
                metadata.update(control_pointer=control_path, control_viewport_sha256=named_frame,
                                control_measurement_frame_sha256=metadata['viewport_sha256'],
                                control_region_rgb_sha256=matched['matched_rgb_regions'][matched['activated_control']])
            yield dict(metadata, pointer=pointer(('original_inputs', i, 'point')), kind='point',
                       space=VIEWPORT_SPACE, label=label, point=action['point'], viewport_size=viewport)
        (notice_index, nessus), = [(i, notice) for i, notice in enumerate(audit['recovery_notices']) if notice['id'] == 'nessus']
        yield dict(common, original_epoch=nessus['epoch'], checkpoint='nessus', kind='point', space=MAP_TILE,
                   pointer=pointer(('audit', 'recovery_notices', notice_index, 'original_tile')), label=nessus['original_city_name'],
                   point=nessus['original_tile'], source_receipt_sha256=nessus['source']['sha256'],
                   actor={'kind': 'base', 'owner_slot': nessus['prior_queue']['owner'], 'native_slot': nessus['native_slot']})



def oak_production_location(metadata, path, checkpoint, city, frame, receipt, native_turn, modal):
    return dict(metadata, checkpoint=checkpoint, pointer=pointer(path), kind='point', space=MAP_TILE,
                label='Oak Workshop design production', point=city['tile'], viewport_sha256=frame,
                source_receipt_sha256=receipt, native_turn=native_turn, modal=modal,
                production_project=city['project'], production_minerals=city['minerals'],
                actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['base_slot']})


def same_year_view_locations(geometry, source_key, actions, metadata, kinds, viewport):
    original_actions = {row['index']: row for row in actions}
    root = (source_key,) if isinstance(source_key, str) else source_key
    for i, stage in enumerate(geometry['original_views']):
        ordinal, point = stage['action_index'], stage['input_point']
        if point != original_actions[ordinal]['point']:
            raise ValueError('Measured location differs from the original same-year action')
        meta = dict(metadata, checkpoint=stage['id'], original_action_index=ordinal,
                    source_receipt_sha256=stage['source_receipt_sha256'])
        for j, element in enumerate(stage['paint']):
            path = (*root, 'original_views', i, 'paint', j, 'bounds')
            named = stage['measured_frame_sha256']
            if 'rectangle' in kinds:
                fields = {k: element[k] for k in ('role', 'value', 'owner_slot') if k in element}
                if 'selected' in element:
                    fields['element_state'] = {'selected': element['selected']}
                yield rectangle(dict(meta, viewport_sha256=named), path, element['label'], element['bounds'],
                                viewport_size=viewport, **fields)
            if 'point' in kinds and element['id'] == stage['activated_control']:
                x, y = point
                x0, y0, x1, y1 = element['bounds']
                if not (x0 <= x < x1 and y0 <= y < y1):
                    raise ValueError('Original same-year input falls outside its observed control')
                actual = stage['actual_frame_sha256']
                yield dict(meta, pointer=pointer((*root, 'original_views', i, 'input_point')),
                           kind='point', space=VIEWPORT_SPACE, label=element['label'], point=point,
                           viewport_size=viewport, viewport_sha256=actual, control_pointer=pointer(path),
                           control_viewport_sha256=named, control_measurement_frame_sha256=actual,
                           control_region_rgb_sha256=stage['control_crop_rgb_sha256'])


def same_year_network_node_locations(document, geometry, metadata, kinds, viewport):
    audit = document['audit']
    source = next(episode for episode in audit['episodes'] if episode['source']['sha256'] == geometry['receipt_sha256'])
    measured = source['measurement']
    if (geometry['terminal'], geometry['native_capital']) != (measured['terminal_original_world_sha256'], measured['capital']):
        raise ValueError('Network Node returned-map location differs from the original same-year receipt')
    yield from same_year_view_locations(geometry, 'same_year_node', audit['same_year_network_node_actions'],
                                        metadata, kinds, viewport)
    if 'point' in kinds:
        capital = geometry['native_capital']
        yield dict(metadata, checkpoint='returned-map', source_receipt_sha256=geometry['terminal'],
                   viewport_sha256=geometry['terminal_frame'], kind='point', space=MAP_TILE,
                   pointer=pointer(('same_year_node', 'native_capital', 'tile')), label=capital['name'],
                   point=capital['tile'], actor={'kind': 'base', 'owner_slot': capital['owner'], 'native_slot': capital['slot']})


def interlude_and_fungus_locations(audit, metadata, kinds, viewport):
    indexed = {event['source_id']: (index, event) for index, event in enumerate(audit['episodes'])}
    book = 'campaign-my3447-recovered-book-of-planet-interlude-'
    index, story = indexed[f'{book}story.measurement-and-input']
    transport_index, transport = indexed[f'{book}physical-click-transport']
    story_witness, actual = story['measurement'], transport['measurement']
    frame, wait_frame = story_witness['body_and_wait_frames']
    point = actual['original_game_action']
    x, y = point
    x0, y0, x1, y1 = story_witness['verified_story_body_bounds']
    if (frame['sha256'] != wait_frame['sha256'] or actual['transport_exit_code'] != 0
            or point != story_witness['next_genuine_physical_gameplay_click']
            or not (x0 <= x < x1 and y0 <= y < y1)):
        raise ValueError('Original interlude body and physical story transport differ')
    context = dict(metadata, checkpoint=story['source_id'], viewport_sha256=frame['sha256'],
                   native_year=story['year'], source_receipt_sha256=story['source']['sha256'])
    if 'rectangle' in kinds:
        for j, element in enumerate(story['paint']):
            yield rectangle(context, ('audit', 'episodes', index, 'paint', j, 'bounds'),
                            element['label'], element['bounds'], viewport_size=viewport)
    if 'point' in kinds:
        yield dict(context, pointer=pointer(('audit', 'episodes', transport_index, 'measurement', 'original_game_action')),
                   kind='point', space=VIEWPORT_SPACE, label='Original story dismissal', point=point,
                   viewport_size=viewport, transport_receipt_sha256=transport['source']['sha256'])
        stage, fungus = indexed['campaign-my3447-recovered-oak-fungus-destroys-farm.measured-control']
        evidence = fungus['measurement']
        city = evidence['native_city']
        tile_rows = evidence['native_tile_rows']
        old, new = tile_rows[0][9], tile_rows[-1][9]
        native = dict(metadata, checkpoint=fungus['source_id'], native_turn=evidence['native_turn'],
                      source_receipt_sha256=fungus['source']['sha256'], kind='point', space=MAP_TILE)
        location = ('audit', 'episodes', stage, 'measurement')
        yield dict(native, pointer=pointer((*location, 'native_city', 'tile')), label=city['name'],
                   point=city['tile'], actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
        yield dict(native, pointer=pointer((*location, 'observed_terrain_tile')), label='Observed farm-to-fungus tile',
                   point=evidence['observed_terrain_tile'], changed_item_mask=old ^ new,
                   removed_item_mask=old & ~new, added_item_mask=new & ~old)


def pre_graviton_locations(document, geometry, metadata, kinds, viewport):
    audit = document['audit']
    episode = next(e for e in audit['episodes'] if e['source']['sha256'] == geometry['receipt_sha256'])
    if geometry['terminal'] != episode['measurement']['terminal_original_world_sha256']:
        raise ValueError('Measured Workshop baseline differs from its original return receipt')
    key = 'before_graviton_workshop'
    yield from same_year_view_locations(geometry, key, audit['same_year_pre_graviton_actions'], metadata, kinds, viewport)
    if 'rectangle' in kinds:
        chassis = geometry['chassis_view']
        context = dict(metadata, checkpoint='pre-graviton-chassis-picker', viewport_sha256=chassis['frame'],
                       source_receipt_sha256=chassis['source'])
        for i, element in enumerate(chassis['paint']):
            yield rectangle(context, (key, 'chassis_view', 'paint', i, 'bounds'), element['label'], element['bounds'],
                            viewport_size=viewport, role=element['role'])


def nessus_report_locations(document, geometry, metadata, kinds, viewport, linked_actions):
    audit = document['audit']
    episodes = {e['source']['sha256']: e['measurement'] for e in audit['episodes']}
    actions = {a['index']: a for a in document['original_inputs']}
    for i, report in enumerate(geometry['original_nessus_reports']):
        witness = episodes[report['receipt_sha256']]
        if report['terminal'] != witness['terminal_original_world_sha256']:
            raise ValueError('Measured Satellite Summary differs from its original returned map')
        scope = dict(metadata, case=f"{metadata['case']}-nessus-{report['id']}")
        values = witness.get('original_actual_report_actions') or witness['actual_report_actions']
        for view in report['original_views']:
            number = view['action_index']
            if view['actual_frame_sha256'] != actions[number]['actual_frame']['sha256']:
                raise ValueError('Measured Satellite Summary differs from its original action frame')
            linked_actions.add(number)
        yield from same_year_view_locations(report, ('original_nessus_reports', i), values, scope, kinds, viewport)
    first = geometry['original_first_nessus_relaunch']
    witness = episodes[first['receipt_sha256']]['original_relaunch_notices'][0]
    view, = first['original_views']
    number = view['action_index']
    queue = first['pending_queue']
    if (view['source_receipt_sha256'] != witness['source']['sha256'] or first['city'] != witness['city']
            or view['actual_frame_sha256'] != actions[number]['actual_frame']['sha256']
            or queue != witness['observed_queues'][1]):
        raise ValueError('Measured first Nessus relaunch differs from its original notice or native queue')
    linked_actions.add(number)
    key = 'original_first_nessus_relaunch'
    yield from same_year_view_locations(first, key, [witness['original_action']], metadata, kinds, viewport)
    if 'point' in kinds:
        yield dict(metadata, checkpoint=view['id'], kind='point', space=MAP_TILE, label=first['city'], point=queue['tile'],
                   pointer=pointer((key, 'pending_queue', 'tile')), source_receipt_sha256=witness['world']['sha256'],
                   viewport_sha256=view['actual_frame_sha256'], production_project=queue['project'],
                   production_minerals=queue['minerals'], actor={'kind': 'base', 'owner_slot': queue['owner'],
                                                               'native_slot': queue['base_slot']})


def gravship_and_capital_locations(document, geometry, native_metadata, viewport_metadata, kinds, viewport):
    audit = document['audit']
    receipt = next(e for e in audit['episodes'] if e['source']['sha256'] == geometry['receipt_sha256'])
    original = receipt['measurement']
    bridge = audit['same_year_gravship_extension']
    if (geometry['original_post_queue_state_sha256'] != bridge['original_post_queue_state']['sha256']
            or geometry['capital_before_after'] != original['capital_before_after']):
        raise ValueError('Measured Gravship production route differs from the original native queue')
    key = 'same_year_gravship_and_capital'
    yield from same_year_view_locations(geometry, key, bridge['actions'], viewport_metadata, kinds, viewport)
    if 'point' not in kinds:
        return
    stages = {v['action_index']: v for v in geometry['original_views']}
    for i, (ordinal, native_source) in enumerate(((1754, 'original_live_first_checkpoint'),
                                                  (1759, 'actual_native_post_queue_map'))):
        queue, view = geometry['capital_before_after'][i], stages[ordinal]
        yield dict(viewport_metadata, kind='point', space=MAP_TILE, checkpoint=view['id'], label='Children of Earth',
                   point=queue['tile'], viewport_sha256=view['measured_frame_sha256'],
                   source_receipt_sha256=original[native_source]['sha256'],
                   pointer=pointer((key, 'capital_before_after', i, 'tile')),
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    i, home = next((i, e) for i, e in enumerate(audit['episodes']) if e['source_id'].endswith('scout-production-and-home'))
    measured = home['measurement']
    slot, repeated_slot = measured['direct_read_home_slots']
    actor = measured['initial_observed_actor']
    if slot != repeated_slot or measured['city_position'] != [actor['x'], actor['y']]:
        raise ValueError('Original Scout location or two home observations disagree')
    yield dict(native_metadata, kind='point', space=MAP_TILE, checkpoint=home['source_id'], label=actor['prototype_name'],
               point=measured['city_position'], fields=['x', 'y'], home_base_id=slot,
               pointer=pointer(('audit', 'episodes', i, 'measurement', 'initial_observed_actor')),
               source_receipt_sha256=home['source']['sha256'], viewport_sha256=measured['original_viewport_sources'][1]['sha256'],
               actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['runtime_id']},
               native_design_id=actor['prototype_id'])


def oak_gravship_locations(document, geometry, native_metadata, viewport_metadata, kinds, viewport):
    audit = document['audit']
    bridge = audit['same_year_oak_gravship_extension']
    events = audit['episodes']
    measured = next(e['measurement'] for e in events if e['source']['sha256'] == geometry['receipt_sha256'])
    if (geometry['post_queue_state_sha256'] != bridge['original_post_queue_state']['sha256']
            or geometry['oak_before_after'] != measured['actual_oak_queue_before_and_after']):
        raise ValueError('Measured Oak production differs from the original native queue')
    key = 'same_year_oak_gravship'
    yield from same_year_view_locations(geometry, key, bridge['actions'], viewport_metadata, kinds, viewport)
    if 'point' not in kinds:
        return
    views = {v['action_index']: v for v in geometry['original_views']}
    for i, (ordinal, source) in enumerate(((1838, 'original_pre_change_world'), (1841, 'settled_after_original_input'))):
        queue, view = geometry['oak_before_after'][i], views[ordinal]
        yield dict(viewport_metadata, kind='point', space=MAP_TILE, checkpoint=view['id'], label='Resplendent Oak',
                   point=queue['tile'], viewport_sha256=view['measured_frame_sha256'],
                   source_receipt_sha256=measured[source]['sha256'],
                   pointer=pointer((key, 'oak_before_after', i, 'tile')),
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    for i, episode in enumerate(events):
        row = episode['measurement']
        path = ('audit', 'episodes', i, 'measurement')
        if episode['source_id'].endswith('original-scout-home-with-changed-slot'):
            actor = row['original_actor']
            home, repeated = row['double_native_home']
            if home != repeated:
                raise ValueError('The two original Scout home reads disagree')
            final = document['route'][-1]
            yield dict(native_metadata, kind='point', space=MAP_TILE, checkpoint=episode['source_id'],
                       label=actor['prototype_name'], point=[actor['x'], actor['y']], fields=['x', 'y'], home_base_id=home,
                       pointer=pointer((*path, 'original_actor')), source_receipt_sha256=episode['source']['sha256'],
                       viewport_sha256=final['source']['frame_sha256'], native_design_id=actor['prototype_id'],
                       actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['runtime_id']})


def settled_gravship_city_locations(document, metadata):
    index, event = next((i, event) for i, event in enumerate(document['audit']['episodes'])
                        if event['source_id'].endswith('gravship-two-city-settled-production'))
    for i, (stage, sample) in enumerate(zip(document['route'], event['measurement']['samples'], strict=True)):
        source = stage['source']
        if sample['source']['sha256'] != source['checkpoint_sha256']:
            raise ValueError('Production sample differs from its original strict settlement')
        for field in ('children_of_earth_original_tile_sample', 'resplendent_oak_original_tile_sample'):
            queue = sample[field]['queue']
            yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                       label=field.removesuffix('_original_tile_sample').replace('_', ' ').title(), point=queue['tile'],
                       pointer=pointer(('audit', 'episodes', index, 'measurement', 'samples', i, field, 'queue', 'tile')),
                       source_receipt_sha256=source['checkpoint_sha256'], viewport_sha256=source['frame_sha256'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def sampled_gravship_threshold_locations(document, metadata):
    index, event = next((i, event) for i, event in enumerate(document['audit']['episodes'])
                        if event['source_id'].endswith(('prototyped-no-observed-actor', 'second-stock-reset-no-observed-actor')))
    for i, sample in enumerate(event['measurement']['actual_original_sources']):
        base_path = ('audit', 'episodes', index, 'measurement', 'actual_original_sources', i, 'original_gaian_queues')
        for j, queue in enumerate(sample['original_gaian_queues']):
            yield dict(metadata, checkpoint=sample['phase'], kind='point', space=MAP_TILE,
                       label=('Children of Earth', 'Resplendent Oak')[j], point=queue['tile'],
                       pointer=pointer((*base_path, j, 'tile')),
                       source_receipt_sha256=sample['original_snapshot']['sha256'],
                       viewport_sha256=sample['original_frame']['sha256'], native_turn=sample['native_turn'],
                       modal=sample['original_native_modal'], production_project=queue['project'],
                       production_minerals=queue['minerals'], prototype_flags=sample['prototype_registry_design']['flags'],
                       prototype_actor_count=len(sample['observed_gaian_actors_design75']),
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def book_story_locations(document, geometry, metadata, kinds, viewport):
    episodes = document['audit']['episodes']
    index, story = next((i, event) for i, event in enumerate(episodes) if 'physical_input' in event)
    witness = geometry['original_book_story_transport']
    physical = story['physical_input']
    if any(witness[k] != value for k, value in physical.items()):
        raise ValueError('Measured Book of Planet click differs from the original transport')
    body, = story['paint']
    body_path = ('audit', 'episodes', index, 'paint', 0, 'bounds')
    context = dict(metadata, checkpoint=story['source_id'], viewport_sha256=physical['original_story_frame_sha256'],
                   native_year=story['year'], source_receipt_sha256=story['source']['sha256'])
    if 'rectangle' in kinds:
        yield rectangle(context, body_path, body['label'], body['bounds'], viewport_size=viewport, role='text')
    if 'point' not in kinds:
        return
    x, y = physical['point']
    left, top, right, bottom = body['bounds']
    if not (left <= x < right and top <= y < bottom):
        raise ValueError('Original Book of Planet click falls outside the measured body')
    yield dict(context, pointer=pointer(('audit', 'episodes', index, 'physical_input', 'point')),
               kind='point', space=VIEWPORT_SPACE, label='Original story dismissal', point=[x, y], viewport_size=viewport,
               control_pointer=pointer(body_path), transport_receipt_sha256=physical['original_transport_sha256'],
               window_geometry_receipt_sha256=witness['original_transport_window_geometry_sha256'],
               preceding_original_action=physical['original_primary_preceding_action'],
               following_original_action=physical['original_primary_following_action'])

def empathy_story_and_project_locations(document, geometry, metadata, kinds, viewport):
    yield from book_story_locations(document, geometry, metadata, kinds, viewport)
    if 'point' not in kinds:
        return
    episodes = document['audit']['episodes']
    stages = {s['year']:s for s in document['route']}
    for i, event in enumerate(episodes):
        if 'hive-empath-guild-' not in event['source_id']:
            continue
        row = event['measurement']
        prior, pending, frame, *_ = row['original_sources']
        label = 'The Hive Empath Guild production'
        frame_digests = (stages[event['year'] - 1]['source']['frame_sha256'], frame['sha256'])
        for j, (queue, receipt, viewport_digest) in enumerate(zip(row['original_prior_and_pending_queues'],
                                                                (prior, pending), frame_digests, strict=True)):
            yield dict(metadata, checkpoint=event['source_id'], kind='point', space=MAP_TILE,
                       label=label, point=queue['tile'], viewport_sha256=viewport_digest,
                       source_receipt_sha256=receipt['sha256'], native_turn=row['native_pending_turn'],
                       pointer=pointer(('audit', 'episodes', i, 'measurement', 'original_prior_and_pending_queues', j, 'tile')),
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})

        if project := event.get('named_project_readback'):
            site = project['installed_at']['state']
            yield dict(metadata, checkpoint=event['source_id'], kind='point', space=MAP_TILE,
                       label=project['original_catalogue_label'], point=[site['x'], site['y']], fields=['x', 'y'],
                       viewport_sha256=frame['sha256'], source_receipt_sha256=row['original_sources'][-1]['sha256'],
                       pointer=pointer(('audit', 'episodes', i, 'named_project_readback', 'installed_at', 'state')),
                       installed_project=project['original_catalogue_id'], project_location_slot=site['runtime_id'],
                       actor={'kind': 'base', 'owner_slot': site['owner'], 'native_slot': site['runtime_id']})


def capital_haze_city_locations(document, metadata):
    episodes = document['audit']['episodes']
    notice_index, notice = next((i, event) for i, event in enumerate(episodes)
                                if event['source_id'].endswith('capital-severe-haze-notice-and-native-city'))
    closure_index, closure = next((i, event) for i, event in enumerate(episodes)
                                  if event['source_id'].endswith('capital-haze-notice-and-settled-native'))
    pending = notice['measurement']
    path = ('audit', 'episodes', notice_index, 'measurement', 'pending_original_two_city_native_rows')
    for i, city in enumerate(pending['pending_original_two_city_native_rows']):
        yield dict(metadata, checkpoint=notice['source_id'], kind='point', space=MAP_TILE,
                   label=city['name'], point=city['tile'], native_turn=pending['native_turn'],
                   viewport_sha256=pending['original_sources'][2]['sha256'],
                   source_receipt_sha256=pending['original_sources'][4]['sha256'],
                   pointer=pointer((*path, i, 'tile')), original_action_index=notice['input']['index'],
                   original_city_row_sha256=city['row_sha256'], native_haze_byte=city['raw_292'],
                   stored_intakes=city['stored_intakes'],
                   actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})
    stages = {stage['year']: stage for stage in document['route']}
    for i, sample in enumerate(closure['measurement']['original_settlements']):
        stage = stages[sample['year']]
        if sample['sampled_world']['sha256'] != stage['source']['checkpoint_sha256']:
            raise ValueError('Measured Haze city readback differs from its original strict settlement')
        path = ('audit', 'episodes', closure_index, 'measurement', 'original_settlements', i, 'cities')
        for j, city in enumerate(sample['cities']):
            yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                       label=city['name'], point=city['tile'], native_turn=sample['native_turn'],
                       viewport_sha256=stage['source']['frame_sha256'],
                       source_receipt_sha256=sample['haze_readings']['sha256'],
                       pointer=pointer((*path, j, 'tile')), native_haze_byte=city['native_292'],
                       original_city_row_sha256=city['original_native_row_sha256'],
                       stored_intakes=city['stored_intakes'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})


def crops_and_satellite_native_locations(document, metadata):
    audit = document['audit']
    for i, episode in enumerate(audit['episodes']):
        event = episode['measurement']
        path = ('audit', 'episodes', i, 'measurement')
        if episode['source_id'].endswith('capital-bumper-crops-notice.measured-control'):
            for j, city in enumerate(event['twice_exact_pending_original_native']['cities']):
                yield dict(metadata, checkpoint=episode['source_id'], kind='point', space=MAP_TILE,
                           label=city['name'], point=city['tile'], native_turn=event['native_turn'],
                           viewport_sha256=event['original_frame']['sha256'], source_receipt_sha256=episode['source']['sha256'],
                           pointer=pointer((*path, 'twice_exact_pending_original_native', 'cities', j, 'tile')),
                           original_action_index=episode['acknowledgment']['index'],
                           native_city_effect_byte=city['raw_290_to_299'][2], original_city_row_sha256=city['row_sha256'],
                           stored_intakes=city['stored_intakes'],
                           actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})
        if episode['source_id'].endswith('capital-haze-expiry-and-bumper-crops'):
            stages = {stage['year']: stage for stage in document['route']}
            for j, sample in enumerate(event['original_settlements']):
                if (stage := stages.get(sample['year'])) is None:
                    continue
                if sample['world']['sha256'] != stage['source']['checkpoint_sha256']:
                    raise ValueError('Original city effect location differs from its strict settlement')
                for k, city in enumerate(sample['cities']):
                    yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                               label=city['name'], point=city['tile'], native_turn=sample['native_turn'],
                               viewport_sha256=stage['source']['frame_sha256'],
                               source_receipt_sha256=sample['native_city_receipt']['sha256'],
                               pointer=pointer((*path, 'original_settlements', j, 'cities', k, 'tile')),
                               native_city_effect_byte=city['raw_city_byte_292'], original_city_row_sha256=city['raw_row_sha256'],
                               stored_intakes=city['stored_intakes'],
                               actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})
        if event.get('project_id') == 74:
            queue, = event['project_city_queues']
            if queue['base_slot'] != event['project_location_slot']:
                raise ValueError('Original Empath Guild report location differs from the native registry')
            yield dict(metadata, checkpoint=episode['source_id'], kind='point', space=MAP_TILE,
                       label=event['native_name'], point=queue['tile'], native_turn=event['native_turn'],
                       viewport_sha256=event['frame_sha256'], source_receipt_sha256=episode['source']['sha256'],
                       pointer=pointer((*path, 'project_city_queues', 0, 'tile')), installed_project=event['project_id'],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def crop_expiry_locations(document, metadata):
    stages = {stage['year']: stage for stage in document['route']}
    i, closure = next((i, event) for i, event in enumerate(document['audit']['episodes'])
                      if event['source_id'].endswith('capital-crops-settled-calendar'))
    path = ('audit', 'episodes', i, 'measurement', 'original_settlements')
    for j, phase in enumerate(closure['measurement']['original_settlements']):
        if (stage := stages.get(phase['year'])) is None:
            continue
        if phase['world']['sha256'] != stage['source']['checkpoint_sha256']:
            raise ValueError('Original crop observation differs from its strict settlement')
        for k, city in enumerate(phase['cities']):
            yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                       label=city['name'], point=city['tile'], native_turn=phase['native_turn'],
                       viewport_sha256=stage['source']['frame_sha256'], source_receipt_sha256=phase['sample']['sha256'],
                       pointer=pointer((*path, j, 'cities', k, 'tile')),
                       native_city_effect_byte=city['raw_city_byte_292'], original_city_row_sha256=city['raw_native_row_sha256'],
                       stored_intakes=city['stored_intakes'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']})


def original_project_site_locations(document, metadata, project_key, project_id, project_name):
    events = document['audit']['episodes']
    i, closure = next((i, event) for i, event in enumerate(events)
                      if event['source_id'].endswith(f'{project_key}-authorization-completion-and-installed'))
    path = ('audit', 'episodes', i, 'measurement')
    stages = {stage['year']: stage for stage in document['route']}
    observed = closure['measurement']
    auth = next(e for e in events if e['source_id'].endswith(f'{project_key}-authorization.measured-control'))
    built = next(e for e in events if e['source_id'].endswith(f'{project_key}-completion.measured-control'))
    city_name = auth['measurement']['site']['name']
    for j, phase in enumerate(observed['original_settled_worlds']):
        stage = stages[phase['year']]
        if phase['world']['sha256'] != stage['source']['checkpoint_sha256']:
            raise ValueError(f'Original {city_name} queue differs from its strict settlement')
        queue = phase['direct_original_queue']
        yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                   label=city_name, point=queue['tile'],
                   viewport_sha256=stage['source']['frame_sha256'], source_receipt_sha256=phase['world']['sha256'],
                   pointer=pointer((*path, 'original_settled_worlds', j, 'direct_original_queue', 'tile')),
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    installed_route = stages[closure['year']]
    scopes = ((auth['source_id'], auth['acknowledgment']['actual_frame']['sha256']),
              (built['source_id'], built['acknowledgment']['actual_frame']['sha256']),
              (installed_route['id'], installed_route['source']['frame_sha256']))
    for j, (sample, (checkpoint, frame)) in enumerate(zip(observed['native_registry_samples'], scopes, strict=True)):
        queue, = sample['native_queue']
        yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                   label=project_name, point=queue['tile'], native_turn=sample['native_turn'],
                   viewport_sha256=frame, source_receipt_sha256=sample['source']['sha256'],
                   pointer=pointer((*path, 'native_registry_samples', j, 'native_queue', 0, 'tile')),
                   project=project_id, project_location_slot=sample['installed'],
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def hercules_and_stasis_locations(document, geometry, metadata, kinds, viewport):
    audit = document['audit']
    prior = geometry['original_prior_hercules_region']
    episode = audit['episodes'][prior['episode_index']]
    m = episode['measurement']
    if (prior['bounds'], prior['prior_frame_sha256'], prior['current_frame_sha256'],
            prior['source_receipt_sha256'], prior['prior_original_year'], prior['current_original_year']) != (
            m['exact_previous_original_region'], m['previous_frame_sha256'], m['current_frame_sha256'],
            episode['source']['sha256'], m['previous_notice_year'], m['actual_pending_year']):
        raise ValueError('Measured earlier Hercules region differs from the original approach receipt')
    if 'rectangle' in kinds:
        previous = dict(metadata, source=RECOVERED_STASIS_GARRISON_SOURCE.with_name(
            f'{RECOVERED_STASIS_GARRISON_SOURCE.stem}-geometry.json').as_posix(),
            checkpoint=f"MY{prior['prior_original_year']}:hercules-perihelion", viewport_sha256=prior['prior_frame_sha256'],
            source_receipt_sha256=prior['source_receipt_sha256'])
        yield rectangle(previous, ('original_prior_hercules_region', 'bounds'), 'Earlier Hercules approach panel',
                        prior['bounds'], viewport_size=viewport, role='dialog',
                        matched_region_rgb_sha256=prior['crop_rgb_sha256'],
                        measurement_reference_viewport_sha256=prior['current_frame_sha256'])
    if 'point' not in kinds:
        return
    yield from crop_expiry_locations(document, metadata)
    i, closure = next((i, event) for i, event in enumerate(audit['episodes'])
                      if event['source_id'].endswith('morgan-collections-dome-to-stasis-garrison-queue'))
    stages = {stage['year']: stage for stage in document['route']}
    for j, phase in enumerate(closure['measurement']['original_settlements']):
        if (stage := stages.get(phase['year'])) is None:
            continue
        if phase['world']['sha256'] != stage['source']['checkpoint_sha256']:
            raise ValueError('Original garrison locations differ from their strict settlement')
        path = ('audit', 'episodes', i, 'measurement', 'original_settlements', j)
        context = dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                       viewport_sha256=stage['source']['frame_sha256'], source_receipt_sha256=phase['world']['sha256'])
        queue = phase['native_city_slot_8_queue']
        yield dict(context, label='Morgan Collections', point=queue['tile'],
                   pointer=pointer((*path, 'native_city_slot_8_queue', 'tile')),
                   production_project=queue['project'], production_minerals=queue['minerals'],
                   local_design_actor_count=phase['design_131_at_city'], native_design_id=131,
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
        for k, (x, y, count) in enumerate(phase['all_design_131_world_tile_counts']):
            yield dict(context, label='ECM Stasis Garrison', point=[x, y], fields=[0, 1],
                       pointer=pointer((*path, 'all_design_131_world_tile_counts', k)),
                       native_design_id=131, owner_slot=queue['owner'], cohort_tile_actor_count=count)


def epidemic_and_starvation_locations(document, metadata):
    audit = document['audit']
    episodes = {event['source_id']: (i, event) for i, event in enumerate(audit['episodes'])}
    i, closure = next(value for key, value in episodes.items() if key.endswith('epidemic-starvation-golden-age-settled'))
    collected = closure['measurement']
    controls = {e['source']['sha256']: e for e in audit['episodes']}
    outbreak, starving, _, repeated, golden, _ = [controls[ref['sha256']]
                                                 for ref in collected['actual_measured_original_controls']]
    confirmed = (outbreak, starving, repeated, golden)
    stages = {stage['year']: stage for stage in document['route']}
    for key in ('actual_original_pending_worlds', 'actual_original_settlements'):
        for j, phase in enumerate(collected[key]):
            native = dict(metadata, kind='point', space=MAP_TILE, native_turn=phase['native_turn'],
                          source_receipt_sha256=phase['world']['sha256'])
            if key == 'actual_original_pending_worlds':
                event = confirmed[j]
                observed = event['phases'][0] if 'phases' in event else event
                acknowledgment = observed['acknowledgment']
                native.update(checkpoint=event['source_id'], original_action_index=acknowledgment['index'],
                              viewport_sha256=acknowledgment['actual_frame']['sha256'])
            else:
                stage = stages[phase['year']]
                if phase['world']['sha256'] != stage['source']['checkpoint_sha256']:
                    raise ValueError('Original epidemic location differs from its strict settlement')
                native.update(checkpoint=stage['id'], viewport_sha256=stage['source']['frame_sha256'])
            path = ('audit', 'episodes', i, 'measurement', key, j, 'gaian_cities')
            for k, (city, name) in enumerate(zip(phase['gaian_cities'], ('Children of Earth', 'Resplendent Oak'), strict=True)):
                yield dict(native, label=name, point=[city['x'], city['y']], fields=['x', 'y'],
                           pointer=pointer((*path, k)), observed_city_population=city['population'],
                           stored_nutrients=city['raw_nutrients'], production_project=city['project_id'],
                           production_minerals=city['raw_minerals'],
                           actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
    yield from oak_stock_reset_locations(audit, metadata, 'third')


def oak_stock_reset_locations(audit, metadata, ordinal):
    suffix = f'{ordinal}-stock-reset-no-observed-actor'
    i, reset = next((i, event) for i, event in enumerate(audit['episodes']) if event['source_id'].endswith(suffix))
    for j, phase in enumerate(reset['measurement']['native_original_samples']):
        path = ('audit', 'episodes', i, 'measurement', 'native_original_samples', j)
        for k, queue in enumerate(phase['observed_gaian_queues']):
            yield dict(metadata, checkpoint=phase['role'], kind='point', space=MAP_TILE,
                       label=('Children of Earth', 'Resplendent Oak')[k], point=queue['tile'], native_turn=phase['native_turn'],
                       viewport_sha256=phase['source_frame']['sha256'], source_receipt_sha256=phase['source']['sha256'],
                       pointer=pointer((*path, 'observed_gaian_queues', k, 'tile')),
                       observed_city_population=phase['observed_gaian_populations'][k],
                       production_project=queue['project'], production_minerals=queue['minerals'],
                       prototype_flags=phase['observed_prototype']['flags'],
                       prototype_actor_count=len(phase['observed_gaian_actors_design75']),
                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})


def oak_pending_actor_locations(audit, geometry, metadata):
    proof = geometry['original_pending_actor_locations']
    reset = next(event for event in audit['episodes'] if event['source']['sha256'] == proof['source_episode_sha256'])
    observations = reset['measurement']['native_original_samples']
    for i, (phase, witness) in enumerate(zip(proof['phases'], observations, strict=True)):
        checkpoint = phase['role']
        frame = phase['viewport_sha256']
        receipt = phase['source_receipt_sha256']
        turn = phase['native_turn']
        if (checkpoint, frame, receipt, turn) != (witness['role'], witness['source_frame']['sha256'],
                                                   witness['source']['sha256'], witness['native_turn']):
            raise ValueError('Original actor locations differ from the sampled Oak reset phase')
        for j, unit in enumerate(phase['actors']):
            path = ('original_pending_actor_locations', 'phases', i, 'actors', j, 'tile')
            yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                       label=unit['prototype_name'], point=unit['tile'], native_turn=turn,
                       viewport_sha256=frame, source_receipt_sha256=receipt, pointer=pointer(path),
                       native_design_id=unit['native_design_id'], order_code=unit['order_code'],
                       damage=unit['damage'], movement_spent=unit['movement_spent'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})


def gaian_growth_locations(document, metadata):
    measurements = document['audit']['growth_city_samples']
    for stage in document['route']:
        year = str(stage['year'])
        witness = measurements[year]
        native = witness['measurement']
        if (native['checkpoint_sha256'], native['frame_sha256']) != (stage['source']['checkpoint_sha256'],
                                                                      stage['source']['frame_sha256']):
            raise ValueError('Original Gaian growth measurement differs from its strict world')
        for i, row in enumerate(native['original_gaian_cities']):
            city = row['native_city']
            path = ('audit', 'growth_city_samples', year, 'measurement', 'original_gaian_cities', i, 'tile')
            yield dict(metadata, checkpoint=stage['id'], kind='point', space=MAP_TILE,
                       label=row['city_name'], point=row['tile'], native_turn=native['native_turn'],
                       viewport_sha256=native['frame_sha256'], source_receipt_sha256=witness['source']['sha256'],
                       pointer=pointer(path), original_city_row_sha256=row['raw_native_row_sha256'],
                       observed_city_population=city['population'], stored_nutrients=city['raw_nutrients'],
                       stored_intakes=row['stored_intakes'], production_project=city['project_id'],
                       production_minerals=city['raw_minerals'],
                       actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})


def solar_storm_project_readback_locations(audit, geometry, metadata):
    proof = geometry['original_satellite_project_readbacks']
    event = next(e for e in audit['episodes'] if e['source']['sha256'] == proof['report_receipt_sha256'])
    readbacks = event['measurement']['verified_project_slot_same_in_report_and_after']
    for i, (sample, expected) in enumerate(zip(proof['samples'], readbacks, strict=True)):
        m = sample['measurement']
        city, = m['project_city_queues']
        if sample['native_readback_sha256'] != expected['sha256'] or city['base_slot'] != m['project_location_slot']:
            raise ValueError('Original storm report project reading differs from its referenced native site')
        path = ('original_satellite_project_readbacks', 'samples', i, 'measurement', 'project_city_queues', 0, 'tile')
        yield dict(metadata, checkpoint=sample['checkpoint'], kind='point', space=MAP_TILE,
                   label=m['native_name'], point=city['tile'], native_turn=m['native_turn'],
                   viewport_sha256=m['frame_sha256'], source_receipt_sha256=sample['native_readback_sha256'],
                   native_world_sha256=m['checkpoint_sha256'], pointer=pointer(path), project=m['project_id'],
                   project_location_slot=m['project_location_slot'], production_project=city['project'],
                   production_minerals=city['minerals'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['base_slot']})


def solar_storm_glyph_locations(audit, geometry, metadata, viewport):
    phases = {phase['actual_input_index']: phase for phase in geometry['original_episode_phases']}
    for ordinal, key in ((3477, 'original_ok'), (3515, 'measured_original_ok_label')):
        phase = phases[ordinal]
        i = phase['episode_index']
        glyph = audit['episodes'][i]['measurement'][key]
        frame = dict(metadata, checkpoint=phase['stage'], original_action_index=ordinal,
                     viewport_sha256=phase['actual_frame_sha256'], source_receipt_sha256=audit['episodes'][i]['source']['sha256'])
        if 'named_frame_sha256' in phase:
            frame['measurement_reference_viewport_sha256'] = phase['named_frame_sha256']
        yield rectangle(frame, ('audit', 'episodes', i, 'measurement', key, 'bounds'), glyph['text'],
                        glyph['bounds'], viewport_size=viewport, role='control-label')
    phase = phases[3485]
    i = phase['episode_index']
    event = audit['episodes'][i]
    frame = dict(metadata, checkpoint=phase['stage'], original_action_index=3485,
                 viewport_sha256=phase['actual_frame_sha256'], source_receipt_sha256=event['source']['sha256'])
    for j, control in enumerate(event['measurement']['measure_control_bounds']):
        glyph = control['glyph']
        path = ('audit', 'episodes', i, 'measurement', 'measure_control_bounds', j, 'glyph', 'bounds')
        yield rectangle(frame, path, glyph['text'], glyph['bounds'], viewport_size=viewport, role='control-label')
    phase = phases[3516]
    i, chooser = next((i, event) for i, event in enumerate(audit['episodes']) if event['source_id'].endswith('surface.actual-cards'))
    reading = chooser['measurement']
    if reading['frame_sha256'] != phase['actual_frame_sha256']:
        raise ValueError('Original chooser glyphs differ from the actual original choice frame')
    frame = dict(metadata, checkpoint=phase['stage'], original_action_index=3516,
                 viewport_sha256=reading['frame_sha256'], source_receipt_sha256=chooser['source']['sha256'])
    path = ('audit', 'episodes', i, 'measurement')
    caption = reading['caption']
    yield rectangle(frame, (*path, 'caption', 'bounds'), caption['painted_label'], caption['bounds'],
                    viewport_size=viewport, role='heading')
    for j, card in enumerate(reading['first_card_row']):
        for k, glyph in enumerate(card['title_rows']):
            yield rectangle(frame, (*path, 'first_card_row', j, 'title_rows', k, 'bounds'), glyph['painted_label'],
                            glyph['bounds'], viewport_size=viewport, role='option-label')


def post_save_satellite_locations(document, geometry, source, geometry_source, metadata, kinds, viewport):
    report = document['audit']['post_save_original_satellite']
    path = ('audit', 'post_save_original_satellite')
    allowed_receipts = {r['source']['sha256'] for r in report['original_measurements'].values()}
    for i, (stage, actual) in enumerate(zip(geometry['post_save_satellite_phases'], report['post_save_inputs'], strict=True)):
        frame = actual['actual_frame']['sha256']
        receipt = stage['original_measurement_sha256']
        if ((stage['actual_input_index'], stage['actual_frame_sha256']) != (actual['index'], frame)
                or actual['index'] <= report['after_save_action'] or receipt not in allowed_receipts):
            raise ValueError('Measured post-save Satellite Summary differs from its guarded original input')
        meta = dict(metadata, checkpoint=stage['checkpoint'], original_action_index=actual['index'],
                    viewport_sha256=frame, source_receipt_sha256=receipt, observation_phase='post-save')
        named = stage.get('named_frame_sha256')
        if named:
            if actual['input'] is not None or named != actual['measured_frame_sha256'] or named == frame:
                raise ValueError('Measured post-save menu region differs from its original frames')
        elif actual['input'] is None or actual['measured_frame_sha256'] != frame:
            raise ValueError('Original post-save report lacks its actual frame')
        for j, element in enumerate(stage['paint']):
            extra = {key: element[key] for key in ('role', 'measurement', 'selected', 'owner_slot', 'column', 'value')
                     if key in element}
            if named:
                extra.update(measurement_reference_viewport_sha256=named,
                             matched_region_rgb_sha256=stage['matched_region_rgb_sha256'][element['id']])
            row = rectangle(dict(meta, source=geometry_source.as_posix()), ('post_save_satellite_phases', i, 'paint', j, 'bounds'),
                            element['label'], element['bounds'], viewport_size=viewport, **extra)
            if 'rectangle' in kinds:
                yield row
            if 'point' in kinds and element['id'] == stage['activated_control']:
                x, y = actual['point']
                left, top, right, bottom = row['bounds']
                if not (left <= x < right and top <= y < bottom):
                    raise ValueError('Post-save original input falls outside the measured control')
                link = {field: row[field] for field in ('source', 'pointer', 'viewport_sha256')}
                yield dict(meta, source=source.as_posix(), kind='point', space=VIEWPORT_SPACE,
                           viewport_size=viewport, label=element['label'], point=actual['point'],
                           pointer=pointer((*path, 'post_save_inputs', i, 'point')), related_control=link,
                           native_year=actual['native_year'], original_source_sha256=report['supplement_index']['sha256'])
    if 'point' in kinds:
        for i, (checkpoint, sample) in enumerate(zip(('post-save-satellite-report', 'post-save-satellite-return-map'),
                                                      report['project_readbacks'], strict=True)):
            m = sample['measurement']
            city, = m['project_city_queues']
            if city['base_slot'] != m['project_location_slot']:
                raise ValueError('Post-save native Pholus location differs from the original project registry')
            yield dict(metadata, checkpoint=checkpoint, observation_phase='post-save', kind='point', space=MAP_TILE,
                       label=m['native_name'], point=city['tile'], viewport_sha256=m['frame_sha256'], native_turn=m['native_turn'],
                       source_receipt_sha256=sample['source']['sha256'], native_world_sha256=m['checkpoint_sha256'],
                       pointer=pointer((*path, 'project_readbacks', i, 'measurement', 'project_city_queues', 0, 'tile')),
                       project=m['project_id'], project_location_slot=m['project_location_slot'],
                       production_project=city['project'], production_minerals=city['minerals'],
                       actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['base_slot']})


def shared_previous_satellite_inputs(directory, document, metadata, viewport):
    shared = document['audit']['shared_prior_post_save_satellite']
    previous_source = RECOVERED_ORBITAL_REBUILD_SOURCE
    previous_geometry = previous_source.with_name(f'{previous_source.stem}-geometry.json')
    raw = (directory / previous_source).read_bytes()
    if sha256(raw).hexdigest() != shared['archive_sha256']:
        raise ValueError('Shared earlier Satellite Summary differs from its original archive')
    previous = json.loads(raw)
    geometry = json.loads((directory / previous_geometry).read_bytes())
    if (geometry['case'], geometry['campaign_sha256']) != (previous_source.stem, shared['archive_sha256']):
        raise ValueError('Shared earlier Satellite Summary differs from its measured controls')
    return {entry['original_action_index']: entry for entry in post_save_satellite_locations(
        previous, geometry, previous_source, previous_geometry, metadata, ('point',), viewport)
            if entry['space'] == VIEWPORT_SPACE}


def morgan_antimatter_locations(document, metadata):
    audit = document['audit']
    supplement = audit['original_asteroid_supplement']
    before, market, strike, settled = supplement['index']['phases']
    site = supplement['observed_site']
    strike_index, episode = next((i, e) for i, e in enumerate(audit['episodes'])
                                 if e['source_id'].endswith('strike.measured-control'))
    measure = episode['measurement']
    prior = market['affected_site_city']
    if ([prior['x'], prior['y']], prior['owner'], prior['runtime_id']) != (site['tile'], site['owner'], site['prior_slot']):
        raise ValueError('Named original Morgan Antimatter site differs from its adjacent native city')
    if strike['affected_site_city'] is not None or settled['affected_site_city'] is not None:
        raise ValueError('Original struck site differs from the two recorded absent-city phases')
    native = dict(metadata, kind='point', space=MAP_TILE)
    yield dict(native, checkpoint=market['source']['name'].removesuffix('.private.json'), native_turn=market['native_turn'],
               pointer=pointer(('audit', 'original_asteroid_supplement', 'observed_site', 'tile')),
               label=site['name'], point=site['tile'], source_receipt_sha256=market['source']['sha256'],
               original_name_receipt_sha256=measure['earlier_native_city_label']['sha256'],
               absent_at_checkpoint=episode['source_id'],
               actor={'kind': 'base', 'owner_slot': site['owner'], 'native_slot': site['prior_slot']})
    for i, phase in enumerate((before, market, strike, settled)):
        for j, city in enumerate(phase['gaian_grid_city_matches']):
            path = ('audit', 'original_asteroid_supplement', 'index', 'phases', i, 'gaian_grid_city_matches', j)
            yield dict(native, checkpoint=phase['source']['name'].removesuffix('.private.json'), native_turn=phase['native_turn'],
                       pointer=pointer(path), fields=['x', 'y'], label='Gaian city at the asteroid boundary',
                       point=[city['x'], city['y']], source_receipt_sha256=phase['source']['sha256'],
                       production_project=city['project_id'], production_minerals=city['raw_minerals'],
                       actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
    frame = measure['source_frame']['sha256']
    strike_source = dict(native, checkpoint=episode['source_id'], native_turn=strike['native_turn'], viewport_sha256=frame,
                         native_world_sha256=strike['source']['sha256'], previous_native_world_sha256=market['source']['sha256'],
                         source_receipt_sha256=episode['source']['sha256'])
    for i, row in enumerate(measure['observed_changed_map_cells']):
        path = ('audit', 'episodes', strike_index, 'measurement', 'observed_changed_map_cells', i, 'tile')
        yield dict(strike_source, pointer=pointer(path), label='Observed asteroid-adjacent tile change', point=row['tile'],
                   observed_native_changes=row['exact_changed_original_columns'])
    item_index, item_episode = next((i, e) for i, e in enumerate(audit['episodes'])
                                    if e['source_id'].endswith('selection-and-map-observation'))
    item_measure = item_episode['measurement']
    _, previous, pending, *_ = item_measure['full_original_stage_sources']
    item_source = dict(native, checkpoint=pending['name'].removesuffix('.private.json'), native_turn=1640,
                       native_world_sha256=pending['sha256'], previous_native_world_sha256=previous['sha256'],
                       source_receipt_sha256=item_episode['source']['sha256'])
    for i, row in enumerate(item_measure['earlier_market_to_riot_exact_original_item_changes']):
        path = ('audit', 'episodes', item_index, 'measurement', 'earlier_market_to_riot_exact_original_item_changes', i, 'tile')
        yield dict(item_source, pointer=pointer(path), label='Observed pre-award Market-to-Riot item-word change',
                   point=row['tile'], observed_native_changes={'items': [row['items_before'], row['items_pending']]},
                   changed_item_mask=row['xor_raw'])


def recovered_save_campaign_locations(directory, kinds=('rectangle',), *, source=RECOVERED_SAVE_SOURCE):
    geometry_source = source.with_name(f'{source.stem}-geometry.json')
    path = directory / source
    if not path.is_file():
        return
    raw = path.read_bytes()
    document = json.loads(raw)
    viewport = document['coordinates']['viewport_size']
    if (document['version'], document['mode'], document['provenance']['executable_sha256'], viewport) != (
            1, 'original campaign with authenticated restart', EXECUTABLE, [1024, 768]):
        raise ValueError(f'Unsupported original campaign location schema at {source.name}')
    geometry = json.loads((directory / geometry_source).read_bytes())
    if (geometry['version'], geometry['case'], geometry['campaign_sha256']) != (1, source.stem, sha256(raw).hexdigest()):
        raise ValueError('Measured original Civil Disorder geometry belongs to a different campaign')
    common = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                  case=source.stem, observation_mode=document['mode'], original_epoch='recovery')
    audit = document['audit']
    if source == RECOVERED_SOLAR_STORM_SOURCE and 'rectangle' in kinds:
        yield from solar_storm_glyph_locations(audit, geometry, common, viewport)
    linked_nessus_actions = set()
    if 'point' in kinds and source in (RECOVERED_APPLIED_GRAVITONICS_SOURCE, RECOVERED_REPEAT_SUNSPOT_SOURCE,
                                      RECOVERED_OAK_THRESHOLD_SOURCE, RECOVERED_SENTIENT_ECONOMETRICS_SOURCE,
                                      RECOVERED_HERCULES_MARKET_SOURCE, RECOVERED_MARKET_DEADLINES_SOURCE,
                                      RECOVERED_CENTAURI_EMPATHY_SOURCE, RECOVERED_CAPITAL_HAZE_SOURCE):
        yield from settled_gravship_city_locations(document, common)
    if source == RECOVERED_CENTAURI_EMPATHY_SOURCE:
        yield from empathy_story_and_project_locations(document, geometry, common, kinds, viewport)
    if 'point' in kinds and source in (RECOVERED_OAK_THRESHOLD_SOURCE, RECOVERED_CAPITAL_HAZE_SOURCE):
        yield from sampled_gravship_threshold_locations(document, common)
    if 'point' in kinds and source == RECOVERED_CAPITAL_HAZE_SOURCE:
        yield from capital_haze_city_locations(document, common)
    if 'point' in kinds and source == RECOVERED_CROPS_SOURCE:
        yield from crops_and_satellite_native_locations(document, common)
    if source == RECOVERED_XENOEMPATHY_SOURCE:
        yield from book_story_locations(document, geometry, common, kinds, viewport)
        if 'point' in kinds:
            yield from original_project_site_locations(document, common, 'xenoempathy-dome', 78, 'The Xenoempathy Dome')
            yield from crop_expiry_locations(document, common)
    if source == RECOVERED_STASIS_GARRISON_SOURCE:
        yield from hercules_and_stasis_locations(document, geometry, common, kinds, viewport)
    if 'point' in kinds and source == RECOVERED_EPIDEMIC_SOURCE:
        yield from epidemic_and_starvation_locations(document, common)
    if 'point' in kinds and source in RECOVERED_GAIAN_GROWTH_SOURCES:
        yield from gaian_growth_locations(document, common)
        if source == RECOVERED_MORGAN_ANTIMATTER_SOURCE:
            yield from morgan_antimatter_locations(document, common)
        if source == RECOVERED_PHOLUS_SOURCE:
            yield from original_project_site_locations(document, common, 'pholus-mutagen', 86, 'The Pholus Mutagen')
        if source == RECOVERED_FOURTH_OAK_RESET_SOURCE:
            yield from oak_stock_reset_locations(audit, common, 'fourth')
            yield from oak_pending_actor_locations(audit, geometry, dict(common, source=geometry_source.as_posix()))
        if source in (RECOVERED_SOLAR_STORM_SOURCE, RECOVERED_REPEAT_SOLAR_STORM_SOURCE):
            yield from solar_storm_project_readback_locations(audit, geometry, dict(common, source=geometry_source.as_posix()))
    if source == RECOVERED_OAK_GRAVSHIP_SOURCE:
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-oak-gravship')
        yield from oak_gravship_locations(document, geometry['same_year_oak_gravship'],
                                         common, provenance, kinds, viewport)
    if source == RECOVERED_GRAVSHIP_SOURCE:
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-gravship-and-capital')
        yield from gravship_and_capital_locations(document, geometry['same_year_gravship_and_capital'],
                                                  common, provenance, kinds, viewport)
    if source == RECOVERED_NESSUS_ASTEROID_SOURCE:
        provenance = dict(common, source=geometry_source.as_posix())
        yield from pre_graviton_locations(document, geometry['before_graviton_workshop'],
                                         dict(provenance, case=f'{source.stem}-pre-graviton-workshop'), kinds, viewport)
        yield from nessus_report_locations(document, geometry, provenance, kinds, viewport, linked_nessus_actions)
    if node := geometry.get('same_year_node'):
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-same-year-node')
        yield from same_year_network_node_locations(document, node, provenance, kinds, viewport)
    if satellite := geometry.get('same_year_satellite'):
        report = next(episode for episode in audit['episodes'] if episode['source']['sha256'] == satellite['receipt_sha256'])
        if satellite['terminal'] != report['measurement']['terminal_original_world_sha256']:
            raise ValueError('Measured Satellite Summary differs from the original return receipt')
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-same-year-satellite')
        yield from same_year_view_locations(satellite, 'same_year_satellite', audit['same_year_satellite_actions'],
                                            provenance, kinds, viewport)
    if social := geometry.get('same_year_cybernetic_preview'):
        receipt = next(episode for episode in audit['episodes'] if episode['source']['sha256'] == social['receipt_sha256'])
        witness = receipt['measurement']
        phases = social['native_readback_phases']
        source_receipts = [phase['source']['sha256'] for phase in phases.values()]
        if (social['terminal'] != witness['terminal_original_world_sha256']
                or source_receipts != [r['sha256'] for r in witness['observed_original_policies']]):
            raise ValueError('Measured Cybernetic policy reads differ from the original return receipt')
        key = 'same_year_cybernetic_preview'
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-same-year-cybernetic')
        yield from same_year_view_locations(social, key, audit['same_year_social_engineering_actions'],
                                            provenance, kinds, viewport)
        if 'point' in kinds:
            baseline = phases['before']
            for i, city in enumerate(social['constant_native_readbacks']['original_city_energy_fields']):
                yield dict(provenance, kind='point', space=MAP_TILE, checkpoint='cybernetic-native-city-readbacks',
                           label='Original Gaian city labs', point=city['tile'], native_turn=witness['native_turn'],
                           pointer=pointer((key, 'constant_native_readbacks', 'original_city_energy_fields', i, 'tile')),
                           viewport_sha256=baseline['original_frame']['sha256'], source_receipt_sha256=baseline['source']['sha256'],
                           actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['slot']}, labs=city['labs'])
    if market := geometry.get('same_year_zero_reserve_market'):
        command_index, command = next((i, event) for i, event in enumerate(audit['episodes'])
                                      if event['source']['sha256'] == market['receipt_sha256'])
        witness = command['measurement']
        if market['terminal'] != witness['terminal_original_world_sha256']:
            raise ValueError('Measured zero-reserve Market differs from the original return receipt')
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-same-year-market')
        yield from same_year_view_locations(market, 'same_year_zero_reserve_market',
                                            audit['same_year_market_command_actions'], provenance, kinds, viewport)
        if 'rectangle' in kinds:
            frame = witness['returned_map_original_frame']
            meta = dict(common, checkpoint='market-returned-map', viewport_sha256=frame['sha256'],
                        source_receipt_sha256=command['source']['sha256'])
            for i, element in enumerate(command['paint']):
                yield rectangle(meta, ('audit', 'episodes', command_index, 'paint', i, 'bounds'),
                                element['label'], element['bounds'], viewport_size=viewport)
    if workshop := geometry.get('same_year_drop_pods_copter'):
        receipt = next(episode for episode in audit['episodes'] if episode['source']['sha256'] == workshop['receipt_sha256'])
        if workshop['terminal_original_world_sha256'] != receipt['measurement']['terminal_original_world_sha256']:
            raise ValueError('Measured Drop Pods and Copter route differs from the original return receipt')
        provenance = dict(common, source=geometry_source.as_posix(), case=f'{source.stem}-same-year-workshop')
        yield from same_year_view_locations(workshop, 'same_year_drop_pods_copter', audit['same_year_workshop_actions'],
                                            provenance, kinds, viewport)
    if source == RECOVERED_BOOM_EXPIRY_SOURCE:
        yield from interlude_and_fungus_locations(audit, common, kinds, viewport)
    for i, stage in enumerate(document['route']):
        for entry in stage_locations(source, document, ('route', i), stage, kinds):
            yield dict(entry, observation_mode=document['mode'], original_epoch=stage['epoch'],
                       source_receipt_sha256=stage['source']['checkpoint_sha256'])
    controls = {}
    for i, measurement in enumerate(audit['ui_measurements']):
        if 'phases' in measurement:
            continue
        actual = measurement['input']
        frame = actual['before_frame'] if actual else measurement['measurement']['measured_paint']
        meta = dict(common, checkpoint=measurement['id'], viewport_sha256=frame['sha256'],
                    source_receipt_sha256=measurement['source']['sha256'])
        if actual:
            meta['original_action_index'] = actual['index']
        for j, element in enumerate(measurement['paint']):
            record = rectangle(meta, ('audit', 'ui_measurements', i, 'paint', j, 'bounds'),
                               element['label'], element['bounds'], viewport_size=viewport)
            if actual and element['id'] == 'ok':
                controls[actual['index']] = record
            if 'rectangle' in kinds:
                yield record
    for i, phase in enumerate(geometry['original_notice_phases']):
        measurement = audit['ui_measurements'][phase['notice_index']]
        observed = measurement['phases'][phase['phase_index']]
        native = observed['input']
        if (native['index'], native['before_frame']['sha256']) != (phase['actual_input_index'], phase['actual_frame_sha256']):
            raise ValueError('Measured original Civil Disorder pre-click frame differs')
        meta = dict(common, source=geometry_source.as_posix(), viewport_sha256=phase['actual_frame_sha256'],
                    checkpoint=f"{phase['stage']}:{phase['phase']}", original_action_index=native['index'],
                    source_receipt_sha256=measurement['source']['sha256'])
        if 'rectangle' in kinds:
            original = dict(meta, source=source.as_posix())
            for j, element in enumerate(observed['paint']):
                path = ('audit', 'ui_measurements', phase['notice_index'], 'phases', phase['phase_index'], 'paint', j, 'bounds')
                yield rectangle(original, path, element['label'], element['bounds'], viewport_size=viewport, role='dialog-region')
        for j, element in enumerate(phase['paint']):
            state = {'selected': element['selected']} if 'selected' in element else {}
            record = rectangle(meta, ('original_notice_phases', i, 'paint', j, 'bounds'), element['label'], element['bounds'],
                               viewport_size=viewport, role=element['role'], measurement=element['measurement'],
                               element_state=state)
            if element['id'] == phase['activated_control']:
                controls[native['index']] = record
            if 'rectangle' in kinds:
                yield record
    expanded_episode_paint = {phase['actual_input_index'] for phase in geometry.get('original_episode_phases', ())}
    if episodes := audit.get('episodes'):
        vaccine_readbacks = [episode['measurement'] for episode in episodes
                             if episode['measurement'].get('project_id') == 84
                             and 'project_city_queues' in episode['measurement']]
        actions = {action['index']: action for action in document['original_inputs']}
        settled_stages = {stage['id']: stage for stage in document['route']}
        for i, episode in enumerate(episodes):
            measured = episode['measurement']
            measured_path = ('audit', 'episodes', i, 'measurement')
            if 'rectangle' in kinds:
                for j, quote in enumerate(measured.get('paint_quotes', ())):
                    frame = quote['original_paint']['sha256']
                    meta = dict(common, checkpoint=quote['stage'], viewport_sha256=frame,
                                source_receipt_sha256=episode['source']['sha256'])
                    for field, readback in quote['original_quotes'].items():
                        for bounds, role in (('painted_bounds', 'quote'), ('numeral_bounds', 'quote-numeral')):
                            path = (*measured_path, 'paint_quotes', j, 'original_quotes', field, bounds)
                            yield rectangle(meta, path, field.replace('_', ' ').title(), readback[bounds],
                                            viewport_size=viewport, role=role, value=readback['value'])
            if 'point' in kinds:
                if solar := measured.get('lost_solar'):
                    meta = dict(common, checkpoint=episode['source_id'], viewport_sha256=measured['notice_frame']['sha256'],
                                source_receipt_sha256=episode['source']['sha256'])
                    city = measured['original_location']['base']
                    yield dict(meta, pointer=pointer((*measured_path, 'original_location', 'base')),
                               kind='point', space=MAP_TILE, label=measured['original_location']['label'],
                               point=[city['x'], city['y']], actor={'kind': 'base', 'owner_slot': city['owner'],
                                                                  'native_slot': city['runtime_id']})
                    for j, collector in enumerate(solar):
                        yield dict(meta, pointer=pointer((*measured_path, 'lost_solar', j, 'tile')),
                                   kind='point', space=MAP_TILE, label='Lost Solar Collector', point=collector['tile'],
                                   changed_item_mask=collector['hailing_item_xor'])
                if 'related_geographic_region_changes' in measured and 'source_frames' in measured:
                    meta = dict(common, checkpoint=episode['source_id'], viewport_sha256=measured['source_frames'][0]['sha256'],
                                source_receipt_sha256=episode['source']['sha256'])
                    for j, change in enumerate(measured['related_geographic_region_changes']):
                        yield dict(meta, pointer=pointer((*measured_path, 'related_geographic_region_changes', j, 'tile')),
                                   kind='point', space=MAP_TILE, label='Measured nutrient resource change', point=change['tile'],
                                   changed_item_mask=change['pending_delta']['items_xor'])
                for j, city in enumerate(measured.get('facility_native_pending', ())):
                    meta = dict(common, checkpoint=episode['source_id'], source_receipt_sha256=episode['source']['sha256'],
                                viewport_sha256=measured['source_original_frame']['sha256'])
                    yield dict(meta, pointer=pointer((*measured_path, 'facility_native_pending', j, 'tile')),
                               kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                               facility=city['network_node_facility_id'], facility_installed=city['network_node_installed'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['native_slot']})
                if 'native_project_queue_samples' in measured:
                    builder = measured['original_builder']
                    for j, queue in enumerate(measured['native_project_queue_samples']):
                        yield dict(common, checkpoint=episode['source_id'], kind='point', space=MAP_TILE,
                                   label=builder['city'], point=queue['tile'], source_receipt_sha256=episode['source']['sha256'],
                                   pointer=pointer((*measured_path, 'native_project_queue_samples', j, 'tile')),
                                   project=measured['project'], production_project=queue['project'],
                                   production_minerals=queue['minerals'], actor={'kind': 'base', 'owner_slot': queue['owner'],
                                                                               'native_slot': queue['base_slot']})
                for field in ('registries', 'settled_after_both'):
                    for j, stage in enumerate(measured.get(field, ())):
                        standalone = stage in vaccine_readbacks
                        for k, queue in enumerate(stage['project_city_queues']):
                            # The standalone Vaccine readback indexes this registered site below.
                            if standalone and queue['base_slot'] == stage['project_location_slot']:
                                continue
                            yield dict(common, checkpoint=episode['source_id'], kind='point', space=MAP_TILE,
                                       label=stage['native_name'], point=queue['tile'], viewport_sha256=stage['frame_sha256'],
                                       source_receipt_sha256=stage['checkpoint_sha256'],
                                       pointer=pointer((*measured_path, field, j, 'project_city_queues', k, 'tile')),
                                       project=stage['project_id'], project_location_slot=stage['project_location_slot'],
                                       production_project=queue['project'], production_minerals=queue['minerals'],
                                       actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
                if 'project_placement' in measured and (queue := measured.get('final_queue')):
                    if queue['tile'] != measured['project_placement']:
                        raise ValueError('Measured final project site differs from the original queue')
                    completion = next(e for e in episodes if e['source']['sha256'] == measured['original_completion']['sha256'])
                    final = completion['measurement']['registries'][-1]
                    checkpoint = measured['source_strict_worlds'][-1]['sha256']
                    settled = next(stage for stage in settled_stages.values() if stage['source']['checkpoint_sha256'] == checkpoint)
                    yield dict(common, checkpoint=episode['source_id'], kind='point', space=MAP_TILE,
                               label=final['native_name'], point=queue['tile'], viewport_sha256=settled['source']['frame_sha256'],
                               source_receipt_sha256=measured['native_registries'][-1]['sha256'],
                               pointer=pointer((*measured_path, 'final_queue', 'tile')), project=final['project_id'],
                               project_location_slot=measured['original_settled_placements'][-1], production_minerals=queue['minerals'],
                               actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
                if 'calibrated_build_text' in measured and (queue := measured.get('pending_queue')):
                    meta = dict(common, checkpoint=episode['source_id'], viewport_sha256=measured['original_frame_sha256'],
                                source_receipt_sha256=measured['pending_snapshot_sha256'])
                    if ack := episode.get('acknowledgment'):
                        meta.update(original_action_index=ack['index'], native_turn=measured['native_pending_turn'])
                    yield dict(meta, pointer=pointer((*measured_path, 'pending_queue', 'tile')), kind='point', space=MAP_TILE,
                               label=measured['original_city_name'], point=queue['tile'], production_project=queue['project'],
                               production_minerals=queue['minerals'], actor={'kind': 'base', 'owner_slot': queue['owner'],
                                                                           'native_slot': queue['base_slot']})
            if 'point' in kinds and measured.get('project_id') == 84:
                for j, queue in enumerate(measured.get('project_city_queues', ())):
                    if queue['base_slot'] != measured['project_location_slot']:
                        continue
                    path = ('audit', 'episodes', i, 'measurement', 'project_city_queues', j, 'tile')
                    yield dict(common, pointer=pointer(path), kind='point', space=MAP_TILE, point=queue['tile'],
                               checkpoint=episode['source_id'], viewport_sha256=measured['frame_sha256'],
                               label='The Hive Longevity Vaccine queue', source_receipt_sha256=episode['source']['sha256'],
                               native_world_sha256=measured['checkpoint_sha256'], native_turn=measured['native_turn'],
                               project=measured['project_id'], project_location_slot=measured['project_location_slot'],
                               production_project=queue['project'], production_minerals=queue['minerals'],
                               installed_project=measured['project_id'],
                               actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
            info = episode.get('input')
            if info is None or info['index'] in linked_nessus_actions:
                continue
            actual = actions[info['index']]
            point = actual['point']
            meta = dict(common, checkpoint=episode['source_id'], original_action_index=info['index'],
                        viewport_sha256=info['before_frame']['sha256'], source_receipt_sha256=episode['source']['sha256'])
            for j, element in enumerate(episode.get('paint', ())):
                record = rectangle(meta, ('audit', 'episodes', i, 'paint', j, 'bounds'),
                                   element['label'], element['bounds'], viewport_size=viewport)
                x0, y0, x1, y1 = element['bounds']
                element_id = element['id']
                selectable = element_id in ('ok', 'ok-control') or (element_id.startswith('card-') and element_id[5:].isdecimal())
                if selectable and x0 <= point[0] < x1 and y0 <= point[1] < y1:
                    controls[info['index']] = record
                if 'rectangle' in kinds and not (source in (RECOVERED_SOLAR_STORM_SOURCE, RECOVERED_REPEAT_SOLAR_STORM_SOURCE,
                                                            RECOVERED_MORGAN_ANTIMATTER_SOURCE)
                                                  and info['index'] in expanded_episode_paint):
                    yield record
            if 'point' in kinds:
                measured = episode['measurement']
                source_hash = episode['source']['sha256']
                if later := measured.get('later_native_trace'):
                    for j, stage in enumerate(later['stages']):
                        city = stage['observed_queue']
                        path = ('audit', 'episodes', i, 'measurement', 'later_native_trace', 'stages', j)
                        yield oak_production_location(common, (*path, 'observed_queue', 'tile'),
                                                      f"{episode['source_id']}:{j}", city,
                                                      stage['original_frame']['sha256'], stage['original_world']['sha256'],
                                                      stage['native_turn'], stage['modal'])
                witnesses = [(('audit', 'episodes', i, 'measurement', field), measured[field], source_hash,
                              episode['source_id'], info['before_frame']['sha256'])
                             for field in ('previous_queue', 'authorized_queue') if field in measured]
                witnesses.extend((('audit', 'episodes', i, 'measurement', 'original_queues_before_after', j), queue,
                                  source_hash, episode['source_id'], info['before_frame']['sha256'])
                                 for j, queue in enumerate(measured.get('original_queues_before_after', ())))
                if settled := episode.get('first_settled'):
                    stage = settled_stages[settled['stage']]
                    witnesses.append((('audit', 'episodes', i, 'first_settled', 'queue'), settled['queue'],
                                      settled['source']['sha256'], stage['id'], stage['source']['frame_sha256']))
                project_name = {84: 'Longevity Vaccine'}.get(measured.get('original_project_id'), 'Neural Amplifier')
                for path, queue, receipt, checkpoint, frame in witnesses:
                    yield dict(common, pointer=pointer((*path, 'tile')), kind='point', space=MAP_TILE,
                               checkpoint=checkpoint, viewport_sha256=frame, label=f'The Hive {project_name} queue',
                               point=queue['tile'], source_receipt_sha256=receipt,
                               production_project=queue['project'], production_minerals=queue['minerals'],
                               actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    turn_frames = {}
    if turn_labels := geometry.get('original_turn_complete_labels'):
        actions = {action['index']: action for action in document['original_inputs'] if action['action'] == 'turn-complete'}
        for i, observed in enumerate(turn_labels):
            index = observed['action_index']
            action = actions[index]
            x, y = action['point']
            left, top, right, bottom = observed['observed_label_bounds']
            if action['year'] != observed['year'] or not (left <= x < right and top <= y < bottom):
                raise ValueError('Original Turn Complete label differs from the observed journal action')
            frame = observed['observed_preturn_frame_sha256']
            turn_frames[index] = frame
            meta = dict(common, source=geometry_source.as_posix(), viewport_sha256=frame,
                        checkpoint=f"recovery:MY{observed['year']}:turn-complete", original_action_index=index,
                        source_receipt_sha256=audit['journal_source']['sha256'],
                        verified_region_rgb_sha256=observed['region_rgb_sha256'])
            path = ('original_turn_complete_labels', i)
            control = rectangle(meta, (*path, 'observed_label_bounds'), observed['observed_label'],
                                observed['observed_label_bounds'], viewport_size=viewport, role='button-label')
            controls[index] = control
            if 'rectangle' in kinds:
                yield control
                for j, word in enumerate(observed['word_bounds']):
                    yield rectangle(meta, (*path, 'word_bounds', j, 'bounds'), word['label'], word['bounds'],
                                    viewport_size=viewport, role='control-word')
    if forecast := geometry.get('original_hercules_forecast'):
        index = forecast['original_action_index']
        actual = next(action for action in document['original_inputs'] if action['index'] == index)
        frame = forecast['actual_frame_sha256']
        if (actual['native_year'], actual['actual_frame']['sha256']) != (forecast['native_year'], frame):
            raise ValueError('Measured Hercules forecast differs from its original journal input')
        meta = dict(common, source=geometry_source.as_posix(), viewport_sha256=frame,
                    checkpoint=forecast['stage'], original_action_index=index, native_turn=forecast['pending_native_turn'],
                    source_receipt_sha256=forecast['source_receipt_sha256'],
                    native_world_sha256=forecast['source_native_world_sha256'],
                    measurement_reference_viewport_sha256=forecast['observed_frame_sha256'])
        for j, element in enumerate(forecast['paint']):
            ident = element['id']
            record = rectangle(meta, ('original_hercules_forecast', 'paint', j, 'bounds'),
                               element['label'], element['bounds'], viewport_size=viewport, role=element['role'],
                               matched_region_rgb_sha256=forecast['matching_regions_rgb_sha256'][ident])
            if ident == 'ok':
                x, y = actual['point']
                left, top, right, bottom = element['bounds']
                if not (left <= x < right and top <= y < bottom):
                    raise ValueError('Hercules forecast original input falls outside the measured control')
                controls[index] = record
            if 'rectangle' in kinds:
                yield record
    if phases := geometry.get('original_episode_phases'):
        actions = {action['index']: action for action in document['original_inputs']}
        measured_by_action = {stage['actual_input_index']: stage for stage in phases}
        for i, stage in enumerate(phases):
            if 'episode_index' in stage:
                event = audit['episodes'][stage['episode_index']]
                event_id = event['source_id']
                if 'episode_phase_index' in stage:
                    event = dict(event['phases'][stage['episode_phase_index']], source=event['source'])
            else:
                event = audit['ui_measurements'][stage['notice_index']]
                event_id = event['id']
            index, frame = stage['actual_input_index'], stage['actual_frame_sha256']
            if stage['stage'] != event_id or frame != actions[index]['actual_frame']['sha256']:
                raise ValueError('Measured episode differs from the original action receipt')
            meta = dict(common, source=geometry_source.as_posix(), viewport_sha256=frame,
                        checkpoint=stage['stage'], original_action_index=index,
                        source_receipt_sha256=event['source']['sha256'])
            if named := stage.get('named_frame_sha256'):
                measured = event['measurement']
                matching_frames = {measured.get('original_pending_frame_sha256'), measured.get('current_frame_sha256'),
                                   measured.get('measured_paint', {}).get('sha256'),
                                   measured.get('source_original_frame', {}).get('sha256'),
                                   measured.get('notice_frame', {}).get('sha256'),
                                   measured.get('original_notice_frame', {}).get('sha256'),
                                   measured.get('original_frame_sha256')}
                if isinstance(original_frame := measured.get('original_frame'), dict):
                    matching_frames.add(original_frame['sha256'])
                if isinstance(source_frame := measured.get('source_frame'), dict):
                    matching_frames.add(source_frame['sha256'])
                for key in ('sources', 'source_frames', 'original_sources', 'original_samples'):
                    matching_frames.update(row['sha256'] for row in measured.get(key, ())
                                           if row.get('name', '').endswith('.png'))
                matching_points = tuple(measured.get(key) for key in ('next_actual_ok_point', 'original_ack',
                                                                       'next_measured_original_input', 'next_original_point',
                                                                       'next_measured_point', 'next_measured_input',
                                                                       'measured_next_point', 'next_actual_original_input'))
                if named not in matching_frames or named == frame or actions[index]['point'] not in matching_points:
                    raise ValueError('Matched episode color regions differ from their original receipt')
                meta['measurement_reference_viewport_sha256'] = named
            elif (index, frame) != (event['input']['index'], event['input']['before_frame']['sha256']):
                raise ValueError('Measured episode lacks the same original input frame')
            if earlier := stage.get('earlier_original_control'):
                calibrated = measured_by_action[earlier['input_index']]
                if earlier['frame_sha256'] != calibrated['actual_frame_sha256']:
                    raise ValueError('Earlier original starvation dialog frame differs')
            for j, element in enumerate(stage['paint']):
                fields = {k: element[k] for k in ('role', 'measurement', 'selected', 'native_id',
                                                   'owner_slot', 'value', 'column') if k in element}
                record = rectangle(meta, ('original_episode_phases', i, 'paint', j, 'bounds'),
                                   element['label'], element['bounds'], viewport_size=viewport, **fields)
                if named:
                    record['matched_region_rgb_sha256'] = stage['matched_rgb_regions'][element['id']]
                if element['id'] == stage['activated_control']:
                    if earlier:
                        prior_control, = (r for r in calibrated['paint'] if r['id'] == calibrated['activated_control'])
                        if prior_control['bounds'] != element['bounds']:
                            raise ValueError('Repeated original starvation control differs from its measured bounds')
                        record.update(earlier_original_action=earlier['input_index'],
                                      earlier_original_viewport_sha256=earlier['frame_sha256'],
                                      earlier_original_region_rgb_sha256=earlier['rgb_sha256'])
                    controls[index] = record
                if 'rectangle' in kinds:
                    yield record
    if chooser := geometry.get('original_research_chooser'):
        receipt = next(episode for episode in audit['episodes'] if episode['source_id'] == chooser['receipt_stage'])
        native, measured = receipt['input'], receipt['measurement']
        if (native['index'], native['before_frame']['sha256'], measured['original_route_sha256'],
                measured['actual_original_chooser_sha256']) != (chooser['actual_input_index'], chooser['actual_frame_sha256'],
                                                                  chooser['source_route_sha256'], chooser['source_world_sha256']):
            raise ValueError('Measured original research chooser differs from the original action receipt')
        meta = dict(common, source=geometry_source.as_posix(), checkpoint=chooser['receipt_stage'],
                    viewport_sha256=chooser['actual_frame_sha256'], original_action_index=native['index'],
                    source_receipt_sha256=chooser['source_receipt_sha256'])
        for j, element in enumerate(chooser['paint']):
            record = rectangle(meta, ('original_research_chooser', 'paint', j, 'bounds'), element['label'],
                               element['bounds'], viewport_size=viewport, role=element['role'],
                               **({'technology': element['technology']} if 'technology' in element else {}))
            if element['id'] == chooser['activated_control']:
                controls[native['index']] = record
            if 'rectangle' in kinds:
                yield record
    if 'point' in kinds and (rollover := audit.get('oak_rollover')):
        for i, stage in enumerate(rollover['measurement']['actual_stages']):
            path = ('audit', 'oak_rollover', 'measurement', 'actual_stages', i, 'observed_city', 'tile')
            yield oak_production_location(common, path, f"{rollover['source_id']}:{i}", stage['observed_city'],
                                          stage['frame_sha256'], stage['sha256'], stage['observed_native_turn'],
                                          stage['observed_modal'])
    matched_controls = {}
    save = audit['save_game']
    if 'confirmation' in save:
        cancel = audit['qualified_path_probe']
        phases = [('qualified-path-probe', ('audit', 'qualified_path_probe', 'paint'), cancel['paint'],
                   cancel['source']['sha256'], cancel['cancel']),
                  ('save-name-verified', ('audit', 'save_game', 'paint'), save['paint'],
                   save['receipt']['sha256'], save['confirmation'])]
        transports = save['transport_receipts_at_save_dialog'][-2:]
    else:
        click = {'index': save['actual_original_confirm_action_index'], 'point': save['original_actual_point'],
                 'reference_frame': save['observed_named_frame'], 'actual_frame': save['actual_before_frame'],
                 'element': 'ok', 'matched_rgb_regions': save['region_rgb_sha256']}
        phases = [('save-name-verified', ('audit', 'save_game', 'paint'), save['paint'], save['receipt']['sha256'], click)]
        transports = [{'point': click['point'], 'source': save['original_transport']}]
    for (checkpoint, path, paint, receipt, click), transport in zip(phases, transports, strict=True):
        if transport['point'] != click['point']:
            raise ValueError('Measured original Save transport differs')
        meta = dict(common, checkpoint=checkpoint, original_action_index=click['index'],
                    viewport_sha256=click['reference_frame']['sha256'], source_receipt_sha256=receipt)
        for j, element in enumerate(paint):
            record = rectangle(meta, (*path, j, 'bounds'), element['label'], element['bounds'], viewport_size=viewport)
            if element['id'] == click['element']:
                matched_controls[click['index']] = (record, click, transport['source']['sha256'])
            if 'rectangle' in kinds:
                yield record
    if proof := geometry.get('hercules_receded'):
        current = audit['hercules']['current']
        if proof['named_frame_sha256'] != current['measurement']['current_frame_sha256']:
            raise ValueError('Measured original Hercules notice differs')
        click = {'index': proof['actual_input_index'], 'actual_frame': {'sha256': proof['actual_frame_sha256']},
                 'element': proof['activated_control'], 'matched_rgb_regions': proof['matched_rgb_regions']}
        meta = dict(common, checkpoint='hercules-receded', original_action_index=click['index'],
                    viewport_sha256=proof['named_frame_sha256'], source_receipt_sha256=current['source']['sha256'])
        for j, element in enumerate(current['paint']):
            record = rectangle(meta, ('audit', 'hercules', 'current', 'paint', j, 'bounds'),
                               element['label'], element['bounds'], viewport_size=viewport)
            if element['id'] == click['element']:
                matched_controls[click['index']] = (record, click, None)
            if 'rectangle' in kinds:
                yield record
    if source == RECOVERED_ORBITAL_REBUILD_SOURCE:
        yield from post_save_satellite_locations(document, geometry, source, geometry_source, common, kinds, viewport)
    if 'point' in kinds:
        shared_inputs = (shared_previous_satellite_inputs(directory, document, common, viewport)
                         if source == RECOVERED_REPEAT_SOLAR_STORM_SOURCE else {})
        market_readbacks = {}
        if source in (RECOVERED_HERCULES_MARKET_SOURCE, RECOVERED_MARKET_DEADLINES_SOURCE,
                      RECOVERED_CENTAURI_EMPATHY_SOURCE, RECOVERED_CAPITAL_HAZE_SOURCE,
                      RECOVERED_LATE_MARKET_SOURCE, RECOVERED_EPIDEMIC_SOURCE, *RECOVERED_GAIAN_GROWTH_SOURCES):
            episode_index, chain = next((i, episode) for i, episode in enumerate(audit['episodes'])
                                        if episode['source_id'].endswith('market-notice-chain'))
            for i, sample in enumerate(chain['measurement']['original_samples']):
                pending, = sample['original_notices']
                paths = ('audit', 'episodes', episode_index, 'measurement', 'original_samples', i)
                index = pending['original_control']['index']
                if index in market_readbacks:
                    raise ValueError('Duplicate original Market acknowledgment')
                market_readbacks[index] = (pending['original_control'], {
                    'prior': dict(source=source.as_posix(), pointer=pointer((*paths, 'prior_ordinary')),
                                  source_receipt_sha256=sample['prior_ordinary']['source']['sha256']),
                    'pending': dict(source=source.as_posix(), pointer=pointer((*paths, 'original_notices', 0)),
                                    source_receipt_sha256=pending['native_world']['sha256']),
                    'following': dict(source=source.as_posix(), pointer=pointer((*paths, 'followed_ordinary')),
                                      source_receipt_sha256=sample['followed_ordinary']['source']['sha256']),
                })
        if chain := audit.get('market_notice_chain'):
            settlements = {r['stage']: i for i, r in enumerate(audit['settled_market'])}
            notices = {r['id']: i for i, r in enumerate(audit['ui_measurements'])}
            for readback in chain:
                action = readback['acknowledgment']
                i = notices[readback['notice']]
                pending = audit['ui_measurements'][i]
                if pending['source'] != readback['notice_source'] or action['index'] in market_readbacks:
                    raise ValueError('Original Market chain differs from its measured notice')
                native = pending['measurement']['native_market_before_ack']['source_captured_world']
                readbacks = {'pending': dict(source=source.as_posix(), source_receipt_sha256=native['sha256'],
                                             pointer=pointer(('audit', 'ui_measurements', i, 'measurement', 'native_market_before_ack')))}
                for phase in ('prior', 'following'):
                    j = settlements[readback[f'{phase}_stage']]
                    receipt = audit['settled_market'][j]['source']
                    if receipt != readback[f'{phase}_source']:
                        raise ValueError('Original Market chain differs from its strict settlement')
                    readbacks[phase] = dict(source=source.as_posix(), source_receipt_sha256=receipt['sha256'],
                                            pointer=pointer(('audit', 'settled_market', j)))
                market_readbacks[action['index']] = (action, readbacks)
        for i, action in enumerate(document['original_inputs']):
            index = action['index']
            if 'point' not in action or index in linked_nessus_actions:
                continue
            meta = dict(common, checkpoint=f'recovery:input-{index}', original_action_index=index,
                        native_year=action.get('native_year', action.get('year')),
                        source_receipt_sha256=audit['journal_source']['sha256'])
            label = 'Turn Complete' if action['action'] == 'turn-complete' else 'Original pointer input'
            if before := action.get('actual_frame'):
                meta['viewport_sha256'] = before['sha256']
            elif index in turn_frames:
                meta['viewport_sha256'] = turn_frames[index]
            if control := controls.get(index):
                if meta['viewport_sha256'] != control['viewport_sha256']:
                    raise ValueError('Measured original notice pointer frame differs')
                label = control['label']
                meta['related_control'] = {field: control[field] for field in ('source', 'pointer', 'viewport_sha256')}
                if matched_region := control.get('matched_region_rgb_sha256'):
                    meta['control_region_rgb_sha256'] = matched_region
                    meta['control_viewport_sha256'] = control['measurement_reference_viewport_sha256']
                    meta['control_measurement_frame_sha256'] = control['viewport_sha256']
            if shared := shared_inputs.get(index):
                if (action['point'], meta['viewport_sha256']) != (shared['point'], shared['viewport_sha256']):
                    raise ValueError('Original shared Satellite Summary action differs from its first capture')
                meta['related_control'] = shared['related_control']
                meta['shared_original_input'] = {field: shared[field] for field in ('source', 'pointer', 'viewport_sha256')}
                label = shared['label']
            if index in matched_controls:
                control, click, transport = matched_controls[index]
                if click['actual_frame']['sha256'] != meta['viewport_sha256']:
                    raise ValueError('Measured original Save pointer frame differs')
                label = control['label']
                meta.update(control_pointer=control['pointer'], control_viewport_sha256=control['viewport_sha256'],
                            control_measurement_frame_sha256=meta['viewport_sha256'],
                            control_region_rgb_sha256=click['matched_rgb_regions'][click['element']])
                if transport:
                    meta['transport_receipt_sha256'] = transport
            if index in market_readbacks:
                original_control, readbacks = market_readbacks[index]
                if ('related_control' not in meta
                        or any(original_control[key] != action[key] for key in ('index', 'action', 'point', 'native_year'))):
                    raise ValueError('Original Market acknowledgment differs from its native readbacks')
                meta['related_native_market'] = readbacks
            yield dict(meta, pointer=pointer(('original_inputs', i, 'point')), kind='point',
                       space=VIEWPORT_SPACE, label=label, point=action['point'], viewport_size=viewport)
        for i, settlement in enumerate(audit.get('settled_market', ())):
            reading = settlement['measurement']
            for j, city in enumerate(reading['original_installed_headquarters']):
                yield dict(common, checkpoint=settlement['stage'], viewport_sha256=reading['frame_sha256'],
                           pointer=pointer(('audit', 'settled_market', i, 'measurement', 'original_installed_headquarters', j, 'tile')),
                           kind='point', space=MAP_TILE, label=f"{city['name']} Headquarters", point=city['tile'],
                           source_receipt_sha256=settlement['source']['sha256'],
                           actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['native_base']['runtime_id']})



def workshop_role_progress_locations(directory, kinds=('rectangle',)):
    if 'point' not in kinds:
        return
    observation = Path('state_trace/observations/smacx-gog-2.0-workshop-t1180-role-progress.json')
    source = observation.with_name(f'{observation.stem}-native-locations.json')
    path = directory / source
    if not path.is_file():
        return
    project = json.loads(path.read_bytes())
    raw = (directory / observation).read_bytes()
    archive = json.loads(raw)
    if (project['version'], project['case'], project['original_archive_sha256'], project['source_save_sha256']) != (
            1, 'workshop-t1180-role-progress', sha256(raw).hexdigest(), archive['reference']['source_save_sha256']):
        raise ValueError('Native Workshop locations differ from their exact original replay')
    settlers = archive['observations'][0]['output']['settled']
    meta = dict(source=source.as_posix(), case=project['case'], edition='alien-crossfire', executable_sha256=EXECUTABLE,
                observation_mode='two fresh original Workshop replays', kind='point', space=MAP_TILE)
    for i, (stage, original) in enumerate(zip(project['settlements'], settlers, strict=True)):
        if ((stage['checkpoint'], stage['native_turn'], stage['native_world_sha256']) != (
                original['id'], original['native_turn'], original['native_world_sha256'])
                or {f"player:{owner['owner']}": owner['unit_count'] for owner in stage['owners']} != original['faction_vehicle_counts']):
            raise ValueError('Native Workshop locations differ from their original settled census')
        actual, repeated = stage['actual_native_source_sha256']
        frame, repeated_frame = stage['actual_frame_sha256']
        checkpoint = dict(meta, checkpoint=stage['checkpoint'], native_turn=stage['native_turn'],
                          source_receipt_sha256=actual, paired_original_source_receipt_sha256=repeated,
                          viewport_sha256=frame, paired_original_viewport_sha256=repeated_frame)
        for group, kind, schema in (('units', 'unit', 'unit_columns'), ('cities', 'base', 'city_columns'),
                                    ('tiles', 'tile', 'tile_columns')):
            columns = project[schema]
            for j, values in enumerate(stage[group]):
                row = dict(zip(columns, values, strict=True))
                location = [row['x'], row['y']]
                entry = dict(checkpoint, point=location, pointer=pointer(('settlements', i, group, j)), fields=['x', 'y'])
                if kind == 'unit':
                    entry.update(label=project['prototype_names'][str(row['prototype_id'])], native_design_id=row['prototype_id'],
                                 home_base_id=row['home_base_id'], order_code=row['order_code'], damage=row['damage'],
                                 movement_spent=row['movement_spent'], work=row['work'])
                elif kind == 'base':
                    entry.update(label=f"Faction {row['owner']} base {row['runtime_id']}",
                                 production_project=row['project_id'], production_minerals=row['raw_minerals'],
                                 observed_city_population=row['population'])
                else:
                    entry.update(label=f"Tile ({row['x']},{row['y']})", tile_visibility_mask=row['visibility_mask'])
                if kind != 'tile':
                    entry['actor'] = {'kind': kind, 'owner_slot': row['owner'], 'native_slot': row['runtime_id']}
                yield entry


def dual_workshop_campaign_locations(directory, kinds=('rectangle',)):
    source = DUAL_WORKSHOP_SOURCE
    path = directory / source
    if not path.is_file():
        return
    raw = path.read_bytes()
    document = json.loads(raw)
    viewport = document['coordinates']['viewport_size']
    if (document['version'], document['mode'], document['provenance']['executable_sha256'], viewport) != (
            1, 'one original same-year Workshop and city queue operation', EXECUTABLE, [1024, 768]):
        raise ValueError(f'Unsupported original campaign location schema at {source.name}')
    geometry_source = source.with_name(f'{source.stem}-geometry.json')
    geometry = json.loads((directory / geometry_source).read_bytes())
    if (geometry['version'], geometry['case'], geometry['campaign_sha256']) != (1, source.stem, sha256(raw).hexdigest()):
        raise ValueError('Measured Workshop geometry belongs to a different campaign')
    common = dict(source=source.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                  case=source.stem, observation_mode=document['mode'], original_epoch='recovery')
    for i, stage in enumerate(document['route']):
        for entry in stage_locations(source, document, ('route', i), stage, kinds):
            yield dict(entry, observation_mode=document['mode'], original_epoch=stage['epoch'],
                       source_receipt_sha256=stage['source']['checkpoint_sha256'])
    controls = {}
    for i, stage in enumerate(document['audit']['measured_stages']):
        meta = dict(common, checkpoint=stage['id'], viewport_sha256=stage['source']['frame_sha256'],
                    source_receipt_sha256=stage['source']['measurement_sha256'])
        for j, element in enumerate(stage['paint']):
            record = rectangle(meta, ('audit', 'measured_stages', i, 'paint', j, 'bounds'),
                               element['label'], element['bounds'], viewport_size=viewport,
                               role=element.get('role'), measurement=element.get('measurement'))
            controls[stage['id'], element['id']] = record
            if 'rectangle' in kinds:
                yield record
    links = {item['index']: (controls[item['stage'], item['element']], item['before_frame']['sha256'])
             for item in document['input_control_links']}
    references = {}
    for i, reading in enumerate(geometry['original_control_witnesses']):
        meta = dict(common, source=geometry_source.as_posix(), checkpoint=reading['named_checkpoint'],
                    viewport_sha256=reading['named_frame_sha256'], source_receipt_sha256=reading['source_receipt_sha256'])
        for j, element in enumerate(reading['paint']):
            record = rectangle(meta, ('original_control_witnesses', i, 'paint', j, 'bounds'),
                               element['label'], element['bounds'], viewport_size=viewport, role=element['role'],
                               measurement='glyph-pixels' if element['role'] == 'text' else 'painted-control')
            if element['id'] == reading['active']:
                references[reading['index']] = (record, reading)
            if 'rectangle' in kinds:
                yield record
    if 'point' not in kinds:
        return
    for field, stage in zip(('queue_before', 'queue_after'), document['route'], strict=True):
        queue = document['audit']['observations'][field]
        yield dict(common, checkpoint=stage['id'], viewport_sha256=stage['source']['frame_sha256'],
                   source_receipt_sha256=stage['source']['checkpoint_sha256'],
                   pointer=pointer(('audit', 'observations', field, 'tile')), label='Resplendent Oak current project',
                   kind='point', space=MAP_TILE, point=queue['tile'], production_project=queue['project'],
                   production_minerals=queue['minerals'],
                   actor={'kind': 'base', 'owner_slot': queue['owner'], 'native_slot': queue['base_slot']})
    for i, action in enumerate(document['original_inputs']):
        if 'point' not in action:
            continue
        index = action['index']
        before = action['before_frame']['sha256']
        if index in links:
            control, measured = links[index]
            extra = {}
        else:
            control, reading = references[index]
            measured = reading['actual_before_frame_sha256']
            extra = {'control_measurement_frame_sha256': measured,
                     'control_region_rgb_sha256': reading['matched_rgb_regions'][reading['active']]}
        if measured != before:
            raise ValueError('Measured Workshop pointer belongs to a different source frame')
        yield dict(common, checkpoint=control['checkpoint'], original_action_index=index, viewport_sha256=before,
                   transport_receipt_sha256=action['transport']['source']['sha256'], native_year=action['native_year'],
                   pointer=pointer(('original_inputs', i, 'point')), label=control['label'], kind='point',
                   point=action['point'], space=VIEWPORT_SPACE, viewport_size=viewport, **extra,
                   related_control={field: control[field] for field in ('source', 'pointer', 'viewport_sha256')})


def solar_flare_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / SOLAR_FLARE_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        yield from stage_locations(SOLAR_FLARE_SOURCE, document, path, stage, kinds)
        if 'point' in kinds and stage['id'] == 'flare-announcement':
            metadata = stage_metadata(SOLAR_FLARE_SOURCE, path, stage)
            yield dict(metadata, pointer='/original_acknowledgment/point', kind='point',
                       space=VIEWPORT_SPACE, label='OK', point=document['original_acknowledgment']['point'],
                       viewport_size=document['coordinates']['viewport_size'])


def asteroid_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / ASTEROID_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    notices = ('asteroid-notice', 'maritime-completion-notice', 'dust-abated-notice')
    acknowledgment_indices = {notice: index for index, notice in enumerate(notices)}
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        yield from stage_locations(ASTEROID_SOURCE, document, path, stage, kinds)
        if 'point' not in kinds or stage['id'] not in acknowledgment_indices:
            continue
        metadata = stage_metadata(ASTEROID_SOURCE, path, stage)
        hit = acknowledgment_indices[stage['id']]
        yield dict(metadata, pointer=pointer(('original_acknowledgments', hit, 'point')), kind='point',
                   space=VIEWPORT_SPACE, label='OK', point=document['original_acknowledgments'][hit]['point'],
                   viewport_size=document['coordinates']['viewport_size'])
        if stage['id'] == 'asteroid-notice':
            for tile, impact in enumerate(document['scoped_terrain']['impact_changes']):
                yield dict(metadata, pointer=pointer(('scoped_terrain', 'impact_changes', tile, 'tile')),
                           kind='point', space=MAP_TILE, label='Changed impact tile', point=impact['tile'])


def acknowledged_campaign_locations(directory, kinds=('rectangle',)):
    for source in (COMMAND_NEXUS_SOURCE, PERIHELION_SOURCE, DATALINKS_CAPTURE_SOURCE):
        if not (directory / source).is_file():
            continue
        document = route_document(directory / source, 'provenance')
        columns = {key: index for index, key in enumerate(document.get('tile_columns', ()))}
        for index, stage in enumerate(document['route']):
            path = ('route', index)
            yield from stage_locations(source, document, path, stage, kinds)
            if 'point' in kinds and 'scoped_tiles' in stage:
                yield from stage_tile_locations(source, path, stage, 'scoped_tiles', columns)
            if 'point' in kinds and (action := stage['original_acknowledgment']):
                metadata = stage_metadata(source, path, stage)
                yield dict(metadata, pointer=pointer((*path, 'original_acknowledgment', 'point')), kind='point',
                           space=VIEWPORT_SPACE, label='OK', point=action['point'],
                           viewport_size=document['coordinates']['viewport_size'])


def gaian_relocation_campaign_locations(directory, kinds=('rectangle',)):
    for name, checkpoint_actions in GAIAN_RELOCATION_ACTIONS.items():
        source = GAIAN_RELOCATION_DIRECTORY / name
        if not (directory / source).is_file():
            continue
        document = route_document(directory / source, 'provenance')
        columns = {key: index for index, key in enumerate(document['tile_columns'])}
        inputs = {action['index']: (index, action) for index, action in enumerate(document['original_inputs'])}
        for index, stage in enumerate(document['route']):
            path = ('route', index)
            yield from stage_locations(source, document, path, stage, kinds)
            if 'point' not in kinds:
                continue
            yield from stage_tile_locations(source, path, stage, 'scoped_tiles', columns)
            if target := checkpoint_actions.get(stage['id']):
                action_index, label = target
                input_index, action = inputs[action_index]
                metadata = stage_metadata(source, path, stage)
                if stage['id'] == 'recovery-save-confirmed':
                    # The stage frame records the map after confirmation.
                    metadata.pop('viewport_sha256')
                yield dict(metadata, pointer=pointer(('original_inputs', input_index, 'point')), kind='point',
                           space=VIEWPORT_SPACE, label=label, point=action['point'],
                           viewport_size=document['coordinates']['viewport_size'])


def pact_break_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / PACT_BREAK_SOURCE
    if not source.is_file():
        return
    document = route_document(source, 'provenance')
    columns = {key: index for index, key in enumerate(document['tile_columns'])}
    for index, stage in enumerate(document['route']):
        path = ('route', index)
        yield from stage_locations(PACT_BREAK_SOURCE, document, path, stage, kinds)
        if 'point' not in kinds:
            continue
        yield from stage_tile_locations(PACT_BREAK_SOURCE, path, stage, 'scoped_tiles', columns)
        if action := stage['original_input']:
            label = 'Superstring Theory' if stage['id'] == 'post-cyberethics-chooser' else 'OK'
            metadata = stage_metadata(PACT_BREAK_SOURCE, path, stage)
            yield dict(metadata, pointer=pointer((*path, 'original_input', 'point')), kind='point',
                       space=VIEWPORT_SPACE, label=label, point=action['point'],
                       viewport_size=document['coordinates']['viewport_size'])
