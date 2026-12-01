"""Index observed locations from the original Lal barter and later Commerce readback."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, MAP_TILE, actors, pointer, rectangle
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path('state_trace/lal-barter-campaign-observations/citizen-gaian-lal-barter.json')
TRADE_CHECKPOINT = 'barter-confirmed-and-treaty-offered'


def lal_barter_campaign_locations(directory, kinds=('rectangle',)):
    source = directory / SOURCE
    if not source.is_file():
        return
    document = json.loads(source.read_text())
    provenance = document['session_provenance']
    viewport = provenance['viewport']
    if (document['version'] != 1 or document['mode'] != 'one consecutive original campaign'
            or provenance['executable_sha256'] != EXECUTABLE or viewport != [1024, 768]
            or document['coordinates'] != {'world': MAP_TILE, 'paint': VIEWPORT_SPACE, 'viewport_size': viewport}):
        raise ValueError('Unsupported Lal barter campaign location schema')

    stages = [(('route', index), stage) for index, stage in enumerate(document['route'])]
    stages.append((('later_capital_commerce',),
                   dict(document['later_capital_commerce'], id='later-capital-commerce')))
    for path, stage in stages:
        checkpoint = stage['id']
        metadata = dict(source=SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                        case=source.stem, observation_mode='one-consecutive-original-campaign',
                        checkpoint=checkpoint, checkpoint_pointer=pointer(path),
                        viewport_sha256=stage['source']['frame_sha256'])
        if 'point' in kinds:
            yield from actors(document, stage, metadata)
            if checkpoint == TRADE_CHECKPOINT:
                for index, (x, y, before, after) in enumerate(document['trade_visibility_changes']):
                    yield dict(metadata, pointer=pointer(('trade_visibility_changes', index)),
                               kind='point', space=MAP_TILE, label=f'Tile ({x},{y})', fields=[0, 1],
                               point=[x, y], visibility_mask_before=before, visibility_mask_after=after)
        if 'rectangle' in kinds:
            for index, control in enumerate(stage['paint']):
                state = {'element_state': {'selected': control['selected']}} if 'selected' in control else {}
                yield rectangle(metadata, (*path, 'paint', index, 'bounds'), control['label'], control['bounds'],
                                viewport_size=viewport, **state)
