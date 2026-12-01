#!/usr/bin/env python3
"""Observe an original compact Classic Unity minerals cache and its city readback."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_viewport_original as city
from ui import classic_explore_viewport_original as explore
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-mineral-cache-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
CITY = UI / 'observations/smac-gog-classic-city-viewport.json'
CLASSIC, startup, native, travel = explore.CLASSIC, explore.startup, explore.native, explore.travel
Paint, paint, hud, editor = explore.Paint, explore.group.paint, explore.hud, explore.group.editor
BUNKER, BUNKER_SLOT = (30, 20), 3
TRACKED = (explore.ORIGIN, (26, 18), explore.TARGET, BUNKER)
ROUTE = [dict(tile_xy=list(tile), moves_spent=spent) for tile, spent in zip(TRACKED[:3], (0, 3, 6))]


def fingerprint():
    digest = sha256(explore.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX, CITY, Path(city.__file__), city.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def notice(image, ocr):
    p = Paint(image, ocr)
    p.frame('reward', 'Operations Director recovery notice', (144, 86, 655, 278), colors={editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (289, 91, 514, 116), parent='reward')
    p.frame('body', 'Unity minerals cache message', (348, 118, 650, 237), 'reward', {editor.OUTLINE})
    p.lines('Minerals cache', (350, 118, 647, 235), 4, 'body',
            {0: 'WE HAVE DISCOVERED A', 1: 'SUFFICIENT MINERALS',
             2: 'SCOUT PATROL AT BUNKER 118', 3: 'NEXT TURN'})
    artwork = explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('illustration', 'image', 'Recovery notice illustration', artwork, 'painted-art', 'reward')
    p.button('ok', 'OK', (149, 248, 649, 275), 'reward')
    explore.campaign(p, 91)
    return {**p.location(), 'recipient': 'Bunker 118', 'announced_project': 'Scout Patrol'}


def recipient(image, ocr, recovered):
    view = city.read_city(image, ocr, 'RESOURCE')
    p = Paint(image, ocr)
    turns = 0 if recovered else 9
    alternate = ('TURNS: ©', 'TURNS: O') if recovered else ()
    p.text('turns', f'TURNS: {turns}', (39, 558, 117, 579), (68, 100, 160), 'production', alternates=alternate)
    p.text('mineral-intake', '001 - 000', (341, 286, 398, 302), (144, 184, 228), 'resources')
    p.text('mineral-surplus', '+001', (609, 288, 650, 301), (176, 212, 235), 'resources',
           alternates=(':+001',))
    stock_area = (20, 493, 120, 557)
    filled, empty = (176, 212, 235), (92, 124, 188)
    fill_pixels = sum(rgb == filled for rgb in image.crop(stock_area).getdata())
    if (fill_pixels > 0) != recovered:
        raise VisionError('Original Classic Bunker mineral production grid differs')
    p.add('production-progress', 'indicator', 'Filled production grid' if recovered else 'Empty production grid',
          stock_area, {filled if recovered else empty}, 'painted-production', 'production')
    return {**view, 'elements': view['elements'] + p.elements, 'forecast_turns': turns, 'production_fill_pixels': fill_pixels}


def map_after_cache(image, ocr):
    view = CLASSIC.original_map.read_hud(image, ocr, False, False)
    p = Paint(image, ocr)
    p.text('energy', 'ENERGY: 91', (560, 573, 675, 589), hud.TEAL_TEXT, alternates=('ENEROY: 91',))
    p.text('tile', '(28,22)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    if paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '28,22':
        raise VisionError('Original Classic selects a different map tile after the cache')
    p.add('explorer-markings', 'image', 'Explorer map markings', (400, 100, 461, 123),
          {explore.SPRITE_WHITE}, 'painted-unit')
    p.add('explorer-bar', 'indicator', 'Explorer map status bar', (401, 76, 412, 102),
          {(0, 255, 0)}, 'painted-status')
    menu = explore.vehicle.root_menu(image)
    return {**view, **menu, 'elements': view['elements'] + p.elements, 'tile_xy': [28, 22]}


def restored_map(image, ocr):
    view = CLASSIC.settling.read_map(image, ocr, 2169)
    p = Paint(image, ocr)
    p.text('energy', 'ENERGY: 91', (560, 573, 675, 589), hud.TEAL_TEXT, alternates=('ENEROY: 91',))
    p.frame('unit-pane', 'Selected-unit pane', (4, 400, 138, 596), colors={hud.GREEN_OUTLINE})
    p.frame('tile-pane', 'Selected map tile pane', (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    p.text('rover', 'UNITY ROVER', (39, 471, 104, 484), hud.GREEN_TEXT, 'unit-pane')
    p.text('home', 'BUNKER 118', (11, 505, 77, 516), hud.GREEN_TEXT, 'unit-pane')
    if paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '28,22':
        raise VisionError('Original Classic selects a different map tile after closing the recipient')
    p.text('tile', '(28,22)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    return {**view, 'elements': view['elements'] + p.elements, 'tile_xy': [28, 22]}


def reload_choice(image, ocr):
    p = Paint(image, ocr)
    palette = CLASSIC.original_map.saved
    filename = CLASSIC.original_map.FILE
    frame = p.frame('load', 'Original in-game Load selector', (234, 0, 564, 374), colors={paint.FRAME})
    if frame['bounds'][1] != 0:
        raise VisionError('Original in-game Load selector does not reach the compact viewport top')
    frame['clipped'] = True
    p.frame('list', 'Original save file list', (244, 0, 558, 292), 'load', {palette.stock.files.LIST_DARK})
    for index, name in enumerate(('..', 'AUTO', filename)):
        y = 4 + index * 22
        focused = image.getpixel((540, y + 9)) in editor.SELECTED
        if focused != (name == filename):
            raise VisionError(f'Original in-game Load focus differs for {name}')
        key = f'row-{index}'
        if focused:
            p.add(key, 'option', name, (246, y, 553, y + 19), editor.SELECTED,
                  'painted-selection', 'list', selected=True)
        p.add(key + '-icon', 'image', name, (250, y, 270, y + 19), palette.stock.files.ICONS,
              'painted-icon', 'list')
        p.text(key + '-label', name, (270, y, 390, y + 19), palette.NAVY if focused else editor.BLUE,
               'list', verify=index != 0)
    p.add('filename', 'field', 'Load filename', (249, 292, 553, 317), {editor.BLUE}, 'painted-control', 'load')
    mark = p.add('filename-highlight', 'selection', 'Selected filename', (251, 296, 322, 311),
                 {editor.BLUE}, 'painted-selection', 'filename', selected=True)
    left, top, right, bottom = mark['bounds']
    p.text('filename-text', filename, (left + 1, top, right - 1, bottom), palette.NAVY, 'filename')
    p.button('ok', 'OK', (250, 317, 399, 344), 'load')
    p.button('cancel', 'CANCEL', (401, 317, 550, 344), 'load')
    return {**p.location(), 'selected_filename': filename}


def route(driver, ocr, folder, initial, spec):
    source, = validate_observations(read_json(PREFIX), read_json(explore.CASES)).values()
    prefix = {step['id']: step for step in source['trace'][:4]}
    city_source, = validate_observations(read_json(CITY), read_json(city.CASES)).values()
    frozen_city = next(step for step in city_source['trace'] if step['id'] == 'city-open')
    if initial != prefix['loaded-map']['world'] or initial != frozen_city['world']:
        raise ProtocolError('Original mineral cache case starts from a different Conquer save')
    moved = explore.explored_world(initial)
    target = moved['bases'][BUNKER_SLOT]
    if (target['x'], target['y'], target['name'], target['project_name'], target['minerals']) != (
            *BUNKER, 'Bunker 118', 'Scout Patrol', 0):
        raise ProtocolError('Original mineral cache recipient starts with the wrong project or mineral stock')
    target['minerals'] = 9
    explorer = moved['units'][explore.EXPLORER]
    trace = []

    def observe(stage, reader, *args, expected=initial):
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != expected:
            raise ProtocolError(f'Original mineral cache world differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, TRACKED)
        flags = explore.exploration_flags(driver, world)
        if trace:
            for slot, (path, flag) in enumerate(zip(trace[0]['waypoints'], trace[0]['exploration_flags'], strict=True)):
                if slot != explore.EXPLORER and (waypoints[slot], flags[slot]) != (path, flag):
                    raise ProtocolError(f'Original mineral cache changes bystander unit {slot} at {stage}')
        with closing(native.ClassicMemory(driver)) as memory:
            records = b''.join(memory.image(native.BASE_TABLE + slot * native.BASE_STRIDE, native.BASE_STRIDE)
                               for slot in range(len(world['bases'])))
        (folder / f'{stage}-private-base-records.bin').write_bytes(records)
        step = {'id': stage, 'locations': locations, 'world': world, 'waypoints': waypoints,
                'tiles': tiles, 'exploration_flags': flags}
        trace.append(step)
        if stage in prefix and {**step, 'tiles': tiles[:3]} != prefix[stage]:
            raise ProtocolError(f'Original mineral cache prefix differs from the frozen Explore step {stage}')
        return locations

    def click(view, key):
        element, = (row for row in view['elements'] if row['id'] == key)
        startup.click(driver, element['bounds'])

    def open_city(phase, recovered):
        point = spec['city_point']
        CLASSIC.saved.first.press(driver, [{'double': point}])
        view = observe(phase, recipient, recovered, expected=moved if recovered else initial)
        trace[-1]['input_viewport_point'] = point
        return view

    start = observe('loaded-map', explore.baseline.map_view, False)
    before = open_city('recipient-before-cache', False)
    count = len(frozen_city['locations']['elements'])
    if (before['elements'][:count], before['queue_rows']) != (
            frozen_city['locations']['elements'], frozen_city['locations']['queue_rows']):
        raise ProtocolError('Original Bunker production layout differs from the frozen compact city')
    click(before, 'close-city')
    observe('map-after-baseline-city', restored_map)
    explore.vehicle.key(driver, 'ctrl+l')
    select = observe('source-save-reselected', reload_choice)
    click(select, 'ok')
    restored = observe('map-before-explore', explore.baseline.map_view, False)
    if restored != start:
        raise ProtocolError('Original reload does not restore the frozen pre-Explore map view')
    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-field-rover', explore.field_rover)
    click(restored, 'menu')
    root = observe('action-headings', lambda image, _ocr: explore.vehicle.root_menu(image))
    heading, = (row for row in root['headers'] if row['label'] == 'ACTION')
    startup.click(driver, heading['bounds'])
    command = observe('explore-command', explore.actions)
    action, = (row for row in command['elements'] if row['id'] == command['explore_command'])
    seed = spec['rng_seed_before_explore']
    receipt = travel.seed_before_turn(driver, folder, seed)
    observed = explore.sample_dispatch(driver, folder, action['bounds'])
    if observed != ROUTE:
        raise ProtocolError('Original mineral cache takes a different Rover route')
    explorer['order'] = 24
    reward = observe('minerals-cache-notice', notice, expected=moved)
    trace[-1]['observed_route'] = observed
    click(reward, 'ok')
    explorer['order'] = 0
    observe('minerals-cache-applied', map_after_cache, expected=moved)
    final_city = open_city('recipient-after-cache', True)
    click(final_city, 'close-city')
    observe('map-restored', restored_map, expected=moved)
    return trace, {'seed': seed, 'checkpoint': 'explore-command', 'readback': receipt}


def capture(args, folder, spec):
    source, compact = folder / 'source', folder / 'compact'
    source.mkdir()
    compact.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, saved, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original mineral cache save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, compact)
        trace, seed = route(driver, ocr, compact, saved[-1]['world'], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original mineral cache changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(saved),
                   'executable_sha256': source_metadata['executable_sha256'], 'bytes_preserved': True,
                   'explore_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
                   'compact_city_observation_sha256': sha256(CITY.read_bytes()).hexdigest()},
        'rng_fixture': seed, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the original compact Classic minerals cache case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-mineral-cache-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original mineral cache recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
