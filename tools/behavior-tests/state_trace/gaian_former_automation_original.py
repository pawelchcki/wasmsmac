#!/usr/bin/env python3
"""Measure six original Former automation choices through their visible branches."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from shutil import disk_usage
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import gaian_compound_former_original as base
from ui import spatial
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
CASES = SOURCE.with_name('cases') / 'gaian-former-automation.json'
SHARED, WORK = base.SHARED, base.work
FUNGUS = 0x20
# Sensor, Forest, Farm, Solar Collector, Xenofungus, Mine, Mag Tube, Road.
MEASURED_IMPROVEMENTS = 0x80000000 | 0x200000 | 0x8000 | 0x40 | FUNGUS | 0x10 | 0x8 | 0x4
BLUE, BLACK = (92, 124, 188), (0, 0, 0)
SHORTCUTS = {
    'AUTOMATIC ROADS': 'CTRL+SHIFT+R', 'AUTOMATIC TUBES': 'CTRL+SHIFT+T',
    'AUTOMATIC SENSORS': 'CTRL+SHIFT+O', 'AUTOMATIC FUNGUS REMOVAL': 'CTRL+SHIFT+F',
    'AUTOIMPROVE HOME BASE': 'CTRL+SHIFT+A', 'FULLY AUTOMATE FORMER': 'SHIFT+A',
}
STOP_TEXT = {
    'AUTOMATIC ROADS': 'AUTOMATED FORMER CANNOT MAKE ANY MORE ROAD CONNECTIONS FROM ITS CURRENT LOCATION.',
    'AUTOMATIC TUBES': 'AUTOMATED FORMER CANNOT MAKE ANY MORE TUBE CONNECTIONS FROM ITS CURRENT LOCATION.',
}


def fingerprint():
    digest = sha256(base.fingerprint().encode('ascii'))
    for path in (SOURCE, CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def stage_fixture(game, fixture):
    base.write_map(game)
    map_path = game / 'maps/PLANET.MP'
    terrain = bytearray(map_path.read_bytes())
    x, y = fixture['fungus']
    location = 15 + 0xaa4 + 44 * (y * 20 + x // 2) + 8
    if struct.unpack_from('<I', terrain, location)[0] != 0:
        raise ProtocolError('The declared original fungus tile is not bare in the private source map')
    struct.pack_into('<I', terrain, location, FUNGUS)
    map_path.write_bytes(terrain)
    faction, = [file for file in game.iterdir() if file.name.casefold() == 'gaians.txt']
    original = faction.read_bytes()
    marker = b'TECH, Ecology, SOCIAL,'
    if original.count(marker) != 1 or fixture['technology'] != 'Magnets':
        raise ProtocolError('The private original Gaian source differs from the declared one-tech fixture')
    updated = original.replace(marker, b'TECH, Ecology, TECH, Magnets, SOCIAL,')
    faction.write_bytes(updated)
    return {'map_sha256': sha256(terrain).hexdigest(), 'gaian_original_sha256': sha256(original).hexdigest(),
            'gaian_fixture_sha256': sha256(updated).hexdigest()}


def selected_menu(image, reader, command):
    result = WORK.terraform_menu(image, reader, True)
    row, = [row for row in result['menu']['child']['rows'] if row.get('label') == command]
    if row['tone'] != 'light' or row['right_glyph_bounds'] is None:
        raise VisionError('The declared original automation choice is unavailable')
    color, = [color for color, tone in reader.FONTS.items() if tone == row['tone']]
    x, y, _, bottom = row['glyph_bounds']
    shortcut = row['right_glyph_bounds']
    scope = (x, y, shortcut[0], bottom)
    caption = base.bounds(image, scope, {color})
    found = base.text(image, tuple(caption), color, reader.vision, compact=True)
    if found != command.replace(' ', ''):
        raise VisionError('The original automation caption has not settled')
    actual_shortcut = base.text(image, tuple(shortcut), color, reader.vision, compact=True)
    if actual_shortcut.replace('SHIFTTA', 'SHIFT+A') != SHORTCUTS[command]:
        raise VisionError('The original automation shortcut has not settled')
    result['chosen_row'] = {**row, 'caption_bounds': caption, 'shortcut': SHORTCUTS[command],
                            'shortcut_ocr': actual_shortcut}
    return result


def stop_paint(image, vision, command):
    expected = STOP_TEXT[command]
    items = []
    for identity, area, color, label in (
            ('notice-title', (390, 257, 638, 283), BLUE, 'OPERATIONS DIRECTOR'),
            ('notice-body', (178, 288, 846, 312), BLUE, expected),
            ('ok-label', (489, 326, 537, 338), BLACK, 'OK')):
        measured = base.text(image, area, color, vision.vision)
        if measured != label:
            raise VisionError(f'The original automation message has not settled at {identity}')
        measured_bounds = base.bounds(image, area, {color})
        items.append(base.element(identity, 'text', measured, measured_bounds, 'glyph-pixels'))
    ok = base.bounds(image, (174, 318, 850, 347), spatial.CONTROL_FILL)
    items.append(base.element('ok', 'button', 'OK', ok, 'painted-control'))
    return {'locations': {'elements': items}, 'stop_notice': expected}


def cancel_paint(image, vision, selected):
    items = []
    for identity, area, color, allowed in (
            ('notice-title', (390, 257, 638, 283), BLUE, {'OPERATIONS DIRECTOR'}),
            ('notice-unit', (180, 290, 420, 310), BLUE, {'UNIT TYPE: FORMERS'}),
            ('notice-order', (180, 311, 530, 330), BLUE,
             {'ORDERS: (AUTOMATIC FUNGUS) REMOVE FUNGUS', 'ORDERS: (AUTOMATIC FUNGUS} REMOVE FUNGUS'}),
            ('notice-work', (180, 331, 340, 350), BLUE, {'TURNS TO GO: 4'}),
            ('ok-label', (492, 433, 530, 453), BLACK, {'OK'})):
        value = base.text(image, area, color, vision.vision)
        if value not in allowed:
            raise VisionError(f'The original automation cancellation message differs at {identity}')
        items.append(base.element(identity, 'text', value, base.bounds(image, area, {color}), 'glyph-pixels'))
    for index, (identity, label, top) in enumerate((('never-mind', 'NEVER MIND.', 360),
                                                     ('cancel-orders', 'CANCEL ORDERS.', 382),
                                                     ('always-cancel', 'ALWAYS CANCEL ORDERS WHEN I CLICK ON A UNIT.', 404))):
        box = (181, top, 842, top + 20)
        label_box = (187, top + 3, 520, top + 19)
        active = image.getpixel((700, top + 4)) in {(120, 164, 212), (104, 140, 196)}
        actual = base.text(image, label_box, BLACK, vision.vision)
        if active != (selected == index) or actual.replace(' | ', ' I ') != label:
            raise VisionError(f'The original automation cancellation focus differs at {identity}')
        items.extend((base.element(identity, 'option', label, base.bounds(image, box, spatial.CONTROL_FILL),
                                   'painted-control', selected=active),
                      base.element(f'{identity}-label', 'text', label, base.bounds(image, label_box, {BLACK}),
                                   'glyph-pixels', parent=identity)))
    items.append(base.element('ok', 'button', 'OK', base.bounds(image, (175, 431, 850, 456), spatial.CONTROL_FILL),
                              'painted-control'))
    return {'locations': {'elements': items}}


class Route:
    def __init__(self, driver, vision, reader, folder, config):
        self.driver, self.vision, self.reader, self.folder, self.config = driver, vision, reader, folder, config
        self.trace, self.origin_tiles = [], None

    def point(self, phase, turn, action=None, layer='map', world=None):
        command = self.config['command']

        def paint(image, native):
            if list(image.size) != self.config['viewport']:
                raise ProtocolError('The original automation viewport dimensions differ')
            if layer == 'root':
                observed = WORK.terraform_menu(image, self.reader, False)
            elif layer == 'terraform':
                observed = selected_menu(image, self.reader, command)
            elif layer == 'stop':
                observed = stop_paint(image, self.vision, command)
            elif layer in ('cancel-default', 'cancel-selected'):
                observed = cancel_paint(image, self.vision, int(layer == 'cancel-selected'))
            else:
                observed = base.map_paint(image, self.vision, native, turn)
            worker = base.field_worker(native)
            return dict(observed, worker=worker, worker_state_word=base.state_word(self.driver, worker),
                        camera=base.map_camera.camera(self.driver))

        observed = WORK.observe(self.driver, self.vision, self.folder, phase, turn, paint, world)
        if (observed['editor'], observed['modal']) != (
                {'active': False, 'used': True}, int(layer in ('terraform', 'stop', 'cancel-default', 'cancel-selected'))):
            raise ProtocolError(f'The original automation editor or modal differs at {phase}')
        census = SHARED.tiles.tiles_at_checkpoint(self.driver, observed['world']['map'])
        rows = census['tiles']
        if self.origin_tiles is None:
            self.origin_tiles = rows
        if len(rows) != len(self.origin_tiles):
            raise ProtocolError('The original automation tile census changed shape')
        before = self.origin_tiles
        worker = observed['worker']
        anchored = [self.config[key] for key in ('home', 'start', 'fungus')]
        anchored.append([worker['x'], worker['y']])
        observed.update(
            tile_census_sha256=hash_value(census),
            scoped_tiles=[dict(zip(census['tile_columns'], row, strict=True)) for row in rows if row[1:3] in anchored],
            native_improvement_changes=[{'tile_xy': old[1:3], 'before': old[9], 'after': new[9]}
                                        for old, new in zip(before, rows, strict=True)
                                        if (old[9] ^ new[9]) & MEASURED_IMPROVEMENTS],
        )
        if action:
            observed['action'] = action
        (self.folder / f'{phase}.native.json').write_text(
            json.dumps({'native_census': census, 'point': observed}, indent=2) + '\n')
        self.trace.append(observed)
        return observed

    def press(self, prior, phase, layer, control, xy):
        action = base.click(self.driver, control, xy, base.stage_control(prior, control))
        return self.point(phase, 2, action, layer, prior['world'] if layer != 'map' else None)

    def advance(self, turn):
        previous = self.trace[-1]
        box = base.stage_control(previous, 'turn-complete')
        x, y = base.TURN_COMPLETE
        if not box[0] <= x < box[2] or not box[1] <= y < box[3]:
            raise ProtocolError('The measured original Turn Complete input misses its control')
        action = {'control': 'turn-complete', 'input_viewport_point': base.TURN_COMPLETE, 'input_target_bounds': box}
        WORK.production.opening.next_turn(self.driver, self.vision, self.folder, f'advance-{turn}', turn)
        return self.point(f'year-{2100 + turn}', turn, action)

    def attempt_activation(self, before):
        command = self.config['command']
        turn = before['world']['turn']
        SHARED.keys.raw_key(self.driver, 'a')
        action = {'key': 'a'}
        if command == 'AUTOMATIC FUNGUS REMOVAL':
            dialog = self.point('activation-warning', turn, action, 'cancel-default', before['world'])
            action = base.click(self.driver, 'cancel-orders', [310, 392], base.stage_control(dialog, 'cancel-orders'))
            focused = self.point('cancel-focused', turn, action, 'cancel-selected', dialog['world'])
            action = base.click(self.driver, 'ok', [510, 444], base.stage_control(focused, 'ok'))
            after = self.point('cancelled', turn, action)
            if after['selection'] != [1, before['worker']['runtime_id']] or after['worker']['order_code'] != 0:
                raise ProtocolError('The original confirmed cancellation did not return control of the field Former')
            return 'removal-progress-then-cancelled'
        after = self.point('activate-key', turn, action)
        if after['tile_census_sha256'] != before['tile_census_sha256']:
            raise ProtocolError('The original activation changed a tile in the sampled settled map')
        if command == 'AUTOIMPROVE HOME BASE':
            if (after['selection'] != before['selection'] or after['world'] != before['world']
                    or after['worker_state_word'] != before['worker_state_word']):
                raise ProtocolError('The original current-cursor activation needs its own home-base branch')
            return 'road-built-route-pending'
        if (after['selection'] != [1, before['worker']['runtime_id']]
                or after['worker'] != before['worker'] or after['worker_state_word'] != 0):
            raise ProtocolError('Original activation did not clear the observed automation state word')
        return 'first-improvement-then-activated'


def capture(args, case, folder):
    config = case['input']
    if disk_usage(tempfile.gettempdir()).free < 4 * (1 << 30):
        raise ProtocolError('Insufficient private scratch for a fresh original automation process')
    with ExitStack() as cleanup:
        startup = SHARED.original.base.FactionVision()
        cleanup.callback(startup.vision.close)
        vision = SHARED.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        menu_reader = WORK.menus.IngameMenuVision()
        cleanup.callback(menu_reader.vision.close)
        driver = SHARED.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        fixture = stage_fixture(driver.work / 'game', config)
        SHARED.original.setup(driver, startup, vision, folder, config['seed'])
        opening = WORK.native(driver)
        placement, world = WORK.place(driver, vision, folder, opening['world'], WORK.STOCK)
        route = Route(driver, vision, menu_reader, folder, config)
        placed = route.point('placed', 1, world=world)
        key = 'KP_Next'
        SHARED.keys.raw_key(driver, key)
        moved = route.point('moved', 1, {'key': key})
        if placed['selection'] != [1, 7] or moved['selection'] != [1, 0]:
            raise ProtocolError('The original automation setup did not select the expected starting actors')
        SHARED.original.timing.hold_units(driver)
        route.point('scout-held', 1, {'key': 'h', 'actor_slot': 0})
        ready = route.advance(2)
        unit = ready['worker']
        fungus, = [tile for tile in ready['scoped_tiles'] if [tile['x'], tile['y']] == config['fungus']]
        if (ready['selection'], unit['order_code'], unit['work'], unit['movement_spent'], [unit['x'], unit['y']]) != (
                [1, 7], 0, 0, 0, config['start']) or not fungus['items'] & FUNGUS:
            raise ProtocolError('The original automation setup lacks the ready worker and declared fungus source')

        root = route.press(ready, 'menu', 'root', 'menu', base.MENU)
        menu = route.press(root, 'terraform', 'terraform', 'header-5', base.TERRAFORM)
        command = config['command']
        box = menu['chosen_row']['bounds']
        x1, y1, x2, y2 = box
        action = base.click(driver, command, [(x1 + x2) // 2, (y1 + y2) // 2], box)
        SHARED.pointer.move(driver, [20, 20])
        if command in STOP_TEXT:
            refused = route.point('no-connections', 2, action, 'stop')
            route.press(refused, 'acknowledged', 'map', 'ok', [512, 332])
            outcome = 'no-more-connections'
        else:
            route.point('assigned', 2, action)
            for turn in range(3, 3 + config['ordinary_years']):
                observed = route.advance(turn)
            outcome = route.attempt_activation(observed)
        metadata = dict(driver.metadata, **fixture, contract=case['algorithm'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'locations': {'space': spatial.VIEWPORT_SPACE, 'size': config['viewport']},
                          'outcome': outcome, 'opening': opening, 'placement': placement, 'trace': route.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    full = read_json(CASES)
    subset = [case for case in full['cases'] if case['id'] in {row['id'] for row in request['cases']}]
    if not subset or request != probe_request(dict(full, cases=subset)):
        raise ProtocolError('Expected only the declared original Former automation choices')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    results, reference = [], None
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, output = capture(args, case, folder)
        if reference is not None and metadata != reference:
            raise ProtocolError('Original automation input runtime changed between branches')
        reference = metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if initial != fingerprint():
        raise ProtocolError('Original Former automation recorder sources changed during capture')
    write_response(dict(reference, adapter_sha256=initial), results)


if __name__ == '__main__':
    main()
