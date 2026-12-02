"""Index measured locations from the original same-year Armor picker replay."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, MAP_TILE, pointer
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path('state_trace/recovered-campaign-observations/citizen-gaian-my3361-resonance-and-cancel.json')


def measured_rectangles(paint, path, metadata, viewport):
    for i, element in enumerate(paint):
        space = element['space']
        fields = {k: element[k] for k in ('measurement', 'native_armor', 'original_shielding') if k in element}
        if space == VIEWPORT_SPACE:
            fields['viewport_size'] = viewport
        yield dict(metadata, pointer=pointer((*path, i, 'bounds')), kind='rectangle', label=element['label'],
                   bounds=element['bounds'], space=space, **fields)


def resonance_workshop_locations(directory, kinds=('rectangle',)):
    path = directory / SOURCE
    if not path.is_file():
        return
    document = json.loads(path.read_bytes())
    viewport = document['viewport']
    if (document['schema_version'], document['executable_sha256'], viewport) != (1, EXECUTABLE, [1024, 768]):
        raise ValueError('Unsupported original Armor picker location schema')
    common = dict(source=SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                  case=SOURCE.stem, observation_mode='original same-year Workshop replay')
    earlier = document['earlier_picker']
    if 'rectangle' in kinds:
        meta = dict(common, checkpoint='MY3341:armor-picker', viewport_sha256=earlier['viewport_sha256'],
                    source_receipt_sha256=earlier['source_receipt_sha256'])
        yield from measured_rectangles(earlier['paint'], ('earlier_picker', 'paint'), meta, viewport)
    for i, action in enumerate(document['original_actions']):
        if 'point' not in action:
            continue
        ordinal = action['index']
        stage = ('original_actions', i)
        named, actual = action['observed_frame_sha256'], action['actual_frame_sha256']
        meta = dict(common, checkpoint=f'MY3361:input-{ordinal}', original_action_index=ordinal,
                    source_receipt_sha256=action['source_receipt_sha256'])
        if 'rectangle' in kinds:
            yield from measured_rectangles(action['paint'], (*stage, 'paint'),
                                           dict(meta, viewport_sha256=named), viewport)
        if 'point' in kinds:
            j, control = next((j, element) for j, element in enumerate(action['paint'])
                              if element['id'] == action['activated_control'])
            x, y = action['point']
            x0, y0, x1, y1 = control['bounds']
            if control['space'] != VIEWPORT_SPACE or not (x0 <= x < x1 and y0 <= y < y1):
                raise ValueError('Original Armor route click falls outside its observed control')
            yield dict(meta, pointer=pointer((*stage, 'point')), kind='point', space=VIEWPORT_SPACE,
                       point=action['point'], label=control['label'], viewport_size=viewport, viewport_sha256=actual,
                       control_pointer=pointer((*stage, 'paint', j, 'bounds')), control_viewport_sha256=named,
                       control_measurement_frame_sha256=actual, control_region_rgb_sha256=action['control_crop_rgb_sha256'])
    if 'point' in kinds:
        terminal = document['terminal']
        oak = terminal['oak_queue_after']
        yield dict(common, checkpoint='MY3361:returned-map', viewport_sha256=terminal['terminal_frame_sha256'],
                   source_receipt_sha256=terminal['terminal_original_world_sha256'], kind='point', space=MAP_TILE,
                   label='Oak Workshop design production', pointer=pointer(('terminal', 'oak_queue_after', 'tile')),
                   point=oak['tile'], native_turn=document['native_turn'], production_project=oak['project'],
                   production_minerals=oak['minerals'], actor={'kind': 'base', 'owner_slot': oak['owner'],
                                                              'native_slot': oak['base_slot']})
