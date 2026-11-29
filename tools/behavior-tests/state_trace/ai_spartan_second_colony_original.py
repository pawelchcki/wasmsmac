#!/usr/bin/env python3
"""Record the original second Spartan Colony Pod without changing the campaign."""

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
from state_trace import ai_spartan_colony_continuation_original as prior
from state_trace import ai_spartan_second_colony_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_spartan_second_colony_win.py')
original, pods = prior.original, prior.pods


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PRIOR_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class SecondColonyDriver(prior.ContinuationDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def compare_checkpoints(observed, known, requested):
    expected = {point['id']: point for point in known}
    needed = {point['id']: point for point in requested}
    watched_tiles = observed[0]['state']['terrain']['tiles']
    frozen_baseline, selected_baseline = None, None
    matched, results = set(), []
    for point in observed:
        phase, state = point['id'], point['state']
        watched_tiles = contract.expansion.recover_terrain(watched_tiles, state['terrain'])
        if phase in expected:
            old = expected[phase]
            earlier = {key: val for key, val in old['state'].items() if key != 'spartan_colony_continuation_trace'}
            baseline = watched_tiles if frozen_baseline is None else frozen_baseline
            if dict(point, state=dict(state, terrain=contract.expansion.terrain(baseline, watched_tiles))) != dict(old, state=earlier):
                raise ProtocolError(f'Original second Spartan Colony Pod changed frozen continuation at {phase}')
            frozen_baseline = watched_tiles
            matched.add(phase)
        if phase in needed:
            baseline = watched_tiles if selected_baseline is None else selected_baseline
            archived = dict(state, terrain=contract.expansion.terrain(baseline, watched_tiles))
            archived['spartan_second_colony_presentation'] = archived.pop('spartan_colony_continuation_presentation')
            results.append(dict(needed[phase], state=archived))
            selected_baseline = watched_tiles
    if matched != expected.keys() or len(results) != len(requested):
        raise ProtocolError('Original second Spartan Colony Pod missed frozen or scoped world observations')
    return results


def replay(driver, vision, directory, case, raw, census, known):
    initial, tiles, completed = prior.replay_prefix(driver, vision, directory, raw, census)
    checkpoints = {point['id']: {'id': point['id'], 'after_action': point['after_action']} for point in known}
    checkpoints.update({point['id']: point for point in case['input']['checkpoints']})
    scope = {'input': {'checkpoints': list(checkpoints.values())}}
    observed = prior.continued_world(driver, vision, directory, scope, initial, tiles)
    events = driver.finish()
    if [row for row in events if row['turn'] < prior.contract.START_TURN] != completed:
        raise ProtocolError('Original second Spartan Colony Pod changed the first completion sequence')
    additional = [row for row in events if row['kind'].startswith('second-')]
    before = [row for row in events if row['turn'] >= prior.contract.START_TURN and not row['kind'].startswith('second-')]
    if before != known[-1]['state']['spartan_colony_continuation_trace']['events']:
        raise ProtocolError('Original second Spartan Colony Pod changed the first actor continuation')
    return compare_checkpoints(observed, known, case['input']['checkpoints']), additional


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    previous = read_json(contract.PRIOR_RECORD)
    if previous['repeat'] != 2 or previous['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original second Spartan Colony Pod requires the accepted first actor continuation')
    known = validate_observations(previous, read_json(prior.contract.CASES))[contract.PRIOR_CASE]['checkpoints']
    observer = original.base.FactionVision()
    vision = pods.ColonyVision()
    driver = None
    try:
        driver = SecondColonyDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for candidate in maps.iterdir():
            if candidate.is_file() and candidate.suffix.casefold() == '.mp':
                candidate.unlink()
        sites = {tuple(row) for row in fixture['mineral_resource_sites']}
        map_data = pods.farm_resource_map(sites)
        map_sha = hashlib.sha256(map_data).hexdigest()
        if map_sha != previous['reference']['map_sha256']:
            raise ProtocolError('Original second Spartan Colony Pod changed the accepted map')
        (maps / 'PLANET.MP').write_bytes(map_data)
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original second Spartan Colony Pod missed native pre-world setup')
        census = pods.read_initial_census(driver, raw, sites)
        points, events = replay(driver, vision, directory, case, raw, census, known)
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=events), indent=2) + '\n')
        points[-1]['state']['spartan_second_colony_trace'] = contract.normalize(points, fixture, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        prior_continuation_sha256=hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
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
        raise ProtocolError('Undeclared original second Spartan Colony Pod case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original second Spartan Colony Pod adapter changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original second Spartan Colony Pod capture failed: {error}', file=sys.stderr)
        raise
