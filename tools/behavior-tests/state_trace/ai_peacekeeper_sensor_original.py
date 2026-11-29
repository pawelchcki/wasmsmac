#!/usr/bin/env python3
"""Record the naturally produced original Peacekeeper Formers choosing and completing its work."""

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
from state_trace import ai_morgan_research_award_original as replay
from state_trace import ai_peacekeeper_sensor_contract as contract
from state_trace import ai_rival_expansion_stock_original as stock
from state_trace import ai_rival_former_original as former, original
from state_trace import ai_rival_research_round_original as prior
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_peacekeeper_sensor_win.py')


def fingerprint():
    digest = hashlib.sha256((former.fingerprint() + prior.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class SensorDriver(former.FormerDriver):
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
    reference, old, points = replay.read_archive(contract.PREFIX_RECORD, stock.CASES, stock.fingerprint())
    actions = old['input']['actions'][:22]
    fixture = dict(old['input']['fixture'], profile=contract.PROFILE)
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original Peacekeeper work replaced a declared stock input or action')
    available = {action['id'] for action in actions}
    return reference, {row['id']: row['state'] for row in points if row['after_action'] in available}


def read_map(driver, vision, frame, raw, world, baseline):
    tiles = former.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    if baseline is None:
        baseline = tiles
    with vision.Image.open(frame) as image:
        paint = prior.map_paint(image.convert('RGB'), vision, raw['turn'] + 2100)
    actor, = [row for row in raw['units'] if row['runtime_id'] == contract.SLOT]
    index = {tuple(row[1:3]): row for row in tiles}
    world.update(terrain=prior.early.census.terrain(baseline, tiles),
                 native_entity_locations=spatial.locations(world, tiles),
                 native_diplomacy=prior.early.diplomacy.native_diplomacy(driver), presentation=paint,
                 sensor_native={'former_work_counter': actor['work'], 'target_tile_record': index[tuple(contract.TILE)]})
    current = original.native(driver)
    stock.production.read_home_bases(driver, current['units'])
    if current != raw:
        frame.with_suffix('.after-map.native.json').write_text(json.dumps(current, indent=2) + '\n')
        raise ProtocolError('Original Peacekeeper work changed during the settled native map read')
    return baseline


def capture(args, case, directory):
    reference, expected = read_prefix(case['input'])
    with ExitStack() as close:
        observer = original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = stock.ColonyVision()
        close.callback(vision.vision.close)
        driver = SensorDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original Peacekeeper work changed its frozen stock map or executable')
        raw = original.setup(driver, observer, vision, directory, case['input']['fixture']['reference_rng_seed'])
        turn = 1
        baseline = None
        points = []
        for action in case['input']['actions']:
            label = action['id']
            if action['kind'] == 'hold-human-and-end-turn':
                if turn == 18:
                    stock.prepare_round(driver, vision, directory, label)
                    original.timing.hold_units(driver)
                    stock.opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(contract.SLOT)
                turn += 1
                raw = stock.advance_round(driver, vision, directory, label, turn)
            world = stock.colony_state(driver, raw)
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if label in expected and world != expected[label]:
                raise ProtocolError(f'Original Peacekeeper work changed the frozen {label} stock world')
            if label in contract.CHECKPOINTS:
                baseline = read_map(driver, vision, directory / f'{label}.png', raw, world, baseline)
                points.append(dict(id=label, after_action=label, state=world))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        definition = former.work_definition(driver, contract.ACTION)
        events = driver.finish()
        points[-1]['state']['peacekeeper_sensor'] = contract.normalize([point['state'] for point in points], events, definition)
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
        raise ProtocolError('Undeclared original Peacekeeper work case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original Peacekeeper work artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Peacekeeper work recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Peacekeeper work capture failed: {error}', file=sys.stderr)
        raise
