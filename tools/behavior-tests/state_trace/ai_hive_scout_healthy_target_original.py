#!/usr/bin/env python3
"""Record the original Hive Scout evaluating a matched healthy target."""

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
from state_trace import ai_facility_maintenance_original as economy
from state_trace import ai_hive_chopper_original as aerial
from state_trace import ai_hive_scout_healthy_target_contract as contract
from state_trace import ai_rival_attack_original as prior
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_hive_scout_healthy_target_win.py')
original = prior.original


def fingerprint():
    digest = hashlib.sha256((prior.fingerprint() + aerial.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.INJURED_RECORD,
                 Path(economy.__file__), Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class HealthyTargetDriver(prior.AttackDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def read_injured():
    saved, suite = read_json(contract.INJURED_RECORD), read_json(contract.INJURED_CASES)
    case, = suite['cases']
    if saved['repeat'] != 2 or saved['reference']['adapter_sha256'] != prior.fingerprint():
        raise ProtocolError('Original healthy Scout requires the frozen injured-target recorder')
    return saved['reference'], validate_observations(saved, suite)[case['id']]['checkpoints']


def world(driver, vision, folder, name, raw, fixture, baseline=None):
    state = prior.snapshot(driver, raw, fixture)
    tiles = prior.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    frame = folder / f'{name}-paint.png'
    driver.snapshot(frame)
    with vision.Image.open(frame) as png:
        paint = aerial.map_ui.paint(png.convert('RGB'), vision, 2100 + raw['turn'])
    state.update(diplomacy=aerial.LIVE.native_diplomacy(driver),
                 treasuries=economy.read_maintenance_state(driver, state)['treasuries'],
                 native_entity_locations=spatial.locations(state, tiles),
                 world_tiles=contract.air.expansion.terrain(tiles if baseline is None else baseline, tiles),
                 presentation={'paint': paint, 'native': aerial.combat_ui.native_presentation(driver)})
    return state, tiles


def capture(args, case, folder):
    fixture = case['input']['fixture']
    contract.check_input(fixture)
    reference, injured = read_injured()
    with ExitStack() as close:
        roster = original.base.FactionVision()
        close.callback(roster.vision.close)
        vision = prior.stock.ColonyVision()
        close.callback(vision.vision.close)
        driver = HealthyTargetDriver(args.assets, args.wine, folder)
        close.callback(driver.close)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if (map_sha, driver.metadata['executable_sha256']) != (reference['map_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original healthy Scout changed the frozen map or executable')
        original.setup(driver, roster, vision, folder, fixture['reference_rng_seed'])
        original.timing.hold_units(driver)
        prior.opening.wait_turn_complete(driver, vision, folder / 'human-held.png')
        raw = original.native(driver)
        held, baseline = world(driver, vision, folder, 'human-held', raw, fixture)
        raw = prior.stage_encounter(driver, raw, fixture)
        ready, _ = world(driver, vision, folder, 'prepared', raw, fixture, baseline)
        driver.arm_after_hold(1)
        driver.click(890, 584)
        settled = prior.stable_phase(driver, vision, folder / 'settled.png', fixture, 'map')
        raw = original.native(driver)
        after, _ = world(driver, vision, folder, 'resolved', raw, fixture, baseline)
        if {key: after[key] for key in settled} != settled:
            raise ProtocolError('Original healthy Scout world moved after settling')
        events = driver.finish()
        points = [dict(spec, state=state) for spec, state in zip(case['input']['checkpoints'], (held, ready, after), strict=True)]
        (folder / 'progress.json').write_text(json.dumps(dict(points=points, events=events), indent=2) + '\n')
        after['scout_healthy_target'] = contract.normalize(points, fixture, events, injured)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256,
                        injured_reference_sha256=hashlib.sha256(contract.INJURED_RECORD.read_bytes()).hexdigest())
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original healthy Scout case')
    initial = fingerprint()
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    metadata, output = capture(args, case, folder)
    if fingerprint() != initial:
        raise ProtocolError('Original healthy Scout recorder changed during capture')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original healthy Scout capture failed: {error}', file=sys.stderr)
        raise
