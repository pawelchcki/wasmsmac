#!/usr/bin/env python3
"""Measure a stock original Thermal Borehole warning, work and completion."""

import argparse
import json
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
from struct import unpack_from
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_production_original as production
from state_trace import world_locations_original as world_locations
from state_trace import workshop_t950_condenser_original as branch
from state_trace import workshop_t950_land_raise_shortfall_original as shortfall
from state_trace import workshop_t950_terraform_cancel_original as cancel_order
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-thermal-borehole.json'
DOCUMENT = HERE / 'workshop-t950-thermal-borehole-contract.md'
soil, stock, original, prior = branch.soil, branch.stock, branch.original, branch.prior
replay, campaign, paint, city, glyph = branch.replay, branch.campaign, branch.paint, branch.city, branch.glyph
BEGIN, SHARED_WORLD_END, CAMERA_SHIFT, END, QUOTED_TURNS = 956, 959, 962, 967, 12
SITE, SIZE = soil.SITE, soil.SIZE
BOREHOLE = 'CONSTRUCT THERMAL BOREHOLE (12 TURNS)'
FARM_ITEMS, BOREHOLE_ITEMS = 0x20109402, 0x21101402
INVALID_POPULATIONS = ((14, 2, (23, 1), 7, 8, 2291), (20, 2, (19, 5), 6, 7, 536583), (27, 2, (13, 1), 6, 8, 1163))
NEIGHBOR_CLIMATE = ([3, 37], [7, 37], [5, 39], [6, 36], [6, 38])


