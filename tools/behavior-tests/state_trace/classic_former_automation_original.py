#!/usr/bin/env python3
"""Measure Classic Former automation and construction destinations in private original processes."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
from shutil import disk_usage
import struct
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import classic_former_original as fixture
from state_trace import gaian_former_aquifer_and_mine_original as work
from state_trace import gaian_former_automation_original as animation
from state_trace import gaian_former_construction_to_original as construction
from ui import classic_first_turn_warning_original as warning
from ui import classic_hq_reports_original as hq
from ui.vision import VisionError

CASES = Path(__file__).with_name('cases') / 'classic-former-automation.json'
COMMON = animation.base
CROSS = animation.SHARED
WORK = animation.WORK
COMMANDS = {**animation.SHORTCUTS, 'CONSTRUCT ROAD TO': 'CTRL+R', 'CONSTRUCT TUBE TO': 'CTRL+T'}
CONSTRUCTION = frozenset(('CONSTRUCT ROAD TO', 'CONSTRUCT TUBE TO'))
MEASURED = animation.MEASURED_IMPROVEMENTS


def fingerprint():
    digest = sha256(fixture.fingerprint().encode() + animation.fingerprint().encode()
                    + construction.fingerprint().encode())
    for file in (Path(__file__), CASES, Path(warning.__file__), Path(hq.__file__)):
        digest.update(file.read_bytes())
    return digest.hexdigest()


def case_terrain(fungus):
    if fungus is None:
        return None
    terrain = bytearray(fixture.arid_map())
    at = 15 + 0xaa4 + fixture.memory.tile_offset(*fungus, 40, 80) + 8
    if struct.unpack_from('<I', terrain, at)[0]:
        raise ProtocolError('Original Classic fungus input requires one bare tile')
    struct.pack_into('<I', terrain, at, animation.FUNGUS)
    return bytes(terrain)


def stock_former(state):
    rows = [unit for unit in state['world']['units'] if unit['owner'] == 1 and unit['prototype_id'] == 1]
    if len(rows) != 1 or rows[0]['prototype_name'] != 'Formers':
        raise ProtocolError('Original Classic route requires one stock Gaian Former')
    return rows[0]


def measured_row(image, reader, command):
    if command in CONSTRUCTION:
        view = work.active_order(image, reader, command)
        row = view['order_row']
        shortcut = row['shortcut']
    else:
        view = animation.selected_menu(image, reader, command)
        row = view['chosen_row']
        shortcut = row['shortcut']
    if shortcut != COMMANDS[command]:
        raise VisionError('Original Classic selected row shortcut differs from its visible caption')
    identity = f'terraform-row-{row["index"]}'
    items = view['locations']['elements']
    next(item for item in items if item['id'] == identity).update(enabled=True)
    next(item for item in items if item['id'] == identity + '-label')['bounds'] = row['caption_bounds']
    next(item for item in items if item['id'] == identity + '-shortcut')['label'] = shortcut
    return {**view, 'chosen_row': row}


def stage_menu(image, reader, command=None):
    if command is not None:
        return measured_row(image, reader, command)
    view = WORK.terraform_menu(image, reader, False)
    if view['menu']['headers'][5]['label'] != 'TERRAFORM':
        raise VisionError('Original Classic Terraform heading is missing')
    return view


def map_paint(image, vision, state, year):
    view = COMMON.map_paint(image, vision, state, year - 2100)
    label, reserve = hq.map_reserves(image, vision.vision)
    view['locations']['elements'].extend((
        COMMON.element('reserve-label', 'text', label['label'], label['bounds'], 'glyph-pixels'),
        COMMON.element('energy-reserves', 'text', str(reserve['amount']), reserve['bounds'], 'glyph-pixels'),
    ))
    return {**view, 'painted_energy_reserves': reserve['amount']}


def priorities(image, vision):
    vision.require_text(image, (165, 256, 855, 286), 'CONFIRM RESEARCH PRIORITIES')
    ocr = vision.vision
    blue, black = (92, 124, 188), (0, 0, 0)
    inks = CROSS.spatial.CONTROL_FILL | {(120, 164, 212), (104, 140, 196)}
    elements = [COMMON.element('research-title', 'text', 'CONFIRM RESEARCH PRIORITIES',
                               COMMON.bounds(image, (165, 256, 855, 286), {blue}), 'glyph-pixels')]
    for index, name in enumerate(('EXPLORE', 'DISCOVER', 'BUILD', 'CONQUER')):
        top = 340 + 22 * index
        scope = (209, top + 1, 298, top + 18)
        caption = fixture.paint.text(image, scope, black, ocr, compact=True)
        if not caption.startswith(name):
            raise VisionError('Original Classic priority caption differs')
        band = (182, top, 843, top + 20)
        checked = sum(r > 50 and b > 100 for r, g, b in image.crop((185, top + 1, 203, top + 19)).getdata())
        if not (checked < 10 or checked > 50):
            raise VisionError('Original Classic priority checkbox is ambiguous')
        elements.append(COMMON.element(name.lower(), 'option', name, COMMON.bounds(image, band, inks),
                                       'painted-control', checked=checked > 50))
    if [item['id'] for item in elements if item.get('checked')] != ['explore']:
        raise VisionError('Original Classic does not display its observed Explore-only initial priorities')
    if fixture.paint.text(image, (489, 438, 536, 454), black, ocr, compact=True) != 'OK':
        raise VisionError('Original Classic priority OK is missing')
    elements.append(COMMON.element('research-ok', 'button', 'OK',
                                   COMMON.bounds(image, (179, 434, 844, 459), inks), 'painted-control'))
    return {'view': 'initial-research-priorities',
            'locations': {'space': CROSS.spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': elements}}


def tile_view(state, sites):
    tiles = state['tiles']
    return [dict(zip(tiles['tile_columns'], row, strict=True))
            for row in tiles['tiles'] if row[:2] in sites]


class Route:
    def __init__(self, driver, folder, reader, vision, spec):
        self.driver, self.folder, self.reader, self.vision = driver, folder, reader, vision
        self.spec = spec
        self.command = spec['command']
        self.origin_tiles = None
        self.sites = None
        self.target = None
        self.trace = []

    def observe(self, phase, year, action=None, layer='map'):
        previous, reason = None, None
        deadline = time.monotonic() + 38
        path = self.folder / (phase + '.png')
        while time.monotonic() < deadline:
            self.driver.snapshot(path)
            try:
                state = fixture.native(self.driver)
                with self.vision.Image.open(path) as source:
                    image = source.convert('RGB')
                    if image.size != fixture.VIEWPORT:
                        raise VisionError('Original Classic physical view differs')
                    result = self.paint(image, state, year, layer)
                if state['world']['turn'] != year - 2100:
                    raise VisionError('Original Classic native and requested sample year differ')
                point = dict(result, phase=phase, mission_year=year, world=state['world'],
                             camera=state['camera'], worker=stock_former(state), selection=state['selection'],
                             modal=state['modal'], energy=state['energy'], alive_mask=state['alive_mask'],
                             tile_census_sha256=hash_value(state['tiles']))
            except (ProtocolError, VisionError) as error:
                previous, reason = None, error
                time.sleep(.25)
                continue
            if point == previous:
                break
            previous = point
            time.sleep(.25)
        else:
            raise ProtocolError(f'Original Classic {phase} did not settle: {reason}')
        if self.origin_tiles is None:
            self.origin_tiles = state['tiles']['tiles']
        now = state['tiles']['tiles']
        if self.sites is not None:
            point['scoped_tiles'] = tile_view(state, self.sites)
        point['improvement_changes'] = [
            {'tile_xy': old[:2], 'before': old[-2], 'after': new[-2]}
            for old, new in zip(self.origin_tiles, now, strict=True) if (old[-2] ^ new[-2]) & MEASURED
        ]
        if action is not None:
            point['action'] = action
        (self.folder / (phase + '.private.json')).write_text(
            json.dumps({'point': point, 'tile_census': state['tiles']}, indent=2) + '\n')
        self.trace.append(point)
        print(f'Observed original Classic {self.command} at {phase}', file=sys.stderr, flush=True)
        return point

    def stop_or_map(self, image, state, year):
        if self.command in animation.STOP_TEXT:
            try:
                return animation.stop_paint(image, self.vision, self.command)
            except VisionError:
                pass
        palette = (49, 78, 44)
        if state['modal'] or all(image.getpixel(point) == palette for point in ((270, 255), (752, 255), (270, 256))):
            raise VisionError('Original Classic has a new centered interruption')
        return map_paint(image, self.vision, state, year)

    def paint(self, image, state, year, layer):
        if layer == 'home-action':
            menu = WORK.menu_locations.observe(image, self.reader)
            if menu['child'] is None or menu['child']['parent_index'] != 4:
                raise VisionError('Original Classic Action cascade is absent')
            enabled = [row for row in menu['child']['rows'] if row.get('label') == 'SET HOME BASE'
                       and row['tone'] == 'light']
            if len(enabled) != 1:
                raise VisionError('Original Classic Set Home Base does not show one enabled row')
            home, = enabled
            shortcut = fixture.paint.text(image, tuple(home['right_glyph_bounds']), (176, 212, 235),
                                       self.reader.vision, compact=True)
            if shortcut != 'CTRL+H':
                raise VisionError('Original Classic Set Home Base shortcut differs')
            return {'menu': menu, 'locations': {'space': CROSS.spatial.VIEWPORT_SPACE, 'size': list(image.size),
                    'elements': [COMMON.element('set-home-base', 'option', home['label'], home['bounds'],
                                                'painted-control', enabled=True)]}}
        if layer in ('root', 'Terraform', 'picker'):
            view = stage_menu(image, self.reader, self.command if layer == 'Terraform' else None)
            if layer == 'picker':
                x, y = construction.project(state['camera'], self.target)
                if not 48 <= x <= 976 or not 24 <= y <= 503:
                    raise VisionError('Original Classic destination lies outside measured map')
                target = COMMON.element('route-destination', 'map-tile', 'Construction destination',
                                        [x - 24, y - 12, x + 24, y + 12], 'camera-projected-tile')
                view['locations']['elements'].append({**target, 'tile_xy': self.target})
            return view
        if layer == 'priorities':
            return priorities(image, self.vision)
        if layer == 'turn-warning':
            panel = warning.warned(image, self.vision.vision, self.warning_yes)
            elements = [COMMON.element(name, 'option', item['label']['label'], item['bounds'],
                                       'painted-control', selected=item['selected'])
                        for name, item in panel['choices'].items()]
            elements.append(COMMON.element('ok', 'button', 'OK', panel['ok']['bounds'], 'painted-control'))
            return {'locations': {'space': CROSS.spatial.VIEWPORT_SPACE, 'size': list(image.size),
                                  'elements': elements}}
        return self.stop_or_map(image, state, year)

    def click(self, point, identity, xy=None):
        box = COMMON.stage_control(point, identity)
        if xy is None:
            l, t, r, b = box
            xy = [(l + r) // 2, (t + b) // 2]
        action = COMMON.click(self.driver, identity, xy, box)
        CROSS.pointer.move(self.driver, [20, 20])
        return action

    def advance(self, current, year):
        action = self.click(current, 'turn-complete', [890, 584])
        # Ordinary button path. If the original gives its real unfinished-unit
        # warning, accept it explicitly without overwriting Former orders.
        def response(image):
            try:
                state = fixture.native(self.driver)
            except ProtocolError as error:
                raise VisionError(str(error)) from error
            if state['modal']:
                try:
                    prompt = priorities(image, self.vision)
                except VisionError:
                    return warning.warned(image, self.vision.vision, False)
                native_year = 2100 + state['world']['turn']
                if native_year not in (year - 1, year):
                    raise VisionError('Original Classic priority pause occurs outside the requested turn')
                return {**prompt, 'native_year': native_year}
            return map_paint(image, self.vision, state, year)

        for attempt in range(3):
            path = self.folder / f'advance-{year}-response-{attempt}.png'
            first = warning.landing.settled(self.driver, self.vision.vision, path, response)
            if first.get('view') == 'turn-warning':
                self.warning_yes = False
                point = self.observe(f'advance-{year}-warning', year - 1, action, 'turn-warning')
                action = self.click(point, 'yes')
                self.warning_yes = True
                point = self.observe(f'advance-{year}-yes', year - 1, action, 'turn-warning')
                action = self.click(point, 'ok')
            elif first.get('view') == 'initial-research-priorities':
                point = self.observe(f'year-{year}-priorities', first['native_year'], action, 'priorities')
                action = self.click(point, 'research-ok', [510, 446])
            else:
                return self.observe(f'year-{year}', year, action)
        raise ProtocolError('Original Classic turn exceeded the bounded observed interruption sequence')

    def setup_worker(self):
        fixture.preferences(self.driver, self.vision, self.folder)
        opened = self.observe('opening', 2101)
        worker = opened['worker']
        if (worker['x'], worker['y'], worker['home_slot']) != (36, 52, -1):
            raise ProtocolError('Original Classic opening Former does not match the independent city stock')
        scout, = [unit for unit in opened['world']['units'] if unit['owner'] == 1 and unit['prototype_id'] == 2]
        if opened['selection'] != [1, scout['slot']]:
            raise ProtocolError('Original Classic does not begin with its exact Scout selected')
        fixture.raw_key(self.driver, 'h')
        held = self.observe('scout-held', 2101, {'key': 'h', 'actor_slot': scout['slot']})
        if (held['world']['units'][scout['slot']]['order'] != 2 or held['selection'] != [1, worker['slot']]
                or {**held['worker'], 'state_word': worker['state_word']} != worker):
            raise ProtocolError('Original Classic Hold did not activate the unchanged Former')
        root = self.observe('home-menu', 2101, self.click(held, 'menu', [60, 539]), 'root')
        action = self.observe('home-action', 2101, self.click(root, 'header-4', [27, 429]), 'home-action')
        homed = self.observe('homed', 2101, self.click(action, 'set-home-base'))
        if homed['worker']['home_slot'] != 0 or homed['selection'] != [1, worker['slot']]:
            raise ProtocolError('Original Classic did not set the exact Former home to Gaia’s Landing')
        fixture.raw_key(self.driver, 'KP_Next')
        moved = self.observe('former-moved', 2101, {'key': 'KP_Next', 'actor_slot': worker['slot']})
        if (moved['worker']['x'], moved['worker']['y'], moved['worker']['spent']) != (37, 53, 3):
            raise ProtocolError('Original Classic did not move the homed Former to the declared ready tile')
        return moved

    def run(self, year):
        moved = self.setup_worker()
        ready = self.advance(moved, year)
        unit = ready['worker']
        x, y = unit['x'], unit['y']
        homes = [base for base in ready['world']['bases'] if base['slot'] == unit['home_slot']]
        if len(homes) != 1 or homes[0]['owner'] != 1 or (unit['order'], unit['work'], unit['spent']) != (0, 0, 0) or ready['selection'] != [1, unit['slot']]:
            raise ProtocolError('Original Classic stock Former is not free and homed to the observed Gaian base')
        self.target = [(x + 2) % 40, y]
        self.sites = [[x, y], [homes[0]['x'], homes[0]['y']], self.target]
        if self.spec['fungus'] is not None:
            self.sites.append(self.spec['fungus'])
        ready = self.observe('ready', year)
        root = self.observe('menu', year, self.click(ready, 'menu', [60, 539]), 'root')
        menu = self.observe('terraform', year, self.click(root, 'header-5', [27, 447]), 'Terraform')
        if root['world'] != ready['world'] or menu['world'] != ready['world']:
            raise ProtocolError('Original Classic menu changed the guarded ready world')
        chosen = f'terraform-row-{menu["chosen_row"]["index"]}'
        action = self.click(menu, chosen)
        if self.command in CONSTRUCTION:
            picker = self.observe('choose-destination', year, action, 'picker')
            if picker['world'] != ready['world']:
                raise ProtocolError('Original Classic destination chooser changed the ready world')
            action = self.click(picker, 'route-destination', construction.project(picker['camera'], self.target))
        current = self.observe('issued', year, action)
        if 'stop_notice' in current:
            self.observe('notice-acknowledged', year, self.click(current, 'ok'))
            return 'no-more-connections'
        for next_year in range(year + 1, year + self.spec['ordinary_years'] + 1):
            current = self.advance(current, next_year)
            if 'stop_notice' in current:
                self.observe('later-notice-acknowledged', next_year, self.click(current, 'ok'))
                return 'later-no-more-connections'
        return 'ordinary-turn-boundary'


def capture(args, case, folder):
    if disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Insufficient private scratch for original Classic Former')
    spec = case['input']
    with ExitStack() as cleanup:
        startup = fixture.work.FactionVision()
        cleanup.callback(startup.vision.close)
        vision = fixture.work.FormerVision()
        cleanup.callback(vision.vision.close)
        menus = cleanup.enter_context(closing(WORK.menus.IngameMenuVision()))
        driver = cleanup.enter_context(closing(fixture.classic.ClassicDriver(args.assets, args.wine, folder)))
        metadata = fixture.prepare(driver, tuple(spec['technologies']), terrain=case_terrain(spec['fungus']))
        rng = fixture.setup(driver, startup, vision, folder)
        route = Route(driver, folder, menus, vision, spec)
        outcome = route.run(2102)
        return dict(driver.metadata, contract=case['algorithm'], ocr_version=startup.vision.version,
                    ocr_model_sha256=startup.vision.model_sha256), {
            'locations': {'space': CROSS.spatial.VIEWPORT_SPACE, 'size': list(fixture.VIEWPORT)},
            'fixture': dict(metadata, rng=rng), 'outcome': outcome, 'route_destination_tile': route.target if
            spec['command'] in CONSTRUCTION else None, 'trace': route.trace,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    accepted = probe_request(read_json(CASES))['cases']
    if not request['cases'] or any(case not in accepted for case in request['cases']):
        raise ProtocolError('Original Classic Former request differs from the declared inputs')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Classic Former artifacts must be owner-only')
    initial = fingerprint()
    reference, results = None, []
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, result = capture(args, case, folder)
        if reference is not None and metadata != reference:
            raise ProtocolError('Original Classic Former runtime changed between branches')
        reference = metadata
        results.append({'id': case['id'], 'output': result, 'status': 'ok'})
    if initial != fingerprint():
        raise ProtocolError('Original Classic Former sources changed during capture')
    write_response(dict(reference, adapter_sha256=initial), results)


if __name__ == '__main__':
    main()
