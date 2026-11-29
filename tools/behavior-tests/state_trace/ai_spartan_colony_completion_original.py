#!/usr/bin/env python3
"""Record an actual original Spartan Colony Pod completion and subsequent placement."""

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
from state_trace import ai_rival_pods_original as pods
from state_trace import ai_spartan_colony_completion_contract as contract
from state_trace import ai_spartan_completion_gate_original as gate
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_spartan_colony_completion_win.py')
original, bloom, guard, social, recon = gate.prior.original, gate.prior.bloom, gate.prior.guard, gate.prior.social, gate.prior.recon
rendering = recon.rendering


def fingerprint():
    digest = hashlib.sha256((pods.fingerprint() + gate.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PRIOR_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class CompletionDriver(gate.GateDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def map_paint(image, vision, year):
    if year == 2101:
        return guard.paint(image, vision, year)
    glyph, green = bloom.glyph, guard.camera.BASE_LABEL_COLOR
    return rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (480, 234, 576, 247), green),
        'gaia-governor-project': glyph(image, vision, '(GOV: COLONY POD)', (470, 248, 584, 260), green),
    })


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    record = read_json(contract.PRIOR_RECORD)
    if record['repeat'] != 2 or record['reference']['adapter_sha256'] != pods.fingerprint():
        raise ProtocolError('Original Spartan completion requires the accepted farm-resource observation')
    old = validate_observations(record, read_json(contract.PRIOR_CASES))[contract.PRIOR_CASE]['checkpoints']
    previous = {point['id']: point['state'] for point in old}
    observer = original.base.FactionVision()
    vision = pods.ColonyVision()
    driver = None
    try:
        driver = CompletionDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for candidate in maps.iterdir():
            if candidate.is_file() and candidate.suffix.casefold() == '.mp':
                candidate.unlink()
        mineral_sites = {tuple(site) for site in fixture['mineral_resource_sites']}
        map_data = pods.farm_resource_map(mineral_sites)
        if hashlib.sha256(map_data).hexdigest() != record['reference']['map_sha256']:
            raise ProtocolError('Original Spartan completion changed the declared farm-resource map')
        (maps / 'PLANET.MP').write_bytes(map_data)
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan completion missed its pre-world native watches')
        census = pods.read_initial_census(driver, raw, mineral_sites)
        points = record_turns(driver, vision, directory, case, raw, census, previous)
        events = driver.finish()
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': events}, indent=2) + '\n')
        points[-1]['state']['spartan_colony_completion_trace'] = contract.normalize(points, fixture, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(map_data).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_rival_pods_sha256=hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        return metadata, output
    finally:
        if driver is not None:
            driver.close()
        observer.vision.close()
        vision.vision.close()


def record_turns(driver, vision, directory, case, raw, census, previous):
    needed = {point['id']: point for point in case['input']['checkpoints']}
    baseline_tiles = None
    points = []
    for year, action in enumerate(case['input']['actions'], start=2101):
        phase = action['id']
        if year != 2101:
            raw = pods.stock.advance_round(driver, vision, directory, phase, year - 2100)
        if phase in previous:
            state = pods.stock.colony_state(driver, raw)
            if year == 2101:
                state['initial_tile_census'] = census
            if state != previous[phase]:
                raise ProtocolError(f'Original Spartan completion changed known farm-resource world at {phase}')
        (directory / f'{phase}-raw.private.json').write_text(json.dumps(raw, separators=(',', ':')) + '\n')
        if phase not in needed:
            continue
        paint = rendering.frame(driver, vision, directory / f'paint-{year}.png',
                                lambda image: map_paint(image, vision, year))
        state, tiles = recon.prior.with_designs(driver, guard.snapshot(driver, raw))
        if baseline_tiles is None:
            baseline_tiles = tiles
        state.update(terrain=contract.expansion.terrain(baseline_tiles, tiles),
                     native_entity_locations=social.locations(state, tiles),
                     spartan_colony_completion_presentation=paint)
        points.append(dict(needed[phase], state=state))
    return points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Spartan Colony Pod completion case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan completion adapter changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan completion capture failed: {error}', file=sys.stderr)
        raise
