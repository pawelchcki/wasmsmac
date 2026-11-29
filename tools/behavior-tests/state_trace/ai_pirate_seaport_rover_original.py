#!/usr/bin/env python3
"""Record original Port Svensgaard production and land Rover dispatch."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_pirate_delivery_return_original as previous
from state_trace import ai_pirate_seaport_rover_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_pirate_seaport_rover_win.py')
original, naval, transport, stock = previous.original, previous.naval, previous.transport, previous.stock
boarded = previous.boarded


def fingerprint():
    digest = hashlib.sha256(previous.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
                 contract.PREFIX_RECORD, contract.NAVAL_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class PortRoverDriver(previous.DeliveryReturnDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def archived(path, case_path, fingerprint):
    saved, suite = read_json(path), read_json(case_path)
    case, = suite['cases']
    if saved['repeat'] != 2 or saved['reference']['adapter_sha256'] != fingerprint():
        raise ProtocolError('Original port Rover requires the frozen original reference adapter')
    return saved['reference'], validate_observations(saved, suite)[case['id']]['checkpoints']


def recipe(driver):
    memory = original.NativeMemory(driver)
    try:
        rows = {}
        for design in (contract.ROVER, contract.POD):
            address = memory.address(naval.opening.UNIT_DEFINITIONS + naval.PROTOTYPE_STRIDE * design)
            components = list(memory.read(address + 36, 4))
            if not 0 <= components[0] < 9:
                raise ProtocolError('Original port Rover has an invalid recorded chassis')
            model = memory.address(naval.CHASSIS_TABLE + naval.CHASSIS_STRIDE * components[0])
            speed, domain = memory.read(model + 72, 2)
            rows[str(design)] = {'name': memory.text(address), 'components': components,
                                 'chassis_speed': speed, 'domain': domain}
        return rows
    finally:
        memory.close()


def early_world(driver, raw, recorded):
    state = naval.census(driver, raw)
    tiles = transport.LOCATIONS.tiles_at_checkpoint(driver, raw['map'])['tiles']
    by_xy = {(tile[1], tile[2]): naval.tile_state(tile) for tile in tiles}
    state['pirate_sites'] = {
        'bases': [by_xy[row['x'], row['y']] for row in state['bases'] if row['owner'] == naval.contract.PIRATES],
        'sea_units': [by_xy[row['x'], row['y']] for row in state['units']
                      if row['owner'] == naval.contract.PIRATES and row['prototype_id'] in naval.contract.DESIGNS],
    }
    if state != recorded:
        raise ProtocolError('Original port Rover initial project choice changed its frozen original world')


def build_foil_watched(driver, vision, directory, fixture, fleet):
    raw = stock.advance_round(driver, vision, directory, 'advance-2', 2)
    early_world(driver, raw, fleet['year-2102'])
    driver.arm_after_hold(transport.contract.SHIP)
    raw = stock.advance_round(driver, vision, directory, 'advance-3', 3)
    early_world(driver, raw, fleet['year-2103'])
    stock.prepare_round(driver, vision, directory, 'before-minerals')
    original.timing.hold_units(driver)
    naval.opening.wait_turn_complete(driver, vision, directory / 'before-minerals.png')
    raw = original.stable(driver, vision, directory / 'year-3-held.png', 45, 3)
    naval.stage_minerals(driver, vision, directory, raw, fixture['transport_mineral_input'])
    stock.advance_round(driver, vision, directory, 'build-foil', 4)
    stock.prepare_round(driver, vision, directory, 'before-deployment')
    original.timing.hold_units(driver)
    naval.opening.wait_turn_complete(driver, vision, directory / 'deployment-held.png')


def scoped_events(native, earlier):
    if [event for event in native if not event['kind'].startswith('rover-')] != earlier:
        raise ProtocolError('Original port Rover changed the frozen 80 delivery and return events')
    new, count = [], 0
    for event in native:
        if event['kind'].startswith('rover-'):
            new.append(dict(event, frozen_events_before=count))
        else:
            count += 1
    return new


def capture(args, case, directory):
    contract.check_input(case['input']['fixture'])
    fixture = previous.contract.prefix_case()['input']['fixture']
    base_reference, base_checkpoints = previous.read_prefix()
    source_reference, frozen = archived(contract.PREFIX_RECORD, previous.contract.CASES, previous.fingerprint)
    fleet_reference, fleet_points = archived(contract.NAVAL_RECORD, naval.contract.CASES, naval.fingerprint)
    fleet = {point['id']: point['state'] for point in fleet_points}
    with ExitStack() as cleanup:
        driver = PortRoverDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        roster = original.base.FactionVision()
        cleanup.callback(roster.vision.close)
        vision = naval.pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        map_data = naval.coast.coastal_ridge_map({tuple(tile) for tile in fixture['mineral_resource_input_sites']})
        (maps / 'PLANET.MP').write_bytes(map_data)
        map_sha = hashlib.sha256(map_data).hexdigest()
        source = naval.stage_roster(game, fixture['roster_substitution'])
        keys = ('map_sha256', 'roster_input_sha256', 'executable_sha256')
        actual = (map_sha, source, driver.metadata['executable_sha256'])
        if any(tuple(ref[key] for key in keys) != actual for ref in (source_reference, base_reference, fleet_reference)):
            raise ProtocolError('Original port Rover changed the accepted map, executable or roster source')
        original.setup(driver, roster, vision, directory, fixture['reference_rng_seed'])
        build_foil_watched(driver, vision, directory, fixture, fleet)
        released = previous.replay_prefix(driver, vision, directory, base_checkpoints, fixture)
        if released != frozen[0]['state']:
            raise ProtocolError('Original port Rover changed the settled offshore delivery world')
        worlds = []
        for turn, phase in enumerate(contract.PHASES, start=6):
            world = previous.later_world(driver, vision, directory, phase, turn)
            tiles = read_json(directory / f'{phase}-tiles.private.json')
            sites = previous.named_tiles(tiles, {'order-target': contract.TARGET})
            worlds.append(dict(world, rover_designs=recipe(driver), rover_sites=sites))
        native = driver.finish()
        earlier = base_checkpoints[-1]['state']['pirate_boarded_trace']['events'] + frozen[-1]['state']['pirate_delivery_return']['events']
        events = scoped_events(native, earlier)
        points = [dict(point, state=state) for point, state in zip(case['input']['checkpoints'], worlds, strict=True)]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=events), indent=2) + '\n')
        worlds[-1]['pirate_seaport_rover'] = contract.normalize(points, case['input']['fixture'], events, frozen)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, roster_input_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_delivery_return_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest(),
                        prior_naval_sha256=hashlib.sha256(contract.NAVAL_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original port Rover case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original port Rover recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original port Rover capture failed: {error}', file=sys.stderr)
        raise
