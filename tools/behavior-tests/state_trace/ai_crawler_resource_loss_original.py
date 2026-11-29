#!/usr/bin/env python3
"""Record the original energy convoy after a declared loss of its bonus."""

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_crawler_energy_original as energy
from state_trace import ai_crawler_minerals_original as minerals
from state_trace import ai_crawler_resource_loss_contract as contract
from state_trace import ai_supply_crawler_original as prior
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


DIRECTORY = Path(__file__).resolve().parent
ORIGINAL, LOCATIONS, UNITS = prior.ORIGINAL, prior.LOCATIONS, prior.UNITS


def fingerprint():
    digest = hashlib.sha256(energy.fingerprint().encode())
    for path in (Path(__file__), contract.SOURCE, contract.CASES, contract.DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def remove_bonus(driver, raw, settled, change):
    tile = settled['terrain']['route_tiles'][-1]
    crawler = settled['units'][contract.prior.CRAWLER]
    if (raw['turn'] != change['turn'] or tile[1:3] != change['tile'] or tile[9] != change['before_items']
            or (crawler['owner'], crawler['prototype_id'], crawler['order_code'], crawler['home_native_slot'],
                [crawler['x'], crawler['y']]) != ('player:2', 5, 3, contract.prior.BASE, change['tile'])
            or minerals.convoy_selector(driver) != contract.energy.ENERGY_SELECTOR):
        raise ProtocolError('Original Crawler bonus removal missed its verified settled energy convoy')
    expected_items = tile[9] & ~(prior.pods.BONUS_RESOURCE | contract.energy.ENERGY_BONUS)
    if expected_items != change['after_items']:
        raise ProtocolError('Original Crawler bonus removal would change undeclared tile fields')
    memory = ORIGINAL.NativeMemory(driver)
    process = Path(memory.file.name).parent
    pid = int(process.name)
    try:
        grid = memory.image_word(LOCATIONS.MAP_TILE_POINTER)
        crawler_address = memory.address(UNITS.UNIT_TABLE + contract.prior.CRAWLER * UNITS.UNIT_STRIDE)
        with Path(memory.file.name).open('r+b', buffering=0) as writer:
            os.kill(pid, signal.SIGSTOP)
            try:
                prior.shared.placement.wait_private_stop(process)
                tiles = LOCATIONS.tiles_at_checkpoint(driver, raw['map'])['tiles']
                before, = [row for row in tiles if row[1:3] == change['tile']]
                if before != tile:
                    raise ProtocolError('Original Crawler bonus tile differs from the captured native record')
                address = grid + before[0]
                raw_tile = memory.read(address, LOCATIONS.MAP_RECORD_BYTES)
                raw_crawler = memory.read(crawler_address, UNITS.UNIT_STRIDE)
                offset = prior.pods.MAP_ITEM_OFFSET
                payload = struct.pack('<I', expected_items)
                expected_tile = raw_tile[:offset] + payload + raw_tile[offset + len(payload):]
                before[9] = expected_items
                if (os.pwrite(writer.fileno(), payload, address + offset) != len(payload)
                        or memory.read(address, LOCATIONS.MAP_RECORD_BYTES) != expected_tile
                        or memory.read(crawler_address, UNITS.UNIT_STRIDE) != raw_crawler
                        or LOCATIONS.tiles_at_checkpoint(driver, raw['map'])['tiles'] != tiles):
                    raise ProtocolError('Original Crawler removal changed unrelated actor or tile fields')
            finally:
                os.kill(pid, signal.SIGCONT)
    finally:
        memory.close()
    if ORIGINAL.native(driver) != raw:
        raise ProtocolError('Original Crawler bonus removal changed unrelated all-player state')


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    with ExitStack() as cleanup:
        driver = minerals.MineralDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        roster = ORIGINAL.base.FactionVision()
        cleanup.callback(roster.vision.close)
        vision = prior.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for entry in maps.iterdir():
            if entry.is_file() and entry.suffix.lower() == '.mp':
                entry.unlink()
        terrain = prior.pods.farm_resource_map({tuple(xy) for xy in fixture['mineral_resource_sites']})
        (maps / 'PLANET.MP').write_bytes(terrain)
        source = prior.scenario_source(game, fixture['source_bonus'])
        ORIGINAL.setup(driver, roster, vision, directory, fixture['reference_rng_seed'])
        ORIGINAL.timing.hold_units(driver)
        prior.shared.COMBAT.opening.wait_turn_complete(driver, vision, directory / 'held-control.png')
        points, raw, state, solar = [], None, None, None
        for spec in case['input']['checkpoints']:
            phase = spec['id']
            turn = contract.CHECKPOINTS[phase]
            if phase == 'prepared':
                prior.stage_home(driver, raw)
            elif phase == 'resource-prepared':
                solar = energy.stage_resource(driver, raw, state, fixture['resource_input'])
            elif phase == 'loss-prepared':
                if fixture['bonus_removed']:
                    remove_bonus(driver, raw, state, fixture['loss_input'])
            elif turn > 1:
                if turn == 2:
                    driver.arm_after_hold(contract.prior.CRAWLER)
                prior.pods.stock.advance_round(driver, vision, directory, f'advance-{turn}', turn)
            raw, state = prior.observe(driver, vision, directory, phase, turn)
            state['convoy_resource'] = {'selector': minerals.convoy_selector(driver)}
            points.append(dict(spec, state=state))
        events = driver.finish()
        (directory / 'progress.json').write_text(json.dumps(dict(checkpoints=points, events=events, solar=solar), indent=2) + '\n')
        state['crawler_resource_loss_trace'] = contract.normalize(points, fixture, events, solar)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(), hive_source_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Crawler bonus loss cases')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    results, reference = [], None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and metadata != reference:
            raise ProtocolError('Original Crawler resource loss cases used different executable or source properties')
        reference = metadata
        results.append(dict(id=case['id'], status='ok', output=output))
    if fingerprint() != initial:
        raise ProtocolError('Original Crawler bonus loss recorder changed during capture')
    write_response(dict(reference, adapter_sha256=initial, contract=ALGORITHM, profile=contract.PROFILE), results)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Crawler bonus loss capture failed: {error}', file=sys.stderr)
        raise
