#!/usr/bin/env python3
"""Record original Spartan design, production and a built Rover's first actions."""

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
from state_trace import ai_spartan_rover_contract as contract
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


DIRECTORY = Path(__file__).resolve().parent
WINDOWS_HELPER = DIRECTORY / 'ai_spartan_rover_win.py'
original, bloom, social, guard, rendering = prior.original, prior.bloom, prior.prior, prior.guard, prior.rendering


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (Path(__file__), WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
                 contract.SOCIAL_RECORD, contract.DESIGN_RECORD, DIRECTORY / 'ai_rival_movement_win.py'):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class RoverDriver(prior.DesignDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def with_designs(driver, frame):
    state, tiles = frame
    return dict(state, unit_designs=prior.design_state(driver)), tiles


def late_view(image, vision, year):
    glyph = bloom.glyph
    return rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (410, 230, 618, 247), guard.camera.BASE_LABEL_COLOR),
        'gaian-unit': glyph(image, vision, 'FORMERS', (29, 638, 118, 655), bloom.GREEN),
    })


def map_state(driver, vision, directory, year):
    if year <= 2112:
        return with_designs(driver, social.map_frame(driver, vision, directory, year))
    paint = rendering.frame(driver, vision, directory / f'paint-{year}.png',
                            lambda image: late_view(image, vision, year))
    state, tiles = with_designs(driver, guard.snapshot(driver, original.native(driver)))
    state['capital_guard_presentation'] = paint
    return state, tiles


def gaian_research_round(driver, vision, directory):
    driver.click(890, 584)
    frames = {}
    inputs = ('Escape', (510, 446), (920, 758), (920, 758))
    for identity, control in zip(social.contract.ALERTS, inputs, strict=True):
        paint = rendering.frame(driver, vision, directory / f'{identity}.png',
                                lambda image: social.alert(image, vision, identity))
        state, tiles = with_designs(driver, guard.snapshot(driver, original.native(driver)))
        state['gaian_research_presentation'] = paint
        frames[identity] = state, tiles
        if control == 'Escape':
            original.base.raw_key(driver, control)
        else:
            driver.click(*control)
    bloom.capture.settled_round(driver, vision, directory, 2112)
    frames['resolved-2112'] = map_state(driver, vision, directory, 2112)
    return frames


def capture(args, case, social_prefix, design_prefix, guard_fixture, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = RoverDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan Rover starts from the armed pre-world observer')
        original.timing.hold_units(driver)
        held, entry = map_state(driver, vision, directory, 2101)
        prepared = with_designs(driver, guard.snapshot(driver, guard.stage(driver, original.native(driver), guard_fixture)))
        frames = {'held': (held, entry), 'prepared': prepared}
        previous_tiles = None
        for turn in range(2, fixture['registry_through_turn'] + 1):
            year = 2100 + turn
            original.timing.hold_units(driver)
            bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
            if year == 2112:
                frames.update(gaian_research_round(driver, vision, directory))
                continue
            driver.click(890, 584)
            bloom.capture.settled_round(driver, vision, directory, year)
            state, tiles = map_state(driver, vision, directory, year)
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
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': events}, indent=2) + '\n')
        contract.check_prefix(points, social_prefix, design_prefix)
        points[-1]['state']['spartan_rover_trace'] = contract.normalize(points, fixture, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_social_record_sha256=hashlib.sha256(contract.SOCIAL_RECORD.read_bytes()).hexdigest(),
                        prior_design_record_sha256=hashlib.sha256(contract.DESIGN_RECORD.read_bytes()).hexdigest())
        return metadata, output
    finally:
        if driver is not None:
            driver.close()
        observer.vision.close()
        vision.vision.close()


def frozen(path, recorder, case_id):
    record, cases = read_json(path), read_json(recorder.contract.CASES)
    if record['repeat'] != 2 or record['reference']['adapter_sha256'] != recorder.fingerprint():
        raise ProtocolError('Original Spartan Rover needs its exact frozen stock campaign')
    return validate_observations(record, cases)[case_id]['checkpoints']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Spartan Rover case')
    initial = fingerprint()
    case, = request['cases']
    guard_id = case['input']['fixture']['guard_first_case']
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == guard_id)
    social_prefix = frozen(contract.SOCIAL_RECORD, social, contract.SOCIAL_CASE)
    design_prefix = frozen(contract.DESIGN_RECORD, prior, contract.DESIGN_CASE)
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='spartan-rover-', dir=args.artifacts))
    metadata, output = capture(args, case, social_prefix, design_prefix, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan Rover recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan Rover capture failed: {error}', file=sys.stderr)
        raise
