"""Catalogue native actors, facility readbacks and original reload controls."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, MAP_TILE, actors, pointer, rectangle
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path('state_trace/new-jerusalem-campaign-observations/believer-new-jerusalem.json')


def base_location(metadata, path, owner, slot, tile):
    label = 'New Jerusalem' if (owner, slot) == (6, 5) else f'Faction {owner} base {slot}'
    return dict(metadata, pointer=pointer(path), kind='point', point=tile, space=MAP_TILE, label=label,
                actor={'kind': 'base', 'owner_slot': owner, 'native_slot': slot})


def new_jerusalem_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / SOURCE
    if not source.is_file():
        return
    document = json.loads(source.read_text())
    viewport = document['viewport']
    if (document['version'] != 1 or document['coordinate_space'] != MAP_TILE
            or document['mode'] != 'one consecutive original campaign with two separate original save reloads'
            or document['session_provenance']['executable_sha256'] != EXECUTABLE
            or viewport != {'space': VIEWPORT_SPACE, 'size': [1024, 768]}):
        raise ValueError('Unsupported original New Jerusalem location schema')
    provenance = dict(source=SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                      case=source.stem)
    if 'point' in kinds:
        for index, row in enumerate(document['primary']):
            path = ('primary', index)
            checkpoint = f"MY{row['year']}"
            metadata = dict(provenance, observation_mode='one-consecutive-original-campaign',
                            checkpoint=checkpoint, checkpoint_pointer=pointer(path), viewport_sha256=row['frame_sha256'])
            if row['world'] is not None:
                yield from actors(document, dict(row, id=checkpoint), metadata)
            else:
                yield base_location(metadata, (*path, 'location', 'tile'), row['location']['owner'],
                                    row['location']['native_slot'], row['location']['tile'])
    for group, mode in (('facility_live_readbacks', 'one-consecutive-original-campaign'),
                        ('facility_save_readbacks', 'fresh-save-replay')):
        for index, row in enumerate(document[group]):
            path = (group, index)
            year = row['year']
            metadata = dict(provenance, observation_mode=mode, checkpoint=f'MY{year}',
                            checkpoint_pointer=pointer(path), facility_source_sha256=row['facility_source_sha256'])
            if 'point' in kinds:
                for i, city in enumerate(row['facilities']):
                    city_metadata = dict(metadata, installed_facility_ids=city['installed_ids'],
                                         viewport_sha256=row['frame_sha256'])
                    yield base_location(city_metadata, (*path, 'facilities', i, 'tile'),
                                        city['owner'], city['slot'], city['tile'])
            if 'rectangle' in kinds and mode == 'fresh-save-replay':
                for key, name in (('load_controls', 'load-file-selected'), ('summary_controls', 'load-world-summary')):
                    controls = dict(metadata, checkpoint=f'MY{year}-{name}', viewport_size=viewport['size'],
                                    reload_receipt_sha256=row['reload_source_sha256'])
                    for i, control in enumerate(row['native_reload'][key]):
                        yield rectangle(controls, (*path, 'native_reload', key, i, 'bounds'),
                                        control['label'], control['bounds'])
