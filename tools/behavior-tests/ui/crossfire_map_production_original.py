#!/usr/bin/env python3
"""Trace original map-based production selection and the one-payment limit."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct
import tempfile

from PIL import ImageChops

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_city_hurry_original as hurry
from ui import crossfire_map_context_viewport_original as context
from ui import crossfire_map_context_commands_original as commands


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-map-production.json'
CITY, SETUP = context.city, context.SETUP
GOLDEN = UI / 'observations/smacx-gog-2.0-crossfire-city-hurry.json'
LIMIT = 'ONLY ONE "HURRY" PAYMENT PER TURN CAN BE MADE AT A SINGLE BASE.'


def fingerprint():
    digest = sha256(commands.fingerprint().encode() + hurry.fingerprint().encode())
    for source in (Path(__file__), CASES, GOLDEN, Path(CITY.picker.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def registered_picker(driver, expected_visible):
    picker, widgets = CITY.picker, CITY.widgets
    memory = CITY.queue.QueueMemory(driver)
    try:
        root, city_window = (memory.address(address) for address in (picker.PICKER_WINDOW, picker.BASE_WINDOW))
        visible = bool(memory.word(root + widgets.WIN_VISIBLE) & 1)
        city_visible = bool(memory.word(city_window + widgets.WIN_VISIBLE) & 1)
        if (visible, city_visible) != (expected_visible, False):
            raise SETUP.VisionError('Original map production changed a window visibility boundary')
        result = {'city_visible': city_visible, 'picker_visible': visible}
        if not visible:
            return result
        owner, base_pointer, focus, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        columns, rows, count, width, height, _, _, capacity = struct.unpack(
            '<8i', memory.read(root + picker.PICKER_GRID, 32))
        if ((owner, base_pointer, first) != (1, memory.address(CITY.actors.BASES_ADDRESS), 0)
                or (columns, rows, count, width, height, capacity) != (5, 3, 5, 135, 108, 15)
                or not 0 <= focus < count or memory.word(root) != memory.address(picker.PICKER_CLASS)):
            raise ProtocolError('Original map production picker changed its owner, card layout, or registry class')
        lists = [picker.native_option_list(memory, root + picker.PICKER_FIRST_LIST + index * picker.PICKER_LIST_BYTES,
                                          count) for index in range(3)]
        options = [{'id': identity, 'label': name, 'details': [first, second]}
                   for (identity, name), (_, first), (_, second) in zip(*lists, strict=True)]
        tree = widgets.collect(memory, root, lambda address, parent, index: (
            ('production-picker', 'production-picker') if address == root else None))
        keys = [name for name, _ in picker.FOOTER]
        children = sorted((node for node in tree if node['parent'] == 'production-picker' and node['subtree_visible']),
                          key=lambda node: node['viewport_bounds'][0])
        if len(children) != len(keys):
            raise SETUP.VisionError('Original map production does not register the four visible footer controls')
        return {**result, 'shape': [columns, rows], 'capacity': capacity, 'cell_stride': [width, height],
                'owner': owner, 'selected_index': focus, 'options': options,
                'native_bounds': tree[0]['viewport_bounds'],
                'native_parent_city': memory.word(root + widgets.WIN_PARENT) == city_window,
                'controls': {name: CITY.registry_record(node) for name, node in zip(keys, children, strict=True)}}
    finally:
        memory.close()


def picker_paint(image, vision, underlay, state, focus):
    picker = CITY.picker
    if state['selected_index'] != focus:
        raise SETUP.VisionError('Original map production card focus has not settled')
    scope = (34, 0, 770, 404)
    delta = ImageChops.difference(image.crop(scope), underlay.crop(scope)).getbbox()
    if not delta or delta[1] != 0:
        raise SETUP.VisionError('Original map production picker does not reach the top edge')
    frame = [value + scope[index % 2] for index, value in enumerate(delta)]
    options = state['options']
    cards = []
    for index in range(state['capacity']):
        option = options[index] if index < len(options) else None
        card = CITY.queue_card(image, vision, index, option)
        if option is not None:
            left, top = 63 + 135 * (index % 5), 4 + 108 * (index // 5)
            card['icon_bounds'] = CITY.spatial.measure_bounds(
                image, (left + 8, top + 22, left + 126, top + 81),
                lambda pixel: pixel not in picker.CARD_BACKGROUND)
        cards.append(card)
    if [card['index'] for card in cards if card['selected']] != [focus]:
        raise SETUP.VisionError('Original map production native and painted card focus disagree')
    controls = {}
    for name, entry in state['controls'].items():
        bounds = entry['native_bounds']
        left, top, right, _ = bounds
        controls[name] = CITY.painted_button(image, vision, tuple(bounds), name.upper(),
                                             (left + 6, top + 2, right - 6, top + 18), False)
    return {'frame_bounds': frame, 'cards': cards, 'controls': controls}


def quote_paint(image, vision, underlay, focus):
    items = hurry.dialog(image, vision, underlay, 'quote', (140, 70, 660, 407), (189, 89, 610, 117),
                         (285, 95, 520, 113), 'OPERATIONS DIRECTOR')
    items.extend((
        hurry.panel(image, 'quote-body', 'Quote text and choices', (190, 118, 607, 211), 'quote'),
        hurry.glyph(image, vision, 'quote-line-1', (197, 122, 601, 140), hurry.BLUE, 'quote-body',
                    "GAIA'S LANDING CAN COMPLETE FORMERS RAPIDLY AT AN ENERGY COST OF"),
    ))
    reserve = hurry.glyph(image, vision, 'quote-line-2', (197, 140, 503, 158), hurry.BLUE, 'quote-body')
    reserve['label'] = reserve['label'].replace('$2.', '32.', 1)
    if reserve['label'] != '32. WE HAVE 11 ENERGY CREDITS IN RESERVE.':
        raise SETUP.VisionError('Original map-based Hurry quote changed its cost or treasury')
    items.append(reserve)
    seen = []
    for index, (top, name) in enumerate(zip((163, 185), hurry.CHOICES, strict=True)):
        identity = f'quote-option-{index}'
        selected = image.getpixel((586, top + 9)) in hurry.hurry.CHOICE_SELECTED
        if selected:
            seen.append(index)
        items.extend((
            hurry.element(identity, 'option', name, CITY.bounds(image, (198, top, 598, top + 21),
                          CITY.spatial.CONTROL_FILL), 'painted-control', 'quote-body', selected=selected),
            hurry.glyph(image, vision, f'{identity}-label', (201, top + 2, 441, top + 18),
                        hurry.BLACK, identity, name),
        ))
    if seen != [focus]:
        raise SETUP.VisionError('Original map-based Hurry choice focus has not settled')
    items.extend(hurry.control(image, vision, 'quote-ok', 'OK', (198, 212, 599, 237), 'quote'))
    return {'elements': items, 'selected_index': focus, 'cost': 32, 'available': 11}


def payment_paint(image, vision, underlay, value, selected):
    items = hurry.dialog(image, vision, underlay, 'payment', (140, 70, 660, 407), (189, 89, 610, 117),
                         (285, 95, 520, 113), 'ENTER PAYMENT AMOUNT (0-11)')
    items.extend((
        hurry.panel(image, 'payment-field', 'Payment field', (193, 120, 605, 151), 'payment'),
        hurry.glyph(image, vision, 'payment-label', (201, 125, 261, 146), hurry.LIGHT,
                    'payment-field', 'PAYMENT:'),
    ))
    selection = hurry.hurry.special.NESTED.measure_glyph(image, (260, 123, 283, 147), hurry.hurry.INPUT_SELECTED)
    if bool(selection) != selected:
        raise SETUP.VisionError('Original map payment selection has not settled')
    if selection:
        items.append(hurry.element('amount-selection', 'selection-highlight', 'Selected payment value', selection,
                                  'painted-highlight', 'payment-field', selected=True))
    field_right = 264 + 7 * len(str(value))
    items.append(hurry.glyph(image, vision, 'payment-value', (264, 129, field_right, 140),
                             hurry.BLACK if selected else hurry.LIGHT, 'payment-field', str(value)))
    caret = CITY.bounds(image, (field_right, 125, field_right + 1, 144), hurry.LIGHT)
    if caret[3] - caret[1] != 17:
        raise SETUP.VisionError('Original map payment caret is between its visible frames')
    items.append(hurry.element('payment-caret', 'text-caret', 'Payment field caret', caret,
                              'painted-caret', 'payment-field'))
    for name, x in (('ok', 198), ('cancel', 400)):
        items.extend(hurry.control(image, vision, f'payment-{name}', name.upper(), (x, 157, x + 200, 181), 'payment'))
    return {'elements': items, 'value': value, 'selected': selected, 'range': [0, 11]}


def limit_paint(image, vision, underlay):
    items = hurry.dialog(image, vision, underlay, 'limit', (130, 70, 670, 407), (169, 89, 632, 117),
                         (285, 95, 520, 113), 'OPERATIONS DIRECTOR')
    items.extend((
        hurry.panel(image, 'limit-body', 'Hurry payment limit', (171, 118, 629, 147), 'limit'),
    ))
    message = hurry.glyph(image, vision, 'limit-message', (176, 122, 617, 141), hurry.BLUE, 'limit-body')
    message['label'] = message['label'].replace('”', '"').replace('PER FURN', 'PER TURN')
    if message['label'] != LIMIT:
        raise SETUP.VisionError('Original map-based payment limit message has not settled')
    items.append(message)
    items.extend(hurry.control(image, vision, 'limit-ok', 'OK', (177, 147, 621, 171), 'limit'))
    return {'elements': items, 'message': LIMIT}


def perform(driver, step, previous):
    if 'keys' in step:
        for key in step['keys']:
            context.prefs.original.base.raw_key(driver, key)
        return None
    if 'card' in step:
        target = previous['paint']['cards'][step['card']]
    elif name := step.get('button'):
        paint = previous['paint']
        if 'controls' in paint:
            target = paint['controls'][name]
        else:
            target, = [item for item in paint['elements'] if item['id'] == name]
    else:
        return context.perform(driver, step, previous)
    x, y = step['point']
    left, top, right, bottom = target['bounds']
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError('Original production input misses the measured card or button')
    driver.click(x, y)
    return [x, y]


def observe(driver, image, vision, step, expected, underlay, identities, opening_camera, transcript, input_point):
    native = context.native.read_native(driver)
    view = step['view']
    if (native['modal_state'], native['map_selection']) != (int(view != 'map'), {'mode': 1, 'unit_runtime_id': 0}):
        raise SETUP.VisionError('Original map production modal or selected Scout has not settled')
    if context.native.map_state(native) != expected:
        if step.get('paid'):
            raise SETUP.VisionError('Original map-based payment has not reached the verified native state')
        raise ProtocolError('Original map production changed the guarded world at a nonpayment boundary')
    world = native['world']
    _, _, _, camera = context.zoom.large_zoom.anchor.native_scene(driver, world, identities.state(world, 'core'))
    if camera != opening_camera:
        raise ProtocolError('Original map production changed the guarded viewport camera')
    registration = registered_picker(driver, view == 'picker')
    if view == 'picker':
        paint = picker_paint(image, vision, underlay, registration, step['focus'])
    elif view == 'context':
        paint = context.context_menu(image, 433, 'capital', transcript, None)
    elif view == 'quote':
        paint = quote_paint(image, vision, underlay, step['focus'])
    elif view == 'payment':
        paint = payment_paint(image, vision, underlay, step['value'], step.get('selected', False))
    elif view == 'limit':
        paint = limit_paint(image, vision, underlay)
    else:
        paint = context.prefs.read_map(image, vision, True)
    year, energy = world['turn'] + 2100, native['energy']['1']
    paint['year'] = SETUP.text(image, vision, (559, 559, 680, 574), commands.TEAL, f'MISSION YEAR {year}')
    energy_paint = commands.scout_hud.UPGRADE.glyph(image, vision, 'credits', (559, 575, 680, 589), commands.TEAL)
    energy_paint['label'] = energy_paint['label'].replace('ENEROY:', 'ENERGY:')
    if energy_paint['label'] != f'ENERGY: {energy}':
        raise SETUP.VisionError('Original map production treasury paint has not settled')
    paint['energy'] = energy_paint
    point = {'id': step['id'], 'view': view, 'native': native, 'camera': camera, 'registration': registration, 'paint': paint}
    if input_point:
        point['input_viewport_point'] = input_point
    return point


def capture(args, case, folder):
    spec = case['input']
    opening, transcripts = commands.reference()
    opening_camera = opening['trace'][0]['camera']
    city_evidence = read_json(GOLDEN)
    city_payment, = validate_observations(city_evidence, read_json(hurry.CASES)).values()
    if city_evidence['repeat'] != 2:
        raise ProtocolError('Original map production needs the independently repeated city payment control')
    with ExitStack() as cleanup:
        prefs = context.prefs
        audio = cleanup.enter_context(prefs.sink.private_sink(folder))
        driver = context.SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = prefs.sink.SINK
        vision = prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = context.SMALL.device(driver)
        if desktop != {'current': spec['viewport'], 'maximum': spec['viewport']}:
            raise ProtocolError('Original map production requires the physical 800×600 viewport')
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        context.SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        world = prefs.original.native(driver)
        baseline = context.native.map_state(context.native.read_native(driver))
        if world != opening['world'] or baseline['energy'] != opening['energy']:
            raise ProtocolError('Original map production differs from its seeded opening')
        paid = deepcopy(baseline)
        paid['energy']['1'] -= 10
        gaia = context.native.gaian_base(paid)
        gaia['raw_minerals'] += 2
        for actual, recorded in ((baseline['world'], city_payment['initial_world']),
                                 (paid['world'], city_payment['paid_world'])):
            common_units = [{key: value for key, value in unit.items() if key != 'home_base_id'}
                            for unit in actual['units']]
            if dict(actual, units=common_units) != recorded:
                raise ProtocolError('Original map production disagrees with the separate city payment worlds')
        identities = prefs.original.Identity(world)
        trace = []
        underlay = None
        for step in spec['steps']:
            path = folder / f'{step["id"]}.png'
            click = perform(driver, step, trace[-1] if trace else None)
            expected = paid if step.get('paid') else baseline
            settle = context.zoom.settle_lit_cursor if step['view'] == 'payment' else SETUP.settle
            trace.append(settle(driver, vision, path, lambda image: observe(
                driver, image, vision, step, expected, underlay, identities, opening_camera, transcripts['capital'], click)))
            if step['view'] == 'map':
                with vision.Image.open(path) as snapshot:
                    underlay = snapshot.convert('RGB')
        if context.SMALL.device(driver) != desktop:
            raise ProtocolError('Original map production changed the desktop size')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': prefs.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'desktop': desktop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    selected = {case['id'] for case in request['cases']}
    suite = read_json(CASES)
    supported = [case for case in suite['cases'] if case['id'] in selected]
    if request != probe_request(dict(suite, cases=supported)):
        raise ProtocolError('Expected only declared original map production cases')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    records, metadata = [], None
    for case in supported:
        folder = Path(tempfile.mkdtemp(prefix=f'{case["id"]}-', dir=args.artifacts))
        run_metadata, output = capture(args, case, folder)
        if metadata is not None and metadata != run_metadata:
            raise ProtocolError('Original map production runtime changed across cases')
        metadata = run_metadata
        records.append({'id': case['id'], 'status': 'ok', 'output': output})
    write_response(dict(metadata, adapter_sha256=fingerprint()), records)


if __name__ == '__main__':
    main()
