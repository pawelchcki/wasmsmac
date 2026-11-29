#!/usr/bin/env python3
"""Record the original Hive Needlejet return on a matched adjacent launch."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_needlejet_loss_original as loss
from state_trace import ai_hive_needlejet_return_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError

WINDOWS_HELPER = SOURCE.with_name('ai_hive_needlejet_return_win.py')
prior, original, pods = loss.prior, loss.ORIGINAL, loss.pods
NEAR = contract.NEAR


def stage(driver, raw, design):
    if (raw['turn'], len(raw['units']), len(raw['bases'])) != (1, 8, 7) or design != prior.contract.DESIGN:
        raise ProtocolError('Original near Needlejet is outside the known opening or design')
    for slot, owner, tile in ((0, 1, (21, 67)), (1, 2, (1, 3)), (2, 2, (1, 3))):
        unit = raw['units'][slot]
        if (unit['runtime_id'], unit['owner'], unit['prototype_id'], unit['x'], unit['y']) != (slot, owner, 2, *tile):
            raise ProtocolError('Original near Needlejet changed the known opening actor identity')
    expected = deepcopy(raw)
    expected['units'][2].update(x=NEAR[0], y=NEAR[1], prototype_id=design['id'], prototype_name=design['name'])
    old = prior.LIVE.native_diplomacy(driver)
    unmodified = prior.LOCATIONS.tiles_at_checkpoint(driver, raw['map'])['tiles']
    expected_tiles = deepcopy(unmodified)
    memory = original.NativeMemory(driver)
    process = Path(memory.file.name).parent
    pid = int(process.name)
    try:
        map_base = memory.image_word(prior.LOCATIONS.MAP_TILE_POINTER)
        columns = raw['map']['width'] // 2

        def tile(point):
            x, y = point
            return map_base + prior.LOCATIONS.MAP_RECORD_BYTES * (y * columns + x // 2)

        with Path(memory.file.name).open('r+b', buffering=0) as writer:
            os.kill(pid, signal.SIGSTOP)
            try:
                prior.air.placement.wait_private_stop(process)

                def put(address, data):
                    if os.pwrite(writer.fileno(), data, address) != len(data) or memory.read(address, len(data)) != data:
                        raise ProtocolError('Original near Needlejet declared input failed readback')

                native_near = tile(NEAR)
                row = memory.read(native_near, prior.LOCATIONS.MAP_RECORD_BYTES)
                if (row[0] >> 5, row[7], row[8] & 3, row[4]) != (3, 2, 0, 4):
                    raise ProtocolError('Original near Needlejet launch tile is outside available Hive-visible land')
                put(native_near + 8, struct.pack('<I', memory.word(native_near + 8) | prior.LOCATIONS.VEHICLE_PRESENT))
                put(native_near + 2, bytes([(row[2] & 0xf0) | 2]))
                place = memory.address(prior.UNITS.UNIT_TABLE + 2 * prior.UNITS.UNIT_STRIDE)
                put(place, struct.pack('<hh', *NEAR))
                put(place + 10, struct.pack('<h', design['id']))
                for label in prior.contract.KNOWN_SITES:
                    flag = tile(prior.contract.SITES[label]) + 4
                    if memory.read(flag, 1) != b'\x02':
                        raise ProtocolError('Original near Needlejet changed earlier Gaian/Hive visibility input')
                    put(flag, b'\x06')
                city_visibility = memory.address(prior.UNITS.BASE_TABLE) + prior.MAPS.BASE_VISIBILITY
                scout_visibility = memory.address(prior.UNITS.UNIT_TABLE) + prior.air.ACTOR_VISIBILITY_BYTE
                if (memory.read(city_visibility, 1), memory.read(scout_visibility, 1)) != (b'\x02', b'\x00'):
                    raise ProtocolError('Original near Needlejet changed the earlier opening visibility marks')
                put(city_visibility, b'\x06')
                put(scout_visibility, b'\x04')
            finally:
                os.kill(pid, signal.SIGCONT)
    finally:
        memory.close()
    pairs = ((1, 2), (2, 1))
    prior.LIVE.stage_contact(driver, [{'from': own, 'to': peer, 'prior_status': 0, 'initial_status': 24} for own, peer in pairs])
    for own, peer in pairs:
        old['relationships'][f'player:{own}']['status'][peer] = 24
    lookup = {tuple(row[1:3]): row for row in expected_tiles}
    for label in prior.contract.KNOWN_SITES:
        lookup[tuple(prior.contract.SITES[label])][6] = 6
    launch = lookup[tuple(NEAR)]
    launch[8] = (launch[8] & 0xf0) | 2
    launch[9] |= 2
    if (original.native(driver) != expected or prior.LIVE.native_diplomacy(driver) != old
            or prior.LOCATIONS.tiles_at_checkpoint(driver, raw['map'])['tiles'] != expected_tiles):
        raise ProtocolError('Original near Needlejet changed another actor, tile or relationship')
    return 2


def fingerprint():
    digest = hashlib.sha256(loss.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.FAR_FIRST, contract.FAR_LOSS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class CapitalReturnDriver(loss.NeedlejetLossDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def reference(path, cases, adapter):
    saved = read_json(path)
    specs = read_json(cases)
    case, = specs['cases']
    if saved['repeat'] != 2 or saved['reference']['adapter_sha256'] != adapter():
        raise ProtocolError('Original Needlejet return requires the immutable far-launch references')
    return saved['reference'], validate_observations(saved, specs)[case['id']]['checkpoints']


def observe_capital_hold(driver, vision, directory, baseline):
    raw = pods.stock.advance_round(driver, vision, directory, 'capital-hold', 3)
    diplomacy = prior.LIVE.native_diplomacy(driver)
    if diplomacy['modal'] or diplomacy['session']:
        raise ProtocolError('Original Needlejet return has not settled on the map by MY2103')
    frame = directory / 'capital-hold-paint.png'
    driver.snapshot(frame)
    with vision.Image.open(frame) as image:
        paint = prior.air.map_ui.paint(image.convert('RGB'), vision, 2103)
    state = prior.snapshot(driver, raw, diplomacy)
    state['presentation'] = {'paint': paint, 'native': prior.air.combat_ui.native_presentation(driver)}
    return loss.world(driver, raw, state, baseline)[0]


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    far_first, opening = reference(contract.FAR_FIRST, prior.contract.CASES, prior.fingerprint)
    far_loss, ending = reference(contract.FAR_LOSS, loss.contract.CASES, loss.fingerprint)
    with ExitStack() as close:
        roster = original.base.FactionVision()
        close.callback(roster.vision.close)
        vision = pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = CapitalReturnDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        map_data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(map_data)
        map_sha = hashlib.sha256(map_data).hexdigest()
        source = prior.scenario_source(game, fixture['source_bonus'])
        keys = ('map_sha256', 'hive_source_sha256', 'executable_sha256')
        match = (map_sha, source, driver.metadata['executable_sha256'])
        if any(tuple(ref[key] for key in keys) != match for ref in (far_first, far_loss)):
            raise ProtocolError('Original Needlejet return changed the frozen executable, map or faction source')
        original.setup(driver, roster, vision, directory, fixture['reference_rng_seed'])
        original.base.raw_key(driver, 'KP_Right')
        original.timing.hold_units(driver)
        prior.air.COMBAT.opening.wait_turn_complete(driver, vision, directory / 'turn-ready.png')
        raw, held = prior.observe(driver, vision, directory, 'held')
        if held != opening[0]['state']:
            raise ProtocolError('Original Needlejet return changed the untouched held checkpoint')
        entry, baseline = loss.world(driver, raw, held)
        slot = stage(driver, raw, held['design'])
        raw, staged = prior.observe(driver, vision, directory, 'prepared')
        ready, _ = loss.world(driver, raw, staged, baseline)
        driver.arm_after_hold(slot)
        driver.click(*prior.contract.TURN_CONTROL)
        raw, first = prior.observe(driver, vision, directory, 'settled')
        returned, _ = loss.world(driver, raw, first, baseline)
        hold = observe_capital_hold(driver, vision, directory, baseline)
        events = driver.finish()
        states = (entry, ready, returned, hold)
        points = [dict(spec, state=world) for spec, world in zip(case['input']['checkpoints'], states, strict=True)]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=events), indent=2) + '\n')
        hold['needlejet_return'] = contract.normalize(points, fixture, events, opening, ending)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, hive_source_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        far_first_sha256=hashlib.sha256(contract.FAR_FIRST.read_bytes()).hexdigest(),
                        far_loss_sha256=hashlib.sha256(contract.FAR_LOSS.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Hive Needlejet return case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Needlejet return recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Needlejet return capture failed: {error}', file=sys.stderr)
        raise
