#!/usr/bin/env python3
"""Record the original Pirates declining two calls after the verified naval battle."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_pirate_combat_original as battle
from state_trace import ai_pirate_parley_contract as contract
from state_trace import diplomacy_live_original as live
from state_trace.schema import ALGORITHM, validate_reference_output
from ui import hive_diplomacy_locations_original as geometry
from ui.save_load_locations_original import bounds, text
from ui.vision import VisionError


original, naval = battle.original, battle.naval


def fingerprint():
    digest = hashlib.sha256((battle.fingerprint() + geometry.fingerprint() + live.fingerprint()).encode())
    for path in (SOURCE, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_prefix(case_input):
    reference, previous, points = battle.archive.read_archive(contract.PREFIX_RECORD, battle.contract.CASES, battle.fingerprint())
    archived = previous['input']
    fixture = dict(archived['fixture'], profile=contract.PROFILE)
    actions = archived['actions'] + [dict(id=label, kind=kind) for label, kind, _ in contract.STEPS]
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original Pirates parley changed the verified naval and Commlink route')
    return reference, archived, points


def replay(driver, vision, setup_vision, directory, source, reference, expected):
    work = driver.work / 'game'
    for path in (work / 'maps').iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    data = naval.coast.coastal_ridge_map({tuple(tile) for tile in source['mineral_resource_input_sites']})
    map_sha = hashlib.sha256(data).hexdigest()
    roster_sha = naval.stage_roster(work, source['roster_substitution'])
    if (map_sha, roster_sha, driver.metadata['executable_sha256']) != (
            reference['map_sha256'], reference['roster_input_sha256'], reference['executable_sha256']):
        raise ProtocolError('Original Pirates parley changed the frozen coastal map, roster or release')
    (work / 'maps/PLANET.MP').write_bytes(data)
    raw = original.setup(driver, setup_vision, vision, directory, source['reference_rng_seed'])
    baseline = None
    for phase in battle.contract.CHECKPOINTS:
        if phase == 'prepared':
            naval.stock.prepare_round(driver, vision, directory, phase)
            original.timing.hold_units(driver)
            naval.opening.wait_turn_complete(driver, vision, directory / 'encounter-held.png')
            raw = battle.encounter.stage(driver, original.native(driver))
            driver.snapshot(directory / f'{phase}.png')
            driver.arm_after_hold(6)
        else:
            raw = naval.stock.advance_round(driver, vision, directory, phase, int(phase[-1]))
        world = naval.census(driver, raw)
        baseline = battle.settled_world(driver, raw, world, phase, vision, directory, baseline)
        old = next(point['state'] for point in expected if point['id'] == phase)
        if world != {key: value for key, value in old.items() if key != 'pirate_naval_combat'}:
            raise ProtocolError(f'Original Pirates parley changed the frozen battle world at {phase}')
    return world, baseline


def glyph(image, vision, label, box, color):
    if text(image, box, color, vision.vision) != label:
        raise VisionError(f'Original Pirates parley could not confirm {label}')
    return {'label': label, 'bounds': bounds(image, box, {color}), 'measurement': 'glyph-pixels'}


def refusal_frame(image):
    color = (73, 108, 61)
    top, = [y for y in range(248, 261) if sum(image.getpixel((x, y)) == color for x in range(168, 856)) > 600]
    cols = [x for x in range(168, 856) if image.getpixel((x, top)) == color]
    if cols != list(range(cols[0], cols[-1] + 1)):
        raise VisionError('Original refusal has a discontinuous top rail')
    left, right = cols[0] - 1, cols[-1] + 1
    ends = [next((y for y in range(top + 1, 565) if image.getpixel((x, y)) != color), None) for x in (left, right)]
    if ends[0] is None or ends[0] != ends[1] or ends[0] < 400:
        raise VisionError('Original refusal has inconsistent side rails')
    return [left, top, right + 1, ends[0]]


def parley_paint(image, vision, phase):
    if image.size != (1024, 768):
        raise VisionError('Original Pirates parley requires the unscaled Gaian viewport')
    elements = {}
    cyan = (0, 255, 255)
    contact_row = (883, 359, 976, 380)
    if phase in contract.LIST_VISIBLE:
        elements['contact'] = glyph(image, vision, '1. SVENSGAARD', contact_row, cyan)
        elements['relation-glyphs'] = {'label': 'Commlink relationship indicator',
                                        'bounds': bounds(image, (976, 359, 1020, 380), {cyan}), 'measurement': 'glyph-pixels'}
        elements['council-label'] = glyph(image, vision, 'COUNCIL', (892, 471, 1019, 492), (228, 104, 24))
    if phase in contract.REFUSALS:
        blue = (92, 124, 188)
        message = (177, 289, 848, 311)
        if 'PIRATES ARE IGNORING OUR TRANSMISSIONS' not in text(image, message, blue, vision.vision):
            raise VisionError('Original refusal did not identify ignored Pirates transmissions')
        elements.update({
            'notice-frame': {'label': 'Communications Officer notice', 'bounds': refusal_frame(image),
                             'measurement': 'painted-frame'},
            'headline': glyph(image, vision, 'COMMUNICATIONS OFFICER', (175, 259, 849, 284), blue),
            'message': {'label': 'Pirates ignoring transmissions', 'bounds': bounds(image, message, {blue}),
                        'measurement': 'glyph-pixels'},
            'ok': {'label': 'OK', 'bounds': bounds(image, (175, 457, 848, 482), {(103, 91, 181), (28, 80, 99)}),
                   'measurement': 'painted-control'},
            'ok-label': glyph(image, vision, 'OK', (490, 461, 528, 476), (0, 0, 0)),
        })
    if phase == 'returned':
        if cyan in image.crop(contact_row).getdata():
            raise VisionError('Original Pirates Commlink contact remains painted after closure')
        return battle.paint(image, vision, phase, 3)
    return battle.transport.MAP_UI.rendering.viewport(elements)


def read_commlink_geometry(driver):
    hud = {node['id']: node for node in geometry.lower.read_tree(driver, {})}
    button = hud['commlink']
    memory = original.NativeMemory(driver)
    try:
        contacts = memory.address(geometry.COMMLINK_LIST)
        hud_root = memory.address(geometry.lower.HUD_ROOT)
        council = memory.address(geometry.COUNCIL)
        if (memory.word(contacts) != memory.address(geometry.COMMLINK_LIST_CLASS)
                or memory.word(contacts + geometry.native.WIN_PARENT) != hud_root):
            raise ProtocolError('Original Pirates Commlink container changed class or HUD parent')

        def identify_contact(address, _parent, _index):
            if address == contacts:
                return 'commlink-list', 'contacts-window'
            if address == council and memory.word(address) == memory.address(geometry.lower.FLAT_BUTTON_CLASS):
                return 'council', 'flat-button'
            raise ProtocolError('Original Pirates Commlink child changed class or identity')

        contact_nodes = geometry.native.collect(memory, contacts, identify_contact)
        popup = memory.address(geometry.PORTRAIT_POPUP)
        if (memory.word(popup) != memory.address(geometry.PORTRAIT_CLASS)
                or memory.word(popup + geometry.native.WIN_PARENT) != memory.address(geometry.map_gui.MAP_ROOT)):
            raise ProtocolError('Original Pirates portrait registry changed class or map parent')
        popup_visible = bool(memory.word(popup + geometry.native.WIN_VISIBLE) & 1)
    finally:
        memory.close()
    return {'native_commlink_button': button['viewport_bounds'], 'commlink_widgets': contact_nodes,
            'portrait_popup_visible': popup_visible}


def observe(driver, vision, directory, phase, baseline):
    frame = directory / f'{phase}.png'
    previous, error = None, None
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        dip = live.native_diplomacy(driver)
        showing = int(phase in contract.REFUSALS)
        try:
            if (dip['modal'], dip['session'], dip['peer_slot']) != (showing, showing, 7):
                raise VisionError('Original Pirates parley has not reached the observed modal and peer state')
            native_geometry = read_commlink_geometry(driver)
            with vision.Image.open(frame) as shot:
                paint = parley_paint(shot.convert('RGB'), vision, phase)
            visible = 'contact' in paint['elements']
            raw = original.native(driver)
            world = naval.census(driver, raw)
            tiles = naval.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
            sites = {tuple(xy) for xy in battle.contract.SITES.values()}
            projection = [row if tuple(row[1:3]) in sites else row[:4] + [None] + row[5:] for row in tiles]
            index = {tuple(row[1:3]): row for row in tiles}
            world.update(terrain=battle.contract.census.terrain(baseline, projection),
                         encounter_tiles={key: index[tuple(xy)] for key, xy in battle.contract.SITES.items()},
                         native_entity_locations=battle.spatial.locations(world, tiles), native_camera=battle.camera_position(driver),
                         diplomacy=dip, treasuries=battle.economy.read_maintenance_state(driver, world)['treasuries'],
                         parley_ui={'paint': paint, 'contact_list_visible': visible, 'native_geometry': native_geometry})
            if world == previous:
                (directory / f'{phase}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
                return world
            previous = world
        except (VisionError, ValueError) as failure:
            previous, error = None, failure
        time.sleep(.25)
    raise ProtocolError(f'Original Pirates parley did not settle at {phase}: {error}')


def click_target(prior, label, kind, point):
    ui = prior['parley_ui']
    if kind in ('open-original-commlink', 'close-original-commlink'):
        box = ui['native_geometry']['native_commlink_button']
    else:
        element = 'contact' if kind == 'hail-original-svensgaard' else 'ok'
        box = ui['paint']['elements'][element]['bounds']
    if not (box[0] <= point[0] < box[2] and box[1] <= point[1] < box[3]):
        raise ProtocolError(f'Original Pirates click is outside the verified geometry at {label}')


def capture(args, case, directory):
    reference, archived, expected = read_prefix(case['input'])
    with ExitStack() as close:
        setup, vision = original.base.FactionVision(), naval.pods.ColonyVision()
        close.callback(setup.vision.close)
        close.callback(vision.vision.close)
        driver = battle.NavalCombatDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        state, baseline = replay(driver, vision, setup, directory, archived['fixture'], reference, expected)
        # Compare new modal worlds against the original postbattle copy of the full terrain projection.
        baseline = battle.contract.census.recover_terrain(baseline, state['terrain'])
        state['terrain'] = battle.contract.census.terrain(baseline, baseline)
        state['parley_ui'] = {'paint': state['presentation'], 'contact_list_visible': False,
                              'native_geometry': read_commlink_geometry(driver)}
        first = contract.POST_BATTLE
        points = [dict(id=first, after_action=first, state=state)]
        for label, kind, point in contract.STEPS:
            click_target(points[-1]['state'], label, kind, point)
            driver.click(*point)
            current = observe(driver, vision, directory, label, baseline)
            points.append(dict(id=label, after_action=label, state=current))
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        events = driver.finish()
        if events != expected[-1]['state']['pirate_naval_combat']['events']:
            raise ProtocolError('Original Pirates parley changed the frozen naval combat sequence')
        points[-1]['state']['pirate_commlink_refusal'] = contract.normalize(points, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        metadata = dict(driver.metadata, map_sha256=reference['map_sha256'], roster_input_sha256=reference['roster_input_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Pirates parley case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Pirates parley recorder changed during recording')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Pirates parley capture failed: {error}', file=sys.stderr)
        raise
