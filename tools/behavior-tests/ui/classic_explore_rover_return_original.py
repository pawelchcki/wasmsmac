#!/usr/bin/env python3
"""Measure original Classic Rover movement on the turn after a Unity Pod discovery."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_monolith_original as monolith
from ui import classic_facility_sale_reset_original as year_reset
from ui import classic_map_camera_original as camera
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-explore-rover-return.json'
MONOLITH = UI / 'observations/smac-gog-classic-explore-monolith.json'
explore = monolith.explore
CLASSIC, native, startup = explore.CLASSIC, explore.native, explore.startup
Paint, hud, editor = explore.Paint, explore.hud, explore.group.editor
ROVER_SLOT = 6
SOUTH = (28, 20)
TRACKED = (explore.ORIGIN, (26, 18), (27, 17), explore.TARGET, SOUTH)


def fingerprint():
    digest = sha256((monolith.fingerprint() + year_reset.fingerprint() + camera.fingerprint()).encode())
    for path in (Path(__file__), CASES, MONOLITH):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def archived_trace(path, suite):
    output, = validate_observations(read_json(path), suite).values()
    return output['trace']


def click(driver, locations, identity):
    entry, = (element for element in locations['elements'] if element['id'] == identity)
    point = explore.vehicle.stock.center(entry['bounds'])
    driver.click(*point)
    return list(point)


def incoming(image, ocr, close_selected, energy):
    p = Paint(image, ocr)
    p.frame('call', 'Incoming Gaian communication', (142, 66, 658, 367), colors={editor.OUTLINE})
    p.text('caller', 'COMMUNICATIONS OFFICER', (274, 72, 527, 94), parent='call')
    p.frame('portrait', 'Gaian caller portrait pane', (148, 96, 283, 263), 'call', {editor.OUTLINE})
    p.frame('body', 'Incoming message', (283, 99, 651, 146), 'call', {editor.OUTLINE})
    p.lines('Incoming channel', (285, 100, 638, 139), 2, 'body', {0: 'LADY DEIRDRE OF THE GAIANS ON CHANNEL 6'})
    for index, (key, label, top, right) in enumerate((
        ('yes', 'YES, SWITCH TO MAIN VIEWSCREEN.', 265, 466),
        ('close', 'NO, CLOSE THE CHANNEL.', 287, 410),
        ('profile', 'DISPLAY FACTION LEADER PROFILE.', 309, 457),
    )):
        p.option(key, label, (151, top, 647, top + 23), index == int(close_selected), 'call', label_right=right)
    p.button('ok', 'OK', (149, 335, 649, 363), 'call')
    year_reset.campaign(p, 2170, energy)
    return {**p.location(), 'channel': 6, 'selected': 'close' if close_selected else 'yes'}


def hostility(image, ocr, energy):
    p = Paint(image, ocr)
    p.frame('notice', 'Gaian hostility notice', (144, 86, 655, 314), colors={editor.OUTLINE})
    p.text('title', 'GAIANS - OBSTINATE', (302, 91, 493, 114), parent='notice')
    p.frame('portrait', 'Gaian portrait pane', (148, 116, 284, 282), 'notice', {editor.OUTLINE})
    p.frame('body', 'Gaian message pane', (283, 117, 653, 199), 'notice', {editor.OUTLINE})
    p.lines('Gaian message', (284, 121, 643, 195), 4, 'body',
            {0: 'NOTHING PERSONAL', 1: 'CRUSH YOUR', 2: 'PLEASURE FROM'})
    p.button('ok', 'OK', (149, 285, 649, 313), 'notice')
    year_reset.campaign(p, 2170, energy)
    return p.location()


def guide(image, ocr, zone, energy):
    p = Paint(image, ocr)
    top = 358 if zone else 475
    p.frame('guide', 'Zone of Control guide' if zone else 'First-contact guide', (7, top, 445, 593))
    p.frame('guide-body', 'Guide message pane', (17, top + 15, 433, 553), 'guide')
    fragments = {2: 'ZONE OF CONTROL'} if zone else {0: 'LADY DEIRDRE OF THE GAIANS'}
    p.lines('Guide', (22, 378 if zone else 496, 430, 551), 9 if zone else 3, 'guide-body', fragments)
    p.button('close', 'CLOSE', (21, 553, 427, 582), 'guide')
    p.add('guide-pointer', 'line', 'Guide connector above the panel', (213, 295, 397, top),
          {(116, 192, 160)}, 'painted-connector', 'guide')
    year_reset.campaign(p, 2170, energy)
    return p.location()


def current_rover(image, ocr, pose, energy, is_monolith, spent=0):
    p = Paint(image, ocr)
    year_reset.campaign(p, 2170, energy)
    for identity, label, bounds in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('occupants', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(identity, label, bounds, colors={hud.GREEN_OUTLINE})
    p.text('unit', 'UNITY ROVER', (34, 469, 109, 486), hud.GREEN_TEXT, 'unit-pane')
    p.text('home', 'IRONHOLM', (11, 505, 84, 516), hud.GREEN_TEXT, 'unit-pane',
           alternates=('LRONHOLM', 'LRONHELM'))
    p.text('movement', f'MOVES: {2 - spent // 3}', (11, 517, 89, 528), hud.GREEN_TEXT, 'unit-pane')
    p.text('orders', 'NO ORDERS', (10, 527, 128, 542), hud.GREEN_TEXT, 'unit-pane')
    xy = explore.group.paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True)
    accepted_xy = {f'{pose[0]},{pose[1]}'}
    if pose == SOUTH:
        accepted_xy.add('28,2C')
    if xy not in accepted_xy:
        raise VisionError(f'Original Classic Rover tile reads {xy!r}')
    p.text('tile', f'({pose[0]},{pose[1]})', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    if is_monolith and pose == explore.TARGET:
        p.text('monolith', 'MONOLITH', (140, 478, 212, 490), hud.GREEN_TEXT, 'tile-pane',
               alternates=('MONCLITH', 'MENCLITH'))
    box = (397, 229, 472, 276) if pose == SOUTH else (397, 182, 472, 226)
    p.add('rover-map-markings', 'image', 'Rover map sprite markings', box, {explore.SPRITE_WHITE}, 'painted-unit')
    p.add('selected-card', 'selection', 'Selected Rover card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'occupants', selected=True)
    return p.location()


def opening(driver, ocr, folder, initial, is_monolith):
    supplies_suite = read_json(explore.CASES)
    supplies, = supplies_suite['cases']
    supplies_trace = archived_trace(monolith.PREFIX, supplies_suite)
    if is_monolith:
        suite = read_json(monolith.CASES)
        case, = suite['cases']
        reference = archived_trace(MONOLITH, suite)
        _, observed, _ = monolith.route(driver, ocr, folder, initial, case['input'], supplies_trace[:4])
        count = len(observed) + 4
    else:
        case = supplies
        reference = supplies_trace
        observed, _ = explore.route(driver, ocr, folder, initial, case['input'])
        count = len(observed)
    if canonical(observed) != canonical(reference):
        raise ProtocolError('Original Rover opening differs from the frozen route')
    return {'case': case['id'], 'matched_checkpoints': count}, observed[-1]['world']


def rover_memory(memory):
    return memory.image(native.UNIT_TABLE + ROVER_SLOT * native.UNIT_STRIDE, native.UNIT_STRIDE)


def checkpoint(driver, memory, ocr, folder, phase, reader, *args, point=None, control=None):
    locations = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
    world = CLASSIC.saved.scenario.state(driver)
    if [row['slot'] for row in world['players']] != list(range(1, 8)):
        raise ProtocolError(f'Original Rover route lost a native faction slot at {phase}')
    paths, tiles = explore.travel.native_observe(driver, world, TRACKED)
    raw = rover_memory(memory)
    status_word, = struct.unpack_from('<I', raw, 4)
    row = {'id': phase, 'locations': locations, 'world': world, 'waypoints': paths, 'tiles': tiles,
           'tile_fields': monolith.tile_fields(driver), 'camera': camera.read_camera(memory),
           'rover_status_raw_at_4': status_word, 'rover_raw_byte_39': raw[39]}
    if point is not None:
        row['input_viewport_point'] = point
    if control is not None:
        row['control'] = control
    return row


def rover_at(row, point, spent):
    rover, = (unit for unit in row['world']['units'] if unit['slot'] == ROVER_SLOT)
    actual = (rover['prototype_name'], rover['owner'], rover['home_slot'], rover['x'], rover['y'],
              rover['moves_spent'], rover['damage'], rover['order'])
    if actual != ('Unity Rover', 5, 2, *point, spent, 0, 0):
        raise ProtocolError(f'Original Ironholm Rover at {row["id"]} reads {actual!r}')


def observe(driver, memory, ocr, folder, spec, is_monolith, initial):
    trace = []
    energy = 91 if is_monolith else 241

    def record(phase, reader, *args, point=None, control=None):
        row = checkpoint(driver, memory, ocr, folder, phase, reader, *args, point=point, control=control)
        trace.append(row)
        return row['locations']

    before = record('rover-before-year', year_reset.map_view, 2169, energy, True)
    warning = record('end-turn-warning', year_reset.warning, False, energy,
                     point=click(driver, before, 'turn-complete'))
    confirmed = record('end-turn-focused', year_reset.warning, True, energy, point=click(driver, warning, 'yes'))
    for row in trace:
        if row['world'] != initial:
            raise ProtocolError(f'Original End Turn control changed the world early at {row["id"]}')
        rover_at(row, explore.TARGET, 6)

    seed = spec['rng_seed_before_end_turn']
    receipt_folder = folder / 'turn-seed'
    receipt_folder.mkdir(mode=0o700)
    seed_readback = explore.travel.seed_before_turn(driver, receipt_folder, seed)
    call = record('incoming-gaian-channel', incoming, False, energy, point=click(driver, confirmed, 'ok'))
    closed = record('close-channel-focused', incoming, True, energy, point=click(driver, call, 'close'))
    hostile = record('gaian-hostility', hostility, energy, point=click(driver, closed, 'ok'))
    for row in trace[-3:]:
        if row['world'] != trace[-3]['world']:
            raise ProtocolError(f'Original human world changed during pending Gaian dialogs at {row["id"]}')
        rover_at(row, explore.TARGET, 6)

    energy += 1
    tutorial = record('first-contact-guide', guide, False, energy, point=click(driver, hostile, 'ok'))
    rover_at(trace[-1], explore.TARGET, 0)
    settled = record('first-contact-dismissed', current_rover, explore.TARGET, energy, is_monolith,
                     point=click(driver, tutorial, 'close'))
    x, y = spec['rover_reselect_point']
    sprite, = (part for part in settled['elements'] if part['id'] == 'rover-map-markings')
    left, top, right, bottom = sprite['bounds']
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError('Original next-year Rover click misses the measured map sprite')
    driver.click(x, y)
    record('unspent-rover-selected', current_rover, explore.TARGET, energy, is_monolith, point=[x, y])
    rover_at(trace[-1], explore.TARGET, 0)

    explore.vehicle.key(driver, 'KP_Left')
    blocked = record('western-move-blocked', guide, True, energy, control='KP_Left')
    prior, attempt = trace[-2:]
    if attempt['world'] != prior['world']:
        raise ProtocolError('Original blocked Rover move changes the guarded world')
    if (prior['rover_status_raw_at_4'], attempt['rover_status_raw_at_4']) != (0x04010000, 0x04010004):
        raise ProtocolError('Original blocked Rover move lacks the measured raw status transition')
    rover_at(attempt, explore.TARGET, 0)
    record('zone-guide-dismissed', current_rover, explore.TARGET, energy, is_monolith,
           point=click(driver, blocked, 'close'))

    explore.vehicle.key(driver, 'KP_Down')
    record('rover-moves-south', current_rover, SOUTH, energy, is_monolith, 3, control='KP_Down')
    rover_at(trace[-1], SOUTH, 3)

    def returned_map(image, vision):
        raw = rover_memory(memory)
        if struct.unpack_from('<hh', raw) != explore.TARGET or raw[40] != 6:
            raise VisionError('Original Rover has not returned to the starting tile')
        return year_reset.map_view(image, vision, 2170, energy)

    explore.vehicle.key(driver, 'KP_Up')
    record('rover-returns-north', returned_map, control='KP_Up')
    rover_at(trace[-1], explore.TARGET, 6)
    return trace, {'seed': seed, 'readback': seed_readback}


def capture(args, folder, spec):
    if spec['viewport'] != list(startup.SIZE):
        raise ProtocolError('Expected the original physical 800×600 viewport')
    source, compact = folder / 'source', folder / 'compact'
    source.mkdir()
    compact.mkdir()
    supplies, = read_json(explore.CASES)['cases']
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, source, supplies['input'])
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        path = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if path.exists():
            raise ProtocolError('Original Rover return save destination already exists')
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, path)
        startup.load_conquer(driver, ocr, compact)
        is_monolith = spec['outcome'] == 'monolith'
        prefix, initial = opening(driver, ocr, compact, stages[-1]['world'], is_monolith)
        memory = close.enter_context(closing(native.ClassicMemory(driver)))
        trace, fixture = observe(driver, memory, ocr, compact, spec, is_monolith, initial)
        if path.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Rover return changed the private original save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
                      'source': prefix, 'rng_fixture': fixture, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Rover return cases')
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in cases['cases']:
        folder = Path(tempfile.mkdtemp(prefix='classic-rover-return-800-', dir=args.artifacts))
        metadata, result = capture(args, folder, case['input'])
        (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
        rows.append({'id': case['id'], 'status': 'ok', 'output': result})
    if fingerprint() != before:
        raise ProtocolError('Original Rover return recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before), rows)


if __name__ == '__main__':
    main()
