#!/usr/bin/env python3
"""Capture original aquifer and compound mining work on the seeded arid map."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import gaian_compound_former_original as field
from ui import (energy_market_victory_original as victory, workshop_mining_platform_original as mining,
                workshop_queued_upgrade_original as research)
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

CASES = Path(__file__).resolve().parent / 'cases/gaian-former-aquifer-and-mine.json'
SHARED, WORK = field.SHARED, field.work
FARM_MINE_ROAD = 0x8000 | 0x10 | 0x04


def fingerprint():
    digest = sha256(field.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(mining.__file__), Path(research.__file__),
                 Path(mining.SEA.C.workshop.__file__), Path(victory.__file__), Path(victory.market.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def configured_map(game, technologies):
    digest = field.write_map(game)
    gaia, = (path for path in game.iterdir() if path.name.casefold() == 'gaians.txt')
    source = gaia.read_bytes()
    marker = b'TECH, Ecology, SOCIAL,'
    if source.count(marker) != 1 or technologies not in ([], ['EcoEng']):
        raise ProtocolError('Original starting-technology fixture differs')
    extras = ''.join(f'TECH, {tech}, ' for tech in technologies).encode('ascii')
    gaia.write_bytes(source.replace(marker, b'TECH, Ecology, ' + extras + b'SOCIAL,'))
    return digest, sha256(gaia.read_bytes()).hexdigest()


def active_order(image, reader, command):
    result = WORK.terraform_menu(image, reader, True)
    rows = [item for item in result['menu']['child']['rows'] if (item.get('label') or '').startswith(command)]
    if len(rows) != 1:
        raise VisionError(f'Original Terraform menu did not identify one row for {command}')
    row, = rows
    if row['tone'] != 'light' or row['right_glyph_bounds'] is None:
        raise VisionError('Original selected Terraform action is not enabled')
    ink, = (color for color, tone in reader.FONTS.items() if tone == row['tone'])
    x, y, _, lower = row['glyph_bounds']
    shortcut = row['right_glyph_bounds']
    caption = bounds(image, (x, y, shortcut[0], lower), {ink})
    label = text(image, tuple(caption), ink, reader.vision, compact=True)
    if not label.startswith(command.replace(' ', '')):
        raise VisionError('Original work caption differs in its measured crop')
    result['order_row'] = {**row, 'ocr_caption': label, 'caption_bounds': caption,
                           'shortcut': text(image, tuple(shortcut), ink, reader.vision, compact=True)}
    return result


def progenitor_breakthrough(image, ocr):
    panel = victory.breakthrough(image, ocr, 2118)
    elements = [element('breakthrough', 'dialog', 'Breakthrough',
                        bounds(image, (240, 87, 785, 682), {(73, 108, 61)}), 'painted-frame')]
    for key in ('caption', 'technology'):
        row = panel[key]
        elements.append(element(f'breakthrough-{key}', 'text', row['label'], row['glyph_bounds'],
                                'glyph-pixels', 'breakthrough'))
    elements.append(element('technology-emblem', 'image', panel['technology']['label'],
                            panel['illustration_bounds'], 'painted-illustration-pixels', 'breakthrough'))
    for index, row in enumerate(panel['category_headers']):
        elements.append(element(f'category-{index}', 'text', row['label'], row['glyph_bounds'],
                                'glyph-pixels', 'breakthrough'))
    for index, (left, top, caption) in enumerate(((251, 371, 'AQUAFARM'), (512, 371, 'FIELD MODULATION'),
                                                   (512, 388, 'ADAPTIVE ECONOMICS'))):
        elements.append(mining.COMMON.measured_text(image, ocr, f'progenitor-outcome-{index}',
                                                  (left, top, left + 249, top + 15), mining.SEA.C.workshop.BLUE,
                                                  'breakthrough', caption))
    elements.extend(mining.SEA.painted_button(image, ocr, 'breakthrough-ok', (250, 647, 775, 674), 'breakthrough'))
    return elements


class Route(field.Route):
    def __init__(self, driver, vision, reader, folder, command):
        super().__init__(driver, vision, reader, folder)
        self.command = command
        self.previous_tiles = None

    def checkpoint(self, identity, turn, action=None, layer=None, expected=None):
        def paint(image, state):
            if image.size != (1024, 768):
                raise ProtocolError('Original work route requires 1024×768')
            if layer == 'terraform':
                result = active_order(image, self.reader, self.command)
            elif layer == 'root':
                result = WORK.terraform_menu(image, self.reader, False)
            elif layer:
                result = self.research_paint(image, state, turn, layer)
            else:
                if state['modal'] != 0:
                    raise VisionError('Original map is still modal')
                result = field.map_paint(image, self.vision, state, turn)
            return dict(result, camera=field.map_camera.camera(self.driver),
                        worker_state_word=field.state_word(self.driver, field.field_worker(state)))

        point = WORK.observe(self.driver, self.vision, self.folder, identity, turn, paint, expected)
        if point['editor'] != {'active': False, 'used': True}:
            raise ProtocolError(f'Original work editor differs at {identity}')
        if layer in ('root', 'terraform') and point['modal'] != int(layer == 'terraform'):
            raise ProtocolError(f'Original work menu modal differs at {identity}')
        actor = field.field_worker(point)
        if [actor['x'], actor['y']] != (field.HOME if identity == 'placed' else field.SITE):
            raise ProtocolError('Original worker left the declared work tile')
        point['worker'] = actor
        census = SHARED.tiles.tiles_at_checkpoint(self.driver, point['world']['map'])
        point['tile_census_sha256'] = hash_value(census)
        point['changed_terrain'] = []
        rows = census['tiles']
        if self.previous_tiles is not None:
            for previous, current in zip(self.previous_tiles, rows, strict=True):
                if previous[:3] != current[:3]:
                    raise ProtocolError('Original complete tile census changed coordinates')
                changed = {column: [old, new]
                           for column, old, new in zip(census['tile_columns'], previous, current, strict=True)
                           if column in ('contour', 'climate', 'items', 'landmark') and old != new}
                if changed:
                    point['changed_terrain'].append({'tile_xy': current[1:3], 'columns': changed})
        self.previous_tiles = rows
        if action:
            point['action'] = action
        self.trace.append(point)
        dump = {'native_census': census, 'point': point}
        (self.folder / f'{identity}.native.json').write_text(json.dumps(dump, indent=2) + '\n')
        print(f'Observed original {self.command} at {identity}', file=sys.stderr, flush=True)
        return point

    def research_paint(self, image, state, turn, layer):
        ocr = self.vision.vision
        if layer in ('after-breakthrough', 'after-priorities', 'after-monument', 'after-gallery') and not state['modal']:
            return field.map_paint(image, self.vision, state, turn)
        if state['modal'] != 1 or layer == 'after-gallery':
            raise VisionError('Original research modal has not reached the requested transition')
        if layer == 'biogenetics':
            _, elements = mining.breakthrough_paint(image, ocr, 'mine-year-2109')
        elif layer == 'progenitor-psych':
            elements = progenitor_breakthrough(image, ocr)
        elif layer in ('priorities', 'after-breakthrough'):
            elements = research.research_locations(image, ocr)
        else:
            label = 'BACK' if layer == 'after-priorities' else 'CLOSE'
            elements = mining.SEA.C.workshop.monument_layout(image, ocr, label)
        return {'locations': SHARED.trance.layout(image, elements)}

    def acknowledge(self, point, identity):
        box = field.stage_control(point, identity)
        left, top, right, bottom = box
        return field.click(self.driver, identity, [(left + right) // 2, (top + bottom) // 2], box)

    def advance(self, turn):
        box = field.stage_control(self.trace[-1], 'turn-complete')
        x, y = field.TURN_COMPLETE
        if not box[0] <= x < box[2] or not box[1] <= y < box[3]:
            raise ProtocolError('Original Turn Complete input misses the measured button')
        action = {'control': 'turn-complete', 'input_viewport_point': [x, y], 'input_target_bounds': box}
        WORK.production.opening.next_turn(self.driver, self.vision, self.folder, f'advance-{turn}', turn)
        if WORK.native(self.driver)['modal'] == 1:
            award_id = {12: 'biogenetics', 19: 'progenitor-psych'}.get(turn)
            if award_id is None:
                raise ProtocolError(f'Original work encountered an undeclared interruption in MY{2100 + turn}')
            award = self.checkpoint(f'{award_id}-{2100 + turn}', turn, action, layer=award_id)
            action = self.acknowledge(award, 'breakthrough-ok')
            if turn == 12:
                priorities = self.checkpoint(f'research-priorities-{2100 + turn}', turn, action, layer='priorities')
            else:
                priorities = self.checkpoint(f'after-breakthrough-{2100 + turn}', turn, action,
                                             layer='after-breakthrough')
            if priorities['modal'] == 0:
                return priorities
            action = self.acknowledge(priorities, 'research-ok')
            for layer in ('after-priorities', 'after-monument', 'after-gallery'):
                point = self.checkpoint(f'{layer}-{2100 + turn}', turn, action, layer)
                if point['modal'] == 0:
                    return point
                action = self.acknowledge(point, 'monument-control')
            raise ProtocolError('Original research acknowledgment did not return to the map')
        return self.checkpoint(f'year-{2100 + turn}', turn, action)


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
        map_sha, faction_sha = configured_map(driver.work / 'game', spec['starting_technologies'])
        SHARED.original.setup(driver, startup, vision, folder, 1)
        opening = WORK.native(driver)
        placement, world = WORK.place(driver, vision, folder, opening['world'], WORK.STOCK)
        route = Route(driver, vision, reader, folder, spec['command'])
        placed = route.checkpoint('placed', 1, expected=world)
        if placed['selection'] != [1, field.CREATED_FORMER]:
            raise ProtocolError('Original fixture did not select the created worker')
        SHARED.keys.raw_key(driver, 'KP_Next')
        moved = route.checkpoint('moved', 1, {'key': 'KP_Next'})
        if moved['selection'] != [1, 0]:
            raise ProtocolError('Original movement did not select the Scout')
        SHARED.original.timing.hold_units(driver)
        route.checkpoint('scout-held', 1, {'key': 'h', 'actor_slot': 0})
        ready = route.advance(2)
        if (ready['worker']['order_code'], ready['worker']['work'], ready['worker']['movement_spent'],
                ready['selection']) != (0, 0, 0, [1, field.CREATED_FORMER]):
            raise ProtocolError('Original Former is not ready on the declared work tile')
        root = route.inspect_menu(ready, 'menu', 'menu', field.MENU, 'root', 'menu')
        menu = route.inspect_menu(root, 'terraform', 'terraform', field.TERRAFORM, 'terraform', 'header-5')
        row = menu['order_row']
        left, top, right, bottom = row['bounds']
        action = field.click(driver, spec['command'], [(left + right) // 2, (top + bottom) // 2], row['bounds'])
        SHARED.pointer.move(driver, [20, 20])
        issued = route.checkpoint('assigned', 2, action)
        if not issued['worker']['order_code'] or not issued['worker']['work']:
            raise ProtocolError('Original menu click did not assign native work')
        aquifer = spec['command'] == 'DRILL TO AQUIFER'
        for turn in range(3, spec['final_native_turn'] + 1):
            point = route.advance(turn)
            actor = point['worker']
            if aquifer and (actor['order_code'], actor['work']) == (0, 0):
                break
            if not aquifer and WORK.work_site(point)['items'] & FARM_MINE_ROAD == FARM_MINE_ROAD:
                break
            if point['selection'][0] == 1 and point['selection'][1] >= 8:
                route.hold_new_worker(point)
        else:
            raise ProtocolError(f'Original {spec["command"]} did not finish in the declared turn bound')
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
    expected = probe_request(read_json(CASES))['cases']
    if not request['cases'] or any(case not in expected for case in request['cases']):
        raise ProtocolError('Expected only the declared original work cases')
    start = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original work artifacts require owner-only storage')
    results = []
    metadata = None
    for case in request['cases']:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        run, output = capture(args, case, folder)
        if metadata is not None and run != metadata:
            raise ProtocolError('Original executable or capture runtime changed between work cases')
        metadata = run
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if start != fingerprint():
        raise ProtocolError('Original work source changed during capture')
    write_response(dict(metadata, adapter_sha256=start), results)


if __name__ == '__main__':
    main()
