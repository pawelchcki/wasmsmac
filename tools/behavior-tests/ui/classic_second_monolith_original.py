#!/usr/bin/env python3
"""Trace two original Rover visits under the recorded Monolith preference states."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_monolith_automation_original as automation
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-second-monolith.json'
AUTOMATION = UI / 'observations/smac-gog-classic-monolith-automation.json'
decisions, rover, edit = automation.decisions, automation.rover, automation.edit
CLASSIC, startup, native = decisions.CLASSIC, decisions.startup, decisions.native
SECOND = 2
TARGET = (28, 18)


def fingerprint():
    digest = sha256(automation.fingerprint().encode())
    for path in (Path(__file__), CASES, AUTOMATION, automation.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def second_rover(image, ocr, pose, remaining):
    p = decisions.Paint(image, ocr)
    p.frame('unit-pane', 'Selected unit pane', (4, 400, 138, 596), colors={rover.hud.GREEN_OUTLINE})
    p.frame('tile-pane', 'Selected map tile pane', (138, 400, 242, 533), colors={rover.hud.GREEN_OUTLINE})
    p.frame('occupants', 'Selected tile occupants', (138, 533, 546, 597), colors={rover.hud.GREEN_OUTLINE})
    for key, label, box in (
        ('unit', 'UNITY ROVER', (34, 468, 109, 486)),
        ('home', 'BUNKER 118', (11, 505, 84, 516)),
        ('movement', f'MOVES: {remaining}', (11, 517, 89, 528)),
        ('order', 'NO ORDERS', (11, 527, 99, 540)),
    ):
        p.text(key, label, box, rover.hud.GREEN_TEXT, 'unit-pane')
    xy = edit.paint.text(image, (197, 511, 229, 529), rover.hud.GREEN_TEXT, ocr, compact=True)
    accepted = {f'{pose[0]},{pose[1]}'}
    if pose == (28, 20):
        accepted.add('28,2C')
    if xy not in accepted:
        raise VisionError(f'Original Bunker Rover tile reads {xy!r}')
    p.text('tile', f'({pose[0]},{pose[1]})', (183, 510, 239, 529), rover.hud.GREEN_TEXT, 'tile-pane', verify=False)
    p.add('rover-card', 'selection', 'Selected Bunker Rover card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'occupants', selected=True)
    p.add('card-text-markings', 'image', 'Bunker Rover card markings', (160, 573, 201, 587),
          {rover.explore.SPRITE_WHITE}, 'painted-glyphs', 'rover-card')
    decisions.campaign(p, 2170, 92)
    return p.location()


def observe(driver, memory, ocr, folder, spec, opening):
    trace = []

    def record(phase, reader, *parameters, point=None, control=None, pose, spent, upgraded=False):
        row = rover.checkpoint(driver, memory, ocr, folder, phase, reader, *parameters, point=point, control=control)
        actor, = (unit for unit in row['world']['units'] if unit['slot'] == SECOND)
        first, = (unit for unit in row['world']['units'] if unit['slot'] == rover.ROVER_SLOT)
        raw = memory.image(native.UNIT_TABLE + SECOND * native.UNIT_STRIDE, native.UNIT_STRIDE)
        measured = (actor['owner'], actor['design'], actor['home_slot'], actor['x'], actor['y'], actor['damage'],
                    actor['moves_spent'], raw[5], raw[36])
        if measured != (5, 11, 3, *pose, 0, spent, int(upgraded), 3 if upgraded else 2):
            raise ProtocolError(f'Original second Rover native state differs at {phase}: {measured!r}')
        if (first['x'], first['y'], first['damage'], first['moves_spent']) != (*TARGET, 0, 6):
            raise ProtocolError(f'Original first Rover changed during the second visit at {phase}')
        if canonical(row['world']['players']) != canonical(opening['world']['players']):
            raise ProtocolError(f'Original second visit changed the faction actor roster at {phase}')
        row['second_rover_fields'] = {'slot': SECOND, 'tile_xy': list(pose), 'byte_at_5': raw[5],
                                      'byte_at_36': raw[36], 'word_at_48': struct.unpack_from('<H', raw, 48)[0]}
        trace.append(row)
        return row['locations']

    point = spec['second_rover_point']
    if opening['camera']['target_tile_xy'] != [28, 20]:
        raise ProtocolError('Original second Rover selection camera differs from the measured input fixture')
    driver.click(*point)
    record('second-rover-selected', second_rover, (28, 22), 2, point=point, pose=(28, 22), spent=0)
    edit.key(driver, 'KP_Up')
    record('second-rover-south', second_rover, (28, 20), 1, control='KP_Up', pose=(28, 20), spent=3)

    rng = rover.explore.travel.seed_before_turn
    seed = folder / 'second-entry-seed'
    seed.mkdir()
    entry = rng(driver, seed, spec['rng_seed'])
    edit.key(driver, 'KP_Up')
    if spec['choice'] == 'always':
        record('second-automatic-map', decisions.returned_map, control='KP_Up', pose=TARGET, spent=6, upgraded=True)
        return trace, {'entry': entry}

    default = record('second-manual-choice', decisions.choices, 'leave', control='KP_Up', pose=TARGET, spent=6)
    focused = record('second-investigate-focused', decisions.choices, 'investigate',
                     point=rover.click(driver, default, 'investigate'), pose=TARGET, spent=6)
    seed = folder / 'second-confirmation-seed'
    seed.mkdir()
    confirmation = rng(driver, seed, spec['rng_seed'])
    result = record('second-manual-result', decisions.investigation_result, point=rover.click(driver, focused, 'ok'),
                    pose=TARGET, spent=6, upgraded=True)
    record('second-manual-map', decisions.returned_map, point=rover.click(driver, result, 'ok'),
           pose=TARGET, spent=6, upgraded=True)
    return trace, {'entry': entry, 'confirmation': confirmation}


def capture(args, folder, spec, source, decision, movement):
    if spec['viewport'] != list(startup.SIZE):
        raise ProtocolError('Expected the original physical 800×600 viewport')
    setup_folder, compact = folder / 'source', folder / 'compact'
    setup_folder.mkdir()
    compact.mkdir()
    setup, = read_json(rover.explore.CASES)['cases']
    with ExitStack() as cleanup:
        ocr = cleanup.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, setup_folder, setup['input'])
        driver = cleanup.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        path = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if path.exists():
            raise ProtocolError('Original second Monolith save already exists')
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, path)
        startup.load_conquer(driver, ocr, compact)
        rover.opening(driver, ocr, compact, stages[-1]['world'], True)
        memory = cleanup.enter_context(closing(native.ClassicMemory(driver)))
        decisions.match_opening(driver, memory, ocr, compact, movement)
        editor_count, initial = automation.frozen_fixture(driver, memory, ocr, compact, decision)
        parent = {'choice': spec['choice'], 'rng_seed_before_choice': spec['rng_seed']}
        matched, _ = automation.observe(driver, memory, ocr, compact, parent, initial)
        if canonical(matched) != canonical(source['trace']):
            raise ProtocolError('Original second visit differs from the full frozen preference prefix')
        trace, seeds = observe(driver, memory, ocr, compact, spec, matched[-1])
        if path.read_bytes() != save.read_bytes():
            raise ProtocolError('Original second visit changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': rover.explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
        'source': {'choice': spec['choice'], 'matched_automation_checkpoints': len(matched),
                   'matched_editor_checkpoints': editor_count, 'matched_movement_checkpoints': 12},
        'choice': spec['choice'], 'rng_fixture': {'seed': spec['rng_seed'], 'readback': seeds}, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected the declared original second Monolith cases')
    observed = validate_observations(read_json(AUTOMATION), read_json(automation.CASES))
    sources = {case['choice']: case for case in observed.values()}
    fixtures = validate_observations(read_json(automation.DECISIONS), read_json(decisions.CASES))
    movements = validate_observations(read_json(decisions.ROUTE), read_json(rover.CASES))
    args.artifacts.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    records = []
    for case in suite['cases']:
        folder = Path(tempfile.mkdtemp(prefix='classic-second-monolith-800-', dir=args.artifacts))
        spec = case['input']
        metadata, result = capture(args, folder, spec, sources[spec['choice']], fixtures[automation.DECISION_CASE],
                                   movements[decisions.ROUTE_ID])
        (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
        records.append({'id': case['id'], 'status': 'ok', 'output': result})
    if fingerprint() != before:
        raise ProtocolError('Original second Monolith recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before), records)


if __name__ == '__main__':
    main()
