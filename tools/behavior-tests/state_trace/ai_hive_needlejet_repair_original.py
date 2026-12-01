#!/usr/bin/env python3
"""Record the original rival Needlejet's damage recovery at its capital."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_needlejet_repair_contract as contract
from state_trace import ai_hive_needlejet_return_original as near
from state_trace.schema import ALGORITHM, validate_reference_output


WINDOWS_HELPER = SOURCE.with_name('ai_hive_needlejet_repair_win.py')
prior, loss, original, pods = near.prior, near.loss, near.original, near.pods
DAMAGE_OFFSET = 16


def fingerprint():
    digest = hashlib.sha256(near.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
                 contract.PREFIX_RECORD, Path(contract.census.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class AircraftRepairDriver(near.CapitalReturnDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def read_prefix():
    return near.reference(contract.PREFIX_RECORD, near.contract.CASES, near.fingerprint)


def stage_damage(driver, raw, receipt):
    actor = raw['units'][contract.SLOT]
    if ((raw['turn'], actor['runtime_id'], actor['owner'], actor['prototype_id'], [actor['x'], actor['y']], actor['damage'])
            != (2, contract.SLOT, 2, 128, contract.CAPITAL, 0)):
        raise ProtocolError('Original aircraft damage fixture requires the known healthy arrival')
    memory = original.NativeMemory(driver)
    process = Path(memory.file.name).parent
    pid = int(process.name)
    try:
        address = memory.address(prior.UNITS.UNIT_TABLE + contract.SLOT * prior.UNITS.UNIT_STRIDE)
        with Path(memory.file.name).open('r+b', buffering=0) as writer:
            os.kill(pid, signal.SIGSTOP)
            try:
                prior.air.placement.wait_private_stop(process)
                before = memory.read(address, prior.UNITS.UNIT_STRIDE)
                damage = bytes([contract.DAMAGE])
                if before[DAMAGE_OFFSET] != 0 or os.pwrite(writer.fileno(), damage, address + DAMAGE_OFFSET) != 1:
                    raise ProtocolError('Original aircraft damage write did not target the declared healthy byte')
                after = memory.read(address, prior.UNITS.UNIT_STRIDE)
                if after != before[:DAMAGE_OFFSET] + damage + before[DAMAGE_OFFSET + 1:]:
                    raise ProtocolError('Original aircraft damage input changed a second native actor byte')
            finally:
                os.kill(pid, signal.SIGCONT)
    finally:
        memory.close()
    modified = deepcopy(raw)
    modified['units'][contract.SLOT]['damage'] = contract.DAMAGE
    native = original.native(driver)
    if native != modified:
        raise ProtocolError('Original aircraft damage input changed a second watched world field')
    receipt.write_text(json.dumps({'slot': contract.SLOT, 'tile': contract.CAPITAL,
                                   'damage_before': before[DAMAGE_OFFSET], 'damage_after': after[DAMAGE_OFFSET]}) + '\n')
    return native


def observe(driver, raw, vision, directory, baseline, phase):
    frame = directory / f'{phase}.png'
    driver.snapshot(frame)
    with vision.Image.open(frame) as shot:
        paint = prior.air.map_ui.paint(shot.convert('RGB'), vision, 2100 + raw['turn'])
    diplomacy = prior.LIVE.native_diplomacy(driver)
    if diplomacy['modal'] or diplomacy['session']:
        raise ProtocolError('Original aircraft repair requires the settled Gaian map')
    live = prior.snapshot(driver, raw, diplomacy)
    live['presentation'] = {'paint': paint, 'native': prior.air.combat_ui.native_presentation(driver)}
    world, tiles = loss.world(driver, raw, live, baseline)
    if original.native(driver) != raw:
        raise ProtocolError('Original aircraft repair changed during its settled snapshot')
    (directory / f'{phase}.native.private.json').write_text(json.dumps(raw, indent=2) + '\n')
    (directory / f'{phase}.terrain.private.json').write_text(json.dumps(tiles) + '\n')
    return world


def replay(driver, setup, vision, directory, expected, fixture):
    game = driver.work / 'game'
    for path in (game / 'maps').iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = original.base.arid_map()
    (game / 'maps' / 'PLANET.MP').write_bytes(terrain)
    source = prior.scenario_source(game, fixture['source_bonus'])
    original.setup(driver, setup, vision, directory, fixture['reference_rng_seed'])
    original.base.raw_key(driver, 'KP_Right')
    original.timing.hold_units(driver)
    prior.air.COMBAT.opening.wait_turn_complete(driver, vision, directory / 'turn-ready.png')
    baseline = None
    for phase, archived in zip(('held', 'prepared', 'settled'), expected[:3], strict=True):
        if phase == 'prepared':
            slot = near.stage(driver, raw, live['design'])
        elif phase == 'settled':
            driver.arm_after_hold(slot)
            driver.click(*prior.contract.TURN_CONTROL)
        raw, live = prior.observe(driver, vision, directory, phase)
        world, tiles = loss.world(driver, raw, live, baseline)
        if world != archived['state'] or archived['id'] != phase:
            raise ProtocolError(f'Original aircraft repair changed the frozen arrival prefix at {phase}')
        if baseline is None:
            baseline = tiles
    return raw, tiles, hashlib.sha256(terrain).hexdigest(), source


def capture(args, case, directory):
    contract.check_input(case['input'])
    reference, expected = read_prefix()
    frozen, = read_json(near.contract.CASES)['cases']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for an independent original aircraft repair session')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), pods.ColonyVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = AircraftRepairDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        raw, baseline, map_sha, source = replay(driver, setup, vision, directory, expected, frozen['input']['fixture'])
        keys = ('map_sha256', 'hive_source_sha256', 'executable_sha256')
        if (map_sha, source, driver.metadata['executable_sha256']) != tuple(reference[key] for key in keys):
            raise ProtocolError('Original aircraft repair changed the frozen original executable, map or source')
        points = []
        for phase, turn in zip(contract.PHASES, contract.TURNS, strict=True):
            if phase == 'declared-damage':
                raw = stage_damage(driver, raw, directory / 'damage-receipt.private.json')
            elif phase != 'healthy-arrival':
                raw = pods.stock.advance_round(driver, vision, directory, f'year-{2100 + turn}', turn)
            world = observe(driver, raw, vision, directory, baseline, phase)
            if phase == 'healthy-arrival':
                world['world_tiles'] = contract.census.terrain(baseline, baseline)
            points.append(dict(id=phase, after_action=phase, state=world))
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        events = driver.finish()
        points[-1]['state']['needlejet_repair'] = contract.normalize(points, events, expected)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        metadata = dict(driver.metadata, map_sha256=map_sha, hive_source_sha256=source, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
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
        raise ProtocolError('Undeclared original aircraft repair fixture')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='aircraft-repair-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original aircraft repair adapter changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [dict(id=case['id'], status='ok', output=output)])


if __name__ == '__main__':
    main()
