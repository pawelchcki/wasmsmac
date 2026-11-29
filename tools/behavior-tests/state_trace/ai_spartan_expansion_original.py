#!/usr/bin/env python3
"""Record original stock Spartan Colony Pod production through MY2168."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_spartan_expansion_contract as contract
from state_trace import ai_spartan_recon_use_original as prior
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


original, bloom, guard, social = prior.original, prior.bloom, prior.guard, prior.social


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    paths = (Path(__file__), contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD)
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def frozen_state(frame, start_tiles):
    state, tiles = frame
    return dict(state, terrain=prior.rendering.contract.terrain(start_tiles, tiles),
                native_entity_locations=social.locations(state, tiles),
                university_locations=social.variant.view_university(state, tiles))


def record_round(raw, turn, path):
    if turn >= contract.START:
        capitals = [row for row in raw['bases'] if row['owner'] == 5]
        actors = [row for row in raw['units'] if row['owner'] == 5]
        if (raw['turn'] != turn or {row['id'] for row in raw['players'] if row['alive']} != set(range(1, 8))
                or len(raw['bases']) != 7 or len(capitals) != 1
                or [(row['runtime_id'], row['prototype_id']) for row in actors] != [(2, 320), (6, 320)]):
            raise ProtocolError('Original Spartan expansion changed the late faction or unit inventory')
        base = capitals[0]
        if (base['runtime_id'], [base['x'], base['y']], base['project_id'], base['population'],
                base['raw_minerals'], base['raw_nutrients']) != (4, contract.CAPITAL, 0, 1, turn - 19, 0):
            raise ProtocolError('Original Spartan expansion changed a settled intermediate capital boundary')
    path.write_text(json.dumps(raw, separators=(',', ':')) + '\n')


def capture(args, case, prefix, guard_fixture, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    if tuple(bloom.locations.TILE_COLUMNS) != contract.COLUMNS:
        raise ProtocolError('Original Spartan expansion needs the verified native tile fields')
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = prior.ReconUseDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan expansion missed the hardware bootstrap')
        original.timing.hold_units(driver)
        raw = original.native(driver)
        _, start_tiles = guard.snapshot(driver, raw)
        guard.stage(driver, raw, guard_fixture)
        frozen, samples = {}, {}
        prefix_ids = {point['id'] for point in prefix}
        timeline = directory / 'original-rounds-private'
        timeline.mkdir()
        for turn in range(2, fixture['registry_through_turn'] + 1):
            year = 2100 + turn
            phase = f'resolved-{year}'
            original.timing.hold_units(driver)
            bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
            if year == 2112:
                prior.prior.gaian_research_round(driver, vision, directory)
                raw = original.native(driver)
            else:
                driver.click(890, 584)
                raw = bloom.capture.settled_round(driver, vision, directory, year)
            record_round(raw, turn, timeline / f'{year}.json')
            if phase in prefix_ids or phase in contract.PHASES:
                frame = prior.map_state(driver, vision, directory, year)
                if phase in prefix_ids:
                    frozen[phase] = frozen_state(frame, start_tiles)
                if phase in contract.PHASES:
                    samples[phase] = frame
            if year == 2119:
                seen = prior.proposal(driver, vision, directory)
                frozen[prior.contract.PROPOSAL] = frozen_state(seen, start_tiles)
                follow = directory / 'after-proposal'
                follow.mkdir()
                bloom.capture.settled_round(driver, vision, follow, year)
                seen = prior.map_state(driver, vision, follow, year)
                frozen[prior.contract.DECLINED] = frozen_state(seen, start_tiles)
        events = driver.finish()
        contract.check_prefix(frozen, prefix, events)
        _, tiles_at_start = samples[contract.PHASES[0]]
        points = []
        for spec in case['input']['checkpoints']:
            state, tiles = samples[spec['id']]
            spatial = social.locations(state, tiles)
            points.append(dict(spec, state=dict(state, terrain=contract.terrain(tiles_at_start, tiles),
                                                native_entity_locations=spatial)))
        tail = [row for row in events if row['turn'] >= contract.START]
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': tail}, indent=2) + '\n')
        points[-1]['state']['spartan_expansion_trace'] = contract.normalize(points, fixture, tail)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_recon_record_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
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
        raise ProtocolError('Undeclared original Spartan expansion case')
    initial = fingerprint()
    case, = request['cases']
    guard_id = case['input']['fixture']['guard_first_case']
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == guard_id)
    prefix = prior.prior.frozen(contract.PREFIX_RECORD, prior, contract.PREFIX_CASE)
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='spartan-expansion-', dir=args.artifacts))
    metadata, output = capture(args, case, prefix, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan expansion recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan expansion capture failed: {error}', file=sys.stderr)
        raise
