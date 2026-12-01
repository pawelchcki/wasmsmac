#!/usr/bin/env python3
"""Observe original TRACE930 spent artillery activation and ordinary recovery."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t930_shard_battery_targeting_original as shot
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t930-shard-battery-recovery.json'
DOCUMENT = HERE / 'workshop-t930-shard-battery-recovery-contract.md'
TARGETING_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t930-shard-battery-targeting.json'
TURN, RENEWED, ACTOR, NEW_ACTOR = shot.TURN, shot.TURN + 1, shot.ACTOR, 308
SIZE, DESIGN, HOME, LOCAL = shot.SIZE, shot.DESIGN, shot.HOME, shot.LOCAL
READY, SPENT = {'mode': 1, 'selected_native_slot': NEW_ACTOR}, {'mode': 1, 'selected_native_slot': ACTOR}
IDLE = {'mode': 0, 'selected_native_slot': -1}
ALREADY = 'THAT UNIT HAS ALREADY MOVED THIS TURN.'
FAILED = 'ARTILLERY BOMBARDMENT FAILED.'
preset, original, prior, replay, campaign, paint = shot.preset, shot.original, shot.prior, shot.replay, shot.campaign, shot.paint
city, glyph, earlier = shot.city, shot.glyph, shot.earlier


def fingerprint():
    digest = sha256(shot.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, TARGETING_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(shot.CASES)
    case, = suite['cases']
    archive = read_json(TARGETING_ARCHIVE)
    if (spec['targeting_case'], spec['targeting_archive_sha256'], spec['source_save_sha256'], spec['spent_native_turn'],
        spec['recovered_native_turn'], spec['source_tile'], spec['cleared_tile'], spec['design_slot'], archive['repeat']) != (
            case['id'], campaign.digest(TARGETING_ARCHIVE), case['input']['source_save_sha256'], TURN, RENEWED,
            list(HOME), list(LOCAL), DESIGN, 2):
        raise ProtocolError('Original TRACE930 recovery differs from its guarded targeting source')
    targeting = validate_observations(archive, suite)[case['id']]
    save, session, primary, production = shot.sources(folder, case['input'])
    return save, session, primary, production, targeting


def roots(image, reader):
    rows = reader.headers(image)
    if not rows or any(row['active'] for row in rows):
        raise VisionError('Original recovery root menu focus differs')
    return preset.menu_headers(image, reader)[0]


def action(image, reader, fire_enabled):
    menu = preset.artillery.menu
    current = menu.observe(image, reader)
    child = current['child']
    if not child or child['parent_index'] != 4:
        raise VisionError('Original Action menu has not settled')
    fired = child['rows'][1]
    activate = next((row for row in child['rows'] if row.get('label') == 'ACTIVATE (MOVE NOW)'), None)
    if ((fired.get('label'), fired.get('tone')) != ('LONG RANGE FIRE', 'light' if fire_enabled else 'dark') or
            activate is None or activate['tone'] != 'light'):
        raise VisionError('Original fire or activation control has a different availability state')
    result = [paint.element('root-menu', 'panel', 'Menu', current['menu_bounds'], 'painted-frame')]
    for row in current['headers']:
        identity = f"menu-{row['index']}"
        result.extend((paint.element(identity, 'option', row['label'], row['bounds'], 'painted-control',
                                     'root-menu', selected=row['active']),
                       paint.element(identity + '-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', identity)))
    result.append(paint.element('action-menu', 'panel', 'Action', child['bounds'], 'painted-frame', 'menu-4'))
    for row in child['rows']:
        identity, label = f"action-row-{row['index']}", row.get('label')
        if label is None:
            result.append(paint.element(identity, 'separator', None, row['bounds'], 'painted-control', 'action-menu'))
            continue
        result.append(paint.element(identity, 'option', label, row['bounds'], 'painted-control', 'action-menu',
                                    enabled=row['tone'] == 'light'))
        glyph_bounds = row['glyph_bounds']
        shortcut = row['right_glyph_bounds']
        if shortcut:
            color = next(color for color, value in reader.FONTS.items() if value == row['tone'])
            glyph_bounds = paint.bounds(image, (*glyph_bounds[:2], shortcut[0], glyph_bounds[3]), {color})
            key = {'LONG RANGE FIRE': 'F', 'ACTIVATE (MOVE NOW)': 'A'}.get(label)
            if key:
                result.append(preset.artillery.measured(image, reader.vision, identity + '-shortcut', shortcut, color,
                                                         identity, key))
            else:
                result.append(paint.element(identity + '-shortcut', 'text', None, shortcut, 'glyph-pixels', identity))
        result.append(paint.element(identity + '-label', 'text', label, glyph_bounds, 'glyph-pixels', identity))
    return result


def activation(image, vision):
    outline = preset.special.dialog_outline(image, (192, 273, 832, 500))
    controls = [paint.element('activate-dialog', 'dialog', 'Select Unit to Activate', outline, 'painted-outline'),
                glyph(image, vision, 'activate-title', (401, 287, 625, 311), paint.BLUE,
                      'SELECT UNIT TO ACTIVATE', 'activate-dialog')]
    choices = (('battery', 'GREEN SHARD BATTERY'), ('speeder', 'VERY GREEN (+) RECON SPEEDER'),
               ('probe', 'HARDENED FUSION SPEEDER PROBE TEAM'))
    for index, (identity, label) in enumerate(choices):
        start = 324 + index * 40
        selected = image.getpixel((211, start)) == (116, 192, 160)
        if selected != (index == 0):
            raise VisionError('Original activation picker does not focus the Shard Battery')
        row = glyph(image, vision, identity, (261, start + 4, 578, start + 34), (120, 164, 212), label, 'activate-dialog')
        controls.append({**row, 'role': 'option', 'selected': selected})
        if selected:
            clip = paint.bounds(image, (209, start - 1, 263, start + 39), {(116, 192, 160)})
            controls.append(paint.element('selected-actor-outline', 'selection-highlight', label, clip, 'painted-highlight',
                                          'activate-dialog', selected=True))
    controls.extend(city.control(image, vision, 'ok', 'OK', (207, 452, 511, 482), (328, 459, 385, 478), parent='activate-dialog'))
    controls.extend(city.control(image, vision, 'cancel', 'CANCEL', (511, 452, 816, 482), (603, 459, 723, 478),
                                 parent='activate-dialog'))
    return controls


def hud(image, vision, year, moved, menu_button):
    if year == TURN + 2100 and menu_button:
        return shot.field(image, vision, moved)
    items, _ = earlier.probe.map_paint(image, vision, year)
    if menu_button:
        items.extend(preset.artillery.menu_button(image, vision.vision))
    ink = earlier.probe.UNIT_INK
    labels = (
        ('unit-name', (12, 636, 138, 652), ink, 'SHARD BATTERY'),
        ('unit-stats', (12, 653, 138, 667), ink, '((13)-1-2*2, ARTILLERY)'),
        ('unit-home', (12, 681, 138, 696), ink, 'RESPLENDENT OAK'),
        ('unit-moves', (12, 696, 138, 709), (255, 0, 0) if moved else ink, 'ALREADY MOVED' if moved else 'MOVES: 2'),
        ('unit-orders', (12, 709, 138, 724), ink, 'NO ORDERS'),
    )
    items.extend(glyph(image, vision, identity, area, color, label) for identity, area, color, label in labels)
    return items


def draw(image, vision, reader, phase, pointer, turn):
    if phase in ('activation-picker', 'activation-focused'):
        return activation(image, vision)
    items = hud(image, vision, turn + 2100, turn == TURN or phase == 'cleared-shot-failed', pointer != [51, 538])
    if phase in ('spent-menu', 'reactivated', 'ready-menu', 'ready-targeting', 'cleared-targeting'):
        items.extend(roots(image, reader))
    if phase in ('spent-action', 'ready-action'):
        items.extend(action(image, reader, phase == 'ready-action'))
    if phase in ('ready-targeting', 'cleared-targeting'):
        items.append(shot.aiming_cursor(image, pointer, phase == 'cleared-targeting'))
    if phase in ('same-turn-refusal', 'cleared-shot-failed'):
        label = ALREADY if phase == 'same-turn-refusal' else FAILED
        items.append(glyph(image, vision, 'field-notice', (335, 523, 690, 544), shot.GOLD, label))
    if phase == 'cleared-shot-failed':
        shot.no_reticle(image, pointer)
    if phase == 'reactivated-map' and reader.headers(image) is not None:
        raise VisionError('Original map menu has not closed after reactivation')
    return items


def observe(driver, vision, reader, phase, pointer, turn, modal, selection, target=False):
    frame = vision.directory / f'{phase}.png'
    previous = error = None
    deadline = time.monotonic() + 30
    time.sleep(.20)
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            live = original.native(driver)
            state = preset.hover.free.source.accepted.source.support.original_world(driver, vision.controller, live)
            if (live['turn'], state['all_faction_diplomacy']['modal'], state['active_selection']) != (turn, modal, selection):
                raise VisionError('Original recovery year, modal or actor selection differs')
            image = replay.screenshot(frame, vision)
            if list(image.size) != SIZE or preset.pointer.input_position(driver) != list(pointer):
                raise VisionError('Original recovery viewport or actual pointer differs')
            camera = preset.hover.free.source.rover.map_camera.camera(driver)
            project = preset.hover.baseline.prior_case.flight.projection
            origin_px = project(list(HOME), camera, live['map']['width'])
            target_px = project(list(LOCAL), camera, live['map']['width'])
            if (origin_px, target_px) != ([528, 312], [720, 312]):
                raise ProtocolError('Original recovery camera and tile projections differ')
            items = draw(image, vision, reader, phase, list(pointer), turn)
            sample = {'id': phase, 'native_turn': turn, 'modal': modal, 'camera': camera, 'viewport_size': SIZE,
                      'reported_pointer_viewport_point': list(pointer), 'source_tile_xy': list(HOME),
                      'source_viewport_point': origin_px, 'sampled_tiles': shot.sampled_tiles(state),
                      'locations': prior.location_set(items), 'world': prior.traced_world(state)}
            if target:
                sample.update(target_tile_xy=list(LOCAL), target_viewport_point=target_px)
            if sample == previous:
                campaign.write_json(vision.directory / f'{phase}.private.json', {'state': state, 'observation': sample})
                print(f'Observed original TRACE930 {phase}', file=sys.stderr, flush=True)
                return sample, state
            previous = sample
        except (VisionError, ValueError) as fault:
            previous, error = None, fault
        time.sleep(.12)
    raise ProtocolError(f'Original TRACE930 {phase} did not settle: {error}')


def route(driver, vision, reader, production, targeting):
    published, first, _ = shot.route(driver, vision, reader, production)
    if first != targeting['trace']:
        raise ProtocolError('Original recovery did not reproduce the accepted farm shot')
    start = {**first[-1], 'id': 'spent-origin'}
    trace = [start]
    states = {}

    def point(label, pointer, turn=TURN, modal=0, selection=IDLE, target=False):
        checkpoint, state = observe(driver, vision, reader, label, pointer, turn, modal, selection, target)
        trace.append(checkpoint)
        states[label] = state
        return checkpoint

    menu_xy, action_xy, fire_xy = (51, 538), (39, 431), shot.MENU_POINT
    city.click(driver, start, 'map-menu', menu_xy)
    current = point('spent-menu', menu_xy)
    city.click(driver, current, 'menu-4', action_xy)
    current = point('spent-action', action_xy, modal=1)
    city.click(driver, current, 'action-row-17', (209, 351))
    current = point('activation-picker', (209, 351), modal=1)
    city.click(driver, current, 'battery', (334, 342))
    current = point('activation-focused', (334, 342), modal=1)
    city.click(driver, current, 'ok', (360, 469))
    current = point('reactivated', (360, 469), selection=SPENT)
    city.click(driver, current, 'map-menu', menu_xy)
    current = point('reactivated-map', menu_xy, selection=SPENT)
    original.base.raw_key(driver, 'f')
    current['input'] = {'control': 'long-range-fire', 'key': 'f'}
    current = point('same-turn-refusal', menu_xy, selection=SPENT)
    city.click(driver, current, 'turn-complete', (888, 584))
    current = point('next-turn-ready', (888, 584), turn=RENEWED, selection=READY)
    city.click(driver, current, 'map-menu', menu_xy)
    current = point('ready-menu', menu_xy, turn=RENEWED, selection=READY)
    city.click(driver, current, 'menu-4', action_xy)
    current = point('ready-action', action_xy, turn=RENEWED, modal=1, selection=READY)
    city.click(driver, current, 'action-row-1', fire_xy)
    current = point('ready-targeting', fire_xy, turn=RENEWED, selection=READY)
    preset.pointer.move(driver, shot.LOCAL_POINT)
    current['input'] = {'control': 'move-pointer', 'pointer_viewport_point': list(shot.LOCAL_POINT)}
    current = point('cleared-targeting', shot.LOCAL_POINT, turn=RENEWED, selection=READY, target=True)
    tile = current['sampled_tiles'][1]
    if tile != targeting['outcome']['target_tile_after'] or tile['native_unit_slots'] or tile['native_base_slots']:
        raise ProtocolError('Original TRACE930 second target is not the measured cleared farm')
    city.click(driver, current, 'aiming-cursor', shot.LOCAL_POINT)
    point('cleared-shot-failed', shot.LOCAL_POINT, turn=RENEWED, target=True)
    return published, first, trace, states


def verify(trace, states, source):
    first = trace[0]
    original_world = first['world']
    spent = source['outcome']['after_actor']
    if (spent['runtime_id'], spent['prototype_id'], spent['movement_spent']) != (ACTOR, DESIGN, 6):
        raise ProtocolError('Original TRACE930 spent actor does not match the first shot')
    ready = {**spent, 'runtime_id': NEW_ACTOR, 'movement_spent': 0}
    fired = {**ready, 'movement_spent': 6}
    points = {row['id']: row for row in trace}
    for checkpoint in trace[1:8]:
        selection = SPENT if checkpoint['id'] in ('reactivated', 'reactivated-map', 'same-turn-refusal') else IDLE
        expected = {**original_world, 'selection': selection,
                    'diplomacy': {**original_world['diplomacy'], 'modal': checkpoint['modal']}}
        if checkpoint['world'] != expected:
            raise ProtocolError(f"Original TRACE930 same-turn activation or refusal changed world at {checkpoint['id']}")
    next_year = points['next-turn-ready']['world']
    if (len(next_year['native']['units']), len(original_world['native']['units']), next_year['prototypes'],
        [row for row in next_year['queues'] if row['owner'] == 1],
        next_year['diplomacy']['relationships']['player:1']['energy'],
        next_year['diplomacy']['relationships']['player:2']['energy']) != (
            309, 314, original_world['prototypes'], [row for row in original_world['queues'] if row['owner'] == 1], 305, 492):
        raise ProtocolError('Original TRACE930 next-year actor count, city projects or reserves differ')
    for checkpoint in trace[8:-1]:
        expected = {**next_year, 'diplomacy': {**next_year['diplomacy'], 'modal': checkpoint['modal']}}
        protos = [row for row in checkpoint['world']['native']['units'] if row['owner'] == 1 and row['prototype_id'] == DESIGN]
        if checkpoint['world'] != expected or protos != [ready]:
            raise ProtocolError(f"Original TRACE930 renewed actor or world differs at {checkpoint['id']}")
    result = trace[-1]['world']
    native = next_year['native']
    expected = {**next_year, 'native': {**native, 'units': [fired if row['runtime_id'] == NEW_ACTOR else row for row in native['units']]},
                'selection': IDLE}
    if result != expected or states['cleared-targeting']['world_tiles'] != states['cleared-shot-failed']['world_tiles']:
        raise ProtocolError('Original TRACE930 empty second shot altered more than movement and selection')
    return {'spent_actor': spent, 'renewed_actor': ready, 'after_second_shot': fired, 'same_turn_message': ALREADY,
            'second_shot_message': FAILED, 'ordinary_turns': 1, 'cleared_tile': trace[-1]['sampled_tiles'][1]}


def capture(args, spec, directory):
    save, session, primary, production, targeting = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE930 replay')
    with ExitStack() as cleanup:
        setup, vision, reader = original.base.FactionVision(), preset.PresetVision(directory), preset.artillery.IngameMenuVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        cleanup.callback(reader.close)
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
        if loaded != targeting['load']:
            raise ProtocolError('Original TRACE930 recovery did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        published, first, trace, states = route(driver, vision, reader, production, targeting)
        initial = read_json(directory / 'load-settled.private.json')['state']
        if preset.hover.loaded_comparison(initial, primary) != production['primary_comparison']:
            raise ProtocolError('Original TRACE930 recovery copied load differs from its accepted world')
        outcome = verify(trace, states, targeting)
        for path in (save, copied):
            replay.private_source(path, original_save_hash)
        result = {'load': loaded, 'replayed_production_checkpoints': [row['id'] for row in published],
                  'replayed_targeting_checkpoints': [row['id'] for row in first], 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE930 Shard Battery recovery case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE930 recovery adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE930 recovery failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
