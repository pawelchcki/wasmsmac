#!/usr/bin/env python3
"""Trace original 800×600 Workshop Obsolete, city eligibility, and restoration."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import struct
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_workshop_upgrade_original as funded
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-workshop-obsolete.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-upgrade.json'
COMPACT, PAINT, CITY = funded.COMPACT, funded.PAINT, funded.city
WORKSHOP, ROSTER = funded.WORKSHOP, funded.roster
ALGORITHM = 'ui.crossfire_workshop_obsolete.v1'
SOURCE = funded.SOURCE
OPTIONS = (66, 65, 64, 2, 0, 69, 73)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
RED_SCOPE = (313, 72, 493, 92)


def fingerprint():
    digest = sha256(funded.fingerprint().encode())
    for source in (Path(__file__), CASES, FUNDED):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def original_prefix(spec):
    document = read_json(funded.CASES)
    record = read_json(FUNDED)
    output, = validate_observations(record, document).values()
    fixture = document['cases'][0]['input']
    condition = {key: fixture[key] for key in ('viewport', 'video_mode', 'seed', 'pointer_park', 'starting_stock')}
    if record['repeat'] != 2 or spec['matched_fixture'] != condition or spec['prefix_through'] != 'built-design':
        raise ProtocolError('Original compact Obsolete requires the frozen funded production prefix')
    end = next(i for i, point in enumerate(output['trace']) if point['id'] == 'built-design')
    return fixture, output['trace'][:end + 1], record['reference']


def park_pointer(driver, fixture):
    PAINT.action(driver, ['move', 19, 19])
    PAINT.action(driver, ['move', *fixture['pointer_park']])


def perform(driver, step, previous, fixture):
    funded.perform(driver, step, previous, fixture)
    time.sleep(.65)
    if step['view'] == 'workshop':
        park_pointer(driver, fixture)


def approach(driver, vision, directory, fixture, prefix):
    retained = []
    previous = None
    setup = directory / 'paired-setup'
    setup.mkdir()
    for step, expected in zip(fixture['steps'][:len(prefix)], prefix, strict=True):
        name = step['id']
        perform(driver, step, previous, fixture)
        point = COMPACT.settle(driver, vision, setup / f'{name}.png',
                               lambda image: funded.checkpoint(driver, image, vision, step, None))
        previous = point['native']
        if name != expected['id'] or previous != expected['native']:
            raise ProtocolError(f'Original compact Obsolete differs from the funded native prefix at {name}')
        if name in ('hold-turn', 'built-design'):
            retained.append(point)
    return retained


def registered_city(driver, view):
    memory = CITY.queue.QueueMemory(driver)
    try:
        base = memory.address(CITY.picker.BASE_WINDOW)
        picker = memory.address(CITY.picker.PICKER_WINDOW)
        city_visible, picker_visible = (
            bool(memory.word(address + CITY.widgets.WIN_VISIBLE) & 1) for address in (base, picker)
        )
        if (city_visible, picker_visible) != (view in ('city', 'picker'), view == 'picker'):
            raise COMPACT.VisionError('Waiting for original compact Obsolete city and picker visibility')
        result = {'city_visible': city_visible, 'picker_visible': picker_visible}
        if city_visible and memory.word(base + CITY.CITY_ID, signed=True) != 0:
            raise ProtocolError('Original compact Obsolete opened a different city')
        if not picker_visible:
            return result
        owner, address, focus, _, first = struct.unpack(
            '<iIiii', memory.read(picker + CITY.picker.PICKER_OWNER, 20)
        )
        grid = struct.unpack('<8i', memory.read(picker + CITY.picker.PICKER_GRID, 32))
        columns, rows, count, width, height, _, _, capacity = grid
        original_base = memory.address(CITY.actors.BASES_ADDRESS)
        if ((owner, address, first) != (1, original_base, 0) or
                (columns, rows, width, height, capacity) != (5, 3, 135, 108, 15)
                or not -1 <= focus < count <= capacity):
            raise ProtocolError('Original compact Obsolete picker grid, focus or owner changed')
        if (memory.word(picker) != memory.address(CITY.picker.PICKER_CLASS)
                or memory.word(picker + CITY.widgets.WIN_PARENT) != base):
            raise ProtocolError('Original compact Obsolete picker no longer belongs to the city')
        lists = [CITY.picker.native_option_list(memory, picker + CITY.picker.PICKER_FIRST_LIST + i *
                                              CITY.picker.PICKER_LIST_BYTES, count) for i in range(3)]
        result['picker'] = {'selected_index': focus, 'columns': columns, 'rows': rows, 'capacity': capacity,
                            'cell_stride': [width, height], 'options': [
                                {'id': number, 'label': name, 'details': [first, second]}
                                for (number, name), (_, first), (_, second) in zip(*lists, strict=True)
                            ]}
        return result
    finally:
        memory.close()


def picker_paint(image, vision, picker, marked):
    expected = OPTIONS[1:] if marked else OPTIONS
    if tuple(row['id'] for row in picker['options']) != expected or picker['selected_index'] != (-1 if marked else 0):
        raise COMPACT.VisionError('Original compact Change offers or native selection differ')
    title_ink = CITY.picker.TITLE_COLORS | {(218, 134, 119), (88, 140, 44)}
    rows = []
    focused = []
    for index in range(picker['capacity']):
        option = picker['options'][index] if index < len(expected) else None
        left, top = 63 + 135 * (index % 5), 4 + 108 * (index // 5)
        cell = (left, top, left + 134, top + 107)
        title_box = (left + 4, top + 3, left + 132, top + 29)
        selected = image.getpixel((left + 2, top + 1)) == CITY.picker.FOCUS_COLOR
        name = f'production-{index}'
        if selected:
            focused.append(index)
        if option is None:
            label = None
            early = (left + 4, top + 3, left + 132, top + 19)
            if any(pixel in title_ink for pixel in image.crop(early).getdata()):
                raise COMPACT.VisionError('Original compact Change has a title in an unused cell')
        else:
            label = option['label'].upper()
        rows.append(element(name, 'option', label, bounds(image, cell, CITY.picker.CARD_EDGE), 'painted-border',
                            selected=selected, occupied=option is not None, native_id=option['id'] if option else None))
        if option:
            if option['id'] == 73:
                words = ('THE MERCHANT', 'EXCHANGE')
                scopes = [(left + 4, top + y1, left + 132, top + y2) for y1, y2 in ((3, 19), (19, 31))]
            else:
                words = (label,)
                scopes = [(title_box[0], title_box[1], title_box[2], top + 19)]
            for line, (expected_text, scope) in enumerate(zip(words, scopes, strict=True)):
                title = funded.glyph(image, vision, f'{name}-title-{line}', scope, title_ink, name)
                if title['label'] == 'COLONY POX':
                    title['label'] = 'COLONY POD'
                if title['label'] != expected_text:
                    raise COMPACT.VisionError(f'Original compact Change title differs from native option {label}')
                rows.append(title)
            for line, (y1, y2) in enumerate(((81, 93), (93, 107))):
                detail = option['details'][line]
                if detail:
                    ink = bounds(image, (left + 4, top + y1, left + 132, top + y2), {CITY.picker.DETAIL_COLOR})
                    rows.append(element(f'{name}-detail-{line}', 'text', detail.upper(), ink, 'glyph-pixels', name))
        if selected:
            rows.append(element('production-focus', 'selection-highlight', label,
                                bounds(image, cell, {CITY.picker.FOCUS_COLOR}), 'painted-highlight', name,
                                selected=True))
    if focused != ([] if marked else [0]):
        raise COMPACT.VisionError('Original compact Change painted selection differs from native selection')
    for index, label in enumerate(('HELP', 'WORKSHOP', 'OK', 'CANCEL')):
        left = 194 + index * 103
        name = f'picker-{label.lower()}'
        rows.extend((
            element(name, 'button', label, bounds(image, (left, 330, left + 100, 353), PAINT.spatial.CONTROL_FILL),
                    'painted-control'),
            funded.glyph(image, vision, f'{name}-label', (left + 6, 334, left + 94, 348), {(0, 0, 0)}, name, label),
        ))
    return {'elements': rows, 'picker': picker}


def abbreviated_title(image, vision, scope):
    from PIL import Image, ImageOps

    crop = image.crop(scope)
    mask = Image.new('L', crop.size)
    mask.putdata([0 if pixel == WHITE else 255 for pixel in crop.getdata()])
    ink = ImageOps.invert(mask).getbbox()
    if ink is None:
        raise COMPACT.VisionError('Original compact Workshop obsolete title has no white glyphs')
    padded = ImageOps.expand(mask.crop(ink), 8, 255)
    label = vision.text(padded.resize((padded.width * 2, padded.height * 2), Image.Resampling.LANCZOS))
    if label != 'OBSOLET':
        raise COMPACT.VisionError(f'Original compact Workshop obsolete title differs: {label}')
    return label


def marked_roster(reader):
    image = reader.image
    reader.panel('roster', 'Design roster', (3, 530, 545, 596))
    for identity, label, region in (
        ('roster-left', 'Show earlier roster slots', (9, 541, 27, 587)),
        ('roster-right', 'Show later roster slots', (517, 541, 542, 587)),
    ):
        reader.add(identity, 'button', label, region, {PAINT.DARK_TEXT, PAINT.BLUE_ART}, 'painted-icon', 'roster')
    cells = []
    for column in range(10):
        left = 26 + column * 49
        name = f'roster-{column}'
        title = (left + 1, 540, left + 48, 551)
        stats = (left + 2, 575, left + 48, 585)
        marked = WHITE in set(image.crop(title).getdata())
        ink = WHITE if marked else PAINT.ROSTER_TEXT
        occupied = ink in set(image.crop(stats).getdata())
        lines = [(abbreviated_title(image, reader.ocr, title) if marked else
                  COMPACT.text(image, reader.ocr, title, {ink})['label'], title)]
        if not occupied:
            second = (left + 2, 551, left + 48, 562)
            lines.append((COMPACT.text(image, reader.ocr, second, {ink})['label'], second))
        label = ' '.join(word for word, _ in lines)
        selected = image.getpixel((left + 32, 541)) in PAINT.HIGHLIGHT
        reader.add(name, 'option', label, (left, 537, left + 49, 589), PAINT.FRAME, 'painted-frame', 'roster',
                   selected=selected, occupied=occupied, column=column)
        for index, (word, scope) in enumerate(lines):
            reader.glyph(f'{name}-name-{index}', word, scope, ink, name)
        if occupied:
            reader.art(f'{name}-icon', label, (left + 3, 550, left + 47, 577), name)
            reader.glyph(f'{name}-value', None, stats, ink, name)
        cells.append({'column': column, 'label': label, 'selected': selected,
                      'occupied': occupied, 'obsolete_marker': marked})
    if sum(cell['obsolete_marker'] for cell in cells) != 1:
        raise COMPACT.VisionError('Original compact Workshop Obsolete roster requires one white marked design')
    return cells


def workshop_paint(driver, image, vision, step):
    window, local = WORKSHOP.geometry.native_bounds(driver)
    reader = PAINT.Painter(image, vision)
    ROSTER.presets_and_footer(reader)
    cells = marked_roster(reader) if step['marked'] else ROSTER.roster(reader)
    preview = ROSTER.draft_controls(reader, window, local)
    if preview['preview_name'] != step['preview'] or [c['column'] for c in cells if c['selected']] != [step['column']]:
        raise COMPACT.VisionError('Original compact Workshop Obsolete preview or painted roster selection differs')
    selected_source = step['draft'] == SOURCE
    marked_source = step['marked'] and selected_source
    if not marked_source and RED in set(image.crop(RED_SCOPE).getdata()):
        raise COMPACT.VisionError('Original compact Workshop has a red banner outside the selected obsolete design')
    if selected_source:
        green = {(116, 156, 56)}
        name = funded.glyph(image, vision, 'context-name', (121, 405, 237, 425),
                            {PAINT.DARK_TEXT}, 'context', 'LASER INFANTRY')
        active = funded.glyph(image, vision, 'context-active', (123, 438, 235, 451),
                              green, 'context', '1 ACTIVE')
        building = funded.glyph(image, vision, 'context-building', (122, 451, 237, 463), green, 'context')
        if building['label'] == 'LIN PREDUCTION':
            building['label'] = '1 IN PRODUCTION'
        if building['label'] != '1 IN PRODUCTION':
            raise COMPACT.VisionError('Original compact Workshop source design usage differs')
        reader.elements.extend((name, active, building))
        if marked_source:
            reader.elements.append(funded.glyph(image, vision, 'context-obsolete', (120, 464, 235, 472),
                                                 green, 'context', 'OBSOLETE'))
    controls = {key: {'local_bounds': shape, 'native_client_bounds': WORKSHOP.geometry.geometry.translate_rect(
        shape, *window['client_bounds'][:2])} for key, shape in local.items()}
    return {'preview': preview, 'roster': cells, 'elements': reader.elements,
            'native_window': {'native_client_bounds': window['client_bounds'], 'local_surface': window['local_surface']},
            'native_controls': controls}


def sample_banner(driver, vision, directory, point, seconds):
    samples = directory / f"{point['id']}-banner-samples"
    samples.mkdir()
    deadline = time.monotonic() + seconds
    runs = []
    banner = None
    sample = 0
    while time.monotonic() < deadline:
        path = samples / f'{sample:03}.png'
        driver.snapshot(path)
        if funded.read_native(driver) != point['native']:
            raise ProtocolError('Original compact Obsolete banner sampling changed the selected design or native world')
        with vision.Image.open(path) as source:
            image = source.convert('RGB')
        visible = RED in set(image.crop(RED_SCOPE).getdata())
        if not runs or visible != runs[-1]:
            runs.append(visible)
        if visible:
            if banner is None:
                banner = funded.glyph(image, vision, 'preview-obsolete', RED_SCOPE, {RED}, 'preview')
                banner['label'] = banner['label'].replace('OBSGLETE', 'OBSOLETE')
            elif bounds(image, RED_SCOPE, {RED}) != banner['bounds']:
                raise ProtocolError('Original compact Obsolete red glyph bounds shifted within the sampling window')
        sample += 1
        time.sleep(.09)
    if sample < 8:
        raise ProtocolError('Original compact Obsolete banner sampling did not collect enough frames')
    diagnostics = {'samples': sample, 'transitions': runs, 'visible_glyph': banner}
    (samples / 'visibility.json').write_text(json.dumps(diagnostics, indent=2) + '\n')


def observe(driver, image, vision, step, baseline):
    state = funded.read_native(driver)
    view = step['view']
    if ((state['workshop_open'], state['modal_state'], state['world']['turn'])
            != (view == 'workshop', int(view in ('workshop', 'picker')), 2)):
        raise COMPACT.VisionError('Waiting for original compact Obsolete modal and year')
    current = funded.design(state, SOURCE)
    if current is None or current['obsolete_for_player'] != step['marked']:
        raise COMPACT.VisionError('Waiting for original compact Obsolete native flag')
    if view == 'workshop' and state['draft']['slot'] != step['draft']:
        raise COMPACT.VisionError('Waiting for original compact Obsolete native draft')
    expected = deepcopy(funded.map_state(baseline))
    funded.design(expected, SOURCE)['obsolete_for_player'] = step['marked']
    if funded.map_state(state) != expected:
        raise ProtocolError('Original compact Obsolete changed a world or design field outside the selected flag')
    registered = registered_city(driver, view)
    if view == 'workshop':
        paint = workshop_paint(driver, image, vision, step)
    elif view == 'city':
        paint = funded.city_paint(image, vision, 'LASER INFANTRY')
        paint['elements'].append(funded.glyph(
            image, vision, 'city-turns', (34, 563, 126, 576), {(68, 100, 160)}, expected='TURNS: 16'
        ))
    elif view == 'picker':
        paint = picker_paint(image, vision, registered['picker'], step['marked'])
    else:
        paint = WORKSHOP.layout.read_map(image, vision, 2102)
    return {'id': step['id'], 'native': state,
            'presentation': {key: registered[key] for key in ('city_visible', 'picker_visible')},
            'paint': dict(paint, space=PAINT.spatial.VIEWPORT_SPACE, size=list(image.size))}


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, prior_meta = original_prefix(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact Obsolete needs the declared physical viewport')
        source = funded.UPGRADE.prepare_source(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = COMPACT.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        map_digest = sha256(terrain).hexdigest()
        if (source != prior_meta['gaian_source'] or map_digest != prior_meta['map_sha256'] or any(
            driver.metadata[key] != prior_meta[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
        )):
            raise ProtocolError('Original compact Obsolete executable, faction source or map differs')
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        trace = approach(driver, vision, directory, fixture, prefix)
        baseline = trace[-1]['native']
        for step in spec['steps']:
            perform(driver, step, trace[-1]['native'], fixture)
            point = COMPACT.settle(driver, vision, directory / f'{step["id"]}.png',
                                   lambda image: observe(driver, image, vision, step, baseline))
            if step.get('sample_banner'):
                sample_banner(driver, vision, directory, point, spec['banner_sample_seconds'])
            trace.append(point)
        if COMPACT.small.device(driver) != desktop:
            raise ProtocolError('Original compact Obsolete changed the physical viewport')
        metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=map_digest, gaian_source=source,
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
        raise ProtocolError('Expected the declared original compact Workshop Obsolete route')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact Workshop Obsolete algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-workshop-obsolete-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact Workshop Obsolete adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
