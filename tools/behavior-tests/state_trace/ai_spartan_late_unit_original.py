#!/usr/bin/env python3
"""Record a late original Spartan unit's production and native placement."""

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
from state_trace import ai_spartan_colony_completion_original as completion
from state_trace import ai_spartan_colony_continuation_original as continuation
from state_trace import ai_spartan_late_unit_contract as contract
from state_trace import ai_spartan_second_colony_original as second
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_spartan_late_unit_win.py')
original, pods = second.original, second.pods


def fingerprint():
    digest = hashlib.sha256(second.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PRIOR_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class LateUnitDriver(second.SecondColonyDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def prior_observations():
    old_case, = read_json(continuation.contract.CASES)['cases']
    known = validate_observations(read_json(second.contract.PRIOR_RECORD), read_json(continuation.contract.CASES))
    prior = read_json(contract.PRIOR_RECORD)
    if prior['repeat'] != 2 or prior['reference']['adapter_sha256'] != second.fingerprint():
        raise ProtocolError('Original Spartan late unit requires the accepted second Colony Pod recorder')
    latest = validate_observations(prior, read_json(second.contract.CASES))
    return prior, known[old_case['id']]['checkpoints'], latest[contract.PRIOR_CASE]['checkpoints']


def replay_prefix(driver, vision, directory, raw, census, known, latest):
    initial, tiles, completed = continuation.replay_prefix(driver, vision, directory, raw, census)
    checkpoints = {point['id']: {'id': point['id'], 'after_action': point['after_action']} for point in known}
    checkpoints.update({point['id']: {'id': point['id'], 'after_action': point['after_action']} for point in latest})
    observed = continuation.continued_world(driver, vision, directory, {'input': {'checkpoints': list(checkpoints.values())}},
                                            initial, tiles)
    verified = second.compare_checkpoints(observed, known, latest)
    for actual, expected in zip(verified, latest, strict=True):
        state = {key: value for key, value in expected['state'].items() if key != 'spartan_second_colony_trace'}
        if actual != dict(expected, state=state):
            raise ProtocolError(f"Original Spartan late unit changed the accepted world at {expected['id']}")
    for point in observed:
        tiles = contract.expansion.recover_terrain(tiles, point['state']['terrain'])
    state = dict(observed[-1]['state'], terrain=contract.expansion.terrain(tiles, tiles))
    state['spartan_late_unit_presentation'] = state.pop('spartan_colony_continuation_presentation')
    old_events = (completed, known[-1]['state']['spartan_colony_continuation_trace']['events'],
                  latest[-1]['state']['spartan_second_colony_trace']['events'])
    return state, tiles, old_events


def map_paint(image, vision, year, project):
    return continuation.map_paint(image, vision, year, project)


def record_late(driver, vision, directory, case, state, tiles):
    specs = {point['id']: point for point in case['input']['checkpoints']}
    points = [dict(specs[contract.PHASES[0]], state=state)]
    for year in range(contract.YEARS[0] + 1, contract.YEARS[-1] + 1):
        phase = f'year-{year}'
        raw = pods.stock.advance_round(driver, vision, directory, phase, year - 2100)
        (directory / f'{phase}-raw.private.json').write_text(json.dumps(raw, separators=(',', ':')) + '\n')
        if phase not in specs:
            continue
        state, current = completion.recon.prior.with_designs(driver, completion.guard.snapshot(driver, raw))
        project = state['bases'][0]['project']['id']
        state['spartan_late_unit_presentation'] = completion.rendering.frame(
            driver, vision, directory / f'paint-{year}.png', lambda image: map_paint(image, vision, year, project))
        state.update(terrain=contract.expansion.terrain(tiles, current),
                     native_entity_locations=completion.social.locations(state, current))
        points.append(dict(specs[phase], state=state))
        tiles = current
    return points


def check_event_prefix(events, accepted):
    completed = [event for event in events if event['turn'] <= 20]
    continued = [event for event in events if 21 <= event['turn'] < contract.FIRST_TURN
                 and not event['kind'].startswith('second-')]
    more = [event for event in events if event['kind'].startswith('second-')]
    if (completed, continued, more) != accepted:
        raise ProtocolError('Original Spartan late unit changed an earlier native decision sequence')


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    previous, known, latest = prior_observations()
    observer = original.base.FactionVision()
    vision = pods.ColonyVision()
    driver = None
    try:
        driver = LateUnitDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for candidate in maps.iterdir():
            if candidate.is_file() and candidate.suffix.casefold() == '.mp':
                candidate.unlink()
        sites = {tuple(row) for row in fixture['mineral_resource_sites']}
        map_data = pods.farm_resource_map(sites)
        map_sha = hashlib.sha256(map_data).hexdigest()
        if map_sha != previous['reference']['map_sha256']:
            raise ProtocolError('Original Spartan late unit changed the accepted farm-resource map')
        (maps / 'PLANET.MP').write_bytes(map_data)
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan late unit missed native pre-world setup')
        census = pods.read_initial_census(driver, raw, sites)
        state, tiles, accepted = replay_prefix(driver, vision, directory, raw, census, known, latest)
        points = record_late(driver, vision, directory, case, state, tiles)
        events = driver.finish()
        check_event_prefix(events, accepted)
        tail = [event for event in events if event['turn'] >= contract.FIRST_TURN]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=tail), indent=2) + '\n')
        points[-1]['state']['spartan_late_unit_trace'] = contract.normalize(points, fixture, tail)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        prior_second_colony_sha256=hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        return metadata, output
    finally:
        if driver:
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
        raise ProtocolError('Undeclared original Spartan late unit case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan late unit adapter changed during recording')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan late unit capture failed: {error}', file=sys.stderr)
        raise
