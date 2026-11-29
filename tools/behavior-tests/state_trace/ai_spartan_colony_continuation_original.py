#!/usr/bin/env python3
"""Record ordinary continuation of the previously created original Spartan Colony Pod."""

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
from state_trace import ai_spartan_colony_completion_original as prior
from state_trace import ai_spartan_colony_continuation_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_spartan_colony_continuation_win.py')
original, pods = prior.original, prior.pods


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PRIOR_RECORD,
                 SOURCE.with_name('ai_rival_founding_win.py'), SOURCE.with_name('ai_rival_movement_win.py')):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class ContinuationDriver(prior.CompletionDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def map_paint(image, vision, year, project):
    if project == 0:
        return prior.map_paint(image, vision, year)
    if project != -3:
        raise VisionError('Original Spartan continuation has an unclassified Gaian map project label')
    glyph = prior.bloom.glyph
    green = prior.guard.camera.BASE_LABEL_COLOR
    return prior.rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), prior.bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (480, 234, 576, 247), green),
        'gaia-governor-project': glyph(image, vision, '(GOV: RECYCLING TANKS)', (462, 248, 592, 260), green),
    })


def replay_prefix(driver, vision, directory, raw, census):
    case, = read_json(prior.contract.CASES)['cases']
    previous = read_json(contract.PRIOR_RECORD)
    if previous['repeat'] != 2 or previous['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original Spartan continuation requires the accepted completion observer')
    frozen = validate_observations(previous, read_json(prior.contract.CASES))[case['id']]['checkpoints']
    old_pods = validate_observations(read_json(prior.contract.PRIOR_RECORD), read_json(prior.contract.PRIOR_CASES))
    old_pods = old_pods[prior.contract.PRIOR_CASE]['checkpoints']
    precedent = {point['id']: point['state'] for point in old_pods}
    observed = prior.record_turns(driver, vision, directory, case, raw, census, precedent)
    for actual, old in zip(observed, frozen, strict=True):
        state = {key: value for key, value in old['state'].items() if key != 'spartan_colony_completion_trace'}
        if actual != dict(old, state=state):
            raise ProtocolError(f"Original Spartan continuation changed its known world at {old['id']}")
    early, latest = observed[0]['state']['terrain']['tiles'], observed[-1]['state']
    full = contract.expansion.recover_terrain(early, latest['terrain'])
    state = dict(latest, terrain=contract.expansion.terrain(full, full))
    state['spartan_colony_continuation_presentation'] = state.pop('spartan_colony_completion_presentation')
    return state, full, frozen[-1]['state']['spartan_colony_completion_trace']['events']


def continued_world(driver, vision, directory, case, state, tiles):
    specs = {point['id']: point for point in case['input']['checkpoints']}
    points = [dict(specs[contract.PHASES[0]], state=state)]
    for year in range(contract.FIRST_YEAR + 1, contract.LAST_YEAR + 1):
        phase = f'year-{year}'
        raw = pods.stock.advance_round(driver, vision, directory, phase, year - 2100)
        (directory / f'{phase}-raw.private.json').write_text(json.dumps(raw, separators=(',', ':')) + '\n')
        if phase not in specs:
            continue
        state, current = prior.recon.prior.with_designs(driver, prior.guard.snapshot(driver, raw))
        project = state['bases'][0]['project']['id']
        state['spartan_colony_continuation_presentation'] = prior.rendering.frame(
            driver, vision, directory / f'paint-{year}.png', lambda image: map_paint(image, vision, year, project))
        state.update(terrain=contract.expansion.terrain(tiles, current),
                     native_entity_locations=prior.social.locations(state, current))
        points.append(dict(specs[phase], state=state))
        tiles = current
    return points


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = pods.ColonyVision()
    driver = None
    try:
        driver = ContinuationDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for candidate in maps.iterdir():
            if candidate.is_file() and candidate.suffix.casefold() == '.mp':
                candidate.unlink()
        sites = {tuple(row) for row in fixture['mineral_resource_sites']}
        map_data = pods.farm_resource_map(sites)
        map_sha = hashlib.sha256(map_data).hexdigest()
        if map_sha != read_json(contract.PRIOR_RECORD)['reference']['map_sha256']:
            raise ProtocolError('Original Spartan continuation changed the accepted farm-resource map')
        (maps / 'PLANET.MP').write_bytes(map_data)
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan continuation missed its pre-world native watches')
        census = pods.read_initial_census(driver, raw, sites)
        state, tiles, accepted_early = replay_prefix(driver, vision, directory, raw, census)
        points = continued_world(driver, vision, directory, case, state, tiles)
        events = driver.finish()
        if [row for row in events if row['turn'] < contract.START_TURN] != accepted_early:
            raise ProtocolError('Original Spartan continuation changed the accepted native completion timeline')
        tail = [row for row in events if row['turn'] >= contract.START_TURN]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=tail), indent=2) + '\n')
        points[-1]['state']['spartan_colony_continuation_trace'] = contract.normalize(points, fixture, tail)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        prior_completion_sha256=hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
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
        raise ProtocolError('Undeclared original Spartan Colony Pod continuation case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan continuation adapter changed during recording')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan continuation capture failed: {error}', file=sys.stderr)
        raise
