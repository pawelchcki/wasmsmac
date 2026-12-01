#!/usr/bin/env python3
"""Record the original Pirates' Gunship assessment, battle and removal of a ship."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as economy
from state_trace import ai_morgan_research_award_original as archive
from state_trace import ai_pirate_combat_contract as contract
from state_trace import ai_pirate_combat_fixture as encounter
from state_trace import ai_pirate_naval_original as naval
from state_trace import ai_pirate_transport_original as transport
from state_trace import ai_rival_attack_original as attack
from state_trace import ai_university_social_completion_original as spatial
from state_trace import original, rendered_world_original as camera
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_pirate_combat_win.py')


def fingerprint():
    digest = hashlib.sha256((naval.fingerprint() + transport.fingerprint() + attack.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT, contract.PREFIX_RECORD,
                 Path(encounter.__file__), Path(spatial.__file__), Path(camera.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class NavalCombatDriver(attack.AttackDriver):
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
    reference, previous, points = archive.read_archive(contract.PREFIX_RECORD, naval.contract.CASES, naval.fingerprint())
    fixture = dict(previous['input']['fixture'], profile=contract.PROFILE, encounter=contract.DECLARED)
    del fixture['transport_mineral_input']
    plan = [dict(id=label, after_action=label) for label in contract.CHECKPOINTS]
    actions = [dict(id=label, kind=kind) for label, kind in contract.ACTIONS]
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=plan):
        raise ProtocolError('Original Pirates combat differs from the declared narrow encounter input')
    return reference, {point['id']: point['state'] for point in points[:2]}


def paint(image, vision, phase, turn):
    if image.size != (1024, 768):
        raise VisionError('Original naval combat requires the unscaled Gaian viewport')
    if phase == 'year-2102':
        return transport.paint(image, vision, 2100 + turn)
    glyph, teal = transport.MAP_UI.bloom.glyph, transport.MAP_UI.bloom.TEAL
    return transport.MAP_UI.rendering.viewport({
        'mission-year': glyph(image, vision, f'MISSION YEAR {2100 + turn}', (784, 726, 900, 741), teal),
        'turn-complete': glyph(image, vision, 'TURN COMPLETE', (835, 576, 966, 592), (228, 104, 24)),
    })


def camera_position(driver):
    memory = original.NativeMemory(driver)
    try:
        zoom, x, y = struct.unpack('<3i', memory.read(memory.address(camera.MAP_CONSOLE + camera.CAMERA_FIELDS), 12))
    finally:
        memory.close()
    return {'zoom_factor': zoom, 'target_tile': [x, y]}


def settled_world(driver, raw, world, phase, vision, directory, baseline):
    tiles = naval.locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
    index = {tuple(row[1:3]): row for row in tiles}
    sites = {key: index[tuple(xy)] for key, xy in contract.SITES.items()}
    contour_locations = {tuple(xy) for xy in contract.SITES.values()}
    projection = [row if tuple(row[1:3]) in contour_locations else row[:4] + [None] + row[5:] for row in tiles]
    if baseline is None:
        baseline = projection
    frame = directory / f'{phase}.png'
    with vision.Image.open(frame) as shot:
        geometry = paint(shot.convert('RGB'), vision, phase, raw['turn'])
    world.update(terrain=contract.census.terrain(baseline, projection), encounter_tiles=sites,
                 native_entity_locations=spatial.locations(world, tiles), presentation=geometry, native_camera=camera_position(driver),
                 diplomacy=transport.shared.LIVE.native_diplomacy(driver),
                 treasuries=economy.read_maintenance_state(driver, world)['treasuries'])
    if original.native(driver) != raw or world['diplomacy']['modal'] or world['diplomacy']['session']:
        raise ProtocolError(f'Original Pirates world or screen did not stay settled at {phase}')
    (directory / f'{phase}-terrain.private.json').write_text(json.dumps(tiles) + '\n')
    return baseline


def capture(args, case, directory):
    reference, archived = archived_worlds(case['input'])
    fixture = case['input']['fixture']
    with ExitStack() as close:
        setup_vision, vision = original.base.FactionVision(), naval.pods.ColonyVision()
        close.callback(setup_vision.vision.close)
        close.callback(vision.vision.close)
        driver = NavalCombatDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        game = driver.work / 'game'
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = naval.coast.coastal_ridge_map({tuple(tile) for tile in fixture['mineral_resource_input_sites']})
        map_sha = hashlib.sha256(data).hexdigest()
        roster_sha = naval.stage_roster(game, fixture['roster_substitution'])
        if (map_sha, roster_sha, driver.metadata['executable_sha256']) != (
                reference['map_sha256'], reference['roster_input_sha256'], reference['executable_sha256']):
            raise ProtocolError('Original Pirates combat changed the frozen coastal map, roster or executable')
        (maps / 'PLANET.MP').write_bytes(data)
        raw = original.setup(driver, setup_vision, vision, directory, fixture['reference_rng_seed'])
        baseline, points, turn = None, [], 1
        for action in case['input']['actions']:
            phase, kind = action['id'], action['kind']
            if kind == 'hold-human-and-end-turn':
                turn += 1
                raw = naval.stock.advance_round(driver, vision, directory, phase, turn)
            elif kind == 'stage-coastal-encounter':
                naval.stock.prepare_round(driver, vision, directory, phase)
                original.timing.hold_units(driver)
                naval.stock.opening.wait_turn_complete(driver, vision, directory / 'encounter-held.png')
                raw = encounter.stage(driver, original.native(driver))
                driver.snapshot(directory / f'{phase}.png')
                driver.arm_after_hold(6)
            world = naval.census(driver, raw)
            (directory / f'{phase}.native.json').write_text(json.dumps(raw, indent=2) + '\n')
            if phase in archived and any(archived[phase][key] != value for key, value in world.items()):
                raise ProtocolError(f'Original Pirates naval combat changed the archived opening at {phase}')
            if phase in contract.CHECKPOINTS:
                baseline = settled_world(driver, raw, world, phase, vision, directory, baseline)
                points.append(dict(id=phase, after_action=phase, state=world))
                (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        events = driver.finish()
        points[-1]['state']['pirate_naval_combat'] = contract.normalize([p['state'] for p in points], events)
        output = {'checkpoints': points}
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        validate_reference_output(output, case['input'])
        metadata = dict(driver.metadata, map_sha256=map_sha, roster_input_sha256=roster_sha, ocr_version=vision.vision.version,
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
        raise ProtocolError('Undeclared original Pirates naval combat case')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    case, = request['cases']
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Pirates combat recorder changed during recording')
    write_response(dict(metadata, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Pirates combat capture failed: {error}', file=sys.stderr)
        raise
