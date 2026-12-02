#!/usr/bin/env python3
"""Measure the original Farm+Solar+Road command and its ordinary work stages."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import workshop_super_former_original as work
from ui import crossfire_first_contact_viewport_original as map_camera, map_hud_locations_original as hud
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
CASES = SOURCE.with_name('cases') / 'gaian-compound-former.json'
SHARED = work.shared
IMPROVEMENTS = {'farm': 0x8000, 'solar': 0x0040, 'road': 0x0004}
COMMAND = 'FARM+SOLAR+ROAD'
CREATED_FORMER = 7
HOME, SITE = list(work.HOME), list(work.WORK)
MENU, TERRAFORM, TURN_COMPLETE = [60, 539], [27, 447], [890, 584]
HOVERED_MENU = {(136, 69, 28), (161, 86, 15), (255, 255, 255)}


def fingerprint():
    digest = sha256(work.fingerprint().encode('ascii'))
    for path in (SOURCE, CASES, Path(map_camera.__file__), Path(hud.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def write_map(game):
    maps = game / 'maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = SHARED.original.base.arid_map()
    (maps / 'PLANET.MP').write_bytes(terrain)
    return sha256(terrain).hexdigest()


def field_worker(state):
    actor, = [unit for unit in state['world']['units'] if unit['runtime_id'] == CREATED_FORMER]
    if (actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['damage']) != (1, work.STOCK, 0, 0):
        raise ProtocolError('The original compound worker changed identity, support or health')
    return actor


def state_word(driver, actor):
    memory = SHARED.original.NativeMemory(driver)
    try:
        units = work.production.fixture_tools
        location = units.UNIT_TABLE + units.UNIT_STRIDE * actor['runtime_id'] + 4
        return memory.image_word(location)
    finally:
        memory.close()


def menu_paint(image, reader, child):
    result = work.terraform_menu(image, reader, child)
    if not child:
        return result
    rows = result['menu']['child']['rows']
    row, = [item for item in rows if item.get('label') in (COMMAND, 'FARM+SOLARTROAD')]
    if row['tone'] != 'light' or row['right_glyph_bounds'] is None:
        raise VisionError('The original compound row is disabled or lacks its shortcut')
    ink, = (color for color, tone in reader.FONTS.items() if tone == row['tone'])
    x, y, _, bottom = row['glyph_bounds']
    shortcut = row['right_glyph_bounds']
    caption = bounds(image, (x, y, shortcut[0], bottom), {ink})
    if (text(image, tuple(caption), ink, reader.vision, compact=True),
            text(image, tuple(shortcut), ink, reader.vision, compact=True)) != (COMMAND, 'CTRL+SHIFT+S'):
        raise VisionError('The original compound caption or shortcut differs')
    result['compound_row'] = {**row, 'label': COMMAND, 'ocr_joined_row': row['label'],
                              'caption_bounds': caption, 'shortcut': 'CTRL+SHIFT+S'}
    row['label'] = COMMAND
    for item in result['locations']['elements']:
        if item['id'] == f'terraform-row-{row["index"]}':
            item['label'] = COMMAND
        elif item['id'] == f'terraform-row-{row["index"]}-label':
            item.update(label=COMMAND, bounds=caption)
        elif item['id'] == f'terraform-row-{row["index"]}-shortcut':
            item['label'] = 'CTRL+SHIFT+S'
    return result


def map_paint(image, vision, state, turn):
    result = work.map_layout(image, state, vision, work.STOCK, False)
    items = result['locations']['elements']
    turn_label, year = (next(item for item in items if item['id'] == identity)
                        for identity in ('turn-label', 'mission-year'))
    if (turn_label['label'], year['label']) != ('TURN COMPLETE', f'MISSION YEAR {2100 + turn}'):
        raise VisionError('The original mission year has not settled on the map')
    hovered = image.getpixel((20, 536)) in HOVERED_MENU
    menu = hud.button_face(image, (8, 528, 120, 548), (20, 536), HOVERED_MENU if hovered else hud.HUD_BUTTON)
    items.append(element('menu', 'button', 'MENU', menu, 'painted-control', highlighted=hovered))
    ink = SHARED.hud.GREEN_TEXT
    for identity, area in (('unit-name', (8, 634, 136, 653)), ('unit-status', (8, 695, 136, 710))):
        if ink in image.crop(area).getdata():
            value = text(image, area, ink, vision.vision)
            items.append(element(identity, 'text', value, bounds(image, area, {ink}), 'glyph-pixels', 'unit-pane'))
    rows = [y for y in range(634, 701) if any(image.getpixel((x, y)) == ink for x in range(144, 239))]
    for index, (_, run) in enumerate(groupby(enumerate(rows), key=lambda pair: pair[1] - pair[0])):
        band = [y for _, y in run]
        region = (144, band[0], 239, band[-1] + 1)
        painted = bounds(image, region, {ink})
        value = text(image, region, ink, vision.vision, compact=painted[0] >= 180)
        identity = f'tile-line-{index}'
        point = re.fullmatch(r'\((\d+),\s*(\d+)\)', value)
        payload = element('tile-location' if point else identity, 'text', value,
                          painted, 'glyph-pixels', 'tile-pane')
        if point:
            payload['tile_xy'] = list(map(int, point.groups()))
        items.append(payload)
    return result


def click(driver, name, xy, box):
    x, y = xy
    if not box[0] <= x < box[2] or not box[1] <= y < box[3]:
        raise ProtocolError(f'The original {name} input misses the measured control')
    driver.click(*xy)
    return {'control': name, 'input_viewport_point': xy, 'input_target_bounds': box}


def stage_control(point, identity):
    source, = [source for source in point['locations']['elements'] if source['id'] == identity]
    return source['bounds']


class Route:
    def __init__(self, driver, vision, reader, folder):
        self.driver, self.vision, self.reader, self.folder = driver, vision, reader, folder
        self.trace = []

    def checkpoint(self, identity, turn, action=None, layer=None, expected=None):
        def paint(image, state):
            if image.size != (1024, 768):
                raise ProtocolError('The original compound route requires its physical viewport')
            actual = menu_paint(image, self.reader, layer == 'terraform') if layer else map_paint(
                image, self.vision, state, turn)
            return dict(actual, camera=map_camera.camera(self.driver),
                        worker_state_word=state_word(self.driver, field_worker(state)))

        point = work.observe(self.driver, self.vision, self.folder, identity, turn, paint, expected)
        if point['editor'] != {'active': False, 'used': True} or point['modal'] != int(layer == 'terraform'):
            raise ProtocolError(f'Original compound route has an unexpected modal or editor at {identity}: '
                                f'{point["modal"]}, {point["editor"]}')
        actor = field_worker(point)
        if [actor['x'], actor['y']] != (HOME if identity == 'placed' else SITE):
            raise ProtocolError(f'The original field worker left the declared tile at {identity}')
        tile = work.work_site(point)
        point['improvements'] = {name: bool(tile['items'] & mask) for name, mask in IMPROVEMENTS.items()}
        census = SHARED.tiles.tiles_at_checkpoint(self.driver, point['world']['map'])
        point['tile_census_sha256'] = hash_value(census)
        for observed in point['tiles']:
            row = next(row for row in census['tiles'] if row[1:3] == [observed['x'], observed['y']])
            if observed['items'] != row[9]:
                raise ProtocolError('Original tile items changed during the native checkpoint')
        if action:
            point['action'] = action
        self.trace.append(point)
        dump = {'native_census': census, 'point': point}
        (self.folder / f'{identity}.native.json').write_text(json.dumps(dump, indent=2) + '\n')
        return point

    def inspect_menu(self, previous, identity, name, xy, layer, control):
        action = click(self.driver, name, xy, stage_control(previous, control))
        return self.checkpoint(identity, 2, action, layer, previous['world'])

    def advance(self, turn):
        previous = self.trace[-1]
        box = stage_control(previous, 'turn-complete')
        x, y = TURN_COMPLETE
        if not box[0] <= x < box[2] or not box[1] <= y < box[3]:
            raise ProtocolError('The original turn input misses the measured Turn Complete button')
        action = {'control': 'turn-complete', 'input_viewport_point': TURN_COMPLETE, 'input_target_bounds': box}
        work.production.opening.next_turn(self.driver, self.vision, self.folder, f'advance-{turn}', turn)
        return self.checkpoint(f'year-{2100 + turn}', turn, action)

    def hold_new_worker(self, point):
        world = point['world']
        home, = [unit for unit in world['units'] if unit['runtime_id'] == point['selection'][1]]
        if (point['selection'][0], home['owner'], home['prototype_id'], home['home_base_id'],
                [home['x'], home['y']], home['order_code'], home['movement_spent']) != (1, 1, 1, 0, HOME, 0, 0):
            raise ProtocolError('The original selected new worker is not the measured ready homed Formers')
        SHARED.keys.raw_key(self.driver, 'h')
        held = self.checkpoint('new-former-held', world['turn'], {'key': 'h', 'actor_slot': home['runtime_id']})
        expected = [dict(unit, order_code=2) if unit is home else unit for unit in world['units']]
        if held['world'] != dict(world, units=expected) or held['tile_census_sha256'] != point['tile_census_sha256']:
            raise ProtocolError('Original Hold altered another field or tile beside the selected new worker order')


def capture(args, case, folder):
    config = case['input']
    with ExitStack() as cleanup:
        startup = SHARED.original.base.FactionVision()
        cleanup.callback(startup.vision.close)
        vision = SHARED.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        menu_reader = work.menus.IngameMenuVision()
        cleanup.callback(menu_reader.vision.close)
        driver = SHARED.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        map_sha = write_map(driver.work / 'game')
        SHARED.original.setup(driver, startup, vision, folder, config['fixture']['reference_rng_seed'])
        opening = work.native(driver)
        placement, world = work.place(driver, vision, folder, opening['world'], work.STOCK)
        route = Route(driver, vision, menu_reader, folder)
        placed = route.checkpoint('placed', 1, expected=world)
        if placed['selection'] != [1, CREATED_FORMER] or any(placed['improvements'].values()):
            raise ProtocolError('Original compound fixture did not establish the selected worker and bare site')
        SHARED.keys.raw_key(driver, config['move_key'])
        moved = route.checkpoint('moved', 1, {'key': config['move_key']})
        if moved['selection'] != [1, 0]:
            raise ProtocolError('Original travel did not select the ready Scout')
        SHARED.original.timing.hold_units(driver)
        route.checkpoint('scout-held', 1, {'key': 'h', 'actor_slot': 0})
        ready = route.advance(2)
        field = field_worker(ready)
        if (field['order_code'], field['movement_spent'], field['work'], ready['selection']) != (
                0, 0, 0, [1, CREATED_FORMER]) or any(ready['improvements'].values()):
            raise ProtocolError('Original compound fixture requires an unchanged bare land tile and ready worker')
        root = route.inspect_menu(ready, 'menu', 'menu', MENU, 'root', 'menu')
        menu = route.inspect_menu(root, 'terraform', 'terraform', TERRAFORM, 'terraform', 'header-5')
        row = menu['compound_row']
        left, top, right, bottom = row['bounds']
        point = [(left + right) // 2, (top + bottom) // 2]
        action = click(driver, COMMAND, point, row['bounds'])
        SHARED.pointer.move(driver, [20, 20])
        route.checkpoint('compound-assigned', 2, action)
        for turn in range(3, config['last_native_turn'] + 1):
            observed = route.advance(turn)
            if turn == 8:
                route.hold_new_worker(observed)
            if all(observed['improvements'].values()):
                break
        else:
            raise ProtocolError('The original compound job did not finish in the declared turn bound')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=map_sha,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'locations': {'space': SHARED.spatial.VIEWPORT_SPACE, 'size': config['viewport']},
                          'opening': opening, 'placement': placement, 'trace': route.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original compound Former case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compound-former-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError('Original compound Former source changed during capture')
    write_response(dict(metadata, adapter_sha256=initial), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
