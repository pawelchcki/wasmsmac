#!/usr/bin/env python3
"""Record original Spartan production exit edges in two frozen campaign routes."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_spartan_colony_population_original as prior
from state_trace import ai_spartan_completion_gate_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_spartan_completion_gate_win.py')
original, bloom, guard, recon = prior.original, prior.bloom, prior.guard, prior.recon


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.DOCUMENT, *contract.CASE_FILES.values(),
                 contract.POPULATION_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class GateDriver(prior.PopulationDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def stock_checkpoint(driver, world, tiles):
    # The inherited complete footprint is a read-only check in this branch.
    footprint = prior.private_footprint(driver, original.native(driver))
    return prior.decorate(world, tiles, prior.native_resources(footprint),
                          int.from_bytes(footprint['editor-flags'], 'little'))


def stock_extension(driver, vision, directory, baseline):
    _, tiles = baseline
    frames = {'stock-2168': stock_checkpoint(driver, baseline, tiles)}
    for year in (2169, 2170):
        original.timing.hold_units(driver)
        bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
        driver.click(890, 584)
        raw = bloom.capture.settled_round(driver, vision, directory, year)
        frame = recon.map_state(driver, vision, directory, year)
        frames[f'resolved-{year}'] = stock_checkpoint(driver, frame, tiles)
        (directory / f'raw-{year}.private.json').write_text(json.dumps(raw, separators=(',', ':')) + '\n')
    return frames, None


def check_stock_prefix(replayed, previous):
    for point in previous:
        expected = {key: value for key, value in point['state'].items() if key != 'spartan_expansion_trace'}
        if replayed[point['id']] != expected:
            raise ProtocolError(f"Original Spartan gate changed the frozen stock world at {point['id']}")


def check_population_prefix(points, events, receipt):
    frozen = validate_observations(read_json(contract.POPULATION_RECORD), read_json(prior.contract.CASES))
    previous = frozen[contract.POPULATION_CASE]['checkpoints']
    prefix = previous[-1]['state']['spartan_colony_population_trace']
    worlds = {point['id']: {k: v for k, v in point['state'].items() if k != 'spartan_colony_population_trace'}
              for point in previous}
    if (worlds != {point['id']: point['state'] for point in points} or receipt != prefix['fixture_receipt']
            or [row for row in events if not row['kind'].startswith('gate-')] != prefix['events']):
        raise ProtocolError('Original Spartan gate differs from the previous repeat-backed population-only observation')


def capture(args, case, older, previous, guard_fixture, directory):
    fixture = case['input']['fixture']
    route = contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = GateDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan gate hardware observer missed its world creation setup')
        frozen, earlier, baseline = prior.historical_world(driver, vision, directory, older, guard_fixture)
        check_stock_prefix(earlier, previous)
        continue_route = stock_extension if route == contract.STOCK else prior.extension
        frames, receipt = continue_route(driver, vision, directory, baseline)
        events = driver.finish()
        prior.stock.contract.check_prefix(frozen, older, events)
        if [row for row in events if 38 <= row['turn'] < prior.contract.BASE_TURN] != (
                previous[-1]['state']['spartan_expansion_trace']['events']):
            raise ProtocolError('Original Spartan gate changed the frozen native production timeline')
        tail = [row for row in events if row['turn'] >= prior.contract.BASE_TURN]
        points = [dict(spec, state=frames[spec['id']]) for spec in case['input']['checkpoints']]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=tail, receipt=receipt),
                                                            indent=2) + '\n')
        if route == contract.POPULATION:
            check_population_prefix(points, tail, receipt)
        points[-1]['state']['spartan_completion_gate'] = contract.normalize(points, fixture, tail, receipt)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_stock_sha256=hashlib.sha256(prior.contract.PREFIX_RECORD.read_bytes()).hexdigest(),
                        prior_population_sha256=hashlib.sha256(contract.POPULATION_RECORD.read_bytes()).hexdigest())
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
    parser.add_argument('--route', choices=tuple(contract.CASE_FILES), required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASE_FILES[args.route])):
        raise ProtocolError('Undeclared original Spartan production gate case')
    initial = fingerprint()
    case, = request['cases']
    guard_id = case['input']['fixture']['guard_first_case']
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == guard_id)
    older = recon.prior.frozen(prior.stock.contract.PREFIX_RECORD, recon, prior.stock.contract.PREFIX_CASE)
    previous = recon.prior.frozen(prior.contract.PREFIX_RECORD, prior.stock, prior.contract.PREFIX_CASE)
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix=args.route + '-', dir=args.artifacts))
    metadata, output = capture(args, case, older, previous, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan gate recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan gate capture failed: {error}', file=sys.stderr)
        raise
