#!/usr/bin/env python3
"""Observe original rival design registration and a Morgan city production run."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_original_unit_design_contract as contract
from state_trace import ai_original_unit_design_win as watch
from state_trace import ai_university_social_completion_original as prior
from state_trace.schema import ALGORITHM, validate_reference_output
from ui import production_picker_locations_original as picker
from ui import workshop_trace_original as workshop
from ui.vision import VisionError


DIRECTORY = Path(__file__).resolve().parent
WINDOWS_HELPER = DIRECTORY / 'ai_original_unit_design_win.py'
original, bloom, rendering, guard = prior.original, prior.bloom, prior.rendering, prior.guard


def fingerprint():
    digest = hashlib.sha256((prior.fingerprint() + workshop.fingerprint()).encode())
    for path in (Path(__file__), WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
                 contract.PREFIX_RECORD, Path(picker.__file__), Path(picker.anchors.__file__),
                 DIRECTORY / 'ai_base_decisions_win.py', DIRECTORY / 'ai_pirate_naval_win.py'):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class DesignDriver(prior.SocialDriver):
    def __init__(self, assets, wine, directory):
        super().__init__(assets, wine, directory)
        self.seed_receipt = directory / 'rng-fixture-input.json'
        self.watches_armed = False

    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)

    def key(self, key):
        if not self.watches_armed and self.seed_receipt.is_file():
            if key != 'Enter' or read_json(self.seed_receipt).get('readback') != {'crt': 1, 'game': 1}:
                raise ProtocolError('Original design watches missed the seeded leader confirmation')
            self.arm_after_hold(0)
            self.watches_armed = True
        super().key(key)

    def finish(self):
        self.stop.touch()
        if self.process.wait(timeout=15) != 0:
            raise ProtocolError('Original design observer did not finish cleanly')
        rows = [json.loads(line) for line in self.events.read_text().splitlines()]
        if rows[:2] != [{'kind': 'started'}, {'kind': 'ready'}] or rows[-1:] != [{'kind': 'finished'}]:
            raise ProtocolError('Original design observer missed the complete debug session')
        return rows[2:-1]


def read_registry(memory):
    records = []
    for slot in range(0, workshop.PROTOTYPE_SLOTS, 8):
        start = memory.address(workshop.PROTOTYPE_TABLE + slot * workshop.PROTOTYPE_SIZE)
        block = memory.read(start, 8 * workshop.PROTOTYPE_SIZE)
        for index in range(8):
            offset = index * workshop.PROTOTYPE_SIZE
            row = watch.prototype(slot + index, block[offset:offset + workshop.PROTOTYPE_SIZE])
            if row is not None:
                records.append(row)
    return records


def read_queues(memory, raw):
    queues = []
    for city in raw['bases']:
        slot = city['runtime_id']
        address = memory.address(picker.anchors.BASES_ADDRESS + slot * picker.anchors.BASE_RECORD_BYTES)
        size, current, *waiting = struct.unpack('<11i', memory.read(address + picker.QUEUE_SIZE_OFFSET, 44))
        if not 0 <= size <= len(waiting) or current != city['project_id']:
            raise ProtocolError('Original design observer missed a stable city production queue')
        queues.append(dict(base_slot=slot, owner=city['owner'], tile=[city['x'], city['y']],
                           project=current, waiting=waiting[:size], minerals=city['raw_minerals']))
    return queues


def design_state(driver):
    raw = original.native(driver)
    memory = original.NativeMemory(driver)
    try:
        return {'registry': read_registry(memory), 'city_queues': read_queues(memory, raw)}
    finally:
        memory.close()


def capture(args, case, previous, guard_fixture, directory):
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = DesignDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.lower() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        fixture = case['input']['fixture']
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original design observer never armed before startup')
        original.timing.hold_units(driver)
        held, entry = prior.map_frame(driver, vision, directory, 2101)
        held['unit_designs'] = design_state(driver)
        staged, prepared = guard.snapshot(driver, guard.stage(driver, original.native(driver), guard_fixture))
        staged['unit_designs'] = design_state(driver)
        frames = {'held': (held, entry), 'prepared': (staged, prepared)}
        previous_tiles = None
        for turn in range(2, fixture['registry_through_turn'] + 1):
            year = 2100 + turn
            original.timing.hold_units(driver)
            bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
            driver.click(890, 584)
            bloom.capture.settled_round(driver, vision, directory, year)
            state, tiles = prior.map_frame(driver, vision, directory, year)
            state['unit_designs'] = design_state(driver)
            if year == 2103:
                state['second_round_terrain'] = rendering.contract.terrain(previous_tiles, tiles)
            frames[f'resolved-{year}'] = state, tiles
            previous_tiles = tiles
        points = []
        for spec in case['input']['checkpoints']:
            state, tiles = frames[spec['id']]
            state['terrain'] = rendering.contract.terrain(entry, tiles)
            state['university_locations'] = prior.variant.view_university(state, tiles)
            state['native_entity_locations'] = prior.locations(state, tiles)
            points.append({**spec, 'state': state})
        events = driver.finish()
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': events}, indent=2) + '\n')
        contract.check_prefix(points, previous)
        points[-1]['state']['unit_design_trace'] = contract.normalize(points, fixture, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(data).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_social_record_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output
    finally:
        if driver is not None:
            driver.close()
        observer.vision.close()
        vision.vision.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original unit design case')
    initial = fingerprint()
    case, = request['cases']
    previous, cases = read_json(contract.PREFIX_RECORD), read_json(prior.contract.CASES)
    if previous['repeat'] != 2 or previous['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original unit design case needs the exact frozen University world')
    prefix = validate_observations(previous, cases)[contract.PREFIX_CASE]['checkpoints'][:len(contract.PHASES)]
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == case['input']['fixture']['guard_first_case'])
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='original-unit-design-', dir=args.artifacts))
    metadata, output = capture(args, case, prefix, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original unit design recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original unit design capture failed: {error}', file=sys.stderr)
        raise
