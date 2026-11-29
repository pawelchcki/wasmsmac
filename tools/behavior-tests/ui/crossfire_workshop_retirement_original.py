#!/usr/bin/env python3
"""Trace original compact Workshop Retire with a built and producing design."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import time
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_workshop_obsolete_original as compact
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-retirement.json'
FROZEN = UI / 'observations/smacx-gog-2.0-crossfire-workshop-obsolete.json'
LARGE = UI / 'observations/smacx-gog-2.0-design-workshop-built-retirement.json'
FUNDED, COMPACT, PAINT = compact.funded, compact.COMPACT, compact.PAINT
QUOTE, CITY = FUNDED.large, compact.CITY
ALGORITHM = 'ui.crossfire_workshop_retirement.v1'
SOURCE = FUNDED.SOURCE
STOCKPILE = -69


def fingerprint():
    digest = sha256(compact.fingerprint().encode())
    for path in (Path(__file__), CASES, FROZEN, LARGE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def compare_state(state, expected):
    if FUNDED.map_state(state) != expected:
        raise ProtocolError('Original compact retirement changed an observed field beyond the source unit, design or project')


def after_retiring(baseline):
    expected = deepcopy(FUNDED.map_state(baseline))
    FUNDED.set_project(expected, STOCKPILE)
    unit = FUNDED.born_unit(expected)
    if unit['prototype_id'] != SOURCE:
        raise ProtocolError('Original compact retirement requires the built source design')
    expected['world']['units'].remove(unit)
    expected['prototypes'] = [unit for unit in expected['prototypes'] if unit['slot'] != SOURCE]
    return expected


def workshop_paint(driver, image, vision, step):
    paint = FUNDED.workshop_paint(driver, image, vision)
    if paint['preview']['preview_name'] != step['preview']:
        raise COMPACT.VisionError('Waiting for the original compact Workshop retirement draft')
    if [row['column'] for row in paint['roster'] if row['selected']] != [step['column']]:
        raise COMPACT.VisionError('Waiting for the original compact Workshop retirement roster selection')
    if not step['retired']:
        green = {(116, 156, 56)}
        name = FUNDED.glyph(image, vision, 'context-name', (121, 405, 237, 425),
                            {PAINT.DARK_TEXT}, 'context', 'LASER INFANTRY')
        in_use = FUNDED.glyph(image, vision, 'context-active', (123, 438, 235, 451), green, 'context', '1 ACTIVE')
        building = FUNDED.glyph(image, vision, 'context-building', (122, 451, 237, 463), green, 'context')
        if building['label'] == 'LIN PREDUCTION':
            building['label'] = '1 IN PRODUCTION'
        if building['label'] != '1 IN PRODUCTION':
            raise COMPACT.VisionError('Waiting for the original compact Workshop retirement source counts')
        paint['elements'].extend((name, in_use, building))
    return paint


def dialog_shell(image, before, outline):
    from PIL import ImageChops

    difference = ImageChops.difference(image, before)
    sides = []
    # The Retire control beneath the dialog repaints in the right side band.
    for left, top, right, bottom in ((125, 164, 210, 440), (597, 164, 675, 321), (597, 341, 675, 440)):
        ink = difference.crop((left, top, right, bottom)).getbbox()
        if ink is None:
            raise COMPACT.VisionError('Original compact Retire has an empty dialog side band')
        sides.append([ink[0] + left, ink[1] + top, ink[2] + left, ink[3] + top])
    exterior = FUNDED.union(sides)
    if not QUOTE.contract.contains(exterior, outline) or any(
        value == edge for value, edge in zip(exterior, (125, 164, 675, 440), strict=True)
    ):
        raise COMPACT.VisionError('Original compact Retire exterior does not contain its observed inset')
    return exterior


def normalized_glyph(image, vision, identity, scope, palette, parent, expected):
    text = FUNDED.glyph(image, vision, identity, scope, palette, parent)
    text['label'] = text['label'].replace('“', '"').replace('”', '"')
    if text['label'] != expected:
        raise COMPACT.VisionError(f'Waiting for original compact Retire {identity}: {text["label"]}')
    return text


def warning_paint(image, vision, before, selected):
    caption = 'CHIEF ENGINEER'
    outline = compact.ROSTER.dialog.dialog_outline(image, (139, 174, 660, 426))
    frame = {QUOTE.GREEN_OUTLINE}
    blue = {QUOTE.TEXT_INK}
    black = {QUOTE.BLACK_INK}
    items = [
        element('warning', 'dialog', caption, dialog_shell(image, before, outline), 'painted-difference'),
        element('warning-inset', 'frame', 'Dialog inset', outline, 'painted-outline', 'warning'),
        element('heading', 'panel', 'Heading', bounds(image, (146, 182, 653, 209), frame),
                'painted-frame', 'warning-inset'),
        FUNDED.glyph(image, vision, 'caption', (305, 185, 490, 204), blue, 'heading', caption),
        element('illustration', 'image', 'Chief Engineer illustration',
                bounds(image, (146, 211, 350, 334), {QUOTE.PORTRAIT_OUTLINE}), 'painted-frame', 'warning-inset'),
        element('message', 'panel', 'Retirement warning', bounds(image, (351, 209, 653, 291), frame),
                'painted-frame', 'warning-inset'),
    ]
    lines = (
        (213, 232, 'DO YOU WISH TO RETIRE THE "LASER INFANTRY"'),
        (232, 250, 'DESIGN? 1 UNIT OF THAT TYPE STILL IN OPERATION WILL'),
        (250, 269, 'BE DISBANDED.'),
    )
    for i, (top, bottom, label) in enumerate(lines):
        items.append(normalized_glyph(image, vision, f'message-line-{i}', (353, top, 643, bottom),
                                      blue, 'message', label))
    choices = (
        ('decline', 'NEVER MIND.', 343, 362, (155, 344, 252, 361)),
        ('confirm', 'RETIRE "LASER INFANTRY" DESIGN.', 365, 384, (155, 366, 400, 383)),
    )
    active = []
    for i, (identity, label, top, bottom, scope) in enumerate(choices):
        selected_in_paint = image.getpixel((623, top + 9)) in QUOTE.CHOICE_HIGHLIGHT
        band = (150, top, 649, bottom)
        items.extend((
            element(identity, 'option', label, bounds(image, band, PAINT.spatial.CONTROL_FILL),
                    'painted-control', 'warning-inset', selected=selected_in_paint),
            normalized_glyph(image, vision, f'{identity}-label', scope, black, identity, label),
        ))
        if selected_in_paint:
            active.append(i)
            items.append(element('choice-focus', 'selection-highlight', label,
                                 bounds(image, band, QUOTE.CHOICE_HIGHLIGHT),
                                 'painted-highlight', identity, selected=True))
    if active != [selected]:
        raise COMPACT.VisionError('Waiting for the original compact Retire choice focus')
    items.extend((
        element('ok', 'button', 'OK', bounds(image, (150, 391, 649, 414), PAINT.spatial.CONTROL_FILL),
                'painted-control', 'warning-inset'),
        FUNDED.glyph(image, vision, 'ok-label', (383, 394, 415, 412), black, 'ok', 'OK'),
    ))
    return {'elements': items, 'selected_index': selected, 'disbanded_units_named': 1}


def town_map(image, vision):
    paint = FUNDED.WORKSHOP.layout.read_map(image, vision, 2103)
    green = {(16, 228, 0)}
    project = FUNDED.glyph(image, vision, 'map-project', (387, 247, 477, 263), green)
    project['label'] = project['label'].replace('STOCKOILE', 'STOCKPILE').replace('ENERPY', 'ENERGY')
    if project['label'] != 'STOCKPILE ENERGY':
        raise COMPACT.VisionError('Waiting for original compact Retire Stockpile Energy map glyphs')
    project['bounds'] = bounds(image, (374, 247, 490, 263), green)
    project['label'] = f'({project["label"]})'
    paint['elements'].extend((
        FUNDED.glyph(image, vision, 'map-base-name', (372, 226, 488, 247), green, expected="GAIA'S LANDING"),
        element('map-base-art', 'image', "Gaia's Landing", bounds(image, (413, 194, 450, 214), {(116, 156, 56)}),
                'painted-base-pixels'),
        project,
    ))
    return paint


def city_paint(image, vision, energy):
    white = {(235, 235, 235)}
    treasury = FUNDED.glyph(image, vision, 'energy-value', (115, 314, 142, 330),
                            {FUNDED.WORKSHOP.STOCK.WORKSHOP_TEXT}, expected=str(energy))
    energy_label = FUNDED.glyph(image, vision, 'energy-label', (62, 316, 116, 330), {(68, 100, 160)})
    energy_label['label'] = energy_label['label'].replace('ENEROY:', 'ENERGY:')
    if energy_label['label'] != 'ENERGY:':
        raise COMPACT.VisionError('Waiting for original compact Retire city treasury caption')
    items = [
        FUNDED.glyph(image, vision, 'city-name', (302, 417, 496, 450), {CITY.city.TITLE},
                     expected="GAIA'S LANDING"),
        element('production-pane', 'panel', 'Production', bounds(image, (4, 400, 137, 595), CITY.OUTLINE),
                'painted-frame'),
        element('project-art', 'image', 'Stockpile Energy illustration',
                bounds(image, (24, 404, 119, 472), {(232, 212, 140), (128, 128, 43)}),
                'painted-illustration-pixels', 'production-pane'),
        FUNDED.glyph(image, vision, 'project-line-0', (6, 470, 134, 489), white, 'production-pane', 'STOCKPILE'),
        FUNDED.glyph(image, vision, 'project-line-1', (6, 489, 134, 504), white, 'production-pane', 'ENERGY'),
        energy_label,
        treasury,
    ]
    for identity, label, scope in (
        ('city-change', 'CHANGE', (138, 543, 239, 568)), ('city-ok', 'OK', (410, 354, 588, 374))
    ):
        button = CITY.painted_button(image, vision, scope, label)
        items.extend((
            element(identity, 'button', label, button['bounds'], 'painted-control'),
            element(f'{identity}-label', 'text', label, button['glyph_bounds'], 'glyph-pixels', identity),
        ))
    turns_scope = (34, 563, 126, 576)
    if (68, 100, 160) in set(image.crop(turns_scope).getdata()):
        raise COMPACT.VisionError('Original compact Retire Stockpile Energy unexpectedly shows a turn estimate')
    return {'elements': items, 'project': 'STOCKPILE ENERGY', 'turn_estimate_visible': False}


def picker_paint(image, vision, picker):
    if [row['id'] for row in picker['options']] != [65, 64, 2, 0, 69, 73] or picker['selected_index'] != 4:
        raise COMPACT.VisionError('Waiting for original compact Retire Stockpile Energy offers and focus')
    titles = CITY.picker.TITLE_COLORS | {(218, 134, 119), (88, 140, 44)}
    details = {CITY.picker.DETAIL_COLOR}
    items, focus = [], []
    for index in range(picker['capacity']):
        option = picker['options'][index] if index < len(picker['options']) else None
        left, top = 63 + 135 * (index % 5), 4 + 108 * (index // 5)
        name = f'production-{index}'
        cell = (left, top, left + 134, top + 107)
        label = option['label'].upper() if option else None
        selected = image.getpixel((left + 2, top + 1)) == CITY.picker.FOCUS_COLOR
        items.append(element(name, 'option', label, bounds(image, cell, CITY.picker.CARD_EDGE), 'painted-border',
                             occupied=option is not None, native_id=option['id'] if option else None, selected=selected))
        first_title = (left + 4, top + 3, left + 132, top + 19)
        if option is None:
            if any(color in titles for color in image.crop(first_title).getdata()):
                raise COMPACT.VisionError('Original compact Retire empty Change cell has painted title ink')
        else:
            title = FUNDED.glyph(image, vision, f'{name}-title-0', first_title, titles, name)
            expected = 'THE MERCHANT' if option['id'] == 73 else label
            title['label'] = title['label'].replace('COLONY POX', 'COLONY POD')
            if title['label'] != expected:
                raise COMPACT.VisionError('Original compact Retire Change painted and native title differ')
            items.append(title)
            if option['id'] == 73:
                items.append(FUNDED.glyph(image, vision, f'{name}-title-1', (left + 4, top + 19, left + 132, top + 31),
                                          titles, name, 'EXCHANGE'))
            for line, (y1, y2) in enumerate(((81, 93), (93, 107))):
                scope = (left + 4, top + y1, left + 132, top + y2)
                identity = f'{name}-detail-{line}'
                if option['id'] == 69:
                    text = FUNDED.glyph(image, vision, identity, scope, details, name)
                    text['label'] = text['label'].replace('MINERALS TE ENERGY', 'MINERALS TO ENERGY')
                    if text['label'] != ('1 ENERGY PER TURN', 'MINERALS TO ENERGY')[line]:
                        raise COMPACT.VisionError('Original compact Retire Stockpile Energy detail differs')
                else:
                    text = element(identity, 'text', None, bounds(image, scope, details), 'glyph-pixels', name)
                items.append(text)
        if selected:
            focus.append(index)
            items.append(element('production-focus', 'selection-highlight', label,
                                 bounds(image, cell, {CITY.picker.FOCUS_COLOR}), 'painted-highlight', name,
                                 selected=True))
    if focus != [picker['selected_index']]:
        raise COMPACT.VisionError('Original compact Retire native and painted Change focus differ')
    for i, label in enumerate(('HELP', 'WORKSHOP', 'OK', 'CANCEL')):
        left = 194 + 103 * i
        name = f'picker-{label.lower()}'
        items.extend((
            element(name, 'button', label, bounds(image, (left, 330, left + 100, 353), PAINT.spatial.CONTROL_FILL),
                    'painted-control'),
            FUNDED.glyph(image, vision, f'{name}-label', (left + 6, 334, left + 94, 348),
                         {(0, 0, 0)}, name, label),
        ))
    return {'elements': items, 'picker': picker}


def observe(driver, image, vision, step, baseline, retired, advanced, before):
    state = FUNDED.read_native(driver)
    view = step['view']
    is_workshop = view in ('workshop', 'warning')
    modal = {'workshop': 1, 'warning': 2, 'picker': 1}.get(view, 0)
    if (state['workshop_open'], state['modal_state'], state['world']['turn']) != (
        is_workshop, modal, step['turn']
    ):
        raise COMPACT.VisionError('Waiting for original compact Retire view and mission year')
    if is_workshop and (state['draft']['slot'], state['draft']['weapon_id']) != (SOURCE, 0 if step['retired'] else 1):
        raise COMPACT.VisionError('Waiting for original compact Retire native draft')
    if step['turn'] == 2:
        compare_state(state, retired if step['retired'] else FUNDED.map_state(baseline))
    elif advanced is not None:
        compare_state(state, advanced)
    else:
        home = FUNDED.gaian_base(state)
        own = [unit for unit in state['world']['units'] if unit['owner'] == 1]
        expected_own = [unit for unit in retired['world']['units'] if unit['owner'] == 1]
        if ((home['project_id'], home['raw_minerals'], state['energy']['1']) != (STOCKPILE, 0, 114)
                or own != expected_own or state['prototypes'] != retired['prototypes']
                or state['map_selection'] != {'mode': 0, 'unit_runtime_id': -1}
                or state['cities'][0] != retired['cities'][0]):
            raise COMPACT.VisionError('Waiting for original compact Retire settled first year of Stockpile Energy')
    city = compact.registered_city(driver, view)
    if view == 'warning':
        paint = warning_paint(image, vision, before, step['selection'])
    elif view == 'workshop':
        paint = workshop_paint(driver, image, vision, step)
    elif view == 'map':
        paint = town_map(image, vision)
    elif view == 'city':
        paint = city_paint(image, vision, state['energy']['1'])
    else:
        paint = picker_paint(image, vision, city['picker'])
    return {'id': step['id'], 'native': state,
            'presentation': {key: city[key] for key in ('city_visible', 'picker_visible')},
            'paint': dict(paint, space=PAINT.spatial.VIEWPORT_SPACE, size=list(image.size))}


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, original = compact.original_prefix(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact Retire needs the declared physical viewport')
        source = FUNDED.UPGRADE.prepare_source(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = COMPACT.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        map_digest = sha256(terrain).hexdigest()
        if (source != original['gaian_source'] or map_digest != original['map_sha256'] or any(
            driver.metadata[key] != original[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
        )):
            raise ProtocolError('Original compact Retire executable, faction source or map differs')
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        trace = compact.approach(driver, vision, directory, fixture, prefix)
        baseline = trace[-1]['native']
        retired = after_retiring(baseline)
        advanced = None
        with vision.Image.open(directory / 'paired-setup/built-design.png') as frame:
            before = frame.convert('RGB')
        for step in spec['steps']:
            compact.perform(driver, step, trace[-1]['native'], fixture)
            if step['view'] == 'warning':
                compact.park_pointer(driver, fixture)
            path = directory / f'{step["id"]}.png'
            point = COMPACT.settle(driver, vision, path, lambda image: observe(
                driver, image, vision, step, baseline, retired, advanced, before
            ))
            if step['id'] == 'leave-workshop':
                advanced = FUNDED.map_state(point['native'])
            if step['view'] == 'workshop':
                with vision.Image.open(path) as frame:
                    before = frame.convert('RGB')
            trace.append(point)
        if COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original compact Retire changed the physical viewport')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=map_digest, gaian_source=source,
                        funded_reference_sha256=sha256(compact.FUNDED.read_bytes()).hexdigest(),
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
        raise ProtocolError('Expected the original compact Workshop Retire route')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact Workshop Retire contract differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-workshop-retirement-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact Retire adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=digest),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
