#!/usr/bin/env python3
"""Record how the original Pirates Foil and Scout act after offshore delivery."""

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
from state_trace import ai_facility_maintenance_original as economy
from state_trace import ai_pirate_boarded_original as boarded
from state_trace import ai_pirate_delivery_return_contract as contract
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_pirate_delivery_return_win.py')
original, transport, stock = boarded.ORIGINAL, boarded.transport, boarded.STOCK
naval = transport.naval


def fingerprint():
    digest = hashlib.sha256(boarded.fingerprint().encode())
    paths = (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
             Path(economy.__file__), Path(spatial.__file__))
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


class DeliveryReturnDriver(boarded.BoardedDriver):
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
    saved = read_json(contract.PREFIX_RECORD)
    if saved['repeat'] != 2 or saved['reference']['adapter_sha256'] != boarded.fingerprint():
        raise ProtocolError('Original Pirates continuation requires the immutable offshore delivery recorder')
    suite = read_json(boarded.contract.CASES)
    checkpoints = validate_observations(saved, suite)[contract.PREFIX_CASE]['checkpoints']
    return saved['reference'], checkpoints


def named_tiles(tiles, sites):
    index = {tuple(row[1:3]): row for row in tiles}
    return {name: index[tuple(tile)] for name, tile in sites.items()}


def original_world(driver, state, tiles):
    treasury = economy.read_maintenance_state(driver, state)
    return dict(state, route_tiles=named_tiles(tiles, contract.ROUTE_TILES),
                native_entity_locations=spatial.locations(state, tiles), treasuries=treasury['treasuries'])


def replay_prefix(driver, vision, directory, checkpoints, fixture):
    raw, state, tiles = None, None, None
    for point in checkpoints:
        phase = point['id']
        if phase == 'prepared':
            boarded.prepare_boarded(driver, raw, fixture)
        elif phase == 'settled':
            driver.arm_after_hold(contract.SHIP)
            stock.advance_round(driver, vision, directory, 'original-release-round', 5)
        raw, state = transport.observe(driver, vision, directory, phase, 5 if phase == 'settled' else 4)
        tiles = read_json(directory / f'{phase}-tiles.private.json')
        state['cargo_sites'] = named_tiles(tiles, boarded.contract.CARGO_SITES)
        expected = {key: value for key, value in point['state'].items() if key != 'pirate_boarded_trace'}
        if state != expected:
            raise ProtocolError(f'Original Pirates continuation changed the frozen delivery checkpoint {phase}')
    return original_world(driver, state, tiles)


def later_world(driver, vision, directory, phase, turn):
    stock.advance_round(driver, vision, directory, f'advance-{turn}', turn)
    _, state = transport.observe(driver, vision, directory, phase, turn)
    tiles = read_json(directory / f'{phase}-tiles.private.json')
    return original_world(driver, state, tiles)


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    reference, checkpoints = read_prefix()
    with ExitStack() as cleanup:
        driver = DeliveryReturnDriver(args.assets, args.wine, directory)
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
        source = naval.stage_roster(game, fixture['roster_substitution'])
        map_sha = hashlib.sha256(map_data).hexdigest()
        if (map_sha, source, driver.metadata['executable_sha256']) != (
                reference['map_sha256'], reference['roster_input_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original Pirates continuation changed the accepted executable, map or roster source')
        original.setup(driver, roster, vision, directory, fixture['reference_rng_seed'])
        transport.build_foil(driver, vision, directory, fixture)
        worlds = [replay_prefix(driver, vision, directory, checkpoints, fixture)]
        for turn, phase in enumerate(contract.PHASES[1:], start=6):
            worlds.append(later_world(driver, vision, directory, phase, turn))
        native = driver.finish()
        prefix = checkpoints[-1]['state']
        earlier = prefix['pirate_boarded_trace']['events']
        if native[:len(earlier)] != earlier:
            raise ProtocolError('Original Pirates continuation changed the 35 original delivery events')
        events = native[len(earlier):]
        points = [dict(point, state=state) for point, state in zip(case['input']['checkpoints'], worlds, strict=True)]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=events), indent=2) + '\n')
        worlds[-1]['pirate_delivery_return'] = contract.normalize(points, fixture, events, prefix)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, roster_input_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_boarded_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Pirates delivery return case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Pirates delivery return recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Pirates delivery return capture failed: {error}', file=sys.stderr)
        raise
