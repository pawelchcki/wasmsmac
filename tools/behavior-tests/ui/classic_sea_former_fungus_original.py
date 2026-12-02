#!/usr/bin/env python3
"""Observe the pinned Classic original authoring and working with sea formers."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import classic_former_original as classic
from ui import classic_city_production_locations_original as city
from ui import classic_scenario_editor_original as editor
from ui import classic_workshop_laser_original as classic_laser
from ui import classic_workshop_locations_original as workshop
from ui import former_work_sources as sources
from ui import ingame_menu_locations_original as menu
from ui import workshop_coastal_foil_original as coast
from ui import workshop_sea_floor_original as height
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/classic-sea-former-fungus.json'
DOCUMENT = HERE / 'classic-sea-former-fungus.md'
HOME, SITE = (23, 29), (25, 29)
LOCAL = {HOME, SITE, (23, 27), (25, 27), (24, 28), (26, 28), (24, 30), (26, 30), (25, 31), (27, 29)}
SIZE = [1024, 768]
RULE_ROWS = (0, 2, 3, 10, 11, 16, 17)
ROW_NAMES = ('CULTIVATE KELP FARM', 'CONSTRUCT MINING PLATFORM', 'CONSTRUCT TIDAL HARNESS',
             'REMOVE SEA FUNGUS', 'PLANT SEA FUNGUS', 'TERRAFORM UP', 'TERRAFORM DOWN')
ORDERS = {15: 'PLANT SEA FUNGUS', 14: 'REMOVE SEA FUNGUS'}
common, sea, special = height.COMMON, height.sea, height.SPECIAL


def require(condition, detail):
    if not condition:
        raise ProtocolError(detail)


def fingerprint():
    checksum = sha256((classic.fingerprint() + height.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(editor.__file__), Path(classic_laser.__file__)):
        checksum.update(path.read_bytes())
    return checksum.hexdigest()


def prepare(driver, spec):
    material = bytearray(coast.coastal_map())
    for x, y, contour in spec['remote_fixture_contours']:
        at = coast.MAP_TERRAIN_START + coast.world_locations.MAP_RECORD_BYTES * (y * 20 + x // 2)
        require(material[at + 1] == 64, 'Classic declared map fixture no longer supplies the two original land rows')
        material[at:at+2] = bytes([64, contour])
    ref = classic.prepare(driver, technologies=tuple(spec['private_starting_tech']), energy=spec['private_starting_bonus'],
                          terrain=bytes(material), stock_former=False)
    game = driver.executable.parent
    installed = [sources.block_rows((game / filename).read_bytes(), 'TERRAIN') for filename in ('alpha.txt', 'alphax.txt')]
    classic_rows, crossfire_rows = [[lines[row].rstrip('\r\n') for row in rows] for lines, rows in installed]
    require(len(classic_rows) == 20 and classic_rows == crossfire_rows, 'The pinned original terrain declaration rows differ')
    declarations = []
    for index, verb in zip(RULE_ROWS, ROW_NAMES, strict=True):
        label = classic_rows[index].split(';', 1)[0].split(',')
        land, land_tech, ocean, ocean_tech, turns, order, land_key, ocean_key = (part.strip() for part in label)
        require(order.replace('$STR0', ocean).upper() == verb, 'Classic installed sea action name differs')
        declarations.append({'index': index, 'land': land, 'land_technology': land_tech, 'sea': ocean,
                             'sea_technology': ocean_tech, 'action': verb, 'turns': int(turns), 'sea_key': ocean_key})
    ref['shared_terrain_declarations_sha256'] = sha256('\n'.join(classic_rows).encode('latin1')).hexdigest()
    return ref, declarations


def names(driver):
    with closing(classic.memory.ClassicMemory(driver)) as memory:
        records = {}
        for slot in range(64, 82):
            address = classic.memory.PROTOTYPE_TABLE + classic.memory.PROTOTYPE_STRIDE * slot
            data = memory.image(address, 32)
            if data[0]:
                records[str(slot)] = classic.memory.name(data)
        return records


def compact(state):
    result = {key: value for key, value in state.items() if key != 'tiles'}
    result['tiles_sha256'] = typed_digest(state['tiles'])
    result['local_tiles'] = [dict(zip(state['tiles']['tile_columns'], row, strict=True))
                             for row in state['tiles']['tiles'] if tuple(row[:2]) in LOCAL]
    worker = next((row for row in result['world']['units'] if row['owner'] == 1 and row['prototype_id'] == 68), None)
    if worker:
        require((worker['slot'], worker['home_slot'], worker['damage']) == (7, 0, 0), 'Classic original Sea Former identity changed')
    result['former'] = worker
    return result


def measure_map(image, ocr, actor=None, tile=None):
    items = [classic.turn_button(image, ocr)]
    face = common.bounds(image, (7, 529, 122, 552), {(57, 50, 18), (51, 19, 7), (136, 69, 28), (161, 86, 15)})
    items.append(common.element('menu-button', 'button', 'MENU', face, 'painted-face-or-label'))
    items.append(common.measured_text(image, ocr, 'mission-year', (784, 725, 902, 742), common.TEAL, None))
    if actor is not None:
        green = common.GREEN
        moves = (12, 682, 132, 696)
        red = (255, 0, 0)
        moved = red in image.crop(moves).getdata()
        items.extend(common.measured_text(image, ocr, key, box, color, None, label) for key, box, color, label in (
            ('unit-name', (12, 638, 132, 653), green, 'SEA FORMERS'), ('unit-stats', (12, 654, 133, 668), green, '(0-2-4)'),
            ('unit-home', (12, 668, 133, 682), green, "GAIA'S LANDING"),
            ('unit-movement', moves, red if moved else green, 'ALREADY MOVED' if moved else None),
            ('unit-order', (12, 696, 133, 710), green, ORDERS.get(actor['order'], 'NO ORDERS')),
        ))
        if actor['order'] in ORDERS:
            items.extend((common.measured_text(image, ocr, 'work-caption', (12, 710, 100, 725), common.YELLOW, None, 'TURNS TO GO:'),
                          common.measured_text(image, ocr, 'work-years', (102, 710, 133, 725), common.YELLOW, None)))
    if tile is not None:
        for key, box in (('tile-kind', (144, 621, 238, 636)), ('tile-depth', (144, 635, 238, 651)),
                         ('tile-coordinates', (185, 678, 236, 696))):
            items.append(common.measured_text(image, ocr, key, box, common.GREEN, None))
        if tile['items'] & 0x20:
            items.append(common.measured_text(image, ocr, 'fungus-label', (144, 650, 239, 668), common.GREEN, None, 'SEA FUNGUS'))
    return items


def element(title, choice):
    return common.element(title, 'option', choice['label'], choice['bounds'], 'painted-control',
                          selected=choice.get('active', False), enabled=choice.get('tone') != 'dark')


def menu_paint(image, reader, index=None):
    native = menu.observe(image, reader)
    child = native['child']
    if len(native['headers']) != 9 or (child and child['parent_index']) != index:
        raise VisionError('Original Classic root/cascade did not settle')
    items = [common.element('menu-root', 'panel', 'Menu', native['menu_bounds'], 'painted-inset-bounds')]
    for header in native['headers']:
        identity = f'header-{header["index"]}'
        items.extend((dict(element(identity, header), parent='menu-root'),
                      common.element(identity + '-caption', 'text', header['label'], header['glyph_bounds'], 'glyph-pixels', identity)))
    if child:
        items.append(common.element('child-menu', 'panel', native['headers'][index]['label'], child['bounds'], 'painted-control'))
        for raw in child['rows']:
            identity = f'row-{raw["index"]}'
            if 'label' not in raw:
                items.append(common.element(identity, 'separator', None, raw['bounds'], 'painted-control', 'child-menu'))
                continue
            items.extend((dict(element(identity, raw), parent='child-menu'),
                          common.element(identity + '-caption', 'text', raw['label'], raw['glyph_bounds'], 'glyph-pixels', identity)))
            if raw['right_glyph_bounds']:
                items.append(common.element(identity + '-shortcut', 'text', None, raw['right_glyph_bounds'], 'glyph-pixels', identity))
    return items


def workshop_paint(image, ocr, phase):
    p = workshop.Painter(image, ocr)
    picker = phase in ('equipment', 'armor')
    p.panel('workshop', 'Design Workshop', classic_laser.body_region(image, picker))
    if picker:
        for row in range(4 if phase == 'equipment' else 2):
            for col in range(5):
                x, y = 242 + 108 * col, 172 + 94 * row
                identity = f'component-{row}-{col}'
                glyph_area = (x + 4, y + 2, x + 103, y + 24)
                visible = workshop.LIGHT in image.crop(glyph_area).getdata()
                labels = ({(0, 0): 'HAND WEAPONS', (2, 4): 'COLONY MODULE', (3, 0): 'TERRAFORMING UNIT',
                           (3, 1): 'TROOP TRANSPORT'} if phase == 'equipment' else
                          {(0, 0): 'NO ARMOR', (0, 1): 'SYNTHMETAL ARMOR'})
                label = labels.get((row, col))
                if visible != bool(label):
                    raise VisionError('Original Classic Sea Former component inventory changed')
                p.add(identity, 'option', label, (x, y, x + 107, y + 92), workshop.FRAME, 'painted-frame', 'workshop',
                      enabled=visible, selected=image.getpixel((x + 1, y + 5)) == height.spatial.FRAME_GREEN)
                if visible:
                    p.glyph(identity + '-caption', label, glyph_area, workshop.LIGHT, identity)
        return p.elements

    initial = phase == 'workshop'
    cost = 56 if initial else 32 if phase == 'unarmored' else 40
    name = 'SEA COLONY POD' if initial else 'SEA FORMERS'
    p.glyph('draft-name', name, (380, 198, 640, 224), workshop.TEXT, 'workshop', verify=True)
    p.glyph('draft-cost', f'COST: {cost}', (470, 225, 554, 242), workshop.TEXT, 'workshop', verify=True)
    p.glyph('draft-stats', '0-1-4' if cost != 40 else '0-2-4', (451, 419, 590, 443), workshop.TEXT, 'workshop', verify=True)
    for identity, title, box in (
        ('chassis', 'Chassis', (242, 172, 350, 266)), ('equipment', 'Equipment', (242, 266, 350, 360)),
        ('armor', 'Shielding', (242, 360, 350, 454)), ('reactor', 'Reactor', (674, 172, 782, 266)),
        ('ability-1', 'Special Ability 1', (674, 266, 782, 360)), ('ability-2', 'Special Ability 2', (674, 360, 782, 454)),
    ):
        p.add(identity, 'card', title, box, workshop.FRAME, 'painted-frame', 'workshop')
    for identity, title, box in workshop.ACTIONS:
        p.button(identity, title, box, 'workshop')
    return p.elements


def choice_quote(image, ocr, reserve, action, cost, selected):
    if action == 'hurry':
        items = common.hurry.dialog_header(image, ocr, (194, 283, 829, 488), (204, 293, 821, 323), (398, 298, 625, 316))
        if items[2]['label'] != 'OPERATIONS DIRECTOR':
            raise VisionError('Original Classic Hurry is missing the Operations Director')
        rows = (('cancel', 'NEVER MIND.'), ('expend', f'SPEND {cost} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
        first, left, right, focus_x, ok = 376, 207, 814, 800, (207, 448, 815, 472)
        for identity, label, box in (
            ('price', f"GAIA'S LANDING CAN COMPLETE SEA FORMERS RAPIDLY AT AN ENERGY COST OF {cost}. WE HAVE", (208, 324, 814, 346)),
            ('reserve', f'{reserve} ENERGY CREDITS IN RESERVE.', (209, 346, 815, 368)),
        ):
            items.append(common.measured_text(image, ocr, identity, box, special.BLUE, 'dialog', label))
        parent = 'dialog'
        colors = common.hurry.CHOICE_SELECTED
    else:
        panel = 'depth-quote'
        first, left, right, focus_x, ok = 340, 271, 750, 700, (270, 390, 750, 415)
        colors = common.refuel.ACTIVATED
        rows = (('cancel', 'CANCEL ACTION.'), ('expend', f'EXPEND {cost} CREDITS.'))
        parent = panel
        items = [common.element(parent, 'dialog', 'Planetary Ecologist',
                common.bounds(image, (242, 251, 783, 545), {height.spatial.FRAME_GREEN}), 'painted-frame', clipped=True)]
        for identity, label, box, ink in (
            ('title', 'PLANETARY ECOLOGIST', (418, 261, 608, 280), special.BLUE),
            ('price', f'IT WILL COST {cost} CREDITS TO THIS AREA; OUR CURRENT RESERVES ARE {reserve}', (269, 288, 753, 309), special.BLUE),
            ('direction', action.upper(), (422, 288, 493, 309), (132, 192, 200)),
            ('reserve-unit', 'CREDITS.', (268, 310, 747, 331), special.BLUE),
        ):
            items.append(common.measured_text(image, ocr, identity, box, ink, parent, label))
    for index, (identity, label) in enumerate(rows):
        top = first + 22 * index
        focused = image.getpixel((focus_x, top + 8)) in colors
        if focused != (identity == selected):
            raise VisionError('Original Classic quoted selection has not settled')
        items.append(common.element(identity, 'option', label,
                     common.bounds(image, (left, top, right, top + 21), height.spatial.CONTROL_FILL), 'painted-control', parent, selected=focused))
        text_left = 213 if action == 'hurry' else 274
        items.append(common.measured_text(image, ocr, identity + '-caption', (text_left, top + 3, left + 253, top + 20),
                     special.BLACK, identity, label))
    items.extend(sea.painted_button(image, ocr, 'quote-ok', ok, parent))
    return items


def city_paint(image, ocr):
    title = city.glyph(image, ocr, (396, 585, 633, 618), city.city.TITLE, "GAIA'S LANDING")
    items = [common.element('city-caption', 'text', title['label'], title['bounds'], 'glyph-pixels')]
    boxes = dict((identity, (box, ink)) for identity, box, ink in (*city.UPPER_CONTROLS, *city.LOWER_CONTROLS))
    for name in ('ok', 'change-production', 'hurry-production', 'queue'):
        box, ink = boxes[name]
        items.append(common.element(name, 'button', name.upper(), common.bounds(image, box, ink), 'painted-control'))
    for identity, box, ink in (('city-project', (10, 637, 132, 655), (53, 61, 115)),
                                ('production-estimate', (28, 724, 113, 744), (68, 100, 160)),
                                ('city-treasury', (224, 471, 260, 488), sea.COAST.STOCK.WORKSHOP_TEXT)):
        items.append(common.measured_text(image, ocr, identity, box, ink, None))
    return items


def status_paint(image, ocr, identity, control):
    glyph = common.measured_text(image, ocr, identity, (185, 678, 236, 696), common.GREEN, None, control)
    return [glyph]


def editor_warning(image, ocr, affirmative):
    state = editor.warning(image, ocr, affirmative)
    items = [common.element('warning', 'dialog', 'Scenario Editor', state['frame'], 'painted-frame')]
    for key, row in state['choices'].items():
        items.append(common.element(key, 'option', key.upper(), row['bounds'], 'painted-control', 'warning', selected=row['selected']))
    items.append(common.element('editor-ok', 'button', 'OK', state['ok']['bounds'], 'painted-control', 'warning'))
    items.extend(common.element(f'warning-line-{i}', 'text', row['label'], row['bounds'], 'glyph-pixels', 'warning')
                 for i, row in enumerate([state['title'], *state['prompt']]))
    return items


def breakthrough(image, ocr):
    for technology, color in (('SOCIAL PSYCH', (232, 212, 140)), ('BIOGENETICS', (173, 196, 192))):
        try:
            title = common.measured_text(image, ocr, 'breakthrough-technology', (367, 129, 664, 174), color, None, technology)
        except VisionError:
            continue
        return [common.measured_text(image, ocr, 'breakthrough-caption', (314, 100, 711, 123), sea.C.workshop.BLUE,
                        None, 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!'), title,
                *sea.painted_button(image, ocr, 'breakthrough-ok', (250, 647, 775, 674))]
    raise VisionError('Original Classic breakthrough is outside the two independently observed titles')


def following_research(image, ocr, state):
    if not state['modal']:
        raise VisionError('Original Classic research continuation is no longer in a modal')
    for observe in (lambda: sea.recovery.upgrade.research_locations(image, ocr),
                    lambda: sea.C.workshop.monument_layout(image, ocr, 'BACK'),
                    lambda: sea.C.workshop.monument_layout(image, ocr, 'CLOSE')):
        try:
            return observe()
        except VisionError:
            pass
    raise VisionError('Original Classic research continuation did not show a measured control')


def common_trace(raw):
    trace = []
    for point in raw:
        if '-private-notice-' in point['id']:
            continue
        normalized = {key: value for key, value in point.items() if key != 'tiles_sha256'}
        if point['id'] == 'remove-MY2111-breakthrough':
            locations = point['locations']
            normalized['locations'] = {**locations, 'elements': [row for row in locations['elements']
                                                                   if row['id'] != 'breakthrough-technology']}
        trace.append(normalized)
    return trace


class Recorder:
    def __init__(self, driver, vision, reader, folder):
        self.driver, self.vision, self.reader, self.folder = driver, vision, reader, folder
        self.trace = []

    def point(self, phase, reader, year, modal=None):
        def capture(image):
            raw = classic.native(self.driver)
            if raw['world']['turn'] != year or (modal is not None and raw['modal'] != modal):
                raise VisionError('Original Classic foreground or native year has not settled')
            state = compact(raw)
            location = height.layout(image, reader(image, self.vision.vision, state))
            camera = state['camera']
            width, height_px = camera['pixels_per_tile_xy']
            half_width, half_height = camera['pixels_per_half_tile_xy']
            fields = [camera['zoom_factor'], *camera['target_tile_xy'], *camera['top_left_tile_xy'],
                      *camera['pixel_origin_xy'], width, half_width, height_px, half_height]
            return {'id': phase, 'size': SIZE, 'locations': location, **state, 'design_names': names(self.driver),
                    'site_viewport_point': height.projection.pixel_for(SITE, fields),
                    'home_viewport_point': height.projection.pixel_for(HOME, fields)}

        frame = self.folder / (phase + '.png')
        try:
            observed = height.sample(self.driver, self.vision, frame, capture, timeout=37)
        except (VisionError, ProtocolError):
            frame.with_suffix('.stopped.private.json').write_text(json.dumps(classic.native(self.driver), indent=2) + '\n')
            raise
        self.trace.append(observed)
        frame.with_suffix('.private.json').write_text(json.dumps(observed, indent=2) + '\n')
        print(f'Observed original Classic {phase} native {year}', file=sys.stderr, flush=True)
        return observed

    def click(self, source, control, xy=None):
        item, = (row for row in source['locations']['elements'] if row['id'] == control)
        left, top, right, bottom = item['bounds']
        if xy is None:
            xy = [(left + right) // 2, (top + bottom) // 2]
        require(item.get('enabled', True) and left <= xy[0] < right and top <= xy[1] < bottom,
                'Original Classic control click does not land in its enabled measured region')
        self.driver.click(*xy)
        source['input'] = {'control': control, 'click_viewport_point': xy}

    def key(self, source, *keys):
        for key in keys:
            classic.raw_key(self.driver, key)
        source['input'] = {'keys': list(keys)}

    def submenu(self, index, enabled=None):
        def launch(image, ocr, state):
            items = menu_paint(image, self.reader, index)
            if enabled is not None:
                test, = (item for item in items if item['role'] == 'option' and item['label'] == 'OMNISCIENT VIEW')
                if test['enabled'] != enabled:
                    raise VisionError('Original Classic Scenario Editor availability did not settle')
            return items
        return launch

    def workmap(self, image, ocr, state):
        site, = (tile for tile in state['local_tiles'] if (tile['x'], tile['y']) == SITE)
        return measure_map(image, ocr, state['former'], site)

    def terrain_menu(self, source, phase, year):
        self.click(source, 'header-5', [27, 446])
        return self.point(phase, self.submenu(5), year, 1)

    def flow(self):
        map_view = lambda image, ocr, state: measure_map(image, ocr)
        root_view = lambda image, ocr, state: measure_map(image, ocr) + menu_paint(image, self.reader)
        opening = self.point('opening', map_view, 1, 0)
        require((opening['world']['bases'][0]['x'], opening['world']['bases'][0]['y']) == HOME,
                'Original Classic seed or city placement differs')
        self.key(opening, 'u')
        draft = self.point('workshop', lambda image, ocr, state: workshop_paint(image, ocr, 'workshop'), 1, 1)
        self.click(draft, 'equipment', [296, 306])
        equip = self.point('equipment', lambda image, ocr, state: workshop_paint(image, ocr, 'equipment'), 1, 2)
        self.click(equip, 'component-3-0', [295, 500])
        bare = self.point('unarmored', lambda image, ocr, state: workshop_paint(image, ocr, 'unarmored'), 1, 1)
        self.click(bare, 'armor', [297, 413])
        armor = self.point('armor', lambda image, ocr, state: workshop_paint(image, ocr, 'armor'), 1, 2)
        self.click(armor, 'component-0-1', [402, 219])
        armored = self.point('armored', lambda image, ocr, state: workshop_paint(image, ocr, 'armored'), 1, 1)
        self.click(armored, 'apply', [295, 500])
        applied = self.point('armored-applied', lambda image, ocr, state: workshop_paint(image, ocr, 'armored'), 1, 1)
        require(applied['design_names'] == {**armored['design_names'], '68': 'Sea Formers'} and applied['world'] == armored['world'],
                'Classic Workshop Apply did not register the distinct armored Sea Former')
        self.click(applied, 'done', [295, 524])
        closed = self.point('workshop-done', map_view, 1, 0)
        self.key(closed, 'v', 'KP_Right')
        cursor = self.point('shore-edit-cursor', lambda image, ocr, state: map_view(image, ocr, state) +
                            status_paint(image, ocr, 'shore-cursor', '(25,29)'), 1, 0)
        self.click(cursor, 'menu-button', [60, 539])
        root = self.point('editor-root', root_view, 1, 0)
        self.click(root, 'header-6', [27, 464])
        scenario = self.point('scenario-inactive', self.submenu(6, False), 1, 1)
        self.click(scenario, 'row-0', [283, 11])
        warning = self.point('editor-warning', lambda image, ocr, state: editor_warning(image, ocr, False), 1, 1)
        self.click(warning, 'yes', [300, 372])
        consent = self.point('editor-focus-yes', lambda image, ocr, state: editor_warning(image, ocr, True), 1, 1)
        self.click(consent, 'editor-ok', [510, 402])
        editor_map = self.point('editor-activated', self.submenu(None), 1, 0)
        self.click(editor_map, 'header-7', [25, 484])
        tools = self.point('edit-map-tools', self.submenu(7), 1, 1)
        self.click(tools, 'row-3', [306, 71])
        def measure_elevation(image, ocr, state):
            values = menu_paint(image, self.reader)
            values.append(common.measured_text(image, ocr, 'elevation-mode', (552, 604, 719, 615), editor.EDITOR_GREEN, None, 'EDITING: ELEVATIONS'))
            values.append(common.measured_text(image, ocr, 'brush-size', (611, 616, 628, 625), editor.EDITOR_GREEN, None))
            return values
        elevation = self.point('elevation-mode', measure_elevation, 1, 0)
        self.click(elevation, 'header-7', [25, 484])
        edit = self.point('remove-elevation-command', self.submenu(7), 1, 1)
        seed_folder = self.folder / 'editor-seed'
        seed_folder.mkdir(mode=0o700)
        before = classic.native(self.driver)
        editor_seed = classic.seed(self.driver, seed_folder)
        require(classic.native(self.driver) == before, 'Original Classic terrain seed changed unrelated state')
        self.click(edit, 'row-16', [306, 331])
        coast_now = self.point('coast-lowered', self.submenu(None), 1, 0)
        require(coast_now['world'] == edit['world'] and coast_now['energy'] == edit['energy'] and
                classic.at_tile(classic.native(self.driver), SITE)['contour'] == 41,
                'Original Classic editor did not lower just the expected unoccupied work site')
        after = classic.native(self.driver)
        changed = [{'xy': start[:2], 'fields': {field: [left, right] for field, left, right in
                    zip(before['tiles']['tile_columns'], start, end, strict=True) if left != right}}
                   for start, end in zip(before['tiles']['tiles'], after['tiles']['tiles'], strict=True) if start != end]
        self.click(coast_now, 'header-6', [27, 464])
        active = self.point('scenario-active', self.submenu(6, True), 1, 1)
        self.click(active, 'row-0', [283, 11])
        disabled = self.point('editor-disabled', self.submenu(None), 1, 0)
        self.click(disabled, 'header-6', [27, 464])
        no_editor = self.point('verify-editor-disabled', self.submenu(6, False), 1, 1)
        self.key(no_editor, 'Escape', 'KP_Left')
        city_cursor = self.point('return-city-cursor', lambda image, ocr, state: map_view(image, ocr, state) +
                                 status_paint(image, ocr, 'city-cursor', '(23,29)'), 1, 0)
        self.key(city_cursor, 'Return')
        capital = self.point('coastal-capital', lambda image, ocr, state: city_paint(image, ocr), 1, 0)
        self.click(capital, 'change-production', [181, 724])
        chooser = self.point('coastal-production', lambda image, ocr, state: production_paint(image, ocr, 6), 1, 1)
        self.click(chooser, 'production-7', [511, 228])
        choice = self.point('focus-sea-former', lambda image, ocr, state: production_paint(image, ocr, 7), 1, 1)
        self.click(choice, 'ok', [561, 515])
        chosen = self.point('confirm-sea-former', lambda image, ocr, state: city_paint(image, ocr), 1, 0)
        require(chosen['world']['bases'][0]['project'] == 68 and chosen['world']['bases'][0]['minerals'] == 9,
                'Original Classic city selected a different Sea Former recipe')
        self.click(chosen, 'hurry-production', [181, 745])
        make_hurry = lambda choice: lambda image, ocr, state: choice_quote(image, ocr, 361, 'hurry', 220, choice)
        quote = self.point('hurry-quote', make_hurry('cancel'), 1, 1)
        self.click(quote, 'expend', [405, 409])
        focus = self.point('hurry-expend', make_hurry('expend'), 1, 1)
        self.click(focus, 'quote-ok', [511, 460])
        paid = self.point('paid-sea-production', lambda image, ocr, state: city_paint(image, ocr), 1, 0)
        require((paid['world']['bases'][0]['minerals'], paid['energy']['1']) == (40, 141),
                'Original Classic full prototype Hurry did not match its stored-mineral and treasury outcome')
        self.click(paid, 'ok', [649, 523])
        start = self.point('funded-map', map_view, 1, 0)
        self.key(start, 'v')
        scout = self.point('scout-ready', map_view, 1, 0)
        self.key(scout, 'h')
        held = self.point('hold-scout', map_view, 1, 0)
        self.click(held, 'turn-complete', [890, 584])
        birth = self.point('sea-former-born', lambda image, ocr, state: measure_map(image, ocr, state['former']), 2, 0)
        require((birth['former']['x'], birth['former']['y'], birth['world']['bases'][0]['minerals']) == (*HOME, 1),
                'Classic original authored Sea Former did not complete via ordinary production')
        self.key(birth, 'KP_Right')
        ready = self.point('sea-former-launched', self.workmap, 2, 0)
        require((ready['former']['x'], ready['former']['y'], ready['former']['spent'], ready['selection']) == (*SITE, 3, [1, 7]),
                'Classic original Sea Former did not sail to its observed shoreline site')
        self.click(ready, 'menu-button', [60, 539])
        root = self.point('sea-ready-menu', root_view, 2, 0)
        return root, changed, editor_seed

    def advance(self, current, tag, year):
        self.click(current, 'turn-complete', [890, 584])
        time.sleep(2)
        phase = f'{tag}-MY{2100 + year}'
        if year not in (5, 11):
            return self.point(phase, self.workmap, year, 0)
        read_priorities = lambda frame, ocr, state: self.workmap(frame, ocr, state) + sea.recovery.upgrade.research_locations(frame, ocr)
        if year == 11:
            notice = self.point(phase + '-breakthrough', lambda frame, ocr, state: breakthrough(frame, ocr), year, 1)
            self.click(notice, 'breakthrough-ok', [512, 659])
            for index in range(3):
                time.sleep(1)
                if not classic.native(self.driver)['modal']:
                    break
                continuation = self.point(phase + f'-private-notice-{index}', following_research, year, 1)
                controls = {row['id']: row for row in continuation['locations']['elements']}
                if 'research-ok' in controls:
                    self.click(continuation, 'research-ok', [510, 446])
                else:
                    self.click(continuation, 'monument-control', [923, 757])
        else:
            priorities = self.point(phase + '-priorities', read_priorities, year, 1)
            self.click(priorities, 'research-ok', [510, 446])
        return self.point(phase, self.workmap, year, 0)

    def fungal_work(self, root, declarations, limit):
        options = self.terrain_menu(root, 'seven-sea-orders', 2)
        offered = {row['label'] for row in options['locations']['elements'] if row['role'] == 'option' and row.get('enabled')}
        require(all(f'{rule["action"]} ({rule["turns"]} TURNS)' in offered for rule in declarations),
                'Original Classic live sea palette differs from its seven declared action rows')
        self.click(options, 'row-7', [295, 260])
        declined_raise = self.point('shallow-raise-refusal', lambda frame, ocr, state: self.workmap(frame, ocr, state) +
                                    menu_paint(frame, self.reader) + height.refusal(frame, ocr), 2, 0)
        lower = self.terrain_menu(declined_raise, 'lower-menu', 2)
        self.click(lower, 'row-8', [295, 280])
        lower_quote = self.point('lower-quote', lambda frame, ocr, state: choice_quote(frame, ocr, 142, 'lower', 36, 'cancel'), 2, 1)
        self.click(lower_quote, 'quote-ok', [511, 402])
        after = self.point('lower-canceled', lambda frame, ocr, state: self.workmap(frame, ocr, state) + menu_paint(frame, self.reader), 2, 0)
        guarded = ('world', 'energy', 'tiles_sha256', 'selection', 'design_names')
        require(all(before[field] == options[field] for before in (declined_raise, lower_quote, after) for field in guarded),
                'Classic sea Raise refusal or unconfirmed Lower altered a native state')

        def finish(menu_open, order, row, tag, first, final):
            submenu = self.terrain_menu(menu_open, f'{tag}-menu', first)
            self.click(submenu, row)
            running = self.point(f'{tag}-start', self.workmap, first, 0)
            require((running['former']['order'], running['former']['work'], running['former']['spent']) == (order, 2, 12),
                    'Original Classic sea fungus work did not start')
            for year in range(first + 1, first + limit + 1):
                running = self.advance(running, tag, year)
                if running['former']['order'] == 0:
                    break
            native_site, = (tile for tile in running['local_tiles'] if (tile['x'], tile['y']) == SITE)
            require((running['former']['order'], running['former']['work'], native_site['items']) == (0, 0, final),
                    'Original Classic sea fungus did not finish within the declared bound')
            return running

        planted = finish(after, 15, 'row-5', 'plant', 2, 0x101022)
        ready = self.advance(planted, 'movement-restored', 8)
        def read_refresh(frame, ocr, state):
            return self.workmap(frame, ocr, state) + menu_paint(frame, self.reader)
        # The original game keeps its root menu open across this ordinary turn.
        refreshed = self.point('remove-ready-root', read_refresh, 8, 0)
        require((refreshed['selection'], refreshed['former']['spent']) == ([1, 7], 0) and refreshed['world'] == ready['world'],
                'Original Classic Sea Former did not regain movement on the planted square')
        removed = finish(refreshed, 14, 'row-4', 'remove', 8, 0x101002)
        return {'planting_completed_my': 2100 + planted['world']['turn'], 'removal_completed_my': 2100 + removed['world']['turn'],
                'native_site': list(SITE), 'shallow_raise': 'refused', 'lower_cancelled_quote': 36}


def capture(args, spec, folder):
    with ExitStack() as stack:
        vision = classic.work.FormerVision()
        stack.callback(vision.vision.close)
        reader = menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = classic.classic.ClassicDriver(args.assets, args.wine, folder)
        stack.callback(driver.close)
        metadata, declarations = prepare(driver, spec)
        launch_seed = classic.setup(driver, vision, vision, folder)
        classic.preferences(driver, vision, folder)
        original = Recorder(driver, vision, reader, folder)
        terrain, edited_tiles, editor_seed = original.flow()
        outcome = original.fungal_work(terrain, declarations, spec['work_turn_limit'])
        (folder / 'classic-sea-fungus-complete-context.private.json').write_text(
            json.dumps({'trace': original.trace, 'editor_tiles_changed': edited_tiles}, indent=2) + '\n')
        result = {'space': 'viewport-pixels-top-left', 'size': SIZE, 'rule_rows': declarations, 'stock_rule_rows_equal': 20,
                  'launch_seed': launch_seed, 'editor_seed': editor_seed, 'editor_tiles_changed': edited_tiles,
                  'trace': common_trace(original.trace), 'outcome': outcome}
        ref = dict(driver.metadata, **metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        (folder / 'classic-sea-fungus-complete.private.json').write_text(json.dumps({'reference': ref, 'output': result}, indent=2) + '\n')
        return ref, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected Classic Sea Former input')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Classic original Sea Former recording requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    baseline = fingerprint()
    metadata, result = capture(args, case['input'], directory)
    require(fingerprint() == baseline, 'Classic original Sea Former adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=baseline, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


def production_paint(image, ocr, selected):
    options = (
        'SYNTHMETAL GARRISON', 'SCOUT PATROL', 'SYNTHMETAL COASTAL', 'TRANSPORT FOIL', 'COLONY POD',
        'SEA COLONY POD', 'FORMERS', 'SEA FORMERS', 'SEA FORMERS', 'TREE FARM', 'PRESSURE DOME',
        'STOCKPILE ENERGY', 'THE WEATHER PARADIGM', 'THE MERCHANT EXCHANGE',
    )
    items = []
    for index in range(20):
        left, top = 175 + index % 5 * 135, 68 + index // 5 * 108
        head = (left + 2, top + 5, left + 133, top + 23)
        fill = {*city.picker.TITLE_COLORS, (218, 134, 119)}
        ink = set(image.crop(head).getdata()) & fill
        label = options[index] if index < len(options) else None
        active = image.getpixel((left + 5, top + 2)) == city.picker.FOCUS_COLOR
        if bool(ink) != bool(label) or active != (index == selected):
            raise VisionError('Original Classic sea production card inventory or focus differs')
        identity = f'production-{index}'
        box = common.bounds(image, (left, top, left + 134, top + 107), city.picker.CARD_EDGE)
        items.append(common.element(identity, 'option', label, box, 'painted-frame', selected=active, enabled=bool(label)))
        if label:
            items.append(common.element(identity + '-caption', 'text', label, common.bounds(image, head, ink),
                         'glyph-pixels', identity))
        if index in (7, 8):
            items.append(common.measured_text(image, ocr, identity + '-name', head,
                         (232, 212, 140), identity, 'SEA FORMERS'))
            color = city.picker.DETAIL_COLOR
            pixels = common.bounds(image, (left + 2, top + 94, left + 132, top + 105), {color})
            profile = sha256(bytes(pixel == color for pixel in image.crop(pixels).getdata())).hexdigest()
            label, calibrated = {
                7: ('0-2-4', '3311e3426430a3dfce28569c17c762263968e55c18ac685114a5d636f75b310a'),
                8: ('0-1-4', 'd912b055c7dcccdd4865b25998c726851859701f56561e6a49b6ac09e2c4e0ae'),
            }[index]
            if profile != calibrated:
                raise VisionError('Original Classic Sea Former stats glyphs changed')
            items.append(common.element(identity + '-stats', 'text', label, pixels, 'verified-glyph-silhouettes', identity,
                         profile_sha256=profile))
    for identity, box in city.picker.FOOTER:
        items.extend(sea.painted_button(image, ocr, identity, box))
    return items


if __name__ == '__main__':
    main()
