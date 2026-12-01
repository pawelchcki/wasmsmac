"""Index native locations and measured paint from original campaign routes."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, MAP_TILE, actors, pointer, rectangle
from ui.spatial import VIEWPORT_SPACE


LAL_SOURCE = Path('state_trace/lal-barter-campaign-observations/citizen-gaian-lal-barter.json')
PROBE_SOURCE = Path('state_trace/workshop-probe-campaign-observations/citizen-gaian-workshop-probe.json')
EXPANSION_SOURCE = Path('state_trace/rival-expansion-campaign-observations/citizen-gaian-rival-cities.json')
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
    if 'point' in kinds:
        yield from actors(document, stage, metadata)
    if 'rectangle' in kinds:
        viewport = document['coordinates']['viewport_size']
        for index, control in enumerate(stage['paint']):
            state = {'element_state': {'selected': control['selected']}} if 'selected' in control else {}
            yield rectangle(metadata, (*path, 'paint', index, 'bounds'), control['label'], control['bounds'],
                            viewport_size=viewport, **state)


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
            metadata = stage_metadata(EXPANSION_SOURCE, path, stage)
            for i, tile in enumerate(row['site_tiles']):
                x, y = tile[columns['x']], tile[columns['y']]
                yield dict(metadata, pointer=pointer((*path, 'site_tiles', i)), kind='point', space=MAP_TILE,
                           label=f'Tile ({x},{y})', fields=[columns['x'], columns['y']], point=[x, y],
                           visibility_mask=tile[columns['visibility_mask']], territory_owner_slot=tile[columns['territory_owner_slot']])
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
