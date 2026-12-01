#!/usr/bin/env python3
"""Observe original TRACE930 Long Range Fire and its actual map effect."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

from PIL import ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint as fingerprint_world, load_request, probe_request, write_response
from state_trace import workshop_t930_paradrop_artillery_presets_original as preset
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t930-shard-battery-targeting.json'
DOCUMENT = HERE / 'workshop-t930-shard-battery-targeting-contract.md'
PRODUCTION_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t930-paradrop-artillery-presets.json'
SIZE, TURN, DESIGN, ACTOR = preset.SIZE, preset.TURN + 1, preset.DESIGN, 313
HOME, LOCAL, FAR = (4, 38), (8, 38), (10, 38)
MENU_POINT, LOCAL_POINT, FAR_POINT = (200, 31), (720, 312), (816, 312)
RED = {(212, 24, 24), (196, 20, 20), (136, 12, 12)}
GOLD = (232, 212, 140)
REFUSAL = 'TARGET IS OUT OF RANGE.'
SUCCESS = 'ARTILLERY BOMBARDMENT SUCCESSFUL! FARM DESTROYED.'
original, prior, replay, campaign, paint = preset.original, preset.prior, preset.replay, preset.campaign, preset.paint
city, glyph, earlier = preset.city, preset.glyph, preset.earlier


def fingerprint():
    digest = sha256(preset.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, PRODUCTION_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(preset.CASES)
    case, = suite['cases']
    archive = read_json(PRODUCTION_ARCHIVE)
    if (spec['production_case'], spec['production_archive_sha256'], spec['source_save_sha256'], spec['native_turn'],
        spec['actor_slot'], spec['design_slot'], spec['source_tile'], spec['local_empty_tile'], spec['far_empty_tile'],
        archive['repeat']) != (case['id'], campaign.digest(PRODUCTION_ARCHIVE), case['input']['save']['sha256'], TURN,
                               ACTOR, DESIGN, list(HOME), list(LOCAL), list(FAR), 2):
        raise ProtocolError('Original TRACE930 targeting differs from its guarded production source')
    reference = validate_observations(archive, suite)[case['id']]
    save, session, primary, _ = preset.sources(folder, case['input'])
    return save, session, primary, reference


def field(image, vision, moved):
    items, _ = earlier.probe.map_paint(image, vision, TURN + 2100)
    items.extend(preset.artillery.menu_button(image, vision.vision))
    ink = earlier.probe.UNIT_INK
    labels = (
        ('unit-name', (12, 636, 138, 652), ink, 'SHARD BATTERY', None),
        ('unit-stats', (12, 653, 138, 667), ink, '((13)-1-2*2, ARTILLERY)', '((13)-1-2*2, ARTILLERY}'),
        ('unit-morale', (12, 667, 138, 681), ink, 'GREEN', None),
        ('unit-home', (12, 681, 138, 696), ink, 'RESPLENDENT OAK', None),
        ('unit-moves', (12, 696, 138, 709), (255, 0, 0) if moved else ink, 'ALREADY MOVED' if moved else 'MOVES: 2', None),
        ('unit-orders', (12, 709, 138, 724), ink, 'NO ORDERS', None),
    )
    for identity, area, color, label, alternate in labels:
        items.append(glyph(image, vision, identity, area, color, label, alternate=alternate))
    for identity, area, label in (('oak-map-name', (469, 327, 589, 343), 'RESPLENDENT OAK'),
                                  ('oak-map-project', (475, 343, 582, 357), '(SHARD BATTERY)')):
        items.append(paint.element(identity, 'text', label, paint.bounds(image, area, {(16, 228, 0)}),
                                   'native-text-and-glyphs'))
    return items


def aiming_cursor(image, point, allowed):
    x, y = point
    allowed_size = (31, 31) if allowed else (26, 26)
    box = paint.bounds(image, (x - 17, y - 17, x + 18, y + 18), RED)
    if (box[2] - box[0], box[3] - box[1]) != allowed_size or not (box[0] <= x < box[2] and box[1] <= y < box[3]):
        raise VisionError('Original artillery aiming icon differs at the tracked pointer')
    label = 'Artillery target reticle' if allowed else 'Blocked targeting pointer'
    return paint.element('aiming-cursor', 'cursor', label, box, 'painted-pointer', enabled=allowed)


def no_reticle(image, point):
    x, y = point
    if any(pixel in RED for pixel in image.crop((x - 16, y - 16, x + 17, y + 17)).getdata()):
        raise VisionError('Original targeting cursor is still visible at the sampled pointer')


def quit_dialog(image, vision):
    items = [paint.element('quit-dialog', 'dialog', 'Sid Meier’s Alpha Centauri',
                           paint.bounds(image, (168, 250, 856, 548), {(73, 108, 61)}), 'painted-outline'),
             glyph(image, vision, 'quit-title', (377, 260, 660, 282), paint.BLUE, "SID MEIER'S ALPHA CENTAURI", 'quit-dialog',
                   alternate='SID MEIER’S ALPHA CENTAURI'),
             glyph(image, vision, 'quit-question', (384, 289, 705, 310), paint.BLUE, 'DO YOU REALLY WANT TO QUIT?', 'quit-dialog',
                   alternate='DO YOU REALLY WANT TO QUIF?')]
    for index, (identity, label, alternate) in enumerate((('quit-no', 'OOPS, NO, WAIT!', 'OOPS, NO, WAITL'),
                                                          ('quit-yes', "YES, THAT'S AN ORDER MISTER!", 'YOS, THAT’S AN ORDER MISTER!'))):
        top = 420 + 22 * index
        selected = image.getpixel((800, top + 8)) in city.locator.SELECTED
        if selected != (index == 0):
            raise VisionError('Original Quit confirmation does not focus the safe default')
        face = (180, top - 2, 842, top + 21)
        ink = (184, 423, 306, 439) if index == 0 else (184, 444, 379, 460)
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                                    'painted-control', 'quit-dialog', selected=selected),
                      glyph(image, vision, identity + '-label', ink, paint.BLACK, label, identity, alternate=alternate)))
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 469, 843, 496), (489, 473, 534, 491), parent='quit-dialog'))
    return items


def draw(image, vision, menu, phase, pointer):
    if phase == 'quit-question':
        return quit_dialog(image, vision)
    items = field(image, vision, phase == 'farm-destroyed')
    if phase in ('menu-targeting', 'far-targeting'):
        headers, _ = preset.menu_headers(image, menu)
        items.extend(headers)
    if phase in ('menu-targeting', 'far-targeting', 'far-rearmed', 'local-targeting', 'local-rearmed'):
        items.append(aiming_cursor(image, pointer, phase in ('local-targeting', 'local-rearmed')))
    if phase in ('far-refused', 'local-cancelled', 'farm-destroyed'):
        no_reticle(image, pointer)
    if phase == 'far-refused':
        items.append(glyph(image, vision, 'field-notice', (335, 523, 690, 544), GOLD, REFUSAL))
    if phase == 'farm-destroyed':
        for identity, area, label, observed in (
                ('bombardment-banner', (356, 525, 562, 543), 'ARTILLERY BOMBARDMENT SUCCESSFUL!', None),
                ('farm-destroyed-banner', (563, 525, 665, 543), 'FARM DESTROYED.', 'FARM DESTROYED,')):
            items.append(glyph(image, vision, identity, area, GOLD, label, alternate=observed))
        plain = replay.screenshot(vision.directory / 'local-cancelled.png', vision)
        area = (670, 273, 770, 350)
        difference = image.crop(area)
        baseline = plain.crop(area)
        delta = ImageChops.difference(difference, baseline).getbbox()
        if delta is None:
            raise VisionError('Original target tile did not change its rendered farm')
        extent = [at + origin for at, origin in zip(delta, (area[0], area[1]) * 2, strict=True)]
        if extent != [674, 292, 768, 336]:
            raise VisionError('Original changed farm pixels have unexpected physical bounds')
        items.append(paint.element('farm-paint-change', 'image', 'Changed farm tile', extent, 'before-after-pixel-difference'))
    return items


def sampled_tiles(state):
    terrain = state['world_tiles']
    rows = {tuple(row[1:3]): dict(zip(terrain['tile_columns'], row, strict=True)) for row in terrain['tiles'] if
            tuple(row[1:3]) in (HOME, LOCAL, FAR)}
    return [{'tile_xy': list(tile), 'address_offset_bytes': rows[tile]['address_offset_bytes'],
             **{field: value for field, value in rows[tile].items() if field not in ('x', 'y', 'address_offset_bytes')},
             'native_unit_slots': [actor['runtime_id'] for actor in state['native']['units'] if (actor['x'], actor['y']) == tile],
             'native_base_slots': [base['runtime_id'] for base in state['native']['bases'] if (base['x'], base['y']) == tile]}
            for tile in (HOME, LOCAL, FAR)]


def observe(driver, vision, reader, phase, point, target=None):
    frame = vision.directory / f'{phase}.png'
    expected_modal = int(phase == 'quit-question')
    sample = previous = error = None
    deadline = time.monotonic() + 28
    time.sleep(.20)
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            live = original.native(driver)
            state = preset.hover.free.source.accepted.source.support.original_world(driver, vision.controller, live)
            if (live['turn'], state['all_faction_diplomacy']['modal']) != (TURN, expected_modal):
                raise VisionError('Original targeting year or modal differs')
            image = replay.screenshot(frame, vision)
            actual_pointer = preset.pointer.input_position(driver)
            if list(image.size) != SIZE or actual_pointer != list(point):
                raise VisionError('Original targeting viewport or actual pointer position differs')
            camera = preset.hover.free.source.rover.map_camera.camera(driver)
            project = preset.hover.baseline.prior_case.flight.projection
            origin_px = project(list(HOME), camera, live['map']['width'])
            if (origin_px != [528, 312] or
                    [project(list(tile), camera, live['map']['width']) for tile in (LOCAL, FAR)] != [list(LOCAL_POINT), list(FAR_POINT)]):
                raise ProtocolError('Original targeting camera and tile projections differ')
            items = draw(image, vision, reader, phase, actual_pointer)
            sample = {'id': phase, 'native_turn': TURN, 'modal': expected_modal, 'camera': camera,
                      'viewport_size': SIZE, 'reported_pointer_viewport_point': actual_pointer,
                      'source_tile_xy': list(HOME), 'source_viewport_point': origin_px,
                      'sampled_tiles': sampled_tiles(state), 'locations': prior.location_set(items),
                      'world': prior.traced_world(state)}
            if target is not None:
                sample.update(target_tile_xy=list(target), target_viewport_point=project(list(target), camera, live['map']['width']))
            if sample == previous:
                campaign.write_json(vision.directory / f'{phase}.private.json', {'state': state, 'observation': sample})
                print(f'Observed original TRACE930 {phase}', file=sys.stderr, flush=True)
                return sample, state
            previous = sample
        except (VisionError, ValueError) as fault:
            previous, error = None, fault
        time.sleep(.12)
    raise ProtocolError(f'Original TRACE930 {phase} did not settle: {error}')


def route(driver, vision, menu, source):
    published = list(preset.route(driver, vision, menu))
    if published != source['trace']:
        raise ProtocolError('Original targeting did not reproduce the measured original Shard Battery production')
    current = {**published[-1], 'id': 'action-origin'}
    trace = [current]
    states = []

    def observe_next(phase, point, target=None):
        check, state = observe(driver, vision, menu, phase, point, target)
        trace.append(check)
        states.append(state)
        return check

    def move(previous, xy):
        preset.pointer.move(driver, xy)
        previous['input'] = {'control': 'move-pointer', 'pointer_viewport_point': list(xy)}

    def key(previous, control, name):
        original.base.raw_key(driver, name)
        previous['input'] = {'control': control, 'key': name}

    city.click(driver, current, 'action-row-1', MENU_POINT)
    current = observe_next('menu-targeting', MENU_POINT)
    move(current, FAR_POINT)
    current = observe_next('far-targeting', FAR_POINT, FAR)
    city.click(driver, current, 'aiming-cursor', FAR_POINT)
    current = observe_next('far-refused', FAR_POINT, FAR)
    key(current, 'long-range-fire', 'f')
    current = observe_next('far-rearmed', FAR_POINT, FAR)
    move(current, LOCAL_POINT)
    current = observe_next('local-targeting', LOCAL_POINT, LOCAL)
    key(current, 'escape', 'Escape')
    current = observe_next('quit-question', LOCAL_POINT)
    city.click(driver, current, 'ok', (511, 482))
    current = observe_next('quit-declined', (511, 482))
    move(current, LOCAL_POINT)
    current = observe_next('local-cancelled', LOCAL_POINT, LOCAL)
    key(current, 'long-range-fire', 'f')
    current = observe_next('local-rearmed', LOCAL_POINT, LOCAL)
    target = current['sampled_tiles'][1]
    if ((target['tile_xy'], target['items'], target['native_unit_slots'], target['native_base_slots']) !=
            (list(LOCAL), 537953280, [], []) or current['world']['selection'] != {'mode': 1, 'selected_native_slot': ACTOR}):
        raise ProtocolError('Original TRACE930 local confirmation target or actor is not the measured empty farm')
    city.click(driver, current, 'aiming-cursor', LOCAL_POINT)
    observe_next('farm-destroyed', LOCAL_POINT, LOCAL)
    return published, trace, states


def verify(trace, states, production):
    birth = production['outcome']['first_field_actor']
    start = trace[0]
    if (birth['runtime_id'], birth['prototype_id'], birth['x'], birth['y'], birth['movement_spent']) != (ACTOR, DESIGN, *HOME, 0):
        raise ProtocolError('Original TRACE930 source artillery actor is not in the measured start state')
    original_world = start['world']
    initial = states[0]
    source_terrain = initial['world_tiles']
    for checkpoint, state in zip(trace[1:-1], states[:-1], strict=True):
        wanted = {**original_world, 'diplomacy': {**original_world['diplomacy'], 'modal': checkpoint['modal']}}
        if checkpoint['world'] != wanted or state['world_tiles'] != source_terrain:
            raise ProtocolError(f"Original TRACE930 aim, refusal or cancel changed the world at {checkpoint['id']}")
    firing = trace[-1]
    result_state = states[-1]
    actor = {**birth, 'movement_spent': 6}
    native = original_world['native']
    expected_world = {**original_world,
                      'native': {**native, 'units': [actor if row['runtime_id'] == ACTOR else row for row in native['units']]},
                      'selection': {'mode': 0, 'selected_native_slot': -1},
                      'diplomacy': {**original_world['diplomacy'], 'modal': 0}}
    expected_rows = []
    for row in source_terrain['tiles']:
        changed = list(row)
        if tuple(row[1:3]) == LOCAL:
            changed[source_terrain['tile_columns'].index('items')] = 537920512
        expected_rows.append(changed)
    expected_tiles = {**source_terrain, 'tiles': expected_rows}
    expected_world['tiles'] = {**original_world['tiles'], 'sha256': fingerprint_world(expected_tiles)}
    if (firing['world'] != expected_world or result_state['world_tiles'] != expected_tiles or
            any(tile['native_unit_slots'] or tile['native_base_slots'] for tile in trace[1]['sampled_tiles'][1:])):
        raise ProtocolError('Original TRACE930 fire changed more than movement, selection and the measured empty farm')
    before_tile, after_tile = trace[-2]['sampled_tiles'][1], firing['sampled_tiles'][1]
    if after_tile != {**before_tile, 'items': 537920512}:
        raise ProtocolError('Original TRACE930 local farm raw field change differs')
    return {'refusal': REFUSAL, 'escape_opens_quit': True, 'empty_target_notice': SUCCESS,
            'before_actor': birth, 'after_actor': actor,
            'target_tile_before': before_tile, 'target_tile_after': after_tile}


def capture(args, spec, directory):
    save, session, primary, source = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE930 replay')
    with ExitStack() as cleanup:
        setup, vision, menu = original.base.FactionVision(), preset.PresetVision(directory), preset.artillery.IngameMenuVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        cleanup.callback(menu.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE930 pinned runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE930 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE930 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        original_save_hash = spec['source_save_sha256']
        replay.private_source(copied, original_save_hash)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE930 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, preset.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != source['load']:
            raise ProtocolError('Original TRACE930 targeting did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        published, trace, states = route(driver, vision, menu, source)
        initial = read_json(directory / 'load-settled.private.json')['state']
        if preset.hover.loaded_comparison(initial, primary) != source['primary_comparison']:
            raise ProtocolError('Original TRACE930 targeting copied load differs from its accepted world')
        outcome = verify(trace, states, source)
        for path in (save, copied):
            replay.private_source(path, original_save_hash)
        result = {'load': loaded, 'replayed_production_checkpoints': [row['id'] for row in published],
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=original_save_hash, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE930 Shard Battery targeting case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE930 targeting adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE930 targeting failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
