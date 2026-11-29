#!/usr/bin/env python3
"""Record the original Hive Gun Penetrator's second flight and removal."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_needlejet_original as prior
from state_trace import ai_hive_needlejet_loss_contract as contract
from state_trace import ai_rival_pods_original as pods
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


SOURCE = Path(__file__).resolve()
WINDOWS_HELPER = SOURCE.with_name('ai_hive_needlejet_loss_win.py')
ORIGINAL = prior.ORIGINAL


def fingerprint():
    digest = hashlib.sha256((prior.fingerprint() + pods.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PRIOR_RECORD,
                 Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class NeedlejetLossDriver(prior.NeedlejetDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(ORIGINAL.transport.runtime / 'pythonw.exe')]
        command.extend(map(ORIGINAL.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def script_fingerprint(game):
    script, = [path for path in game.iterdir() if path.is_file() and path.name.casefold() == 'xscript.txt']
    content = script.read_bytes()
    text = content.decode('latin1').replace('\r\n', '\n')
    _, found, tail = text.partition('\n#PLANECRASH\n')
    entry = re.split(r'\n#[A-Z][A-Z0-9_]*(?=\n|$)', tail, maxsplit=1)[0]
    if not found or 'fuel range' not in entry or 'crashed' not in entry:
        raise ProtocolError('Original Needlejet requires the pinned fuel-loss script entry')
    return hashlib.sha256(content).hexdigest()


def replay_prefix(driver, vision, directory, known):
    points = []
    raw, state, slot = None, None, None
    for expected in known:
        phase = expected['id']
        if phase == 'prepared':
            slot = prior.stage(driver, raw, state['design'])
        elif phase == 'settled':
            driver.arm_after_hold(slot)
            driver.click(*prior.contract.TURN_CONTROL)
        raw, state = prior.observe(driver, vision, directory, phase)
        frozen = {key: value for key, value in expected['state'].items() if key != 'needlejet_route'}
        if state != frozen:
            raise ProtocolError(f'Original Needlejet loss changed the accepted {phase} checkpoint')
        points.append(state)
    return raw, points[-1]


def world(driver, raw, state, baseline=None):
    economy, tiles = prior.air.map_ui.bloom.state_snapshot(driver, raw)
    state = dict(state, economy=economy['ecology'],
                 world_tiles=contract.expansion.terrain(tiles if baseline is None else baseline, tiles),
                 native_entity_locations=spatial.locations(state, tiles),
                 tracked_aircraft_work={f"unit-slot:{unit['runtime_id']}": unit['work'] for unit in raw['units']
                                        if (unit['owner'], unit['prototype_id']) == (2, prior.contract.DESIGN_SLOT)})
    return state, tiles


def late_observation(driver, vision, directory, baseline):
    raw = pods.stock.advance_round(driver, vision, directory, 'after-loss', 3)
    diplomacy = prior.LIVE.native_diplomacy(driver)
    if diplomacy['modal'] or diplomacy['session']:
        raise ProtocolError('Original Needlejet post-loss world still has a modal diplomacy view')
    frame = directory / 'after-loss-paint.png'
    driver.snapshot(frame)
    with vision.Image.open(frame) as image:
        paint = prior.air.map_ui.paint(image.convert('RGB'), vision, 2103)
    state = prior.snapshot(driver, raw, diplomacy)
    state['presentation'] = {'paint': paint, 'native': prior.air.combat_ui.native_presentation(driver)}
    return world(driver, raw, state, baseline)[0]


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    prior_case, = read_json(prior.contract.CASES)['cases']
    previous = read_json(contract.PRIOR_RECORD)
    if previous['repeat'] != 2 or previous['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original Needlejet loss requires the accepted first flight recorder')
    known = validate_observations(previous, read_json(prior.contract.CASES))[prior_case['id']]['checkpoints']
    with ExitStack() as cleanup:
        roster = ORIGINAL.base.FactionVision()
        cleanup.callback(roster.vision.close)
        vision = pods.ColonyVision()
        cleanup.callback(vision.vision.close)
        driver = NeedlejetLossDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        map_data = ORIGINAL.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(map_data)
        source = prior.scenario_source(game, fixture['source_bonus'])
        map_sha = hashlib.sha256(map_data).hexdigest()
        reference = previous['reference']
        if (map_sha, source) != (reference['map_sha256'], reference['hive_source_sha256']):
            raise ProtocolError('Original Needlejet loss changed the accepted terrain or declared faction source')
        crash_sha = script_fingerprint(game)
        ORIGINAL.setup(driver, roster, vision, directory, fixture['reference_rng_seed'])
        ORIGINAL.base.raw_key(driver, 'KP_Right')
        ORIGINAL.timing.hold_units(driver)
        prior.air.COMBAT.opening.wait_turn_complete(driver, vision, directory / 'turn-ready.png')
        raw, state = replay_prefix(driver, vision, directory, known)
        before, tiles = world(driver, raw, state)
        after = late_observation(driver, vision, directory, tiles)
        events = driver.finish()
        earlier = [row for row in events if not row['kind'].startswith('late-')]
        if earlier != known[-1]['state']['needlejet_route']['events']:
            raise ProtocolError('Original Needlejet loss changed the first native flight')
        late = [row for row in events if row['kind'].startswith('late-')]
        points = [dict(spec, state=s) for spec, s in zip(case['input']['checkpoints'], (before, after), strict=True)]
        (directory / 'progress.json').write_text(json.dumps(dict(points=points, events=late), indent=2) + '\n')
        after['needlejet_loss'] = contract.normalize(points, fixture, late)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, hive_source_sha256=source,
                        crash_script_sha256=crash_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        prior_needlejet_sha256=hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Hive Needlejet loss case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Needlejet loss recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Needlejet loss capture failed: {error}', file=sys.stderr)
        raise
