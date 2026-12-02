#!/usr/bin/env python3
"""Capture the original Former construction destination and native travel."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import gaian_former_aquifer_and_mine_original as work
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

CASES = Path(__file__).resolve().parent / 'cases/gaian-former-construction-to.json'
SHARED, WORK, FIELD = work.SHARED, work.WORK, work.field


def fingerprint():
    digest = sha256(work.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def fixture(game, technology):
    map_sha, faction_sha = work.configured_map(game, [])
    if technology is None:
        return map_sha, faction_sha
    if technology != 'Magnets':
        raise ProtocolError('Only the original Monopole Magnets fixture is declared')
    gaia, = (path for path in game.iterdir() if path.name.casefold() == 'gaians.txt')
    source = gaia.read_bytes()
    marker = b'TECH, Ecology, SOCIAL,'
    if source.count(marker) != 1:
        raise ProtocolError('Original setup did not expose the expected Gaian starting-technology record')
    source = source.replace(marker, b'TECH, Ecology, TECH, Magnets, SOCIAL,')
    gaia.write_bytes(source)
    return map_sha, sha256(source).hexdigest()


def project(camera, tile):
    if (camera['zoom_factor'], camera['pixels_per_tile_xy'], camera['pixels_per_half_tile_xy']) != (
            0, [96, 48], [48, 24]):
        raise VisionError('Original routing fixture requires the measured unscaled map camera')
    return [pixel + (value - origin) * step for pixel, value, origin, step in zip(
        camera['pixel_origin_xy'], tile, camera['top_left_tile_xy'], camera['pixels_per_half_tile_xy'], strict=True)]


def waypoint(driver, actor):
    units = WORK.production.fixture_tools
    with closing(SHARED.original.NativeMemory(driver)) as memory:
        offset = memory.address(units.UNIT_TABLE + units.UNIT_STRIDE * actor['runtime_id'])
        raw = memory.read(offset, units.UNIT_STRIDE)
    if struct.unpack_from('<hh', raw) != (actor['x'], actor['y']) or raw[17] != actor['order_code']:
        raise VisionError('Original construction worker changed during the waypoint read')
    return [struct.unpack_from('<h', raw, offset)[0] for offset in (20, 28)]


class Route(work.Route):
    def __init__(self, driver, vision, reader, folder, command, destination):
        super().__init__(driver, vision, reader, folder, command)
        self.destination = destination

    def checkpoint(self, identity, turn, action=None, layer=None, expected=None):
        def paint(image, state):
            if image.size != (1024, 768):
                raise VisionError('Original construction fixture requires the measured physical viewport')
            actor = FIELD.field_worker(state)
            camera = FIELD.map_camera.camera(self.driver)
            if layer == 'terraform':
                result = work.active_order(image, self.reader, self.command)
            elif layer == 'root':
                result = WORK.terraform_menu(image, self.reader, False)
            elif layer == 'picker':
                result = self.picker(image, state, camera)
            else:
                result = FIELD.map_paint(image, self.vision, state, turn)
            return dict(result, camera=camera, worker_state_word=FIELD.state_word(self.driver, actor),
                        first_waypoint=waypoint(self.driver, actor))

        point = WORK.observe(self.driver, self.vision, self.folder, identity, turn, paint, expected)
        if point['editor'] != {'active': False, 'used': True} or point['modal'] != int(layer == 'terraform'):
            raise ProtocolError(f'Original routing modal or editor differs at {identity}: {point["modal"]}')
        point['worker'] = FIELD.field_worker(point)
        census = SHARED.tiles.tiles_at_checkpoint(self.driver, point['world']['map'])
        point['tile_census_sha256'] = hash_value(census)
        point['route_tiles'] = [dict(zip(census['tile_columns'], row, strict=True)) for row in census['tiles']
                                if row[1:3] in [FIELD.SITE, self.destination, [21, 67], [21, 69]]]
        if action:
            point['action'] = action
        self.trace.append(point)
        (self.folder / f'{identity}.native.json').write_text(
            json.dumps({'native_census': census, 'point': point}, indent=2) + '\n')
        print(f'Observed original {self.command} at {identity}', file=sys.stderr, flush=True)
        return point

    def picker(self, image, state, camera):
        result = WORK.map_layout(image, state, self.vision, WORK.STOCK, False)
        x, y = project(camera, self.destination)
        if not (48 <= x <= 976 and 24 <= y <= 503):
            raise VisionError('Original destination is outside the visible map')
        target = element('construction-destination', 'map-tile', 'Construction destination',
                         [x - 24, y - 12, x + 24, y + 12], 'camera-projected-tile')
        target['tile_xy'] = self.destination
        result['locations']['elements'].extend(WORK.terraform_menu(image, self.reader, False)['locations']['elements'])
        result['locations']['elements'].append(target)
        return result


def capture(args, case, folder):
    spec = case['input']
    with ExitStack() as cleanup:
        startup = SHARED.original.base.FactionVision()
        cleanup.callback(startup.vision.close)
        vision = SHARED.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        reader = WORK.menus.IngameMenuVision()
        cleanup.callback(reader.vision.close)
        driver = SHARED.original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        map_sha, faction_sha = fixture(driver.work / 'game', spec['technology'])
        SHARED.original.setup(driver, startup, vision, folder, 1)
        opening = WORK.native(driver)
        placement, world = WORK.place(driver, vision, folder, opening['world'], WORK.STOCK)
        route = Route(driver, vision, reader, folder, spec['command'], spec['destination'])
        placed = route.checkpoint('placed', 1, expected=world)
        if placed['selection'] != [1, FIELD.CREATED_FORMER]:
            raise ProtocolError('Original construction fixture did not select the created worker')
        SHARED.keys.raw_key(driver, 'KP_Next')
        moved = route.checkpoint('moved', 1, {'key': 'KP_Next'})
        if (moved['selection'], [moved['worker']['x'], moved['worker']['y']]) != ([1, 0], FIELD.SITE):
            raise ProtocolError('Original construction worker did not move to the declared source tile')
        SHARED.original.timing.hold_units(driver)
        route.checkpoint('scout-held', 1, {'key': 'h', 'actor_slot': 0})
        ready = route.advance(2)
        if (ready['worker']['order_code'], ready['worker']['work'], ready['worker']['movement_spent'],
                ready['selection']) != (0, 0, 0, [1, FIELD.CREATED_FORMER]):
            raise ProtocolError('Original Former is not ready to accept the construction destination')
        root = route.inspect_menu(ready, 'menu', 'menu', FIELD.MENU, 'root', 'menu')
        menu = route.inspect_menu(root, 'terraform', 'terraform', FIELD.TERRAFORM, 'terraform', 'header-5')
        row = menu['order_row']
        left, top, right, bottom = row['bounds']
        action = FIELD.click(driver, spec['command'], [(left + right) // 2, (top + bottom) // 2], row['bounds'])
        SHARED.pointer.move(driver, [20, 20])
        picker = route.checkpoint('choose-destination', 2, action, layer='picker')
        center = project(picker['camera'], spec['destination'])
        action = FIELD.click(driver, 'construction-destination', center,
                             FIELD.stage_control(picker, 'construction-destination'))
        SHARED.pointer.move(driver, [20, 20])
        route.checkpoint('destination-assigned', 2, action)
        for turn in range(3, spec['last_year'] - 2100 + 1):
            point = route.advance(turn)
            actor = point['worker']
            if [actor['x'], actor['y']] == spec['destination'] and not actor['order_code']:
                break
            if point['selection'][0] == 1 and point['selection'][1] >= 8:
                route.hold_new_worker(point)
        else:
            raise ProtocolError('Original construction did not settle on the destination in the declared window')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=map_sha,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'locations': {'space': SHARED.spatial.VIEWPORT_SPACE, 'size': [1024, 768]},
                          'fixture_faction_sha256': faction_sha, 'opening': opening,
                          'placement': placement, 'trace': route.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    declared = probe_request(read_json(CASES))['cases']
    if not request['cases'] or any(case not in declared for case in request['cases']):
        raise ProtocolError('Expected only the declared original construction-destination cases')
    start = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original construction artifacts require owner-only storage')
    results = []
    metadata = None
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        run, output = capture(args, case, folder)
        if metadata is not None and run != metadata:
            raise ProtocolError('Original executable or capture runtime changed between construction cases')
        metadata = run
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if start != fingerprint():
        raise ProtocolError('Original construction source changed during capture')
    write_response(dict(metadata, adapter_sha256=start), results)


if __name__ == '__main__':
    main()
