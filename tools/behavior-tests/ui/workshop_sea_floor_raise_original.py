#!/usr/bin/env python3
"""Capture the original Sea Former paying for and completing a deep-water Raise."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from ui import workshop_sea_floor_original as height
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/design-workshop-sea-floor-raise.json'
DOCUMENT = HERE / 'design-workshop-sea-floor-raise.md'
sea, START, common, special = height.sea, height.START, height.COMMON, height.SPECIAL
SIZE, DEEP = [1024, 768], (23, 67)
SHELF_BEFORE = {height.HOME, height.SHELF, DEEP, (25, 67), (23, 65), (23, 69), (22, 66), (24, 66), (22, 68), (24, 68)}
RESERVE, QUOTE = 142, 128
EDITOR_STATE = 0x009A64C0


def require(condition, detail):
    if not condition:
        raise ProtocolError(detail)


def fingerprint():
    digest = sha256(height.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, height.tide.PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(driver, fixture, spec):
    sources = height.prepare(driver, {**fixture, 'additional_starting_technology': 'EnvEcon', 'work_tile': height.SHELF})
    game = driver.work / 'game'
    faction, = (file for file in game.iterdir() if file.name.casefold() == 'gaians.txt')
    previous = faction.read_bytes()
    base_bonus = f'ENERGY, {spec["starting_source"]["prior_energy_bonus"]}'.encode('ascii')
    new_bonus = f'ENERGY, {spec["starting_source"]["funded_energy_bonus"]}'.encode('ascii')
    require(previous.count(base_bonus) == 1, 'Expected one previous private starting budget')
    funded = previous.replace(base_bonus, new_bonus)
    faction.write_bytes(funded)
    sources['gaian_source'].update(pre_extra_energy_sha256=sha256(previous).hexdigest(),
                                   overridden_sha256=sha256(funded).hexdigest())

    terrain = game / 'maps/PLANET.MP'
    contents = bytearray(terrain.read_bytes())
    x, y = DEEP
    index = sea.COAST.MAP_TERRAIN_START + sea.COAST.world_locations.MAP_RECORD_BYTES * (y * 20 + x // 2) + 1
    depth = spec['initial_depth_edit']
    require(contents[index] == depth['prior_contour'], 'Original private coastal source changed at the deep tile')
    contents[index] = depth['loaded_contour']
    terrain.write_bytes(contents)
    sources['original_coastal_map_sha256'] = sources['map_sha256']
    sources['map_sha256'] = sha256(contents).hexdigest()
    sources['single_map_byte_edit'] = index
    return sources


def route_source(spec):
    require(spec == {'sealed_sea_former_sha256': height.tide.PREFIX_SHA,
                     'initial_depth_edit': {'tile': list(DEEP), 'prior_contour': 50, 'loaded_contour': 36},
                     'starting_source': {'added_tech': 'EnvEcon', 'prior_energy_bonus': 250, 'funded_energy_bonus': 350},
                     'viewport': SIZE, 'known_source_checkpoints': 19, 'first_native_year': 2, 'last_native_year': 14},
            'Undeclared protected original deep-water Raise input')
    suite, archive = read_json(sea.CASES), read_json(height.tide.PREFIX)
    require(archive['repeat'] == 2 and sha256(height.tide.PREFIX.read_bytes()).hexdigest() == spec['sealed_sea_former_sha256'],
            'Expected the frozen repeat-backed original Sea Former source')
    case, = suite['cases']
    route = case['input']
    observed = validate_observations(archive, suite)[case['id']]
    limit = spec['known_source_checkpoints']
    return route['fixture'], route['steps'][:limit], observed['trace'][:limit]


def glyph(image, ocr, identity, area, ink, expected=None, parent=None):
    return common.measured_text(image, ocr, identity, area, ink, parent, expected)


def funded_workshop_paint(image, vision, reader, step, state):
    screen, ocr = step['screen'], vision.vision
    credits = state['energy']['1']
    if screen == 'city':
        before = state['human_base']['project_id'] == 1
        turns = 7 if before else 0 if state['human_base']['raw_minerals'] == 40 else 31
        name = 'FORMERS' if before else 'SEA FORMERS'
        items = sea.C.workshop.city_layout(image, ocr)
        items.extend((glyph(image, ocr, 'active-project', (10, 637, 132, 655), (53, 61, 115), name),
                      glyph(image, ocr, 'project-turns', (28, 724, 113, 744), (68, 100, 160), f'TURNS: {turns}'),
                      glyph(image, ocr, 'credits', (224, 471, 260, 488), sea.COAST.STOCK.WORKSHOP_TEXT, str(credits))))
        return {'project': name, 'turns': turns, 'credits': credits}, items
    if screen != 'quote':
        return sea.render(image, vision, reader, step, state)

    items = common.hurry.dialog_header(image, ocr, (194, 283, 829, 488), (204, 293, 821, 323), (398, 298, 625, 316))
    if items[2]['label'] != 'OPERATIONS DIRECTOR':
        raise VisionError('Original funded Sea Formers Hurry dialog title differs')
    items.extend((glyph(image, ocr, 'quote-line-1', (208, 324, 814, 346), special.BLUE,
                        "GAIA'S LANDING CAN COMPLETE SEA FORMERS RAPIDLY AT AN ENERGY COST OF 220. WE HAVE", 'dialog'),
                  glyph(image, ocr, 'quote-line-2', (209, 346, 815, 368), special.BLUE, f'{credits} ENERGY CREDITS IN RESERVE.', 'dialog')))
    focus = int(step['id'] == 'focus-full-former-payment')
    for index, (top, label) in enumerate(zip((376, 398, 420), ('NEVER MIND.', 'SPEND 220 ENERGY CREDITS.', 'MAKE PARTIAL PAYMENT.'), strict=True)):
        identity = f'quote-option-{index}'
        selected = image.getpixel((800, top + 8)) in common.hurry.CHOICE_SELECTED
        if selected != (focus == index):
            raise VisionError('Original funded Sea Formers Hurry focus differs')
        items.extend((common.element(identity, 'option', label, common.bounds(image, (207, top - 1, 814, top + 21),
                      height.spatial.CONTROL_FILL), 'painted-control', 'dialog', selected=selected),
                      glyph(image, ocr, identity + '-label', (213, top + 3, 460, top + 20), special.BLACK, label, identity)))
    items.extend(sea.painted_button(image, ocr, 'quote-ok', (207, 448, 815, 472), 'dialog'))
    return {'full_cost_energy': 220, 'available_energy': credits, 'selected': focus}, items


def inherited_setup(driver, vision, reader, folder, steps, accepted):
    trace = []
    for step, original in zip(steps, accepted, strict=True):
        identity, control = step['id'], step['input']
        if 'target' in step:
            sea.C.check_input(trace[-1], step)
        if control == 'hold':
            START.timing.hold_units(driver)
            sea.naval.PRODUCTION.opening.wait_turn_complete(driver, vision, folder / 'held-scout.png')
        elif control == 'turn2':
            sea.naval.PRODUCTION.opening.next_turn(driver, vision, folder, identity, 2)
        else:
            height.send(driver, control)
        if identity == sea.FUNDING_END:
            height.send(driver, ('move', 26, 32))
        expected = deepcopy(original)
        expected['world']['players'][0]['owned_tech_ids'].append(59)
        expected['energy']['1'] += 100

        def observe(image):
            state = height.read_recorder_state(driver, step['screen'])[0]
            if any(value != expected[key] for key, value in state.items() if key != 'picker'):
                raise VisionError(f'Original funded {identity} changed an undeclared inherited native field')
            picker = state['picker']
            if step['screen'] == 'picker':
                eligible = [row for row in picker['items'] if row['native_id'] != 13]
                extra = [row for row in picker['items'] if row['native_id'] == 13]
                if (eligible, picker['selected_index'], extra) != (expected['picker']['items'], expected['picker']['selected_index'],
                         [{'native_id': 13, 'label': 'Tree Farm', 'details': ['87 turns', 'Econ/Psych/Forest']}]):
                    raise VisionError('Original funded picker differs beyond the measured Tree Farm row')
            elif picker != expected['picker']:
                raise VisionError('Original funded inherited picker lifecycle differs')
            readouts, elements = funded_workshop_paint(image, vision, reader, step, state)
            return {'id': identity, 'input': control, 'screen': step['screen'], 'readouts': readouts,
                    'locations': height.layout(image, elements), **state}

        trace.append(height.sample(driver, vision, folder / f'prefix-{identity}.png', observe))
    (folder / 'inherited-prefix.private.json').write_text(json.dumps(trace, indent=2) + '\n')
    return trace


def raised_quote(image, ocr, paid_focus):
    dialog = 'raise-quote'
    title = 'PLANETARY ECOLOGIST'
    items = [common.element(dialog, 'dialog', title,
                common.bounds(image, (242, 251, 783, 545), {height.spatial.FRAME_GREEN}), 'painted-frame', clipped=True),
             common.element('raise-heading', 'panel', title,
                common.bounds(image, (266, 259, 756, 284), {special.OUTLINE}), 'painted-frame', dialog),
             glyph(image, ocr, 'raise-title', (418, 261, 608, 280), special.BLUE, title, 'raise-heading'),
             common.element('raise-body', 'panel', 'Raise Terrain quote',
                common.bounds(image, (265, 281, 757, 334), {special.OUTLINE}), 'painted-frame', dialog),
             glyph(image, ocr, 'raise-cost-and-reserve', (269, 288, 753, 309), special.BLUE,
                'IT WILL COST 128 CREDITS TO THIS AREA; OUR CURRENT RESERVES ARE 142', 'raise-body'),
             glyph(image, ocr, 'raise-verb', (416, 288, 494, 309), (132, 192, 200), 'RAISE', 'raise-body'),
             glyph(image, ocr, 'raise-reserve-unit', (268, 310, 747, 331), special.BLUE, 'CREDITS.', 'raise-body')]
    for index, (identity, label, area) in enumerate((('raise-cancel', 'CANCEL ACTION.', (274, 343, 374, 359)),
                                                       ('raise-expend', 'EXPEND 128 CREDITS.', (274, 365, 426, 382)))):
        top = 340 + 22 * index
        focus = image.getpixel((700, top + 10)) in common.refuel.ACTIVATED
        if focus != (index == paid_focus):
            raise VisionError('Original deep-water Raise quote focus differs')
        items.extend((common.element(identity, 'option', label,
                     common.bounds(image, (271, top, 750, top + 21), height.spatial.CONTROL_FILL), 'painted-control', dialog, selected=focus),
                     glyph(image, ocr, identity + '-label', area, special.BLACK, label, identity)))
    items.extend(sea.painted_button(image, ocr, 'raise-ok', (270, 390, 750, 415), dialog))
    return items


def map_paint(image, vision, reader, screen, state, former, tile):
    ocr = vision.vision
    if screen == 'breakthrough':
        return height.mining.breakthrough_paint(image, ocr, 'mine-year-2109')[1]
    if screen in ('monument', 'gallery'):
        return sea.C.workshop.monument_layout(image, ocr, 'BACK' if screen == 'monument' else 'CLOSE')
    panel = 'map-hud'
    red, green = (255, 0, 0), common.GREEN
    moves_area = (12, 682, 132, 696)
    shows_spent = red in image.crop(moves_area).getdata()
    former_tile = (former['x'], former['y'])
    shore = former_tile == height.SHELF
    complete = tile['contour'] == 56
    work = former['order_code'] == 20
    fields = [('mission-year', (784, 725, 902, 742), common.TEAL, f'MISSION YEAR {2100 + state["world"]["turn"]}'),
              ('unit-name', (12, 638, 132, 653), green, 'SEA FORMERS'), ('unit-stats', (12, 654, 133, 668), green, '(0-2-4)'),
              ('unit-home', (12, 668, 133, 682), green, "GAIA'S LANDING"),
              ('unit-movement', moves_area, red if shows_spent else green,
                                'ALREADY MOVED' if shows_spent else f'MOVES: {3 if shore else 2}'),
              ('unit-order', (12, 696, 133, 710), green, 'TERRAFORM UP' if work else 'NO ORDERS'),
              ('tile-kind', (144, 621, 238, 636), green, 'OCEAN SHELF' if shore or complete else 'OCEAN'),
              ('tile-depth', (144, 635, 238, 651), green, f'DEPTH: {488 if shore else 162 if complete else 1162}M'),
              ('tile-coordinates', (185, 678, 236, 696), green, f'({former_tile[0]},{former_tile[1]})')]
    if work:
        fields.append(('work-remaining', (10, 709, 135, 725), common.YELLOW, None))
    items = [glyph(image, ocr, identity, area, ink, expected, panel) for identity, area, ink, expected in fields]
    items.extend(dict(element, parent=panel) if element['id'] == 'turn-button' else element
                 for element in common.refuel.painted_turn(image, ocr))
    menu_face = common.bounds(image, (7, 529, 122, 552), {(57, 50, 18), (51, 19, 7), (136, 69, 28), (161, 86, 15)})
    items.extend((common.element('menu-button', 'button', 'MENU', menu_face, 'painted-face-or-label', panel),
                  dict(sea.recovery.owner_balance(image, ocr, state['energy']['1']), parent=panel)))
    items = sea.naval.geometry.grouped(items, 'Measured deep-water Raise HUD', panel)
    if screen == 'terraform':
        items.extend(height.height_menu(image, reader))
    elif screen == 'priorities':
        items.extend(sea.recovery.upgrade.research_locations(image, ocr))
    elif screen in ('quote', 'quote-focus'):
        items.extend(raised_quote(image, ocr, int(screen == 'quote-focus')))
    elif reader.headers(image):
        items.extend(sea.menu_paint(image, reader, 'former-menu'))
    return items


def original_state(driver):
    state, registry, table = sea.actual_state(driver, 'map')
    with closing(START.NativeMemory(driver)) as memory:
        flags = memory.image_word(EDITOR_STATE)
    editor = {'active': bool(flags & 0x40), 'used': bool(flags & 0x20)}
    actor, = (row for row in state['world']['units'] if row['runtime_id'] == 7)
    require(not any(editor.values()) and (actor['owner'], actor['home_base_id'], actor['prototype_id'], actor['damage']) == (1, 0, 68, 0)
            and state['design'] == sea.DESIGN and len(state['world']['players']) == 7 and set(state['energy']) == set('1234567')
            and state['human_base']['project_id'] == 68 and state['queue_size'] == 0 and state['garrison'] == [0],
            'Original deep-water Raise changed a protected fixture, design, actor or faction invariant')
    tiles = [dict(zip(table['tile_columns'], tile, strict=True)) for tile in table['tiles'] if tuple(tile[1:3]) in SHELF_BEFORE]
    target, = (tile for tile in tiles if (tile['x'], tile['y']) == DEEP)
    require(len(tiles) == len(SHELF_BEFORE), 'Original captured deep-water neighborhood is incomplete')
    view, focus, _ = height.camera.camera_and_selection(driver, state['world'])
    return {'size': SIZE, **state, 'actor': actor, 'editor': editor, 'target_tile': target, 'local_tiles': tiles,
            'native_registry_sha256': typed_digest(registry), 'camera_fields': view, 'pixel_origin_xy': view[5:7],
            'home_viewport_point': height.projection.pixel_for(height.HOME, view),
            'target_viewport_point': height.projection.pixel_for(DEEP, view), 'focus': focus}


def same_year(before, after, *, funds=0, orders=None):
    world = deepcopy(before['world'])
    if orders:
        next(row for row in world['units'] if row['runtime_id'] == 7).update(orders)
    treasury = {**before['energy'], '1': before['energy']['1'] - funds}
    return (world == after['world'] and treasury == after['energy'] and
            all(before[field] == after[field] for field in ('local_tiles', 'native_registry_sha256', 'editor')))


class DeepRaise:
    def __init__(self, driver, vision, reader, folder):
        self.driver, self.vision, self.reader, self.folder = driver, vision, reader, folder
        self.trace = []

    def observe(self, phase, year, screen, position=DEEP):
        frame = self.folder / f'{phase}.png'

        def read(image):
            state = original_state(self.driver)
            former = state['actor']
            if state['world']['turn'] != year or (former['x'], former['y']) != position:
                raise VisionError('Original deep-water Raise checkpoint has not settled at its year and tile')
            layer = screen
            modal = state['modal_state']
            if layer == 'advance':
                layer = {5: 'priorities', 12: 'breakthrough'}.get(year, 'unmeasured-modal') if modal else 'map'
            require(layer != 'unmeasured-modal', 'Original deep-water Raise stopped at an unmeasured modal')
            if modal != int(layer in ('terraform', 'quote', 'quote-focus', 'priorities', 'breakthrough', 'monument', 'gallery')):
                raise VisionError('Original deep-water Raise foreground has not settled')
            if state['focus'] != [state['map_selection']['mode'], state['map_selection']['unit_runtime_id']]:
                raise VisionError('Original deep-water Raise map focus has not settled')
            elements = map_paint(image, self.vision, self.reader, layer, state, former, state['target_tile'])
            return {'id': phase, 'screen': layer, 'native_turn': year, 'locations': height.layout(image, elements), **state}

        try:
            measured = height.sample(self.driver, self.vision, frame, read, timeout=36)
        except (VisionError, ProtocolError):
            frame.with_suffix('.stopped.private.json').write_text(json.dumps(original_state(self.driver), indent=2) + '\n')
            raise
        self.trace.append(measured)
        frame.with_suffix('.private.json').write_text(json.dumps(measured, indent=2) + '\n')
        print(f'Observed original {phase} native {year}', file=sys.stderr, flush=True)
        return measured

    def click(self, source, control):
        element, = (element for element in source['locations']['elements'] if element['id'] == control)
        require(element.get('enabled', True), f'Original deep-water Raise {control} is unavailable')
        left, top, right, bottom = element['bounds']
        xy = [(left + right) // 2, (top + bottom) // 2]
        sequence = self.driver.message_sequence
        self.driver.click(*xy)
        receipt = read_json(self.folder / f'control-message-{sequence}.json')
        require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin']) ==
                (True, xy, [512, 513, 514], [0, 0]), f'Original deep-water Raise {control} delivery differs')
        source['input'] = {'control': control, 'click_viewport_point': xy, 'messages': receipt['messages']}

    def advance(self, current, year):
        self.click(current, 'turn-button')
        time.sleep(2)
        phase = f'raise-year-{2100 + year}'
        point = self.observe(phase, year, 'advance')
        if point['screen'] == 'breakthrough':
            for origin, action, next_phase, next_screen in (
                ('breakthrough', 'breakthrough-ok', 'raise-biogenetics-priorities', 'priorities'),
                ('priorities', 'research-ok', 'raise-monument', 'monument'),
                ('monument', 'monument-control', 'raise-monument-gallery', 'gallery'),
                ('gallery', 'monument-control', phase + '-resumed', 'map'),
            ):
                require(point['screen'] == origin, 'Original breakthrough did not reach its measured next control')
                self.click(point, action)
                point = self.observe(next_phase, year, next_screen)
        elif point['screen'] == 'priorities':
            self.click(point, 'research-ok')
            point = self.observe(phase + '-resumed', year, 'map')
        return point

    def run(self, spec):
        first = spec['first_native_year']
        near = self.observe('inherited-shelf-selection', first, 'map', height.SHELF)
        require((near['focus'], near['actor']['movement_spent'], near['target_tile']['contour'], near['energy']['1']) ==
                ([1, 7], 3, 36, RESERVE), 'Original pre-move deep-water Raise condition differs')
        height.send(self.driver, 'KP_Right')
        near['input'] = {'key': 'KP_Right'}
        deep = self.observe('arrived-deep-site', first, 'map')
        require((deep['focus'], deep['actor']['movement_spent'], deep['target_tile']['climate'], deep['target_tile']['contour']) ==
                ([1, 7], 6, 40, 36) and deep['energy'] == near['energy'], 'Original Sea Former did not reach its verified deep site')
        self.click(deep, 'menu-button')
        root = self.observe('deep-menu', first, 'map')
        self.click(root, 'menu-5')
        cascade = self.observe('deep-terraform', first, 'terraform')
        self.click(cascade, 'terrain-row-6')
        quote = self.observe('deep-raise-quote', first, 'quote')
        self.click(quote, 'raise-expend')
        focused = self.observe('deep-raise-expend-focus', first, 'quote-focus')
        require(all(same_year(deep, stage) for stage in (root, cascade, quote, focused)),
                'Original deep-water Raise menus, quote or focus changed native state')
        self.click(focused, 'raise-ok')
        started = self.observe('deep-raise-start', first, 'map')
        changed = {'order_code': 20, 'work': 2, 'movement_spent': 12}
        require(started['actor'] == {**focused['actor'], **changed} and same_year(focused, started, funds=QUOTE, orders=changed),
                'Original paid Raise did not spend the observed treasury or start the work')
        finish = started
        for year in range(first + 1, spec['last_native_year'] + 1):
            finish = self.advance(finish, year)
            if finish['actor']['order_code'] == 0:
                break
        require((finish['native_turn'], finish['actor']['work'], finish['actor']['order_code'], finish['actor']['movement_spent'],
                 finish['target_tile']['contour'], finish['target_tile']['region']) == (13, 0, 0, 12, 56, 65),
                'Original deep-water Raise did not settle to the observed sea terrain within its bound')
        return {'paid_energy': QUOTE, 'work_order': 20, 'native_completion_turn': finish['native_turn'],
                'target': list(DEEP), 'contour_before': deep['target_tile']['contour'], 'contour_after': finish['target_tile']['contour']}


def capture(args, spec, folder):
    fixture, steps, accepted = route_source(spec)
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = height.mining.MiningDriver(args.assets, args.wine, folder)
        stack.callback(driver.close)
        sources = prepare(driver, fixture, spec)
        START.setup(driver, observer, vision, folder, fixture['seed'])
        setup = inherited_setup(driver, vision, reader, folder, steps, accepted)
        adapter = DeepRaise(driver, vision, reader, folder)
        outcome = adapter.run(spec)
        metadata = dict(driver.metadata, **sources, sealed_sea_former_sha256=spec['sealed_sea_former_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        result = {'space': 'viewport-pixels-top-left', 'size': SIZE, 'verified_prefix': [step['id'] for step in setup],
                  'verified_prefix_sha256': typed_digest(setup), 'trace': adapter.trace, 'outcome': outcome}
        (folder / 'completed-sea-floor-raise-case.json').write_text(json.dumps({'reference': metadata, 'output': result}, indent=2) + '\n')
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected original deep-water Raise case')
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original deep-water Raise requires owner-only artifacts')
    folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, case['input'], folder)
    require(fingerprint() == before, 'Original deep-water Raise source changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
