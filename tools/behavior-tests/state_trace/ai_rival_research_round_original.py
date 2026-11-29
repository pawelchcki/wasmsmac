#!/usr/bin/env python3
"""Record one original farm-map round with awards at three rival capitals."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_first_research_targets_original as early
from state_trace import ai_morgan_research_award_original as award
from state_trace import ai_rival_research_round_contract as contract
from state_trace import ai_rival_pods_original as pods, ai_technology_original as technology, original
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_rival_research_round_win.py')


def fingerprint():
    digest = hashlib.sha256((award.fingerprint() + pods.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class RivalResearchDriver(technology.TechnologyDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def read_prefix(case_input):
    reference, old, points = award.read_archive(contract.PREFIX_RECORD, pods.CASES, pods.fingerprint())
    actions = old['input']['actions'][:11]
    fixture = dict(old['input']['fixture'], profile=contract.PROFILE)
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original rival research replaced an accepted farm-map input, action or checkpoint')
    available = {action['id'] for action in actions}
    return reference, {row['id']: row['state'] for row in points if row['after_action'] in available}


def native_names(driver):
    memory = original.NativeMemory(driver)
    try:
        return {str(tech): memory.text(memory.image_word(technology.TECH_DEFINITIONS + tech * technology.TECH_STRIDE + 4))
                for tech in contract.TECH_IDS}
    finally:
        memory.close()


def map_paint(image, vision, year):
    if image.size != (1024, 768):
        raise VisionError('Original rival research requires the unscaled map viewport')
    glyph = spatial.bloom.glyph
    return spatial.rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {year}', (784, 726, 900, 741), spatial.bloom.TEAL),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
        'gaia-city': glyph(image, vision, "GAIA'S LANDING", (430, 232, 600, 247), spatial.guard.camera.BASE_LABEL_COLOR),
        'gaian-unit': glyph(image, vision, 'FORMERS', (29, 638, 118, 655), spatial.bloom.GREEN),
    })


def read_map(driver, vision, frame, raw, world, baseline):
    tiles = pods.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    if baseline is None:
        baseline = tiles
    with vision.Image.open(frame) as image:
        paint = map_paint(image.convert('RGB'), vision, raw['turn'] + 2100)
    world.update(terrain=early.census.terrain(baseline, tiles),
                 native_entity_locations=spatial.locations(world, tiles),
                 native_diplomacy=early.diplomacy.native_diplomacy(driver), presentation=paint)
    current = original.native(driver)
    early.later.production.read_home_bases(driver, current['units'])
    if current != raw:
        frame.with_suffix('.after-map.native.json').write_text(json.dumps(current, indent=2) + '\n')
        raise ProtocolError('Original rival research changed during the settled map read')
    return baseline


def capture(args, case, directory):
    reference, expected = read_prefix(case['input'])
    fixture = case['input']['fixture']
    with ExitStack() as close:
        observer = original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = RivalResearchDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        sites = {tuple(tile) for tile in fixture['mineral_resource_sites']}
        data = pods.farm_resource_map(sites)
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original rival research changed its frozen farm map or executable')
        raw = original.setup(driver, observer, vision, directory, fixture['reference_rng_seed'])
        census = pods.read_initial_census(driver, raw, sites)
        turn = 1
        points = []
        baseline = None
        for action in case['input']['actions']:
            label = action['id']
            if action['kind'] == 'hold-human-and-end-turn':
                if turn == 10:
                    pods.stock.prepare_round(driver, vision, directory, label)
                    original.timing.hold_units(driver)
                    pods.stock.opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(0)
                turn += 1
                raw = pods.stock.advance_round(driver, vision, directory, label, turn)
            world = pods.stock.colony_state(driver, raw)
            if turn == 1:
                world['initial_tile_census'] = census
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if label in expected and world != expected[label]:
                raise ProtocolError(f'Original rival research changed the frozen {label} farm-map world')
            if label in contract.CHECKPOINTS:
                baseline = read_map(driver, vision, directory / f'{label}.png', raw, world, baseline)
                points.append(dict(id=label, after_action=label, state=world))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        names = native_names(driver)
        events = driver.finish()
        points[-1]['state']['rival_research_round'] = contract.normalize([point['state'] for point in points], events, names)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        reference = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256,
                         prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return reference, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original rival research case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original rival research artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original rival research recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original rival research round capture failed: {error}', file=sys.stderr)
        raise
