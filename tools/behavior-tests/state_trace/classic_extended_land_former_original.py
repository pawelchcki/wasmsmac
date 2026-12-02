#!/usr/bin/env python3
"""Capture ordinary stock land Former height and field work in original Classic SMAC."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import classic_former_original as classic
from state_trace import land_former_height_original as crossfire_pixels
from ui import ingame_menu_locations_original as menus
from ui import spatial
from ui import scout_patrol_locations_original as projection
from ui import workshop_mining_platform_original as discovery
from ui import workshop_queued_upgrade_original as research
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/classic-extended-land-former.json'
INSTALLATIONS = HERE / 'cases/classic-land-former-installations.json'
MENU, END_TURN = [24, 538], [890, 584]
HEIGHT_SITE = [38, 52]
LAND_PAINT = crossfire_pixels.hud
element = classic.paint.element


def fingerprint():
    digest = sha256(classic.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, INSTALLATIONS, Path(crossfire_pixels.__file__), Path(menus.__file__), Path(spatial.__file__),
                 Path(projection.__file__), Path(discovery.__file__), Path(research.__file__),
                 Path(discovery.SEA.C.workshop.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def rocky_plateau():
    material = bytearray(classic.arid_map())
    start, stride = 15 + 0xAA4, classic.memory.TILE_BYTES
    for offset in range(start, start + 1600 * stride, stride):
        material[offset:offset + 2] = bytes([128, 84])
    spot = classic.memory.tile_offset(*HEIGHT_SITE, 40, 80)
    material[start + spot + 5] = 128
    return bytes(material)


def farm_tile():
    material = bytearray(classic.arid_map())
    offset = 15 + 0xAA4 + classic.memory.tile_offset(37, 53, 40, 80) + 8
    material[offset:offset + 4] = (0x8000).to_bytes(4, 'little')
    return bytes(material)


def pressed(point, control, xy=None):
    row, = [e for e in point['locations']['elements'] if e['id'] == control]
    left, top, right, bottom = row['bounds']
    x, y = xy if xy else ((left + right) // 2, (top + bottom) // 2)
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError('Classic input misses the original measured control')
    return {'control': control, 'click_viewport_point': [x, y], 'target_bounds': row['bounds']}


def project(camera, site):
    fields = [camera['zoom_factor'], *camera['target_tile_xy'], *camera['top_left_tile_xy'], *camera['pixel_origin_xy']]
    for cell, half in zip(camera['pixels_per_tile_xy'], camera['pixels_per_half_tile_xy'], strict=True):
        fields.extend((cell, half))
    return projection.pixel_for(site, fields)


def map_paint(image, vision, state):
    rows = LAND_PAINT(vision, image)
    ink = classic.hud.ORANGE_TEXT
    menu = classic.landing.caption(image, vision.vision, classic.paint, (37, 529, 93, 548), 'MENU', ink)
    menu_bounds = classic.hud.button_face(image, (0, 521, 130, 555), (20, 539), classic.hud.HUD_BUTTON)
    rows.extend((element('menu', 'button', menu['label'], menu_bounds, 'painted-control'),
                 element('menu-label', 'text', menu['label'], menu['bounds'], 'glyph-pixels', 'menu')))
    if state['selection'] == [0, -1]:
        rows.append(classic.turn_button(image, vision.vision))
    if state['modal'] == 0:
        teal = classic.hud.TEAL_TEXT
        data = classic.landing.caption(image, vision.vision, classic.paint, (785, 724, 900, 741),
                                       f"MISSION YEAR {state['world']['turn'] + 2100}", teal, compact=True)
        rows.append(element('mission-year', 'text', data['label'], data['bounds'], 'glyph-pixels'))
        area = (784, 740, 900, 756)
        try:
            observed = classic.paint.text(image, area, teal, vision.vision, compact=True).replace('ENEROY', 'ENERGY')
        except VisionError:
            observed = None
        if observed == f"ENERGY:{state['energy']['1']}":
            rows.append(element('mission-energy', 'text', f"ENERGY: {state['energy']['1']}",
                                classic.paint.bounds(image, area, {teal}), 'glyph-pixels'))
    return rows


def notice(image, vision):
    ocr = vision.vision
    parsers = [
        ('biogenetics', lambda: discovery.breakthrough_paint(image, ocr, 'mine-year-2109')[1], 'breakthrough-ok'),
        ('social-psych', lambda: discovery.breakthrough_paint(image, ocr, 'mine-year-2113')[1], 'breakthrough-ok'),
        ('priorities', lambda: research.research_locations(image, ocr), 'research-ok'),
        ('monument', lambda: discovery.SEA.C.workshop.monument_layout(image, ocr, 'BACK'), 'monument-control'),
        ('gallery', lambda: discovery.SEA.C.workshop.monument_layout(image, ocr, 'CLOSE'), 'monument-control'),
    ]
    for identity, read, control in parsers:
        try:
            return identity, read(), control
        except VisionError:
            continue
    rows = starvation_paint(image, ocr)
    if rows[-1]['selected']:
        return 'starvation-proceed', rows, 'starvation-ok'
    return 'starvation', rows, 'starvation-proceed'


def starvation_paint(image, ocr):
    blue, black = (92, 124, 188), (0, 0, 0)
    measured = discovery.COMMON.measured_text
    rows = [measured(image, ocr, identity, area, blue, None, label) for identity, area, label in (
        ('starvation-title', (425, 262, 613, 281), 'PSYCH CHAPLAIN'),
        ('starvation-message', (386, 289, 846, 309), "OUR CITIZENS ARE STARVING AT GAIA'S LANDING! FACTORIES ABANDONED"),
        ('starvation-message-end', (386, 309, 846, 329), 'BY HUNGRY WORKERS.'),
    )]
    rows.extend(discovery.SEA.painted_button(image, ocr, 'starvation-ok', (512, 470, 841, 494)))
    for top, identity, label in ((420, 'starvation-zoom', 'ZOOM TO BASE CONTROL'),
                                  (442, 'starvation-proceed', 'PROCEED')):
        glyph = measured(image, ocr, f'{identity}-label', (184, top + 2, 379, top + 19), black, identity, label)
        highlighted = image.getpixel((600, top + 6)) in discovery.COMMON.refuel.ACTIVATED
        bounds = classic.paint.bounds(image, (180, top - 1, 841, top + 21), spatial.CONTROL_FILL)
        rows.extend((glyph, element(identity, 'option', label, bounds, 'painted-control', selected=highlighted)))
    if rows[-1]['selected'] == rows[-3]['selected']:
        raise VisionError('Original Classic starvation notice has ambiguous option focus')
    return rows


def farm_warning(image, vision, continued):
    ocr = vision.vision
    blue, black = discovery.SEA.SPECIAL.BLUE, (0, 0, 0)
    result = []
    for identity, area, label in (
            ('replacement-title', (418, 260, 608, 280), 'PLANETARY ECOLOGIST'),
            ('replacement-farm', (271, 287, 751, 312), 'A PREVIOUS TERRAIN ENHANCEMENT (FARM) WILL BE REPLACED BY THIS'),
            ('replacement-question', (271, 309, 751, 332), 'OPERATION. DO YOU WISH TO CONTINUE?')):
        result.append(discovery.COMMON.measured_text(image, ocr, identity, area, blue, None, label))
    for index, (identity, label) in enumerate((('replacement-cancel', 'CANCEL ACTION.'),
                                                ('replacement-continue', 'CONTINUE.'))):
        top = 340 + 22 * index
        selected = image.getpixel((700, top + 8)) in discovery.COMMON.refuel.ACTIVATED
        if selected != (index == int(continued)):
            raise VisionError('The original Farm replacement option focus differs')
        bounds = classic.paint.bounds(image, (270, top, 750, top + 21), spatial.CONTROL_FILL)
        result.extend((element(identity, 'option', label, bounds, 'painted-control', selected=selected),
                       discovery.COMMON.measured_text(image, ocr, identity + '-label', (273, top + 2, 419, top + 19),
                                                      black, identity, label)))
    result.extend(discovery.SEA.painted_button(image, ocr, 'replacement-ok', (270, 390, 750, 415)))
    return result


class Route:
    def __init__(self, driver, vision, menu_reader, folder, former_slot, spec):
        self.driver = driver
        self.vision = vision
        self.reader = menu_reader
        self.folder = folder
        self.slot = former_slot
        self.site = None
        self.spec = spec
        self.trace = []
        self.last_tiles = None

    def actor(self, state):
        actor, = [row for row in state['world']['units'] if row['slot'] == self.slot]
        if [actor[k] for k in ('owner', 'prototype_id', 'home_slot', 'damage')] != [1, 1, -1, 0]:
            raise ProtocolError('Classic extended work lost its independent stock former identity')
        if self.site and [actor['x'], actor['y']] != self.site:
            raise ProtocolError('Classic worker moved off the declared work site')
        return actor

    def click(self, point, identity, xy=None):
        receipt = pressed(point, identity, xy)
        self.driver.click(*receipt['click_viewport_point'])
        return receipt

    def sample(self, identity, turn, receipt=None, *, phase='map', callback=None, full_map=False):
        path = self.folder / f'{identity}.png'
        end = time.monotonic() + 35
        prior = failure = None
        while time.monotonic() < end:
            self.driver.snapshot(path)
            state = classic.native(self.driver)
            if state['world']['turn'] > turn:
                raise ProtocolError(f'Original Classic passed the requested native year at {identity}')
            try:
                if state['world']['turn'] != turn:
                    raise VisionError('Classic native year has not settled')
                if state['alive_mask'] & 0xFE != 0xFE:
                    raise ProtocolError('Original Classic trace lost a playable faction')
                with self.vision.Image.open(path) as source:
                    image = source.convert('RGB')
                if image.size != classic.VIEWPORT:
                    raise ProtocolError('Classic extended work requires the actual 1024×768 viewport')
                modal = state['modal']
                next_click = None
                if phase == 'advance' and modal == 1:
                    name, rows, next_click = notice(image, self.vision)
                else:
                    if modal != int(phase in {'menu-child', 'quote', 'replacement'}):
                        raise VisionError('Original Classic native modal does not match the requested phase')
                    rows = map_paint(image, self.vision, state)
                    if callback:
                        rows.extend(callback(image))
                    name = identity
                actor = self.actor(state)
                live_site = self.site or [actor['x'], actor['y']]
                tile = classic.at_tile(state, live_site)
                tiles = state.pop('tiles')
                point = dict(id=name if not next_click else f'{name}-{2100 + turn}', input=receipt, **state,
                             worker=actor, work_tile=tile, tile_census_sha256=hash_value(tiles),
                             work_site_viewport_point=project(state['camera'], live_site),
                             locations={'space': 'viewport-pixels-top-left', 'size': list(image.size), 'elements': rows})
                if full_map:
                    point['terrain'] = tiles
                current = point, tiles, next_click
                if current == prior:
                    self.archive(point, tiles)
                    return point, next_click
                prior = current
            except (VisionError, ValueError) as fault:
                prior, failure = None, fault
            time.sleep(.2)
        raise ProtocolError(f'Original Classic {identity} did not settle: {failure}')

    def archive(self, point, tiles):
        changed = []
        if self.last_tiles is not None:
            for old, new in zip(self.last_tiles, tiles['tiles'], strict=True):
                fields = {name: [a, b] for name, a, b in zip(tiles['tile_columns'], old, new, strict=True)
                          if name in {'contour', 'climate', 'rockiness', 'items', 'landmarks'} and a != b}
                if fields:
                    changed.append({'tile_xy': new[:2], 'fields': fields})
        point['changed_terrain'] = changed
        self.last_tiles = tiles['tiles']
        self.trace.append(point)
        (self.folder / f"{point['id']}.native.private.json").write_text(json.dumps({'point': point, 'tiles': tiles}) + '\n')
        print(f"Observed original Classic {self.spec['command']} {point['id']}", file=sys.stderr, flush=True)

    def advance(self, current, turn):
        if current['selection'][0] == 1:
            active, = [u for u in current['world']['units'] if u['slot'] == current['selection'][1]]
            if active['owner'] != 1 or active['slot'] == self.slot:
                raise ProtocolError('Classic turn advance would issue Hold to the work actor or another faction')
            classic.raw_key(self.driver, 'h')
            current, _ = self.sample(f'hold-{turn - 1}', turn - 1, {'key': 'h', 'actor_slot': active['slot']})
        receipt = self.click(current, 'turn-complete', END_TURN)
        prior_modal_phases = set()
        for index in range(6):
            point, next_click = self.sample(f'year-{2100 + turn}', turn, receipt, phase='advance')
            if next_click is None:
                return point
            if point['id'] in prior_modal_phases:
                raise ProtocolError('Original Classic did not accept the previous measured acknowledgement')
            prior_modal_phases.add(point['id'])
            receipt = self.click(point, next_click)
        raise ProtocolError('Original Classic turn presented too many unexpected interruption stages')


def work_input(route, ready, spec):
    receipt = route.click(ready, 'menu', MENU)
    point, _ = route.sample('root-menu', 2, receipt, phase='menu-root',
                            callback=lambda image: crossfire_pixels.menu_paint(image, route.reader, None))
    receipt = route.click(point, 'terraform-header')
    point, _ = route.sample('terraform-menu', 2, receipt, phase='menu-child',
                            callback=lambda image: crossfire_pixels.menu_paint(image, route.reader, spec['command']))
    receipt = route.click(point, 'work-command')
    verb, cost = spec['payment_verb'], 0
    if verb:
        reserve = ready['energy']['1']
        quote, _ = route.sample('payment-offered', 2, receipt, phase='quote',
                                callback=lambda image: crossfire_pixels.quote_paint(image, route.vision, verb, reserve, 'cancel'))
        receipt = route.click(quote, 'expend')
        focused, _ = route.sample('expend-selected', 2, receipt, phase='quote',
                                  callback=lambda image: crossfire_pixels.quote_paint(image, route.vision, verb, reserve, 'expend'))
        cost = crossfire_pixels.element(quote, 'quote-cost-reserve')['cost']
        if any(stage[key] != ready[key] for stage in (quote, focused) for key in ('world', 'energy', 'work_tile')):
            raise ProtocolError('Original Classic quote or focus changed the native world before payment')
        receipt = route.click(focused, 'quote-ok')
    if spec.get('replace_farm'):
        warning, _ = route.sample('replacement-offered', 2, receipt, phase='replacement',
                                  callback=lambda image: farm_warning(image, route.vision, False))
        receipt = route.click(warning, 'replacement-continue')
        focused, _ = route.sample('replacement-focused', 2, receipt, phase='replacement',
                                  callback=lambda image: farm_warning(image, route.vision, True))
        if any(stage[key] != ready[key] for stage in (warning, focused) for key in ('world', 'energy', 'work_tile')):
            raise ProtocolError('Original Classic replacement prompt changed the world before confirmation')
        receipt = route.click(focused, 'replacement-ok')
    assigned, _ = route.sample('assigned', 2, receipt)
    if (assigned['energy'] != {**ready['energy'], '1': ready['energy']['1'] - cost}
            or assigned['work_tile'] != ready['work_tile'] or assigned['worker']['order'] == 0):
        raise ProtocolError('Original Classic did not start work with the measured payment and original site')
    return assigned, cost


def validate_completion(before, after, spec):
    kind = spec['effect']
    if kind == 'raise':
        changed = after['contour'] > before['contour']
    elif kind == 'lower':
        changed = after['contour'] < before['contour']
    elif kind == 'level':
        changed = after['rockiness'] < before['rockiness'] and after['contour'] == before['contour']
    else:
        flag = spec.get('item_flag', 0x80)
        changed = after['items'] & flag and not before['items'] & flag
        if spec.get('replace_farm'):
            changed = changed and before['items'] & 0x8000 and not after['items'] & 0x8000
    if not changed:
        raise ProtocolError(f'Original Classic {kind} ended without the guarded terrain outcome')


def capture(args, folder, spec):
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Classic extended work needs 4 GiB of private disposable storage')
    with ExitStack() as stack:
        ocr = classic.work.FactionVision()
        stack.callback(ocr.vision.close)
        vision = classic.work.FormerVision()
        stack.callback(vision.vision.close)
        reader = menus.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = classic.classic.ClassicDriver(args.assets, args.wine, folder)
        stack.callback(driver.close)
        terrain = rocky_plateau() if spec['rocky_plateau'] else farm_tile() if spec.get('replace_farm') else None
        fixture = classic.prepare(driver, spec['starting_technologies'], spec['starting_energy_bonus'], terrain)
        seed = classic.setup(driver, ocr, vision, folder)
        prefix = classic.ready(driver, vision, folder, movement=spec['movement'])
        route = Route(driver, vision, reader, folder, prefix['former_slot'], spec)
        former = route.actor(prefix['moved'])
        route.site = [former['x'], former['y']]
        if spec['rocky_plateau'] and route.site != HEIGHT_SITE:
            raise ProtocolError('The Classic Gaian Former did not reach the authored highland tile')
        moved, _ = route.sample('work-site-reached', 1, {'key': spec['movement']})
        prepared = route.advance(moved, 2)
        ready, _ = route.sample('ready', 2, full_map=True)
        if (prepared['worker'] != ready['worker'] or ready['selection'] != [1, route.slot]
                or any(ready['worker'][key] for key in ('order', 'work', 'spent'))):
            raise ProtocolError('The Classic land Former is not the selected, ready stock actor')
        if spec['rocky_plateau'] and (ready['work_tile']['contour'], ready['work_tile']['rockiness']) != (84, 2):
            raise ProtocolError('Original Classic did not load the declared Rocky contour-84 tile')
        if spec.get('replace_farm') and (route.site != [37, 53] or not ready['work_tile']['items'] & 0x8000):
            raise ProtocolError('Original Classic did not load the declared replaceable Farm')
        current, cost = work_input(route, ready, spec)
        for turn in range(3, spec['last_native_turn'] + 1):
            current = route.advance(current, turn)
            if (current['worker']['order'], current['worker']['work']) == (0, 0):
                break
        else:
            raise ProtocolError('The original Classic work did not finish in the declared turn bound')
        completed, _ = route.sample('completed', turn, full_map=True)
        validate_completion(ready['work_tile'], completed['work_tile'], spec)
        metadata = {**driver.metadata, 'ocr_version': vision.vision.version, 'ocr_model_sha256': vision.vision.model_sha256}
    return metadata, {'viewport_size': list(classic.VIEWPORT), 'fixture': fixture, 'seed': seed,
                      'work_site_xy': route.site, 'cost': cost, 'trace': route.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    expected = [case for path in (CASES, INSTALLATIONS) for case in probe_request(read_json(path))['cases']]
    if not request['cases'] or any(case not in expected for case in request['cases']):
        raise ProtocolError('Expected only the declared original Classic extended land work cases')
    adapter = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Classic extended work needs owner-only artifacts')
    results, metadata = [], None
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        print(f'Private original Classic Former artifacts: {folder}', file=sys.stderr, flush=True)
        reference, result = capture(args, folder, case['input'])
        if metadata is not None and reference != metadata:
            raise ProtocolError('Original Classic runtime changed between extended work cases')
        metadata = reference
        results.append({'id': case['id'], 'status': 'ok', 'output': result})
    if fingerprint() != adapter:
        raise ProtocolError('Original Classic extended work sources changed during capture')
    write_response({**metadata, 'contract': request['cases'][0]['algorithm'], 'adapter_sha256': adapter}, results)


if __name__ == '__main__':
    main()
