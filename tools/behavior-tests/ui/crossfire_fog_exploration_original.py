#!/usr/bin/env python3
"""Observe original compact Alien Crossfire exploration and remembered tile paint."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_value, load_request, probe_request, write_response
from state_trace import original, rendered_world_original as anchors, world_locations_original as geography
from ui import crossfire_map_context_viewport_original as map_context, spatial
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'crossfire-fog-exploration.json'
SETUP, SMALL, PREFS = map_context.SETUP, map_context.SMALL, map_context.prefs
FOG_LABEL = 'SHOW FOG OF WAR.'
FOG_MASK = 1  # Observed in the committed More Preferences word after the original OK.
LANDMARK_BIT_21 = 1 << 21
# Ordinary turns also set item bit 20. Its meaning is outside this observation.
CHANGING_ITEM_BITS = geography.VEHICLE_PRESENT | (1 << 20)
BLACK, GREEN, TEAL = (0, 0, 0), {(116, 156, 56)}, {(60, 148, 124)}


def fingerprint():
    digest = sha256()
    for dependency in (SETUP, PREFS, anchors, geography, map_context.native):
        digest.update(dependency.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, Path(map_context.__file__), SETUP.BASE_LOCATION, SETUP.BASE_DIAGRAM):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def native_preferences(driver):
    memory = original.NativeMemory(driver)
    try:
        game = memory.image_word(PREFS.GAME_PREFERENCES)
        more = memory.image_word(PREFS.MORE_PREFERENCES)
    finally:
        memory.close()
    return {'game_word': game, 'more_word': more,
            'pause_at_end': bool(game & PREFS.PAUSE_AT_END_MASK), 'show_fog': bool(more & FOG_MASK)}


def read_exploration(census, players):
    slots = [player['id'] for player in players]
    if slots != list(range(1, 8)):
        raise ProtocolError('Original exploration requires all seven native faction slots')
    return {str(slot): [[tile[1], tile[2]] for tile in census['tiles'] if tile[6] & (1 << slot)]
            for slot in slots}


def landmark_bit_readback(rows, sample_tiles):
    set_sites = {(row[1], row[2]) for row in rows if row[10] & LANDMARK_BIT_21}
    return {'set_tile_count': len(set_sites),
            'sample_tiles': [{'tile_xy': tile, 'set': tuple(tile) in set_sites} for tile in sample_tiles]}


def tile_samples(image, camera, sample_tiles, occupied):
    left, top = camera['top_left_tile_xy']
    offset_x, offset_y = camera['pixel_origin_xy']
    half_x, half_y = camera['pixels_per_half_tile_xy']
    points = []
    for x, y in sample_tiles:
        px, py = offset_x + (x - left) * half_x, offset_y + (y - top) * half_y
        bounds = [px - 8, py - 6, px + 9, py + 7]
        if not (0 <= bounds[0] < bounds[2] <= image.width and 0 <= bounds[1] < bounds[3] <= 342):
            raise ProtocolError('Original fog sample falls outside the compact main map')
        point = {'tile_xy': [x, y], 'projected_center': [px, py], 'sample_bounds': bounds}
        if (x, y) in occupied:
            points.append(dict(point, sampled=False))
            continue
        crop = image.crop(bounds)
        black_pixels = sum(pixel == BLACK for pixel in crop.getdata())
        area = crop.width * crop.height
        points.append(dict(point, sampled=True, pixel_count=area, black_pixels=black_pixels,
                           center_rgb=list(image.getpixel((px, py))), rgb_sha256=sha256(crop.tobytes()).hexdigest(),
                           bounds=None if black_pixels == area else spatial.measure_bounds(
                               image, bounds, lambda pixel: pixel != BLACK)))
    return points


def paint_map(image, vision, step, camera, world, sample_tiles):
    labels = SETUP.read_map(image, vision)
    labels['year'] = SETUP.text(image, vision, (559, 559, 680, 574), TEAL, f'MISSION YEAR {2100 + step["turn"]}')
    labels['scout'] = SETUP.text(image, vision, (14, 470, 127, 484), GREEN, 'SCOUT PATROL')
    cursor = SETUP.text(image, vision, (186, 509, 238, 528), GREEN)
    x, y = step['scout']
    if not re.fullmatch(rf'[({{]\s*{x}\s*,\s*{y}\s*\)', cursor['label']):
        raise VisionError('Original compact HUD tile locations have not settled')
    labels['tile'] = dict(cursor, label=f'({x}, {y})', tile_xy=[x, y])
    occupied = {(actor['x'], actor['y']) for roster in ('units', 'bases') for actor in world[roster]}
    return {'labels': labels, 'tile_samples': tile_samples(image, camera, sample_tiles, occupied)}


def observe(driver, vision, image, step, identities, opening_camera, sample_tiles):
    committed = native_preferences(driver)
    _, panel = PREFS.read_state(driver)
    if bool(panel) != ('checked' in step) or committed['show_fog'] != step['fog']:
        raise VisionError('Original compact fog preference state has not settled')
    native = map_context.native.read_native(driver)
    world = native['world']
    scout, = [unit for unit in world['units'] if unit['owner'] == 1]
    if (world['turn'], [scout['x'], scout['y']], scout['movement_spent']) != (step['turn'], step['scout'], 0):
        raise VisionError('Original compact Scout location and turn have not settled')
    if (native['map_selection'] != {'mode': 1, 'unit_runtime_id': scout['runtime_id']}
            or native['workshop_open'] or native['editor'] != {'active': False, 'used': False}
            or committed['pause_at_end']):
        raise ProtocolError('Original fog fixture differs from its guarded stock controls')
    _, _, _, camera = anchors.native_scene(driver, world, identities.state(world, 'core'))
    if camera != opening_camera:
        raise ProtocolError('Original fog route changed the projection of the compact map')
    census = geography.tiles_at_checkpoint(driver, world['map'])
    # Bit 21 changes on the observed fog commits. Compare other map fields
    # separately and preserve both the full census digest and bit readback.
    rows = census['tiles']
    without_bit_21 = [[*row[:10], row[10] & ~LANDMARK_BIT_21] for row in rows]
    terrain = [[*row[1:6], row[7], row[9] & ~CHANGING_ITEM_BITS, row[10]] for row in without_bit_21]
    result = {'id': step['id'], 'camera': camera, 'native': native, 'preferences': committed,
              'explored_by_faction': read_exploration(census, world['players']), 'terrain_sha256': hash_value(terrain),
              'tile_state_sha256': hash_value(census), 'tiles_without_landmark_bit_21_sha256': hash_value(without_bit_21),
              'landmark_bit_21': landmark_bit_readback(rows, sample_tiles)}
    if panel is not None:
        result['panel'] = PREFS.read_panel(image, vision, panel, 'map', True)
        fog, = [row for row in result['panel']['rows'] if row['label'] == FOG_LABEL]
        if fog['checked'] != step['checked']:
            raise VisionError('Original compact Show Fog of War checkbox has not settled')
    else:
        if native['modal_state'] != 0:
            raise VisionError('Original compact scouting map is still modal')
        result['paint'] = paint_map(image, vision, step, camera, world, sample_tiles)
    return result, census


def perform(driver, step, previous):
    if key := step.get('key'):
        original.base.raw_key(driver, key)
        return {'key': key}
    if control := step.get('control'):
        panel = previous['panel']
        if control == 'ok':
            box = panel['buttons']['OK']['painted_bounds']
        else:
            fog, = [row for row in panel['rows'] if row['label'] == FOG_LABEL]
            box = fog['checkbox_paint']
        x1, y1, x2, y2 = box
        point = [(x1 + x2) // 2, (y1 + y2) // 2]
        driver.click(*point)
        return {'control': control, 'input_viewport_point': point, 'input_target_bounds': box}
    return None


def capture(args, case, folder):
    spec = case['input']
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(PREFS.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = PREFS.sink.SINK
        vision = PREFS.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        if desktop != {'current': spec['viewport'], 'maximum': spec['viewport']}:
            raise ProtocolError('Original fog route requires the physical 800×600 display')
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        opening = original.native(driver)
        if opening != SETUP.baselines()[0]:
            raise ProtocolError('Original fog route differs from the verified compact seed-1 world')
        identities = original.Identity(opening)
        _, _, _, opening_camera = anchors.native_scene(driver, opening, identities.state(opening, 'core'))
        if (opening_camera['target_tile_xy'], opening_camera['pixels_per_tile_xy']) != ([19, 67], [96, 48]):
            raise ProtocolError('Original fog route starts from an unverified camera and pitch')

        trace = []
        previous = None
        for step in spec['steps']:
            action = perform(driver, step, previous)
            filename = folder / step['id']
            point, census = SETUP.settle(driver, vision, filename.with_suffix('.png'), lambda image: observe(
                driver, vision, image, step, identities, opening_camera, spec['sample_tiles']))
            filename.with_suffix('.native-map.json').write_text(json.dumps(census, indent=2) + '\n')
            if previous is not None:
                if point['terrain_sha256'] != previous['terrain_sha256']:
                    raise ProtocolError(f'Original sequence changed a guarded terrain field at {step["id"]}')
                if step['turn'] == previous['native']['world']['turn'] and (
                        map_context.native.map_state(point['native']) != map_context.native.map_state(previous['native'])
                        or point['tiles_without_landmark_bit_21_sha256'] != previous['tiles_without_landmark_bit_21_sha256']):
                    raise ProtocolError(f'Original fog dialog changed guarded world or tile fields at {step["id"]}')
                if point['preferences']['show_fog'] == previous['preferences']['show_fog'] and (
                        step['turn'] == previous['native']['world']['turn']
                        and point['tile_state_sha256'] != previous['tile_state_sha256']):
                    raise ProtocolError(f'Original fog draft changed a tile field at {step["id"]}')
            if action is not None:
                point['action'] = action
            trace.append(point)
            previous = point
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original fog route changed the physical display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': spatial.VIEWPORT_SPACE, 'size': spec['viewport'], 'desktop': desktop,
                          'native_tiles_observed': census['native_tile_count'], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original compact fog exploration case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-fog-exploration-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, folder)
    if fingerprint() != initial:
        raise ProtocolError('Original fog recorder dependencies changed during capture')
    write_response(dict(metadata, adapter_sha256=initial), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
