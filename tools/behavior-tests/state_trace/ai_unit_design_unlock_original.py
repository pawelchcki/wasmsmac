#!/usr/bin/env python3
"""Record original University design consideration with a single starting unlock."""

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
from state_trace import ai_original_unit_design_original as prior
from state_trace import ai_unit_design_unlock_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


original, bloom, social, guard, rendering = prior.original, prior.bloom, prior.prior, prior.guard, prior.rendering
SOURCE_MARKER = b'  TECH, InfNet, TECH, 1, SOCIAL, ++RESEARCH, SOCIAL, --PROBE, DRONE, 4, FACILITY, 8'
TOKEN = b'TECH, InfNet,'


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (Path(__file__), contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def configure_source(game, extra_tech):
    path, = [p for p in game.iterdir() if p.is_file() and p.name.casefold() == 'univ.txt']
    stock = path.read_bytes()
    if stock.count(SOURCE_MARKER) != 1 or SOURCE_MARKER.count(TOKEN) != 1 or extra_tech not in (None, 'Physic'):
        raise ProtocolError('Original University bonus fixture needs the stock faction setup row')
    updated = stock
    if extra_tech is not None:
        row = SOURCE_MARKER.replace(TOKEN, TOKEN + b' TECH, Physic,')
        updated = stock.replace(SOURCE_MARKER, row)
        path.write_bytes(updated)
    after = path.read_bytes()
    if after != updated:
        raise ProtocolError('Original University source did not retain the declared exact input')
    return dict(original_sha256=hashlib.sha256(stock).hexdigest(), loaded_sha256=hashlib.sha256(after).hexdigest())


def capture(args, case, prefix, guard_fixture, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = prior.DesignDriver(args.assets, args.wine, directory)
        game = driver.work / 'game'
        maps = game / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        source = configure_source(game, fixture['university_extra_starting_technology'])
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original University design unlock observer missed pre-world generation')
        original.timing.hold_units(driver)
        held, entry = social.map_frame(driver, vision, directory, 2101)
        held['unit_designs'] = prior.design_state(driver)
        prepared, staged = guard.snapshot(driver, guard.stage(driver, original.native(driver), guard_fixture))
        prepared['unit_designs'] = prior.design_state(driver)
        frames = {'held': (held, entry), 'prepared': (prepared, staged)}
        previous_tiles = None
        for turn in range(2, fixture['registry_through_turn'] + 1):
            year = 2100 + turn
            original.timing.hold_units(driver)
            bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
            driver.click(890, 584)
            bloom.capture.settled_round(driver, vision, directory, year)
            state, tiles = social.map_frame(driver, vision, directory, year)
            state['unit_designs'] = prior.design_state(driver)
            if year == 2103:
                state['second_round_terrain'] = rendering.contract.terrain(previous_tiles, tiles)
            frames[f'resolved-{year}'] = state, tiles
            previous_tiles = tiles
        points = []
        for spec in case['input']['checkpoints']:
            state, tiles = frames[spec['id']]
            state['terrain'] = rendering.contract.terrain(entry, tiles)
            state['university_locations'] = social.variant.view_university(state, tiles)
            state['native_entity_locations'] = social.locations(state, tiles)
            points.append({**spec, 'state': state})
        events = driver.finish()
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': events, 'source': source},
                                                            indent=2) + '\n')
        contract.check_prefix(points, events, prefix, fixture)
        points[-1]['state']['university_design_unlock_trace'] = contract.normalize(points, fixture, events, source)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        baseline_design_record_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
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
        raise ProtocolError('Undeclared original University design unlock inputs')
    initial = fingerprint()
    prefix, cases = read_json(contract.PREFIX_RECORD), read_json(prior.contract.CASES)
    if prefix['repeat'] != 2 or prefix['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original University design control needs the exact earlier design trace')
    captured = validate_observations(prefix, cases)[contract.PREFIX_CASE]['checkpoints']
    guard_cases = read_json(guard.contract.CASES)['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    results, reference = [], None
    for case in request['cases']:
        guard_id = case['input']['fixture']['guard_first_case']
        guard_fixture = next(row['input']['fixture'] for row in guard_cases if row['id'] == guard_id)
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, output = capture(args, case, captured, guard_fixture, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError('Original University unlock variants ran under different original environments')
        reference = metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != initial:
        raise ProtocolError('Original University design unlock recorder changed during capture')
    write_response(dict(reference, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial), results)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original University design unlock capture failed: {error}', file=sys.stderr)
        raise
