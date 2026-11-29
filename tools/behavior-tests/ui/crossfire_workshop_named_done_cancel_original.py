#!/usr/bin/env python3
"""Trace original compact Workshop Cancel and Done on a named Laser draft."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_workshop_obsolete_original as compact
from ui import crossfire_workshop_rename_original as rename
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-named-done-cancel.json'
FUNDED = compact.FUNDED
COMPACT, PAINT, CITY, WORKSHOP = compact.COMPACT, compact.PAINT, compact.CITY, compact.WORKSHOP
FUNDED_ADAPTER = compact.funded
ALGORITHM = 'ui.crossfire_workshop_named_done_cancel.v1'
SLOT = FUNDED_ADAPTER.SOURCE


def fingerprint():
    digest = sha256(compact.fingerprint().encode())
    for path in (Path(__file__), CASES, FUNDED, Path(rename.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def reference(spec):
    suite = read_json(FUNDED_ADAPTER.CASES)
    record = read_json(FUNDED)
    output, = validate_observations(record, suite).values()
    fixture = suite['cases'][0]['input']
    paired = {key: fixture[key] for key in ('viewport', 'video_mode', 'seed', 'pointer_park')}
    prefix = output['trace'][:5]
    if (record['repeat'] != 2 or spec['fixture'] != paired or spec['prefix_through'] != 'laser'
            or [row['id'] for row in prefix] != ['map', 'tour', 'workshop', 'weapon', 'laser']):
        raise ProtocolError('Original compact named draft requires the verified Laser opening')
    applied = next(row['native'] for row in output['trace'] if row['id'] == 'apply')
    return fixture, prefix, record['reference'], applied


def prepare_source(driver, metadata):
    source = FUNDED_ADAPTER.UPGRADE.prepare_source(driver)
    maps = driver.work / 'game/maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = COMPACT.original.base.arid_map()
    (maps / 'PLANET.MP').write_bytes(terrain)
    digest = sha256(terrain).hexdigest()
    if (source != metadata['gaian_source'] or digest != metadata['map_sha256'] or any(
        driver.metadata[key] != metadata[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
    )):
        raise ProtocolError('Original compact named draft requires the paired executable, assets, source and map')
    return source, digest


def prepare_draft(driver, vision, directory, fixture, prefix):
    setup = directory / 'paired-setup'
    setup.mkdir()
    trace = []
    prior = None
    for step, expected in zip(fixture['steps'][:len(prefix)], prefix, strict=True):
        name = step['id']
        compact.perform(driver, step, prior, fixture)
        point = COMPACT.settle(driver, vision, setup / f'{name}.png',
                               lambda image: FUNDED_ADAPTER.checkpoint(driver, image, vision, step, None))
        prior = point['native']
        if name != expected['id'] or prior != expected['native']:
            raise ProtocolError(f'Original compact named draft differs from the accepted opening at {name}')
        if name in ('workshop', 'weapon', 'laser'):
            trace.append(point)
    return trace


def editor_selection(image, vision):
    reader = PAINT.Painter(image, vision)
    dialog = rename.dialog
    outline = dialog.dialog_outline(image, (166, 248, 634, 354))
    reader.elements.append(element('editor', 'dialog', 'Unit name', outline, 'painted-outline'))
    reader.add('heading', 'panel', 'Name prompt', (174, 254, 627, 279), {dialog.OUTLINE}, 'painted-frame', 'editor')
    reader.glyph('heading-label', 'WHAT SHALL WE CALL THIS UNIT TYPE?', (249, 258, 546, 276),
                 dialog.BLUE, 'heading', verify=True)
    reader.add('field', 'field', 'Name', (177, 285, 621, 316), {dialog.OUTLINE}, 'painted-frame', 'editor', focused=True)
    reader.glyph('name-label', 'NAME:', (182, 291, 222, 308), PAINT.TEXT, 'field', verify=True)
    reader.add('name-selection', 'selection', 'Selected default name', (223, 288, 618, 311),
               {rename.FIELD_SELECTION}, 'painted-selection', 'field', selected=True)
    left, top, right, bottom = reader.elements[-1]['bounds']
    reader.glyph('default-name', 'LASER INFANTRY', (left + 1, top + 1, right - 1, bottom - 1),
                 dialog.BLACK, 'name-selection', verify=True)
    reader.button('editor-ok', 'OK', (179, 323, 397, 343), 'editor', verify=True)
    reader.button('editor-cancel', 'CANCEL', (401, 323, 619, 343), 'editor', verify=True)
    return {'elements': reader.elements}


def production_paint(image, vision, picker, step, name):
    options = picker['options']
    expected_ids = [65, 64, 2, 0, 69, 73]
    if step['published']:
        expected_ids.insert(0, SLOT)
    if [row['id'] for row in options] != expected_ids or picker['selected_index'] != step['selected']:
        raise COMPACT.VisionError('Waiting for the original compact named draft production offers')
    if step['published'] and options[0]['label'] != name:
        raise ProtocolError('Original compact Change does not name the published native design')

    titles = CITY.picker.TITLE_COLORS | {(218, 134, 119), (88, 140, 44)}
    details = {CITY.picker.DETAIL_COLOR}
    items, focus = [], []
    for index in range(picker['capacity']):
        left, top = 63 + 135 * (index % 5), 4 + 108 * (index // 5)
        identity = f'production-{index}'
        card = (left, top, left + 134, top + 107)
        option = options[index] if index < len(options) else None
        label = option['label'].upper() if option else None
        selected = image.getpixel((left + 2, top + 1)) == CITY.picker.FOCUS_COLOR
        items.append(element(identity, 'option', label, bounds(image, card, CITY.picker.CARD_EDGE),
                             'painted-border', selected=selected, occupied=option is not None,
                             native_id=option['id'] if option else None))
        first = (left + 4, top + 3, left + 132, top + 19)
        if option is None:
            if any(pixel in titles for pixel in image.crop(first).getdata()):
                raise COMPACT.VisionError('Original compact Change paints a label in an unused card')
        else:
            title = FUNDED_ADAPTER.glyph(image, vision, f'{identity}-title-0', first, titles, identity)
            title['label'] = title['label'].replace('COLONY POX', 'COLONY POD')
            if title['label'] != ('THE MERCHANT' if option['id'] == 73 else label):
                raise COMPACT.VisionError(f'Original compact Change painted title differs from {label}')
            items.append(title)
            if option['id'] == 73:
                items.append(FUNDED_ADAPTER.glyph(image, vision, f'{identity}-title-1',
                                                 (left + 4, top + 19, left + 132, top + 31),
                                                 titles, identity, 'EXCHANGE'))
            for line, (start, end) in enumerate(((81, 93), (93, 107))):
                content = option['details'][line]
                if content:
                    box = (left + 4, top + start, left + 132, top + end)
                    items.append(element(f'{identity}-detail-{line}', 'text', content.upper(),
                                         bounds(image, box, details), 'glyph-pixels', identity))
        if selected:
            focus.append(index)
            items.append(element('production-focus', 'selection-highlight', label,
                                 bounds(image, card, {CITY.picker.FOCUS_COLOR}), 'painted-highlight', identity,
                                 selected=True))
    if focus != [picker['selected_index']]:
        raise COMPACT.VisionError('Original compact Change focus differs between paint and native state')
    for index, label in enumerate(('HELP', 'WORKSHOP', 'OK', 'CANCEL')):
        left = 194 + 103 * index
        identity = f'picker-{label.lower()}'
        items.extend((
            element(identity, 'button', label,
                    bounds(image, (left, 330, left + 100, 353), PAINT.spatial.CONTROL_FILL), 'painted-control'),
            FUNDED_ADAPTER.glyph(image, vision, f'{identity}-label', (left + 6, 334, left + 94, 348),
                                 {(0, 0, 0)}, identity, label),
        ))
    return {'elements': items, 'picker': picker}


def observe(driver, image, vision, step, spec, stock, named):
    view = step['view']
    state = FUNDED_ADAPTER.read_native(driver)
    expected = named if step['published'] else stock
    if FUNDED_ADAPTER.map_state(state) != expected:
        raise ProtocolError(f'Original compact named draft changes outside the observed commit at {step["id"]}')
    modals = {'workshop': 1, 'weapon': 2, 'selected': 2, 'typed': 2, 'picker': 1}
    opened = view in ('workshop', 'weapon', 'selected', 'typed')
    if (state['workshop_open'], state['modal_state']) != (opened, modals.get(view, 0)):
        raise COMPACT.VisionError(f'Waiting for original compact named draft view at {step["id"]}')
    if opened:
        slot, weapon, custom = step['draft']
        expected_draft = {'slot': slot, 'chassis_id': 0, 'weapon_id': weapon, 'armor_id': 0, 'reactor_id': 1,
                          'ability_flags': 0, 'custom_name': spec['name'] if custom else ''}
        if state['draft'] != expected_draft:
            raise COMPACT.VisionError('Waiting for original compact named draft recipe and type name')
    registration = compact.registered_city(driver, 'city' if view == 'city-tour' else view)
    if view == 'selected':
        paint = editor_selection(image, vision)
    elif view == 'typed':
        paint = rename.editor_paint(image, vision, True, spec['name'])
    elif view == 'picker':
        paint = production_paint(image, vision, registration['picker'], step, spec['name'])
    else:
        adapted = dict(step, turn=1)
        if view == 'workshop':
            adapted['draft'] = [*step['draft'][:2], 0]
        paint = FUNDED_ADAPTER.checkpoint(driver, image, vision, adapted, None)['paint']
    if 'roster_column' in step:
        column = step['roster_column']
        card = paint['roster'][column]
        if not (card['occupied'] and card['label'] == '3. RAY'
                and card['selected'] == (view == 'workshop' and state['draft']['slot'] == SLOT)):
            raise COMPACT.VisionError('Waiting for the original compact named design roster card')
    return {'id': step['id'], 'native': state,
            'presentation': {key: registration[key] for key in ('city_visible', 'picker_visible')},
            'paint': dict(paint, space=PAINT.spatial.VIEWPORT_SPACE, size=list(image.size))}


def perform(driver, step, previous, fixture, name):
    if step['action'] == 'type-name':
        subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '65', name], env=driver.env,
                       check=True, timeout=12)
    else:
        FUNDED_ADAPTER.perform(driver, step, previous, fixture)
    time.sleep(.65)
    compact.park_pointer(driver, fixture)


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, reference_metadata, applied = reference(spec)
    stock = FUNDED_ADAPTER.map_state(prefix[0]['native'])
    named = deepcopy(FUNDED_ADAPTER.map_state(applied))
    FUNDED_ADAPTER.design(named, SLOT)['name'] = spec['name']
    if dict(named, prototypes=[row for row in named['prototypes'] if row['slot'] != SLOT]) != stock:
        raise ProtocolError('Original compact named draft reference changes more than one prototype')
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact named draft requires the declared physical viewport')
        source, digest = prepare_source(driver, reference_metadata)
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        trace = prepare_draft(driver, vision, directory, fixture, prefix)
        for step in spec['steps']:
            perform(driver, step, trace[-1]['native'], fixture, spec['name'])
            point = COMPACT.settle(
                driver, vision, directory / f'{step["id"]}.png',
                lambda image: observe(driver, image, vision, step, spec, stock, named)
            )
            trace.append(point)
        if COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original compact named draft changed the physical viewport')
        metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=digest, gaian_source=source,
                        funded_reference_sha256=sha256(FUNDED.read_bytes()).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'desktop': desktop, 'matched_prefix': [row['id'] for row in prefix], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact named draft exits')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact named draft algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-workshop-named-done-cancel-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact named draft adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
