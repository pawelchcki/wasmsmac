#!/usr/bin/env python3
"""Trace original compact context commands for tile inspection and a Scout round trip."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_map_context_viewport_original as context
from ui import crossfire_individual_upgrade_original as scout_hud


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-map-context-commands.json'
CONTEXT_REFERENCE = UI / 'observations/smacx-gog-2.0-crossfire-map-context-viewport.json'
GREEN, TEAL = {(116, 156, 56)}, {(60, 148, 124)}


def fingerprint():
    digest = sha256()
    for source in (Path(__file__), CASES, Path(context.__file__), context.CASES, CONTEXT_REFERENCE):
        digest.update(source.read_bytes())
    for dependency in (context.prefs, context.menu, context.zoom, context.native, scout_hud):
        digest.update(dependency.fingerprint().encode())
    return digest.hexdigest()


def reference():
    case, = read_json(context.CASES)['cases']
    observation = read_json(CONTEXT_REFERENCE)
    output = validate_observations(observation, read_json(context.CASES))[case['id']]
    if observation['repeat'] != 2:
        raise ProtocolError('Original compact commands need the verified compact popup baseline')
    transcript = case['input']['transcripts']
    if transcript['capital'][1]['label'] != 'ACTIVATE UNIT HERE':
        raise ProtocolError('Original compact commands need the occupied capital transcript')
    return output, {name: transcript[name] for name in ('capital', 'near')} | {
        'empty-capital': [*transcript['capital'][:1], *transcript['capital'][2:]],
    }


def tile_details(image, vision, tile):
    x, y = tile
    setup = context.SETUP
    paint = setup.text(image, vision, (186, 509, 238, 528), GREEN)
    if not re.fullmatch(rf'[({{]\s*{x}\s*,\s*{y}\s*\)', paint['label']):
        raise setup.VisionError('Original compact HUD tile coordinates have not settled')
    paint['label'] = f'({x}, {y})'
    return {
        'tile_xy': tile,
        'coordinates': paint,
        'terrain': setup.text(image, vision, (145, 465, 240, 477), GREEN, 'FLAT & ARID'),
        'elevation': setup.text(image, vision, (145, 454, 240, 466), GREEN,
                                f'ELEV: {236 if x == 19 else 212}M'),
    }


def unit_details(image, vision, visible):
    boxes = {
        'name': ((14, 470, 127, 484), 'SCOUT PATROL'),
        'stats': ((45, 484, 105, 496), '(1-1-1)'),
        'movement': ((11, 516, 129, 528), 'MOVES: 1'),
        'order': ((11, 528, 129, 540), 'NO ORDERS'),
    }
    setup = context.SETUP
    if not visible:
        if any(context.zoom.compact.optional_bounds(image, box, GREEN) for box, _ in boxes.values()):
            raise setup.VisionError('Original compact empty inspected tile still paints a unit')
        return None
    items = {name: setup.text(image, vision, box, GREEN) for name, (box, _) in boxes.items()}
    items['stats']['label'] = items['stats']['label'].replace('{', '(')
    if any(items[name]['label'] != label for name, (_, label) in boxes.items()):
        found = {name: item['label'] for name, item in items.items()}
        raise setup.VisionError(f'Original compact Scout HUD differs: {found}')
    return items


def map_paint(image, vision, step, readout, scene):
    turn = readout['world']['turn']
    paint = {
        'tile': tile_details(image, vision, step['inspect']),
        'unit': unit_details(image, vision, step['inspect'] == step['scout']),
        'year': context.SETUP.text(image, vision, (559, 559, 680, 574), TEAL, f'MISSION YEAR {2100 + turn}'),
    }
    energy = scout_hud.UPGRADE.glyph(image, vision, 'credits', (559, 575, 680, 589), TEAL)
    energy['label'] = energy['label'].replace('ENEROY:', 'ENERGY:')
    if energy['label'] != f'ENERGY: {readout["energy"]["1"]}':
        raise context.SETUP.VisionError('Original compact HUD energy differs from live treasury')
    paint['energy'] = energy
    if 'menu' not in step:
        base, unit, name = scene
        paint['map_anchors'] = context.zoom.compact.paint_anchors(image, vision, base, unit, name, True)
    return paint


def observe(driver, image, vision, step, baseline, opening_camera, identities, transcripts, input_point):
    readout = context.native.read_native(driver)
    world = readout['world']
    scout, = [unit for unit in world['units'] if unit['runtime_id'] == 0]
    if (world['turn'] != step['turn'] or [scout['x'], scout['y']] != step['scout']
            or scout['movement_spent'] != 0 or readout['modal_state'] != int('menu' in step)):
        raise context.SETUP.VisionError('Original compact commands have not reached the selected route boundary')
    if (scout['owner'], scout['prototype_id'], scout['home_base_id'], scout['order_code'],
            readout['map_selection']) != (1, 2, -1, 0, {'mode': 1, 'unit_runtime_id': 0}):
        raise ProtocolError('Original compact commands changed the identity or active selection of the Scout')
    if baseline is not None and context.native.map_state(readout) != baseline:
        raise ProtocolError('Original compact tile inspection or menu opening changed the guarded world')
    base, unit, name, camera = context.zoom.large_zoom.anchor.native_scene(
        driver, world, identities.state(world, 'core'))
    if camera != opening_camera:
        raise context.SETUP.VisionError('Original compact commands changed the settled camera')
    actual = {'id': step['id'], 'native': readout, 'camera': camera,
              'hud': map_paint(image, vision, step, readout, (base, unit, name))}
    if role := step.get('menu'):
        actual['paint'] = context.context_menu(image, step['left'], role, transcripts[role], None)
    if input_point:
        actual['input_viewport_point'] = input_point
    return actual


def capture(args, case, folder):
    spec = case['input']
    opening, transcripts = reference()
    opening_camera = opening['trace'][0]['camera']
    setup, small, prefs = context.SETUP, context.SMALL, context.prefs
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(prefs.sink.private_sink(folder))
        driver = small.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = prefs.sink.SINK
        vision = prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = small.device(driver)
        if desktop != {'current': spec['viewport'], 'maximum': spec['viewport']}:
            raise ProtocolError('Original compact commands require the declared physical viewport')
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        small.launch_original(driver, spec['video_mode'])
        setup.start_world(driver, vision, folder, spec['seed'])
        world = prefs.original.native(driver)
        native = context.native.read_native(driver)
        if world != opening['world'] or native['energy'] != opening['energy']:
            raise ProtocolError('Original compact context commands need the matched map, roster and treasuries')
        identities = prefs.original.Identity(world)
        trace = []
        stable = context.native.map_state(native)
        for step in spec['steps']:
            name = step['id']
            if step.get('move'):
                stable = None
            input_point = context.perform(driver, step, trace[-1] if trace else None)
            frame = folder / f'{name}.png'
            settle = setup.settle if 'menu' in step else context.zoom.settle_lit_cursor
            point = settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, stable, opening_camera, identities, transcripts, input_point))
            stable = context.native.map_state(point['native'])
            trace.append(point)
        if small.device(driver) != desktop:
            raise ProtocolError('Original compact commands changed the physical display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': prefs.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'desktop': desktop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the original compact map context commands route')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-context-commands-', dir=args.artifacts))
    metadata, output = capture(args, case, folder)
    write_response(dict(metadata, adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