def fingerprint():
    digest = sha256(branch.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(shortfall.__file__), Path(cancel_order.__file__),
                 Path(production.__file__), Path(world_locations.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(directory, spec):
    fields = ('soil_case', 'soil_archive_sha256', 'source_save_sha256', 'shared_field_checkpoints', 'work_tile')
    if set(spec) != {*fields, 'native_turn', 'gaian_reserve'} or (spec['native_turn'], spec['gaian_reserve']) != (BEGIN, 0):
        raise ProtocolError('Original TRACE950 Thermal Borehole branch source differs')
    return shortfall.sources(directory, {**{field: spec[field] for field in fields},
                                        'native_turn': BEGIN, 'gaian_reserve': 0, 'quoted_raise_cost': shortfall.COST})


def warning(image, vision, continued):
    frame_color = stock.preset.spatial.FRAME_GREEN
    runs = stock.special.NESTED.runs
    top = list(runs(range(245, 779), lambda x: image.getpixel((x, 255)) == frame_color, (480, 520)))
    sides = [list(runs(range(256, 565), lambda y: image.getpixel((x, y)) == frame_color, (270, 310)))
             for x in (262, 760)]
    if top != [(263, 760)] or sides != [[(256, 546)], [(256, 546)]]:
        raise VisionError('Original Farm replacement warning outline differs')
    parent = 'farm-replacement'
    items = [paint.element(parent, 'dialog', 'Planetary Ecologist', [262, 255, 761, 546],
                           'painted-top-and-side-strokes', clipped=True)]
    for identity, area, label in (
            ('warning-heading', (418, 260, 608, 280), 'PLANETARY ECOLOGIST'),
            ('warning-farm', (271, 287, 751, 312), 'A PREVIOUS TERRAIN ENHANCEMENT (FARM) WILL BE REPLACED BY THIS'),
            ('warning-continue', (271, 309, 751, 332), 'OPERATION. DO YOU WISH TO CONTINUE?')):
        items.append(glyph(image, vision, identity, area, paint.BLUE, label, parent))
    for identity, label, y, selected in (
            ('cancel', 'CANCEL ACTION.', 340, not continued), ('continue', 'CONTINUE.', 362, continued),
            ('ok', 'OK', 392, None)):
        if selected is not None and (image.getpixel((740, y + 5)) in city.locator.SELECTED) != selected:
            raise VisionError('Original Farm replacement warning choice is not focused')
        items.extend(city.control(image, vision, identity, label, (269, y - 2, 752, y + 22),
                                  (480, y + 2, 541, y + 19) if identity == 'ok' else (275, y + 2, 480, y + 18),
                                  selected=selected, parent=parent))
    return [*items, *shortfall.actor_hud(image, vision)], {'selected_warning_choice': 'continue' if continued else 'cancel'}


def reopened_terraform(image, vision, reader, initial):
    observed = soil.menus.observe(image, reader)
    child = observed['child']
    elements = [row for row in initial['locations']['elements'] if not row['id'].startswith('minerals-advice')]
    by_id = {row['id']: row for row in elements}
    if not child or child['parent_index'] != 5 or len(child['rows']) != 34 or child['bounds'] != by_id['terrain-submenu']['bounds']:
        raise VisionError('Original Thermal Borehole reopened Terraform submenu differs')
    for header in observed['headers']:
        identity = 'terraform' if header['index'] == 5 else f"menu-{header['index']}"
        if (header['bounds'], header['glyph_bounds'], header['active']) != (
                by_id[identity]['bounds'], by_id[identity + '-label']['bounds'], by_id[identity]['selected']):
            raise VisionError('Original Thermal Borehole reopened header geometry differs')
    for row in child['rows']:
        label = row.get('label')
        identity = {soil.SOIL: 'soil-enricher', soil.CONDENSER: 'condenser'}.get(label, f"terrain-{row['index']}")
        element = by_id[identity]
        if (row['bounds'], label) != (element['bounds'], element['label']):
            raise VisionError('Original Thermal Borehole reopened row geometry or label differs')
        if label and (row['glyph_bounds'], row['tone'] == 'light') != (by_id[identity + '-label']['bounds'], element['enabled']):
            raise VisionError('Original Thermal Borehole reopened row ink or enabled state differs')
        shortcut = by_id.get(identity + '-shortcut')
        if row.get('right_glyph_bounds') != (shortcut['bounds'] if shortcut else None):
            raise VisionError('Original Thermal Borehole reopened shortcut geometry differs')
    return elements, {'terrain_options': initial['terrain_options']}


def working_hud(image, vision, remaining):
    items = []
    ink = stock.earlier.probe.UNIT_INK
    labels = [('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), '(0-1-1, SUPER)'),
              ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'), ('tile-elevation', (144, 621, 239, 637), 'ELEV: 244M'),
              ('tile-terrain', (144, 637, 239, 651), 'FLAT & ARID')]
    labels.extend((('unit-order', (12, 695, 139, 710), 'CONSTRUCT THERMAL'),
                   ('unit-order-continuation', (12, 710, 139, 723), 'BOREHOLE'),
                   ('tile-nutrient', (144, 651, 239, 666), 'NUTRIENT BONUS'), ('tile-farm', (144, 666, 240, 680), 'FARM')))
    remaining_box, remaining_ink = (10, 724, 134, 738), (255, 255, 0)
    if remaining == 7:
        prefix = paint.text(image, (10, 724, 102, 738), remaining_ink, vision.vision)
        digit = paint.text(image, (103, 724, 112, 738), remaining_ink, vision.vision, compact=True)
        if (prefix, digit) != ('TURNS TO GO:', '7'):
            raise VisionError('Original Thermal Borehole split seven-turn glyph differs')
        items.append(paint.element('turns-to-go', 'text', f'{prefix} {digit}',
                                   paint.bounds(image, remaining_box, {remaining_ink}), 'glyph-pixels'))
    else:
        items.append(glyph(image, vision, 'turns-to-go', remaining_box, remaining_ink, f'TURNS TO GO: {remaining}'))
    for identity, area, label in labels:
        items.append(glyph(image, vision, identity, area, ink, label, alternate=label.replace(')', '}')))
    return items


def completed_hud(image, vision):
    ink = stock.earlier.probe.UNIT_INK
    labels = (
        ('unit-name', (12, 638, 138, 655), 'SUPER FORMERS'), ('unit-stats', (12, 654, 138, 669), '(0-1-1, SUPER)'),
        ('unit-home', (12, 668, 138, 682), 'RESPLENDENT OAK'), ('unit-orders', (12, 695, 139, 710), 'NO ORDERS'),
        ('tile-elevation', (144, 621, 239, 637), 'ELEV: 244M'), ('tile-terrain', (144, 637, 239, 651), 'FLAT & ARID'),
        ('tile-nutrient', (144, 651, 239, 666), 'NUTRIENT BONUS'), ('tile-improvement', (144, 666, 240, 680), 'THERMAL'),
        ('tile-improvement-continuation', (144, 680, 240, 695), 'BOREHOLE'),
    )
    items = [glyph(image, vision, identity, area, ink, label, alternate=label.replace(')', '}')) for identity, area, label in labels]
    items.append(glyph(image, vision, 'unit-moves', (12, 682, 138, 696), (255, 0, 0), 'ALREADY MOVED'))
    return items


def work_map(image, vision, turn, remaining):
    items, _ = stock.map_view(image, vision, turn + 2100, turn < CAMERA_SHIFT)
    items.extend(stock.preset.artillery.menu_button(image, vision.vision))
    items.extend(working_hud(image, vision, remaining) if remaining is not None else completed_hud(image, vision))
    return items, {'painted_work_remaining': remaining}


def warning_route(driver, vision, reader, birth, baseline):
    menu = branch.shared_route(driver, vision, reader, birth, baseline)
    first = len(vision.trace) - 1
    control, = (row for row in menu['locations']['elements'] if row['id'] == 'terrain-15')
    if (control['label'], control['enabled'], control['bounds'], menu['all_faction_energy']['player:1']) != (
            BOREHOLE, True, [140, 301, 491, 321], 0):
        raise ProtocolError('Original TRACE950 Thermal Borehole offer or initial reserve differs')

    def observe(phase, painter, modal):
        return shortfall.terrain(vision, soil.observe(driver, vision, phase, painter, BEGIN, modal=modal))

    shortfall.terrain(vision, menu)
    branch.click(driver, menu, 'terrain-15', (254, 311))
    current = observe('replacement-cancel-default', lambda image: warning(image, vision, False), 1)
    branch.click(driver, current, 'ok', (511, 400))
    current = observe('cancelled-to-root-menu', lambda image: cancel_order.menus(image, vision, reader, False), 0)
    branch.click(driver, current, 'menu-5', (27, 447))
    current = observe('terraform-reopened', lambda image: reopened_terraform(image, vision, reader, menu), 1)
    branch.click(driver, current, 'terrain-15', (254, 311))
    current = observe('replacement-reopened', lambda image: warning(image, vision, False), 1)
    branch.click(driver, current, 'continue', (328, 373))
    current = observe('replacement-continue-focused', lambda image: warning(image, vision, True), 1)
    branch.click(driver, current, 'ok', (511, 400))
    return first, observe('borehole-started', lambda image: work_map(image, vision, BEGIN, QUOTED_TURNS), 0)


def notice_lines(image, vision):
    boxes = []
    for top, bottom in stock.special.NESTED.runs(
            range(260, 370), lambda y: any(image.getpixel((x, y)) == paint.BLUE for x in range(169, 855)), (4, 20)):
        area = (169, top, 855, bottom)
        boxes.append((paint.text(image, area, paint.BLUE, vision.vision), paint.bounds(image, area, {paint.BLUE})))
    return boxes


def riot_controls(image, vision):
    parent = 'notice'
    items = []
    top = image.getpixel((799, 428)) in city.locator.SELECTED
    bottom = image.getpixel((799, 450)) in city.locator.SELECTED
    if top == bottom:
        raise VisionError('Original Drone Riots option focus is not uniquely painted')
    for identity, label, box, ink, selected in (
            ('zoom', 'ZOOM TO BASE CONTROL', (178, 416, 843, 442), (183, 422, 426, 438), top),
            ('proceed', 'PROCEED', (178, 440, 843, 465), (183, 444, 264, 458), bottom),
            ('no-popup', 'DON’T SHOW AS POPUP', (179, 469, 511, 494), (262, 473, 435, 492), None),
            ('ok', 'OK', (512, 469, 843, 494), (650, 473, 700, 492), None)):
        items.extend(city.control(image, vision, identity, label, box, ink, selected=selected, parent=parent))
    return items, 'zoom' if top else 'proceed'


def turn_notice(image, vision):
    boxes = notice_lines(image, vision)
    labels = [label for label, _ in boxes]
    heading, *body = labels
    if heading == 'OPERATIONS DIRECTOR' and len(body) == 1 and body[0] in {
            f'{city_name} (HIVE) BUILDS {orbital}.'
            for city_name in ('U.N. HEADQUARTERS', 'SOCIETY GRID')
            for orbital in ('ORBITAL POWER TRANSMITTER', 'ORBITAL DEFENSE POD', 'SKY HYDROPONICS LAB', 'NESSUS MINING STATION')}:
        kind = 'orbital-completion'
    elif heading == 'CHIEF ECONOMIST' and len(body) == 3 and body[:2] == [
            'CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE',
            'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS'] and any(
                body[2].replace('M.¥.', 'M.Y.').replace('FORCED TO', 'FORCE TO') ==
                f'BEFORE M.Y. {year}, WE WILL BE FORCE TO CAPITULATE!' for year in (3079, 3080, 3083, 3086, 3087, 3088)):
        kind = 'energy-market'
    elif heading == 'OPERATIONS DIRECTOR' and len(body) == 4 and [text.replace('’', "'") for text in body] == [
            "PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT THE LEADER'S HORDEL ALL",
            "BASES WITHIN 6 SQUARES OF THE LEADER'S HORDE AFFECTED, EXCEPT",
            'THOSE WITH HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES! (RADIUS',
            "OF EFFECT EQUALS HALF BASE'S POPULATION)."]:
        kind = 'prometheus'
    elif labels == ['PSYCH CHAPLAIN', 'DRONE RIOTS AT CHILDREN OF EARTH! NON-ESSENTIAL BASE FUNCTIONS', 'SUSPENDED.']:
        kind = 'capital-drone-riots'
    else:
        raise VisionError(f'Original Borehole route met an unverified notice: {labels}')
    items = [paint.element('notice', 'dialog', heading,
                           paint.bounds(image, (168, 250, 856, 548), {(73, 108, 61)}), 'painted-outline')]
    items.extend(paint.element(f'notice-text-{index}', 'text', label, bounds, 'glyph-pixels', 'notice')
                 for index, (label, bounds) in enumerate(boxes))
    payload = {'notice': kind, 'notice_readback': labels}
    if kind == 'capital-drone-riots':
        items.append(paint.element('chaplain-portrait', 'image', 'Psych Chaplain',
                                   paint.bounds(image, (178, 287, 378, 408), {(30, 53, 30)}), 'painted-frame', 'notice'))
        controls, selection = riot_controls(image, vision)
        items.extend(controls)
        payload['selected_notice_choice'] = selection
    else:
        items.extend(city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (489, 423, 534, 441), parent='notice'))
    return items, payload


def clock(driver):
    with closing(original.NativeMemory(driver)) as memory:
        return memory.image_word(0x009A64D4), memory.image_word(0x009B7AE4, signed=True)


def next_surface(driver, vision, turn, previous_labels):
    frame = vision.directory / 'turn-transition.png'
    earlier = None
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        image = replay.screenshot(frame, vision)
        year, modal = clock(driver)
        try:
            if (year, modal) == (turn + 1, 0):
                stock.earlier.probe.map_paint(image, vision, year + 2100)
                signature = year, modal, None
            elif year in (turn, turn + 1) and modal == 1:
                _, payload = turn_notice(image, vision)
                labels = tuple(payload['notice_readback'])
                if labels == previous_labels:
                    raise VisionError('Original previous popup has not cleared')
                if year == turn + 1 and payload['notice'] not in ('prometheus', 'capital-drone-riots'):
                    raise VisionError('Original advanced native year has an unverified pending notice')
                signature = year, modal, (payload['notice'], labels)
            else:
                raise VisionError('Original turn is advancing')
            if signature == earlier:
                return signature
            earlier = signature
        except (ValueError, VisionError):
            earlier = None
        time.sleep(.25)
    raise ProtocolError(f'Original Borehole turn after MY{turn + 2100} did not reach a verified next surface')


def epidemic_census(driver):
    with closing(original.NativeMemory(driver)) as memory:
        if (memory.image_word(0x00949870), memory.image_word(0x00949874), memory.read(memory.address(0x009A64E8), 1)[0]) != (40, 80, 2):
            raise ProtocolError('Original epidemic diagnostic map or native human differs')
        count = memory.image_word(0x009A64CC)
        if not 1 <= count <= 512:
            raise ProtocolError('Original epidemic diagnostic city count differs')
        invalid, locations = [], []
        for slot in range(count):
            raw = memory.read(memory.address(production.BASE_TABLE) + production.BASE_STRIDE * slot, production.BASE_STRIDE)
            x, y = unpack_from('<hh', raw)
            if not (1 <= raw[4] <= 7 and 0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0):
                raise ProtocolError('Original epidemic city census has an unknown owner or tile')
            location = {'base_slot': slot, 'owner': raw[4], 'tile': [x, y]}
            locations.append(location)
            population, = unpack_from('<b', raw, 6)
            worked, specialists = unpack_from('<Ii', raw, 120)
            if not (1 <= population <= 127 and 0 <= specialists <= population and worked & 1 and worked >> 21 == 0):
                invalid.append({**location, 'population': population, 'specialists': specialists, 'worked_mask': worked})
        return {'base_count': count, 'city_tiles': locations, 'invalid_city_fields': invalid}


def narrow_worker_and_terrain(driver):
    with closing(original.NativeMemory(driver)) as memory:
        if (memory.image_word(0x00949870), memory.image_word(0x00949874), memory.read(memory.address(0x009A64E8), 1)[0]) != (40, 80, 2):
            raise ProtocolError('Original limited worker read lacks its declared source map')
        count = memory.image_word(0x009A64C8)
        if not 0 <= count <= 2048:
            raise ProtocolError('Original limited worker census count differs')
        actors, selected = [], []
        for slot in range(count):
            stride = production.UNIT_STRIDE
            data = memory.read(memory.address(production.UNIT_TABLE) + stride * slot, stride)
            owner, (x, y), (design,) = data[14], unpack_from('<hh', data), unpack_from('<h', data, 10)
            if not (0 <= owner <= 7 and 0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0):
                raise ProtocolError('Original limited worker census has an unknown owner or tile')
            actor = {'native_slot': slot, 'owner': owner, 'prototype_id': design, 'tile': [x, y]}
            actors.append(actor)
            if (owner, design) == (1, 72):
                selected.append({'runtime_id': slot, 'owner': owner, 'prototype_id': design, 'x': x, 'y': y,
                                 'damage': data[16], 'order_code': data[17], 'work': data[37], 'movement_spent': data[40]})
    production.read_home_bases(driver, selected)
    worker, = selected
    raw = {'world_tiles': world_locations.tiles_at_checkpoint(driver, {'width': 40, 'height': 80})}
    camera = stock.hover.free.source.rover.map_camera.camera(driver)
    view = stock.hover.baseline.prior_case.flight.projection

    def project(xy):
        try:
            return view(xy, camera, 40)
        except ProtocolError as error:
            if str(error) != 'Original Needlejet projection is outside the physical viewport':
                raise
            return None

    site_point = project(SITE)
    return {'worker': worker, 'native_actor_tiles': actors, 'camera': camera,
            'work_site_viewport_point': site_point, 'work_site_inside_viewport': site_point is not None,
            'terrain_area': [{**soil.sensor.tile_state(raw, xy), 'tile_viewport_point': project(xy)} for xy in branch.AREA],
            'oak_native_minerals': stock.mineral_fields(driver), 'all_faction_energy': city.energy.balances(driver)}


def native_boundary(driver, vision, phase, turn, modal, painter):
    path = vision.directory / f'{phase}.private.json'
    frame = vision.directory / f'{phase}.png'
    previous = None
    for _ in range(10):
        driver.snapshot(frame)
        image = replay.screenshot(frame, vision)
        try:
            elements, data = painter(image)
            if clock(driver) != (turn, modal):
                raise VisionError('Original limited native read lacks its measured turn and modality')
        except (ValueError, VisionError):
            previous = None
            time.sleep(.25)
            continue
        try:
            original.native(driver)
        except ProtocolError as error:
            if str(error) != 'unknown base population':
                raise
            census = epidemic_census(driver)
        else:
            return None
        if not census['invalid_city_fields']:
            raise ProtocolError('Original epidemic raw city read lacks an invalid population invariant')
        result = {'id': phase, 'native_turn': turn, 'modal': modal, 'viewport_size': SIZE,
                  'locations': prior.location_set(elements), **data,
                  'native_observer': 'unsupported', 'native_reader_diagnostic': 'unknown base population',
                  'raw_city_census': census, **narrow_worker_and_terrain(driver)}
        if result == previous:
            campaign.write_json(path, {'observation': result})
            vision.trace.append(result)
            return result
        previous = result
        time.sleep(.25)
    raise ProtocolError('Original epidemic raw diagnostic did not stabilize')


def epidemic(driver, vision, phase, turn):
    def painter(image):
        items, data = turn_notice(image, vision)
        if data['notice'] != 'prometheus':
            raise VisionError('Original epidemic notice has not settled')
        return [*items, *working_hud(image, vision, 2)], {**data, 'painted_pending_work_remaining': 2}

    point = native_boundary(driver, vision, phase, turn, 1, painter)
    if point is None or point['notice'] != 'prometheus':
        raise ProtocolError('Original epidemic native boundary differs')
    return point


def riot(driver, vision, phase, turn, wanted):
    def painter(image):
        items, data = turn_notice(image, vision)
        if (data.get('notice'), data.get('selected_notice_choice')) != ('capital-drone-riots', wanted):
            raise VisionError('Original capital Drone Riots notice or focus differs')
        return items, data

    point = native_boundary(driver, vision, phase, turn, 1, painter)
    return point if point is not None else shortfall.terrain(
        vision, soil.observe(driver, vision, phase, painter, turn, modal=1))


def settled_work(driver, vision, phase, turn, remaining, encountered_epidemic):
    def painter(image):
        return work_map(image, vision, turn, remaining)

    if encountered_epidemic:
        point = native_boundary(driver, vision, phase, turn, 0, painter)
        if point is not None:
            return point
    return shortfall.terrain(vision, soil.observe(driver, vision, phase, painter, turn))


def route(driver, vision, reader, birth, baseline):
    first, current = warning_route(driver, vision, reader, birth, baseline)
    encountered_epidemic = False
    for turn in range(BEGIN, END):
        branch.click(driver, current, 'turn-complete', (890, 583))
        previous_labels = None
        for index in range(6):
            year, modal, surface = next_surface(driver, vision, turn, previous_labels)
            if modal == 0:
                remaining = BEGIN + QUOTED_TURNS - year if year < END else None
                phase = f'my{year + 2100}' if remaining is not None else 'borehole-completed'
                current = settled_work(driver, vision, phase, year, remaining, encountered_epidemic)
                break
            notice, previous_labels = surface
            phase = f'{turn}-notice-{index + 1}'
            if notice == 'prometheus':
                current = epidemic(driver, vision, 'prometheus-notice', year)
                encountered_epidemic = True
            elif notice == 'capital-drone-riots':
                current = riot(driver, vision, 'capital-drone-riots', year, 'zoom')
                branch.click(driver, current, 'proceed', (221, 452))
                current = riot(driver, vision, 'capital-drone-riots-proceed-focused', year, 'proceed')
                branch.click(driver, current, 'ok', (676, 482))
                continue
            else:
                current = shortfall.terrain(vision, soil.observe(
                    driver, vision, phase, lambda image: turn_notice(image, vision), year, modal=1))
            branch.click(driver, current, 'ok', (511, 432))
        else:
            raise ProtocolError('Original Thermal Borehole route exceeded the bounded notice count')
    result = []
    for point in vision.trace[first:]:
        if 'notice' in point and 'world' in point:
            fields = ('id', 'native_turn', 'modal', 'viewport_size', 'locations', 'notice', 'notice_readback', 'worker',
                      'work_tile', 'work_site_viewport_point', 'oak', 'oak_native_minerals', 'all_faction_energy', 'input',
                      'selected_notice_choice')
            result.append({**{field: point[field] for field in fields if field in point},
                           'strict_world_sha256': sha256(json.dumps(
                               point['world'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()})
        else:
            result.append(point)
    return result



def native_terrain(point):
    return [tile['native_row'] for tile in point['terrain_area']]


def verify(trace, birth):
    points = {row['id']: row for row in trace}
    menu = points['terraform-menu']
    initial = [points[phase] for phase in ('replacement-cancel-default', 'cancelled-to-root-menu',
                                          'terraform-reopened', 'replacement-reopened', 'replacement-continue-focused')]
    if ([row['modal'] for row in initial] != [1, 0, 1, 1, 1] or
            [row.get('selected_warning_choice') for row in initial] != ['cancel', None, None, 'cancel', 'continue']):
        raise ProtocolError('Original Thermal Borehole warning modality or focus differs')
    unchanged = ('worker', 'work_tile', 'terrain_area', 'all_faction_energy', 'oak', 'oak_native_minerals')
    for point in initial:
        world = menu['world']
        if (point['world'] != {**world, 'diplomacy': {**world['diplomacy'], 'modal': point['modal']}} or
                any(point[field] != menu[field] for field in unchanged)):
            raise ProtocolError('Original Farm replacement warning or Cancel changed the measured world')
    worked = [point for point in trace if 'painted_work_remaining' in point]
    for index, point in enumerate(worked[:-1]):
        worker = point['worker']
        if (point['native_turn'], worker['order_code'], worker['movement_spent'], worker['work'], point['painted_work_remaining']) != (
                BEGIN + index, 18, 3, 4 * (index + 1), QUOTED_TURNS - index):
            raise ProtocolError('Original Thermal Borehole progression differs')
        if native_terrain(point) != native_terrain(menu):
            raise ProtocolError('Original Thermal Borehole changes the site before completion')
    natal = birth['trace'][-1]
    settled = [point for point in trace if 'world' in point]
    for point in settled:
        worker = point['worker']
        mineral_stock = point['native_turn'] - BEGIN + 3
        if ((worker['owner'], worker['prototype_id'], worker['damage'], worker['home_base_id'], [worker['x'], worker['y']]) !=
                (1, 72, 0, 39, SITE) or point['work_site_unit_slots'] != [worker['runtime_id']] or
                point['work_site_viewport_point'] != ([576, 288] if point['native_turn'] < CAMERA_SHIFT else [528, 312]) or
                point['all_faction_energy']['player:1'] != 0 or
                point['oak'] != {**natal['oak'], 'minerals': mineral_stock} or
                point['oak_native_minerals'] != {**natal['oak_native_minerals'], 'minerals_stored': mineral_stock} or
                [row['id'] for row in point['world']['native']['players']] != list(range(1, 8))):
            raise ProtocolError(f"Original Thermal Borehole actor, location, resource or faction guard differs at {point['id']}")
    return verify_completion(menu, worked, trace)


def verify_completion(menu, worked, trace):
    before, finish = worked[-2:]
    if len(worked) != QUOTED_TURNS or finish['id'] != 'borehole-completed':
        raise ProtocolError('Original Thermal Borehole route did not reach its settled endpoint')
    epidemic_point, = (point for point in trace if point.get('notice') == 'prometheus')
    riots = [point for point in trace if point.get('notice') == 'capital-drone-riots']
    if [point.get('selected_notice_choice') for point in riots] != ['zoom', 'proceed']:
        raise ProtocolError('Original capital Drone Riots route and Proceed focus differ')
    blocked = [point for point in trace if point.get('native_observer') == 'unsupported']
    if blocked != [epidemic_point, *riots, finish]:
        raise ProtocolError('Original strict observer boundary scope differs')
    for point in blocked:
        raw = point['raw_city_census']
        anomalies = tuple((row['base_slot'], row['owner'], tuple(row['tile']), row['population'], row['specialists'], row['worked_mask'])
                          for row in raw['invalid_city_fields'])
        if (point['native_turn'], point['native_reader_diagnostic'], raw['base_count'], anomalies) != (
                END, 'unknown base population', 40, INVALID_POPULATIONS) or 'world' in point:
            raise ProtocolError('Original unaccepted native city-row signature differs')
        if len(raw['city_tiles']) != raw['base_count'] or set(point['all_faction_energy']) != {f'player:{i}' for i in range(1, 8)}:
            raise ProtocolError('Original limited city location or faction census differs')
        worker = point['worker']
        actor, = (row for row in point['native_actor_tiles'] if row['native_slot'] == worker['runtime_id'])
        expected_slot = before['worker']['runtime_id']
        if ([worker[k] for k in ('runtime_id', 'owner', 'prototype_id', 'home_base_id', 'damage', 'x', 'y')], actor) != (
                [expected_slot, 1, 72, 39, 0, *SITE], {'native_slot': expected_slot, 'owner': 1, 'prototype_id': 72, 'tile': SITE}):
            raise ProtocolError('Original limited worker identity differs')
        if point['all_faction_energy'] != epidemic_point['all_faction_energy']:
            raise ProtocolError('Original notice/finished treasury differs')
    observed = [epidemic_point, *riots, finish]
    if [(point['modal'], point['worker']['order_code'], point['worker']['work'], point['worker']['movement_spent'],
         point['oak_native_minerals']['minerals_stored']) for point in observed] != [
            (1, 18, 44, 3, 13), (1, 18, 44, 0, 13), (1, 18, 44, 0, 13), (0, 0, 0, 3, 14)]:
        raise ProtocolError('Original limited notice or finished order/work/stock differs')
    if any(native_terrain(point) != native_terrain(before) for point in observed[:-1]):
        raise ProtocolError('Original pending notice changes the terrain before work completes')
    if (epidemic_point['painted_pending_work_remaining'] != 2 or finish['painted_work_remaining'] is not None or
            epidemic_point['camera']['target_tile_xy'] != [19, 5] or epidemic_point['work_site_inside_viewport'] or
            epidemic_point['work_site_viewport_point'] is not None or
            any(row['tile_viewport_point'] is not None for row in epidemic_point['terrain_area']) or
            any(not point['work_site_inside_viewport'] for point in [*riots, finish])):
        raise ProtocolError('Original pending or completed work HUD or native camera scope differs')
    initial, final = native_terrain(menu), native_terrain(finish)
    if initial[0][9] != FARM_ITEMS or final[0] != [*initial[0][:9], BOREHOLE_ITEMS, initial[0][10]]:
        raise ProtocolError('Original finished site does not match the Farm-to-Borehole replacement')
    changes = []
    for old, new in zip(initial[1:], final[1:], strict=True):
        if old != new:
            if new[1:3] not in NEIGHBOR_CLIMATE or (old[3], new[3], old[:3], old[4:]) != (97, 98, new[:3], new[4:]):
                raise ProtocolError('Original completed Borehole neighboring tile delta differs')
            changes.append({'tile_xy': new[1:3], 'climate_before': old[3], 'climate_after': new[3]})
    if [row['tile_xy'] for row in changes] != list(NEIGHBOR_CLIMATE):
        raise ProtocolError('Original five observed neighbor climate deltas differ')
    if (finish['oak_native_minerals']['mineral_surplus'], finish['all_faction_energy']['player:1'],
            finish['work_site_viewport_point']) != (1, 0, [768, 288]):
        raise ProtocolError('Original completed worker location or guarded current city resources differ')
    return {'constructed': 'Thermal Borehole', 'original_removed_improvement': 'Farm', 'tile': SITE,
            'viewport_size': SIZE, 'work_site_viewport_point': finish['work_site_viewport_point'],
            'displayed_estimate_turns': QUOTED_TURNS, 'ordinary_turn_advances_after_assignment': END - BEGIN,
            'tile_items_before': FARM_ITEMS, 'tile_items_after': BOREHOLE_ITEMS, 'observed_neighbor_climate_changes': changes,
            'complete_worker': stable_worker(finish['worker']), 'settled_native_city_observer': 'unsupported'}


def stable_worker(worker):
    return {key: value for key, value in worker.items() if key != 'runtime_id'}


def repeated_borehole_scope(trace):
    stable = []
    variant_fields = {'world', 'native_actor_tiles', 'all_faction_energy', 'oak_homed_actor_slots', 'work_site_unit_slots'}
    for point in trace:
        if point['native_turn'] <= SHARED_WORLD_END:
            stable.append(point)
        elif 'notice' not in point or point.get('native_observer') == 'unsupported':
            stable.append({**{key: value for key, value in point.items() if key not in variant_fields},
                           'worker': stable_worker(point['worker']),
                           'gaian_energy': point['all_faction_energy']['player:1'],
                           'native_faction_slots': sorted(int(player.split(':')[1]) for player in point['all_faction_energy'])})
    return stable


def capture(args, spec, directory):
    (save, session, primary), birth, baseline = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 Thermal Borehole replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = soil.menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 stock runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['source_save_sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain_map = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain_map).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain_map)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, birth, baseline)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace, birth)
        for path in (save, copied):
            replay.private_source(path, expected)
        campaign.write_json(directory / 'variant-checkpoints.private.json',
                            {'trace': [point for point in trace if point['native_turn'] > SHARED_WORLD_END]})
        result = {'load': loaded, 'replayed_birth_checkpoints': [row['id'] for row in birth['trace']],
                  'replayed_field_checkpoints': [row['id'] for row in baseline['trace'][:branch.PREFIX_COUNT]],
                  'trace': repeated_borehole_scope(trace), 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=expected, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 Thermal Borehole case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 Thermal Borehole adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 Thermal Borehole failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
