#!/usr/bin/env python3
"""Record original capital lab calls and first rival research targets."""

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

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_first_research_targets_contract as contract
from state_trace import ai_hive_capital_guard_original as map_ui
from state_trace import ai_later_opening_original as later, ai_opening_original as opening
from state_trace import ai_spartan_expansion_contract as census, ai_technology_original as technology, original
from state_trace import ai_university_social_completion_original as spatial
from state_trace import diplomacy_live_original as diplomacy, world_locations_original as locations
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_first_research_targets_win.py')


def fingerprint():
    digest = hashlib.sha256((later.fingerprint() + technology.fingerprint() + map_ui.fingerprint()
                             + locations.fingerprint() + diplomacy.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 census.SOURCE, Path(spatial.__file__), SOURCE.with_name('ai_research_completion_win.py')):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class FirstTargetDriver(technology.TechnologyDriver):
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
    old_suite = read_json(later.CASES)
    case, = old_suite['cases']
    previous = read_json(contract.PREFIX_RECORD)
    if previous['repeat'] != 2 or previous['reference']['adapter_sha256'] != later.fingerprint():
        raise ProtocolError('Original first research requires the frozen later-opening reference')
    count = len(case_input['actions'])
    if case_input != dict(fixture=dict(case['input']['fixture'], profile=contract.PROFILE),
                          actions=case['input']['actions'][:count]) or count != 4:
        raise ProtocolError('Original first research changed its four-checkpoint stock route')
    return previous['reference'], validate_observations(previous, old_suite)[case['id']]['checkpoints'][:count]


def native_names(driver):
    memory = original.NativeMemory(driver)
    try:
        return {str(tech): memory.text(memory.image_word(technology.TECH_DEFINITIONS + tech * technology.TECH_STRIDE + 4))
                for tech in contract.TECH_IDS}
    finally:
        memory.close()


def read_map(driver, vision, frame, raw, world, baseline):
    tiles = locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    if baseline is None:
        baseline = tiles
    with vision.Image.open(frame) as image:
        view = map_ui.paint(image.convert('RGB'), vision, 2100 + raw['turn'])
    world.update(terrain=census.terrain(baseline, tiles),
                 native_entity_locations=spatial.locations(world, tiles), native_diplomacy=diplomacy.native_diplomacy(driver),
                 presentation=view)
    current = original.native(driver)
    later.production.read_home_bases(driver, current['units'])
    if current != raw:
        frame.with_suffix('.after-map.native.json').write_text(json.dumps(current, indent=2) + '\n')
        raise ProtocolError('Original first research world changed during the settled map read')
    return baseline


def capture(args, case, directory):
    reference, expected = read_prefix(case['input'])
    with ExitStack() as close:
        observer = original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = original.transport.base.ContextVision()
        close.callback(vision.vision.close)
        driver = FirstTargetDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original first research changed the frozen map or executable')
        first = original.setup(driver, observer, vision, directory, case['input']['fixture']['reference_rng_seed'])
        identities = later.AdditiveOpeningIdentity(first)
        previous = baseline = None
        points = []
        for turn, old in enumerate(expected, 1):
            label = old['id']
            if turn > 1:
                original.timing.hold_units(driver)
                if turn == 3:
                    opening.wait_turn_complete(driver, vision, directory / f'{label}-held.png')
                    driver.arm_after_hold(0)
                opening.next_turn(driver, vision, directory, label, turn)
            frame = directory / f'{label}.png'
            raw = original.stable(driver, vision, frame, 45, turn)
            world = identities.observe(driver, raw, previous)
            if world != old['state']:
                raise ProtocolError(f'Original first research changed the frozen {label} world')
            (directory / f'{label}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if turn > 1:
                baseline = read_map(driver, vision, frame, raw, world, baseline)
            points.append(dict(id=label, after_action=label, state=world))
            previous = raw
            (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        names = native_names(driver)
        events = driver.finish()
        calls = contract.check_events([point['state'] for point in points], events)
        points[-1]['state']['first_research_targets'] = dict(technology_labels=names, events=events, calls=calls)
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
        raise ProtocolError('Undeclared original first research case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Original first research artifacts: {directory}', file=sys.stderr, flush=True)
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original first research recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original first research capture failed: {error}', file=sys.stderr)
        raise
