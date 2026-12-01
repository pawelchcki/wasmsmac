"""Project the typed original MY3171 Habitation Dome availability and Cancel record."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


FACTS_SHA256 = '018ba5ad3729fb8a6f14c68658c6fbae37a8cf093954b6828ba124a328722e20'
MODE = 'original-campaign-same-year-availability-extension-v1'
CASE = 'gaian-my3171-habitation-dome-availability-cancel'
ARCHIVE = Path('state_trace/original-campaign-sidecar-observations') / f'{CASE}.json'
ARCHIVE_SHA256 = 'd5b677066ccaf2f85b58f8d7a8e615f19d18703b9a042d63062228a8f3c5fcac'
STAGES = ('map-before', 'capital-open', 'picker-open', 'picker-focused', 'picker-cancelled', 'map-after')
CONTROLS = (None, 'change', 'dome-card', 'cancel', 'close-city')
POINTS = ([186, 228], [187, 724], [648, 338], [665, 515], [648, 524])
SIZE = [1024, 768]
MAP_SPACE = 'original-map-tile'
VIEWPORT_SPACE = 'viewport-pixels-top-left'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def paint(identity, label, bounds, role, measurement, **extra):
    return dict(id=identity, label=label, bounds=bounds, role=role, measurement=measurement, **extra)


def glyph(identity, row):
    return paint(identity, row['text'], row['bounds'], 'text', 'glyph-pixels')


def project(encoded):
    require(sha256(encoded).hexdigest() == FACTS_SHA256, 'typed original source digest differs')
    facts = json.loads(encoded)
    require(facts['record_type'] == MODE and facts['native_tile_count'] == len(POINTS), 'unexpected typed source')
    trace = []
    for source in facts['distinct_original_stages']:
        trace.append(dict(id=source['label'], original_world=source['original_world'],
                          original_frame=source['original_frame'], paint=[]))
    trace[0]['paint'] = [glyph('city-map-label', facts['painted_city_label'])]
    for index in (1, 4):
        trace[index]['paint'] = [
            glyph('city-title', facts['painted_city_panel_title']),
            paint('change', 'Change', facts['original_change'], 'button', 'painted-control'),
            paint('close-city', 'Close', facts['original_city_close'], 'button', 'painted-control'),
        ]
    for index, (native, receipt) in enumerate(zip(facts['native_picker_projections'],
                                                  facts['original_native_picker_reads'], strict=True), 2):
        stage = trace[index]
        stage.update(native_picker=native, picker_receipt=receipt)
        stage['paint'] = [
            paint('dome-card', native['authored']['label'], native['measured_controls']['card'],
                  'option', 'painted-card-frame', selected=native['selected_index'] == native['authored_index']),
            paint('ok', 'OK', native['measured_controls']['ok'], 'button', 'painted-control'),
            paint('cancel', 'Cancel', native['measured_controls']['cancel'], 'button', 'painted-control'),
        ]
    trace[3]['paint'].extend(glyph(identity, sample) for identity, sample in zip(
        ('dome-title', 'dome-mineral-message', 'dome-effect'), facts['painted_dome'], strict=True))
    trace[3]['paint'].append(paint('dome-focus', trace[3]['native_picker']['authored']['label'],
                                  facts['focused_border'], 'selection', 'painted-focus-border', focused=True))
    for index, (row, control) in enumerate(zip(facts['original_input_journal'], CONTROLS, strict=True)):
        stage = trace[index]
        stage['original_input'] = dict(event=row['event'], before=row['frames'][0], after=row['frames'][1],
                                       next_stage=trace[index + 1]['id'])
        if control is not None:
            stage['original_input']['control'] = control
    document = {
        'schema_version': 1, 'observation_mode': MODE, 'case': CASE,
        'provenance': {'typed_facts_sha256': FACTS_SHA256, 'extension_sha256': facts['source_sha256'],
                       'owner_tar_sha256': facts['owner_tar_sha256'], 'prior_seal': facts['authentic_previous_seal'],
                       'prior_save_receipt': facts['previous_save'], 'prior_terminal_receipt': facts['original_terminal']},
        'coordinates': {'viewport_size': facts['viewport']['size'], 'viewport_space': VIEWPORT_SPACE,
                        'map_space': MAP_SPACE, 'bounds': 'half-open XYXY'},
        'world_scope': {'native_turn': facts['native_turn'], 'mission_year': facts['year'],
                        'completed_turns': facts['completed_turns'], 'faction_slots': facts['original_faction_ids'],
                        'units': facts['total_units'], 'cities': 40, 'terrain_rows': facts['total_tile_rows'],
                        'city_count_source': 'owner supplied scoped world census',
                        'complete_native_world_exact_before_after': facts['original_native_full_world_exact'],
                        'map_world_exact_before_after': facts['map_before_and_closed_complete_native_world_exact'],
                        'selected_actor': facts['centered_game_map_camera']},
        'city': {'name': 'Children of Earth', 'native': facts['actual_original_city'],
                 'queue': facts['actual_original_city_queue'],
                 'facility_receipt': facts['original_native_facility_witness']},
        'trace': trace,
        'outcome': {'picker_cancelled': True, 'queue_and_facilities_preserved': True,
                    'displayed_numeric_price': None, 'displayed_turn_estimate': None,
                    'picker_ok_issued': False, 'turn_submitted': False},
        'source_limit': facts['source_limit'],
    }
    validate(document)
    return document


def contains(bounds, point):
    left, top, right, bottom = bounds
    x, y = point
    return left <= x < right and top <= y < bottom


def validate(document):
    require((document['schema_version'], document['observation_mode'], document['case']) == (1, MODE, CASE),
            'wrong original case')
    require(document['provenance']['typed_facts_sha256'] == FACTS_SHA256, 'typed source is unpinned')
    require(document['coordinates']['viewport_size'] == SIZE, 'wrong physical viewport')
    scope = document['world_scope']
    require((scope['native_turn'], scope['mission_year'], scope['completed_turns'], scope['faction_slots'],
             scope['cities'], scope['units'], scope['terrain_rows']) == (1071, 3171, 1070, list(range(1, 8)), 40, 1661, 1600)
            and scope['complete_native_world_exact_before_after'] is True
            and scope['map_world_exact_before_after'] is True, 'wrong scoped original world')
    city = document['city']
    require(city['name'] == 'Children of Earth' and city['native']['population'] == 14
            and (city['native']['runtime_id'], city['native']['owner'], city['native']['x'], city['native']['y'],
                 city['native']['project_id'], city['native']['raw_minerals']) == (38, 1, 0, 38, -69, 0)
            and city['queue'] == {'base_slot': 38, 'owner': 1, 'tile': [0, 38], 'project': -69,
                                  'waiting': [], 'minerals': 0}, 'original city queue or native city differs')
    require(document['outcome'] == {'picker_cancelled': True, 'queue_and_facilities_preserved': True,
                                   'displayed_numeric_price': None, 'displayed_turn_estimate': None,
                                   'picker_ok_issued': False, 'turn_submitted': False},
            'unsupported numeric price, estimate or completion')
    trace = document['trace']
    require(tuple(s['id'] for s in trace) == STAGES, 'wrong original stage order')
    stages = [s['original_frame']['sha256'] for s in trace]
    worlds = [s['original_world']['sha256'] for s in trace]
    require(worlds[0] == worlds[1] == worlds[4] == worlds[5] and worlds[2] == worlds[3] != worlds[0],
            'original world receipts differ across cancellation')
    require(stages[1] == stages[4], 'returned city paint differs from original city receipt')
    for index, (stage, point, control) in enumerate(zip(trace[:-1], POINTS, CONTROLS, strict=True)):
        item = stage['original_input']
        require(item['event'] == {'index': 4135 + index, 'action': 'click', 'point': point,
                                  'screen': f'action-{4135 + index}', 'native_year': 3171}
                and item['next_stage'] == STAGES[index + 1] and item.get('control') == control,
                'wrong original action or control')
        before, after = item['before']['sha256'], item['after']['sha256']
        require((before == stages[index]) == (index != 0)
                and (after == stages[index + 1]) == (index != 4), 'original action and stage frame bindings differ')
        if control:
            matches = [row for row in stage['paint'] if row['id'] == control]
            require(len(matches) == 1 and contains(matches[0]['bounds'], point), 'click misses exact measured control')
    require('original_input' not in trace[-1], 'unexpected input on returned map')
    open_picker, focused = (trace[i]['native_picker'] for i in (2, 3))
    require(open_picker['native_options'] == focused['native_options']
            and [open_picker['selected_index'], focused['selected_index']] == [24, 18],
            'wrong picker options or original focus')
    for index, native in enumerate((open_picker, focused), 2):
        require((native['native_turn'], native['city_slot'], native['owner'], native['city_tile'],
                 native['first_index'], native['visible'], native['authored_index'],
                 len(native['native_options'])) == (1071, 38, 1, [0, 38], 5, 20, 18, 27)
                and native['authored_visible'] is True
                and native['authored'] == native['native_options'][18]
                == {'id': 25, 'label': 'Habitation Dome', 'details': ['-No Minerals-', 'Increase Population Limit']}
                and native['frame_sha256'] == stages[index] and native['checkpoint_sha256'] == worlds[index],
                'wrong native picker receipt or offer')
    expected_ids = (
        ('city-map-label',), ('city-title', 'change', 'close-city'), ('dome-card', 'ok', 'cancel'),
        ('dome-card', 'ok', 'cancel', 'dome-title', 'dome-mineral-message', 'dome-effect', 'dome-focus'),
        ('city-title', 'change', 'close-city'), (),
    )
    for s, ids in zip(trace, expected_ids, strict=True):
        require(tuple(row['id'] for row in s['paint']) == ids, 'unknown or unmeasured paint row')
        for row in s['paint']:
            x0, y0, x1, y1 = row['bounds']
            require(0 <= x0 < x1 <= SIZE[0] and 0 <= y0 < y1 <= SIZE[1], 'paint outside physical viewport')
    require(not contains(trace[0]['paint'][0]['bounds'], POINTS[0]), 'map click conflated with city label')


def encode(document):
    return (json.dumps(document, indent=2, ensure_ascii=False) + '\n').encode()


def original_locations(directory, kinds):
    """Emit only the exact pinned original sidecar and its measured projections."""
    path = directory / ARCHIVE
    if not path.is_file():
        return
    encoded = path.read_bytes()
    require(sha256(encoded).hexdigest() == ARCHIVE_SHA256, 'original sidecar digest differs')
    doc = json.loads(encoded)
    validate(doc)
    receipt = doc['provenance']['extension_sha256']
    common = dict(source=ARCHIVE.as_posix(), case=CASE, edition='alien-crossfire',
                  observation_mode=MODE, source_receipt_sha256=receipt)
    city = doc['city']
    tile = '/city/queue/tile'
    if 'point' in kinds:
        yield dict(common, pointer=tile, checkpoint='capital-open', kind='point', space=MAP_SPACE,
                   label=city['name'], point=city['queue']['tile'], production_project=city['queue']['project'],
                   production_minerals=city['queue']['minerals'],
                   actor={'kind': 'base', 'owner_slot': 1, 'native_slot': 38})
    for index, stage in enumerate(doc['trace']):
        stem = f'/trace/{index}'
        frame = dict(common, checkpoint=stage['id'], checkpoint_pointer=stem,
                     viewport_sha256=stage['original_frame']['sha256'],
                     space=VIEWPORT_SPACE, viewport_size=SIZE)
        controls = {}
        for j, row in enumerate(stage['paint']):
            pointer = f'{stem}/paint/{j}/bounds'
            controls[row['id']] = (pointer, row['label'])
            if 'rectangle' in kinds:
                state = {k: row[k] for k in ('selected', 'focused') if k in row}
                yield dict(frame, pointer=pointer, kind='rectangle', label=row['label'],
                           bounds=row['bounds'], role=row['role'], measurement=row['measurement'],
                           **({'element_state': state} if state else {}))
        if 'point' in kinds and (action := stage.get('original_input')):
            control = action.get('control')
            if control is None:
                label = city['name']
                links = {'target_tile_pointer': tile}
            else:
                pointer, label = controls[control]
                links = {'control_pointer': pointer, 'control_id': control}
            yield dict(dict(frame, viewport_sha256=action['before']['sha256']),
                       pointer=f'{stem}/original_input/event/point', kind='point',
                       label=label, point=action['event']['point'], original_action_index=action['event']['index'],
                       after_checkpoint=action['next_stage'],
                       after_viewport_sha256=action['after']['sha256'], **links)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('facts', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    output = encode(project(args.facts.read_bytes()))
    with args.out.open('xb') as stream:
        stream.write(output)


if __name__ == '__main__':
    main()
