#!/usr/bin/env python3
"""Observe an original compact Classic Unity Foil recovery and selection."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_viewport_original as explore
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-explore-foil-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
CLASSIC, startup, native, travel = explore.CLASSIC, explore.startup, explore.native, explore.travel
Paint, paint, hud, editor = explore.Paint, explore.group.paint, explore.hud, explore.group.editor
FOIL = (29, 17)
TRACKED = (explore.ORIGIN, (26, 18), explore.TARGET, FOIL)
FOIL_SLOT = 9
ROUTE = [dict(tile_xy=list(tile), moves_spent=spent) for tile, spent in zip(TRACKED[:3], (0, 3, 6))]


def fingerprint():
    digest = sha256(explore.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def notice(image, ocr):
    p = Paint(image, ocr)
    p.frame('reward', 'Operations Director recovery notice', (144, 86, 655, 278), colors={editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (289, 91, 514, 116), parent='reward')
    p.frame('body', 'Unity Foil recovery message', (348, 118, 650, 237), 'reward', {editor.OUTLINE})
    p.lines('Unity Foil recovery', (350, 118, 647, 235), 2, 'body',
            {0: 'WE HAVE RECOVERED A', 1: 'IT CONTAINS A UNITY FOIL IN WORKING CONDITION'})
    artwork = explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('illustration', 'image', 'Recovery notice illustration', artwork, 'painted-art', 'reward')
    p.button('ok', 'OK', (149, 248, 649, 275), 'reward')
    explore.campaign(p, 91)
    return {**p.location(), 'announced_actor': 'Unity Foil'}


def guide(image, ocr):
    p = Paint(image, ocr)
    p.frame('guide', 'Nutrient resource guide', (8, 467, 541, 593), colors={editor.OUTLINE})
    p.frame('guide-body', 'Nutrient guide message pane', (16, 474, 532, 555), 'guide', {editor.OUTLINE})
    p.lines('Nutrient guide', (18, 474, 528, 551), 3, 'guide-body',
            {0: 'ABUNDANT RESOURCES', 1: 'PRODUCE ADDITIONAL', 2: 'INCREASE YOUR POPULATION'})
    p.button('close-guide', 'CLOSE', (21, 553, 521, 581), 'guide')
    p.text('sea-terrain', 'OCEAN SHELF', (140, 450, 237, 468), hud.GREEN_TEXT)
    explore.campaign(p, 91)
    return p.location()


def foil_map(image, ocr):
    p = Paint(image, ocr)
    explore.campaign(p, 91)
    for key, label, area in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.text('unit', 'UNITY FOIL', (44, 471, 102, 485), hud.GREEN_TEXT, 'unit-pane')
    p.text('attributes', '0-1-2, SLOW', (39, 484, 103, 495), hud.GREEN_TEXT, 'unit-pane', verify=False)
    p.text('morale', 'HARDENED (+)', (10, 495, 77, 506), hud.GREEN_TEXT, 'unit-pane', verify=False)
    p.text('home', 'BUNKER 118', (11, 505, 84, 516), hud.GREEN_TEXT, 'unit-pane')
    p.text('moves', 'MOVES: 2', (11, 517, 91, 528), hud.GREEN_TEXT, 'unit-pane')
    p.text('cargo', 'CARGO: 0/1', (10, 527, 69, 539), hud.GREEN_TEXT, 'unit-pane', verify=False)
    p.text('orders', 'NO ORDERS', (10, 539, 67, 549), hud.GREEN_TEXT, 'unit-pane')
    p.text('sea-terrain', 'OCEAN SHELF', (140, 450, 237, 468), hud.GREEN_TEXT, 'tile-pane')
    p.text('depth', 'DEPTH: 884M', (143, 466, 209, 478), hud.GREEN_TEXT, 'tile-pane',
           alternates=('GEPTH: 884M',))
    if paint.text(image, (196, 512, 230, 527), hud.GREEN_TEXT, ocr) != '29,17':
        raise VisionError('Original selected Unity Foil tile differs')
    p.text('tile', '(29,17)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    p.add('foil-card', 'selection', 'Selected Unity Foil card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    p.add('foil-card-glyphs', 'image', 'Unity Foil card markings', (151, 542, 205, 586),
          {explore.SPRITE_WHITE}, 'painted-glyphs', 'foil-card')
    p.add('foil-map-bar', 'indicator', 'Unity Foil map status bar', (353, 195, 368, 222),
          {(0, 255, 0)}, 'painted-status')
    return {**p.location(), 'tile_xy': list(FOIL)}


def route(driver, ocr, folder, initial, spec):
    frozen, = validate_observations(read_json(PREFIX), read_json(explore.CASES)).values()
    prefix = frozen['trace'][:4]
    if initial != prefix[0]['world']:
        raise ProtocolError('Original Unity Foil case starts from a different Conquer save')
    moved = explore.explored_world(initial)
    foil = {'slot': FOIL_SLOT, 'x': FOIL[0], 'y': FOIL[1], 'tile_offset_bytes': native.tile_offset(*FOIL, 48, 48),
            'owner': 5, 'design': 13, 'prototype_name': 'Unity Foil', 'home_slot': 3,
            'damage': 0, 'order': 0, 'moves_spent': 0}
    moved['units'].append(foil)
    moved['players'][4]['unit_slots'].append(FOIL_SLOT)
    moved['bases'][3]['supported_unit_slots'].append(FOIL_SLOT)
    moved['units'][explore.EXPLORER]['order'] = 24
    trace = []

    def observe(stage, reader, *args, world_wanted=initial):
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != world_wanted:
            raise ProtocolError(f'Original Unity Foil world differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, TRACKED)
        flags = explore.exploration_flags(driver, world)
        if trace:
            original_paths = trace[0]['waypoints']
            original_flags = trace[0]['exploration_flags']
            for slot in range(len(initial['units'])):
                if slot != explore.EXPLORER and (waypoints[slot], flags[slot]) != (original_paths[slot], original_flags[slot]):
                    raise ProtocolError(f'Original Unity Foil case changes bystander unit {slot} at {stage}')
        with closing(native.ClassicMemory(driver)) as memory:
            raw = b''.join(memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
                           for slot in range(len(world['units'])))
        (folder / f'{stage}-private-actors.bin').write_bytes(raw)
        trace.append({'id': stage, 'locations': locations, 'world': world, 'waypoints': waypoints,
                      'tiles': tiles, 'exploration_flags': flags})
        return locations

    def click(view, key):
        element, = (row for row in view['elements'] if row['id'] == key)
        startup.click(driver, element['bounds'])

    start = observe('loaded-map', explore.baseline.map_view, False)
    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-field-rover', explore.field_rover)
    click(start, 'menu')
    root = observe('action-headings', lambda image, _ocr: explore.vehicle.root_menu(image))
    heading, = (row for row in root['headers'] if row['label'] == 'ACTION')
    startup.click(driver, heading['bounds'])
    command = observe('explore-command', explore.actions)
    for actual, previous in zip(trace, prefix, strict=True):
        shared = {**actual, 'tiles': actual['tiles'][:3]}
        if shared != previous:
            raise ProtocolError(f'Original Unity Foil opening differs from the frozen Explore case at {actual["id"]}')
    action, = (row for row in command['elements'] if row['id'] == command['explore_command'])
    seed = spec['rng_seed_before_explore']
    receipt = travel.seed_before_turn(driver, folder, seed)
    observed = explore.sample_dispatch(driver, folder, action['bounds'])
    if observed != ROUTE:
        raise ProtocolError('Original Unity Foil recovery takes a different Rover route')
    recovery = observe('unity-foil-notice', notice, world_wanted=moved)
    trace[-1]['observed_route'] = observed
    click(recovery, 'ok')
    tutorial = observe('nutrient-guide', guide, world_wanted=moved)
    click(tutorial, 'close-guide')
    observe('foil-selected', foil_map, world_wanted=moved)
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
            raise ProtocolError('Original Unity Foil save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, compact)
        trace, seed = route(driver, ocr, compact, saved[-1]['world'], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Unity Foil recovery changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(saved),
                   'executable_sha256': source_metadata['executable_sha256'], 'bytes_preserved': True,
                   'explore_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest()},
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
        raise ProtocolError('Expected the original compact Classic Unity Foil case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-explore-foil-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Unity Foil recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
