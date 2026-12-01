#!/usr/bin/env python3
"""Record the original natural University Commons and subsequent worker allocation."""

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
from state_trace import ai_city_growth_original as growth
from state_trace import ai_facility_completion_original as facility
from state_trace import ai_morgan_research_award_original as archive
from state_trace import ai_recreation_commons_contract as contract
from state_trace import ai_rival_expansion_stock_original as stock
from state_trace import ai_rival_pods_original as pods
from state_trace import ai_spartan_colony_continuation_original as route, original
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_recreation_commons_win.py')


def fingerprint():
    digest = hashlib.sha256((route.fingerprint() + facility.fingerprint() + growth.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class CommonsDriver(facility.CompletionDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def archived_worlds(case_input):
    reference, previous, points = archive.read_archive(contract.PREFIX_RECORD, route.contract.CASES, route.fingerprint())
    frozen = previous['input']
    fixture = dict(frozen['fixture'], profile=contract.PROFILE)
    del fixture['watch_spartan_turns'], fixture['continuation_years']
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    if case_input != dict(fixture=fixture, actions=frozen['actions'], checkpoints=plan):
        raise ProtocolError('Original Commons changed a declared farm-map input or action')
    tiles = points[0]['state']['terrain']['tiles']
    expected, maps = {}, {}
    for point in points:
        expected[point['id']] = point['state']
        tiles = contract.census.recover_terrain(tiles, point['state']['terrain'])
        maps[point['id']] = tiles
    return reference, expected, maps


def city_fields(driver, raw):
    work = growth.city_work(driver, raw)
    city = growth.university_base(raw)
    memory = original.NativeMemory(driver)
    try:
        address = growth.BASE_TABLE + growth.BASE_STRIDE * city['runtime_id']
        flags = memory.read(memory.address(address + facility.facility.FACILITY_BYTE_OFFSET), 1)[0]
        if (city['runtime_id'], stock.opening.project_name(memory, -6)) != (2, 'recreation-commons'):
            raise ProtocolError('Original Commons lost the independent native city or loaded facility definition')
    finally:
        memory.close()
    return dict(work, facility_bits_0_7=flags, specialist_codes=city['doctor_codes'])


def capture(args, case, directory):
    reference, archived, terrain = archived_worlds(case['input'])
    fixture = case['input']['fixture']
    with ExitStack() as close:
        setup_vision, vision = original.base.FactionVision(), pods.ColonyVision()
        close.callback(setup_vision.vision.close)
        close.callback(vision.vision.close)
        driver = CommonsDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        paths = driver.work / 'game/maps'
        for path in paths.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        sites = {tuple(site) for site in fixture['mineral_resource_sites']}
        map_data = pods.farm_resource_map(sites)
        map_sha = hashlib.sha256(map_data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original Commons changed the frozen farm map or executable')
        (paths / 'PLANET.MP').write_bytes(map_data)
        raw = original.setup(driver, setup_vision, vision, directory, fixture['reference_rng_seed'])
        pods.read_initial_census(driver, raw, sites)
        turn, baseline, points = 1, None, []
        for action in case['input']['actions']:
            label = action['id']
            if action['kind'] == 'hold-human-and-end-turn':
                if turn == contract.TURN:
                    stock.prepare_round(driver, vision, directory, label)
                    original.timing.hold_units(driver)
                    stock.opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(contract.CITY_SLOT)
                turn += 1
                raw = stock.advance_round(driver, vision, directory, label, turn)
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if label not in archived:
                continue
            frozen = archived[label]
            world, tiles = route.prior.guard.snapshot(driver, raw)
            if any(frozen[key] != value for key, value in world.items()) or terrain[label] != tiles:
                raise ProtocolError(f'Original Commons diverged from the frozen original world at {label}')
            if label in contract.CHECKPOINTS:
                if baseline is None:
                    baseline = tiles
                with vision.Image.open(directory / f'{label}.png') as image:
                    paint = route.map_paint(image.convert('RGB'), vision, 2100 + turn, world['bases'][0]['project']['id'])
                if paint != frozen['spartan_colony_continuation_presentation']:
                    raise ProtocolError(f'Original Commons lost the frozen viewport geometry at {label}')
                world.update(presentation=paint, terrain=contract.census.terrain(baseline, tiles),
                             native_entity_locations=route.prior.social.locations(world, tiles),
                             university_city_work=city_fields(driver, raw))
                if original.native(driver) != raw:
                    raise ProtocolError(f'Original Commons changed while reading settled coordinates at {label}')
                points.append(dict(id=label, after_action=label, state=world))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        events = driver.finish()
        points[-1]['state']['university_commons_trace'] = contract.normalize([p['state'] for p in points], events)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        prefix_sha256=hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original Recreation Commons case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Commons recorder changed during recording')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Commons capture failed: {error}', file=sys.stderr)
        raise
