#!/usr/bin/env python3
"""Record Spartan Recon Rover availability and original later AI decisions."""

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
from state_trace import ai_spartan_recon_use_contract as contract
from state_trace import ai_spartan_rover_original as prior
from state_trace.schema import ALGORITHM, validate_reference_output
from ui import workshop_research_auto_design_original as auto
from ui.vision import VisionError


DIRECTORY = Path(__file__).resolve().parent
WINDOWS_HELPER = DIRECTORY / 'ai_spartan_recon_use_win.py'
original, bloom, social, guard, rendering = prior.original, prior.bloom, prior.social, prior.guard, prior.rendering


def fingerprint():
    digest = hashlib.sha256(prior.fingerprint().encode())
    for path in (Path(__file__), WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 Path(auto.__file__), Path(auto.audio.__file__), Path(auto.spatial.__file__),
                 Path(auto.bounds.__code__.co_filename)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class ReconUseDriver(prior.RoverDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def proposal(driver, vision, directory):
    label = contract.PROPOSAL
    items = rendering.frame(driver, vision, directory / f'{label}.png',
                            lambda image: auto.proposals_layout(image, vision.vision, 'no'))
    state, tiles = prior.with_designs(driver, guard.snapshot(driver, original.native(driver)))
    state['design_proposal_presentation'] = rendering.viewport({row['id']: row for row in items})
    option = next(row for row in items if row['id'] == 'proposal-ok')
    left, top, right, bottom = option['bounds']
    driver.click((left + right) // 2, (top + bottom) // 2)
    return state, tiles


def colony_view(image, vision, year):
    glyph = bloom.glyph
    box = (35, 640, 107, 656)
    crop = image.crop(box)
    ocr = vision.vision
    mask = ocr.Image.new('L', crop.size, 255)
    mask.putdata([0 if pixel == bloom.GREEN else 255 for pixel in crop.getdata()])
    padded = ocr.ImageOps.expand(mask, 4, 255)
    size = (padded.width * 2, padded.height * 2)
    readings = [ocr.text(padded.resize(size, mode))
                for mode in (ocr.Image.Resampling.NEAREST, ocr.Image.Resampling.LANCZOS)]
    if readings != ['COLONY POD', 'COLONY POD']:
        raise VisionError('Original Colony Pod glyphs do not match the measured HUD')
    return rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (410, 230, 618, 247), guard.camera.BASE_LABEL_COLOR),
        'gaian-unit': {'label': 'COLONY POD', 'bounds': auto.bounds(image, box, {bloom.GREEN}),
                       'measurement': 'glyph-pixels'},
    })


def map_state(driver, vision, directory, year):
    if year < 2132:
        return prior.map_state(driver, vision, directory, year)
    paint = rendering.frame(driver, vision, directory / f'paint-{year}.png',
                            lambda image: colony_view(image, vision, year))
    state, tiles = prior.with_designs(driver, guard.snapshot(driver, original.native(driver)))
    state['capital_guard_presentation'] = paint
    return state, tiles


def capture(args, case, prefix, guard_fixture, directory):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    observer = original.base.FactionVision()
    vision = bloom.stock.ColonyVision()
    driver = None
    try:
        driver = ReconUseDriver(args.assets, args.wine, directory)
        maps = driver.work / 'game' / 'maps'
        for item in maps.iterdir():
            if item.is_file() and item.suffix.casefold() == '.mp':
                item.unlink()
        terrain = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        if not driver.watches_armed:
            raise ProtocolError('Original Spartan Recon hardware missed pre-world arming')
        original.timing.hold_units(driver)
        held, entry = prior.map_state(driver, vision, directory, 2101)
        prepared = prior.with_designs(driver, guard.snapshot(driver, guard.stage(driver, original.native(driver), guard_fixture)))
        frames = {'held': (held, entry), 'prepared': prepared}
        previous_tiles = None
        for turn in range(2, fixture['registry_through_turn'] + 1):
            year = 2100 + turn
            original.timing.hold_units(driver)
            bloom.opening.wait_turn_complete(driver, vision, directory / f'ready-{year}.png')
            if year == 2112:
                frames.update(prior.gaian_research_round(driver, vision, directory))
                continue
            driver.click(890, 584)
            bloom.capture.settled_round(driver, vision, directory, year)
            state, tiles = map_state(driver, vision, directory, year)
            if year == 2103:
                state['second_round_terrain'] = rendering.contract.terrain(previous_tiles, tiles)
            frames[f'resolved-{year}'] = state, tiles
            previous_tiles = tiles
            if year == 2119:
                frames[contract.PROPOSAL] = proposal(driver, vision, directory)
                follow = directory / 'after-proposal'
                follow.mkdir()
                bloom.capture.settled_round(driver, vision, follow, year)
                frames[contract.DECLINED] = map_state(driver, vision, follow, year)
        for state, tiles in frames.values():
            state['terrain'] = rendering.contract.terrain(entry, tiles)
            state['university_locations'] = social.variant.view_university(state, tiles)
            state['native_entity_locations'] = social.locations(state, tiles)
        points = [dict(spec, state=frames[spec['id']][0]) for spec in case['input']['checkpoints']]
        events = driver.finish()
        (directory / 'progress.json').write_text(json.dumps({'points': points, 'events': events}, indent=2) + '\n')
        contract.check_prefix(frames, prefix)
        points[-1]['state']['spartan_recon_use_trace'] = contract.normalize(points, fixture, events)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256,
                        prior_spartan_rover_record_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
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
        raise ProtocolError('Undeclared original Spartan Recon use case')
    initial = fingerprint()
    case, = request['cases']
    guard_id = case['input']['fixture']['guard_first_case']
    guard_fixture = next(row['input']['fixture'] for row in read_json(guard.contract.CASES)['cases']
                         if row['id'] == guard_id)
    prefix = prior.frozen(contract.PREFIX_RECORD, prior, contract.PREFIX_CASE)
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='spartan-recon-use-', dir=args.artifacts))
    metadata, output = capture(args, case, prefix, guard_fixture, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Spartan Recon recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Spartan Recon capture failed: {error}', file=sys.stderr)
        raise
