#!/usr/bin/env python3
"""Measure original TRACE1000 Repair Fusion Transport production eligibility."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import load_request, probe_request, write_response
from state_trace import t1000_repair_bay_original as workshop
from state_trace import t1000_repair_catalogue_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
REFERENCE = SOURCE.with_name('observations') / 'smacx-gog-2.0-t1000-repair-bay.json'
aero, campaign, original, oracle, paint, prior, rover = (workshop.aero, workshop.campaign, workshop.original,
                                                        workshop.oracle, workshop.paint, workshop.prior, workshop.rover)
source, require = workshop.source, workshop.require
DIRECTIONS = ((-1, -1), (1, -1), (-2, 0), (2, 0), (-1, 1), (1, 1), (0, -2), (0, 2))


def fingerprint():
    digest = sha256(workshop.fingerprint().encode())
    for path in (SOURCE, CASES, REFERENCE, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def terrain_world(world, fixture):
    terrain = world['world_tiles']
    columns = terrain['tile_columns']
    contour, region = (columns.index(name) for name in ('contour', 'region'))
    cells = {tuple(row[1:3]): {'tile_xy': list(row[1:3]), 'contour': row[contour], 'region': row[region]}
             for row in terrain['tiles']}
    width = fixture['campaign']['width']
    neighbors = {}
    for identity in ('capital', 'city'):
        x, y = fixture[identity]['tile_xy']
        site = cells[x, y]
        neighbors[identity] = {'site': site, 'neighbors': [cells[(x+dx) % width, y+dy] for dx, dy in DIRECTIONS]}
    return {'native_tile_count': len(cells), 'observed_contour_min': min(row['contour'] for row in cells.values()),
            'observed_regions': sorted({row['region'] for row in cells.values()}), **neighbors}


def open_city(driver, trace, start, key):
    if key == 'city':
        return trace.show_oak(driver, start, 'oak-open', True)
    source.orbital.pointer(driver, start, 'world-map', (800, 657))
    target = trace.fixture['capital']['tile_xy']
    width = trace.fixture['campaign']['width']

    def located(image):
        items, _ = aero.earth.map_view(image, trace, 3101)
        center_x, center_y = aero.fungus.capital.projected_point(rover.map_camera.camera(driver), target, width)
        label = prior.glyph(image, trace, 'capital-label', (center_x - 55, center_y + 17, center_x + 55, center_y + 29),
                            aero.MAP_GREEN, 'CHILDREN OF EARTH', alternate='CHILDRERI OF EARTH')
        return [*items, label], {'capital_center_xy': [center_x, center_y]}

    anchor = trace.measured(driver, 'capital-located', located)
    hit = anchor['capital_center_xy']
    label = workshop.contract.elements(anchor)['capital-label']
    require(label['bounds'][0] <= hit[0] < label['bounds'][2] and 0 <= label['bounds'][1] - hit[1] < 55,
            'Original capital glyph and its camera-derived tile center do not agree')
    driver.click(*hit)
    anchor['pointer_input'] = {'click_viewport_point': hit, 'target_tile_xy': target}
    return trace.measured(driver, 'capital-open', lambda im: source.capital_view(im, trace))


def production_picker(driver, image, trace, base_slot):
    picker, widgets = aero.picker, aero.city.widgets
    with closing(original.NativeMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW) or
                not memory.word(root + widgets.WIN_VISIBLE) & 1):
            raise VisionError('Original city production picker is still opening')
        owner, base, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        columns, rows, count, width, height, _, _, capacity = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        expected_base = memory.address(rover.production.BASE_TABLE + base_slot * rover.production.BASE_STRIDE)
        if (owner, base, columns, rows, width, height, capacity) != (1, expected_base, 5, 4, 135, 108, 20):
            raise ProtocolError('Original city picker window or grid registration differs')
        if not 0 <= selected < count <= 128 or not 0 <= first < count:
            raise VisionError('Original city picker indices are still preparing')
        scroll = root + picker.PICKER_SCROLL
        if memory.word(scroll) != memory.address(picker.SCROLL_CLASS):
            raise VisionError('Original city production scroll class is unavailable')
        scrollbar_visible = bool(memory.word(scroll + widgets.WIN_VISIBLE) & 1)
        lists = [workshop.predecessor.picker_rows(memory, root + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
    options = [{'native_id': identity, 'label': label, 'details': [line1, line2]}
               for (identity, label), (_, line1), (_, line2) in zip(*lists, strict=True)]
    items = []
    for index, option in enumerate(options[first:first + capacity], first):
        area = aero.city.naval.native_cell_region(index - first)
        x, y, right, _ = area
        identity = f'option-{index}'
        focused = image.getpixel((x + 5, y + 2)) == picker.FOCUS_COLOR
        if focused != (index == selected):
            raise VisionError('Original city production paint and native focus disagree')
        label = option['label']
        label_area = (x + 3, y + 4, right - 2, y + 33)
        title_palette = picker.TITLE_COLORS | {(218, 134, 119)}
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['native_id'], selected=focused),
                      paint.element(identity + '-label', 'text', label, paint.bounds(image, label_area, title_palette),
                                    'glyph-pixels', identity)))
        for i, caption in enumerate(option['details'], 1):
            if caption:
                top, bottom = ((y + 81, y + 94), (y + 94, y + 105))[i - 1]
                box = paint.bounds(image, (x + 2, top, right - 2, bottom), {picker.DETAIL_COLOR})
                items.append(paint.element(f'{identity}-detail-{i}', 'text', caption, box, 'glyph-pixels', identity))
        if focused:
            items.append(paint.element(identity + '-focus', 'selection-highlight', label,
                                       paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', identity))
    for identity, area in picker.FOOTER:
        x, y, right, bottom = area
        items.extend(aero.city.control(image, trace, identity, identity.upper(), area, (x + 5, y + 3, right - 5, bottom - 2)))
    if scrollbar_visible:
        shade = {(53, 61, 115), (17, 50, 79)}
        for identity, caption, area, role in (
                ('scroll-up', 'Scroll up', (865, 84, 886, 107), 'button'),
                ('scroll-thumb', 'Scroll position', (865, 108, 886, 479), 'scroll-thumb'),
                ('scroll-down', 'Scroll down', (865, 479, 886, 500), 'button')):
            items.append(paint.element(identity, role, caption, paint.bounds(image, area, shade), 'painted-scrollbar'))
    return items, {'catalogue': {'options': options, 'selected_index': selected, 'first_index': first,
                                 'visible_capacity': capacity, 'scrollbar_visible': scrollbar_visible}}



def catalogue(driver, trace, point, city):
    slot = point[city]['native_slot']
    group = 'oak' if city == 'city' else 'capital'
    oracle.click_center(driver, point, 'change')

    def measure(image, first=None):
        items, details = production_picker(driver, image, trace, slot)
        options = details['catalogue']['options']
        if first is not None and details['catalogue']['first_index'] != first:
            raise VisionError('Original Choose Production page is not ready')
        offered = [index for index, row in enumerate(options)
                   if row['native_id'] == 72 or row['label'] == 'Repair Fusion Transport']
        return items, {**details, 'target_indices': offered, 'scoped_city': city}

    initial = trace.measured(driver, f'{group}-choose', measure)
    source.key(driver, initial, 'Home')
    home = trace.measured(driver, f'{group}-choose-home', lambda image: measure(image, 0))
    require(initial['catalogue']['options'] == home['catalogue']['options'],
            'Original Home changed the native production catalogue')
    oracle.click_center(driver, home, 'cancel')
    read_city = (lambda image: source.rocky.view(image, trace, True)) if city == 'city' else (
        lambda image: source.capital_view(image, trace))
    returned = trace.measured(driver, f'{group}-choose-canceled', read_city)
    require(returned['world_sha256'] == point['world_sha256'], 'Original Cancel changed the sampled complete city world')
    source.key(driver, returned, 'Escape')
    map_point = trace.ready_map(driver, f'{group}-map-restored', 3101, world_map=True)
    return map_point, home['target_indices']


def capture(args, fixture, folder):
    save, session, witness = workshop.inputs(args.inputs, fixture)
    require(sha256(REFERENCE.read_bytes()).hexdigest() == fixture['workshop_reference_sha256'],
            'Frozen original Repair Bay Apply trace differs')
    ref = read_json(REFERENCE)
    require(ref['repeat'] == 2, 'Original Repair Bay Apply trace was not independently repeated')
    expected, = ref['observations']
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = oracle.Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        require(all(driver.metadata[k] == session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Original TRACE1000 runtime differs from its sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        require(not any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()),
                'Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == fixture['campaign']['map_sha256'], 'Original TRACE1000 startup map differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = workshop.load(driver, trace, folder, save, fixture)
        require(raw == witness['native'], 'Original TRACE1000 restored a different native world')
        end = workshop.run_route(driver, trace, witness['prototype_registry'])
        require(expected['output'] == {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                                      'load': loaded, 'trace': trace.trace, 'end': end}, 'Original Workshop prefix differs')
        start = trace.ready_map(driver, 'production-map-start', 3101, world_map=True)
        complete = workshop.predecessor.full_world(trace, start)
        before = aero.canonical_world(complete)
        registered, = [row for row in complete['prototype_registry'] if row['slot'] == 72]
        require(registered == workshop.contract.REGISTERED, 'Original registered Repair Fusion Transport differs')
        availability = {}
        for key in ('capital', 'city'):
            city = open_city(driver, trace, start, key)
            start, availability[key] = catalogue(driver, trace, city, key)
        prefix_count = len(expected['output']['trace'])
        points = trace.trace[prefix_count:]
        for point in points:
            require(aero.canonical_world(workshop.predecessor.full_world(trace, point)) == before,
                    f'Original catalogue inspection changed the underlying world at {point["id"]}')
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'workshop_prefix_count': prefix_count, 'registered_design': registered,
                          'terrain': terrain_world(complete, fixture), 'availability': availability, 'trace': points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    require(not args.inputs.stat().st_mode & 0o077 and (args.pilot or load_request() == probe_request(suite)),
            'Original TRACE1000 requires its owner-only fixture')
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient space for fresh private original')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original raw captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE1000 production capture: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    require(fingerprint() == digest, 'Original TRACE1000 production reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'],
                    workshop_reference_sha256=case['input']['workshop_reference_sha256'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        prefix, = read_json(REFERENCE)['observations']
        contract.validate(output, case['input'], prefix['output'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
