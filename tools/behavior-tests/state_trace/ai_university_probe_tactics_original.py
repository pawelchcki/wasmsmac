#!/usr/bin/env python3
"""Record the original University Probe's world-map and research choices."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_probe_guard_original as guard
from state_trace import ai_hive_probe_theft_original as prior
from state_trace import ai_pirate_combat_original as camera
from state_trace import ai_unit_design_unlock_original as unlock
from state_trace import ai_university_bonus_original as bonus
from state_trace import ai_university_probe_tactics_contract as contract
from state_trace import ai_university_social_completion_original as spatial
from state_trace.schema import ALGORITHM, validate_reference_output
from ui.spatial import VIEWPORT_SPACE
from ui.vision import VisionError


WINDOWS_HELPER = SOURCE.with_name('ai_university_probe_tactics_win.py')
original, live, locations = guard.original, guard.live, guard.locations


def fingerprint():
    digest = hashlib.sha256((guard.fingerprint() + unlock.fingerprint() + bonus.fingerprint()
                             + camera.fingerprint() + locations.fingerprint()).encode())
    for path in (SOURCE, WINDOWS_HELPER, contract.SOURCE, contract.CASES, contract.DOCUMENT,
                 Path(contract.census.__file__), Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class UniversityProbeDriver(prior.TheftDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WINDOWS_HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, paths))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def load_source(game, knows_ecology):
    path, = [item for item in game.iterdir() if item.is_file() and item.name.casefold() == 'univ.txt']
    stock = path.read_bytes()
    marker, token = unlock.SOURCE_MARKER, unlock.TOKEN
    if stock.count(marker) != 1 or marker.count(token) != 1:
        raise ProtocolError('Original University Probe fixture needs the stock University source bonuses')
    row = marker.replace(token, token + b' TECH, Ecology,') if knows_ecology else marker
    edited = stock.replace(marker, row + b', UNIT, 6')
    path.write_bytes(edited)
    if path.read_bytes() != edited:
        raise ProtocolError('Original University Probe source failed exact input readback')
    return hashlib.sha256(stock).hexdigest(), hashlib.sha256(edited).hexdigest()


def stage(driver, raw, knows_ecology):
    sites = contract.SITES
    guard.attest_city_scout(raw, sites)
    actor, = [row for row in raw['units'] if (row['owner'], row['prototype_id']) == (3, 6)]
    owner, = [row for row in raw['players'] if row['id'] == 3]
    if ((actor['runtime_id'], [actor['x'], actor['y']], actor['damage'], actor['order_code'], actor['movement_spent'])
            != (3, sites['probe_home'], 0, 0, 0) or owner['owned_tech_ids'] != ([2, 6] if knows_ecology else [2])):
        raise ProtocolError('Original University Probe fixture did not produce the declared actor and source technologies')
    expected_world = deepcopy(raw)
    x, y = sites['probe_adjacent']
    expected_world['units'][actor['runtime_id']].update(x=x, y=y)
    expected_diplomacy = live.native_diplomacy(driver)
    memory = original.NativeMemory(driver)
    process = Path(memory.file.name).parent
    pid = int(process.name)
    try:
        array = memory.image_word(locations.MAP_TILE_POINTER)
        half_width = raw['map']['width'] // 2

        def tile(x, y):
            return array + locations.MAP_RECORD_BYTES * (half_width * y + x // 2)

        with Path(memory.file.name).open('r+b', buffering=0) as writer:
            os.kill(pid, signal.SIGSTOP)
            try:
                prior.wait_private_stop(process)
                home, destination, city = (tile(*sites[key]) for key in ('probe_home', 'probe_adjacent', 'gaia'))
                home_cell, destination_cell, city_cell = (memory.read(addr, locations.MAP_RECORD_BYTES)
                                                           for addr in (home, destination, city))
                stack = [unit for unit in raw['units'] if [unit['x'], unit['y']] == sites['probe_home']]
                if (len(stack) != 2 or any(unit['owner'] != 3 for unit in stack)
                        or any([unit['x'], unit['y']] == sites['probe_adjacent'] for unit in raw['units'])
                        or (home_cell[8] & 3, destination_cell[8] & 3, city_cell[8] & 3) != (3, 0, 3)
                        or (home_cell[4], destination_cell[4], city_cell[4]) != (8, 2, 2)
                        or destination_cell[0] >> 5 < 3 or (destination_cell[7], city_cell[7]) != (1, 1)):
                    raise ProtocolError('Original University or target map tiles differ from the declared fixture')

                def put(address, data):
                    memory.read(address, len(data))
                    if os.pwrite(writer.fileno(), data, address) != len(data) or memory.read(address, len(data)) != data:
                        raise ProtocolError('Original University Probe fixture failed private input readback')

                actors = prior.first.units
                unit_record = memory.address(actors.UNIT_TABLE + actors.UNIT_STRIDE * actor['runtime_id'])
                city_visibility = memory.address(actors.BASE_TABLE) + prior.maps.BASE_VISIBILITY
                if memory.read(city_visibility, 1) != b'\x02':
                    raise ProtocolError('Original Gaian target city already has an undeclared foreign sight bit')
                put(destination + 8, struct.pack('<I', memory.word(destination + 8) | locations.VEHICLE_PRESENT))
                put(destination + 2, bytes([(destination_cell[2] & 0xF0) | 3]))
                put(unit_record, struct.pack('<hh', x, y))
                for field in (destination + 4, city + 4, city_visibility):
                    put(field, b'\x0A')
            finally:
                os.kill(pid, signal.SIGCONT)
    finally:
        memory.close()
    pairs = ((1, 3), (3, 1))
    live.stage_contact(driver, [{'from': a, 'to': b, 'prior_status': 0, 'initial_status': 24} for a, b in pairs])
    for a, b in pairs:
        expected_diplomacy['relationships'][f'player:{a}']['status'][b] = 24
    if original.native(driver) != expected_world or live.native_diplomacy(driver) != expected_diplomacy:
        raise ProtocolError('Original University Probe placement changed unrelated projected world or relationship fields')
    return actor['runtime_id']


def notice_paint(vision, image, knows_ecology):
    original_modal = prior.probe.COMBAT
    lines = [('caption', 'OPERATIONS DIRECTOR', (390, 257, 840, 283))]
    if knows_ecology:
        lines.append(('mission', 'THE UNIVERSITY PROBE TEAM HAS DOWNLOADED OUR WORLD MAP!', (382, 280, 840, 310)))
    else:
        lines.extend(contract.TECH_NOTICE_LINES)
    elements = []
    for name, label, box in lines:
        observed = original_modal.setup.contrasted(vision.vision, image, box, dark=False)
        if observed != label:
            raise VisionError(f'Original University Probe notice {name} reads {observed}')
        elements.append(original_modal.glyph_element(image, name, label, box, original_modal.DIALOG_INK))
    return {'space': VIEWPORT_SPACE, 'size': list(image.size), 'view': 'operations-director',
            'notice_bounds': bonus.notice_frame(image), 'text': elements,
            'ok': prior.probe.dark_control(vision, image, (180, 418, 842, 445), 'OK')}


def native_probe(driver, world):
    actor = contract.team(world)
    memory = original.NativeMemory(driver)
    try:
        units = prior.first.units
        address = memory.address(units.UNIT_TABLE + units.UNIT_STRIDE * actor['native_slot'])
        raw = memory.read(address, units.UNIT_STRIDE)
        if raw[14] != 3 or struct.unpack_from('<h', raw, 10)[0] != 6:
            raise ProtocolError('Original University Probe live slot changed owner or design')
        active = memory.image_word(prior.ACTIVE_FACTION)
        tech = memory.read(memory.address(prior.TECH_OWNERSHIP), 7)
        return {'active_faction': active, 'applied_physics_owner_mask': tech[3], 'centauri_ecology_owner_mask': tech[6],
                'team_fields': {'visibility_mask': raw[39], 'probe_action': raw[44], 'probe_sabotage': raw[45], 'morale': raw[36]}}
    finally:
        memory.close()


def observe(driver, vision, directory, phase, knows_ecology, baseline):
    frame = directory / f'{phase}.png'
    modal = phase == 'notice'
    turn = 2 if phase == 'settled' else 1
    previous, error = None, None
    deadline = time.monotonic() + 50
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        raw = original.native(driver)
        diplomacy = live.native_diplomacy(driver)
        try:
            if (raw['turn'], diplomacy['modal'], diplomacy['session']) != (turn, int(modal), 0):
                raise VisionError('Original University Probe turn or modal state has not settled')
            with vision.Image.open(frame) as shot:
                image = shot.convert('RGB')
            if image.size != (1024, 768):
                raise VisionError('Original University Probe requires the original unscaled viewport')
            paint = notice_paint(vision, image, knows_ecology) if modal else prior.map_paint(vision, image, 2100 + turn)
            world = prior.first.stock.colony_state(driver, deepcopy(raw))
            tiles = locations.tiles_at_checkpoint(driver, raw['map'])['tiles']
            intelligence = prior.maps.capture_map(driver, world)
            if intelligence.pop('tile_visibility_masks') != [row[6] for row in tiles]:
                raise VisionError('Original University Probe tile visibility reads have not settled')
            world.update(diplomacy=diplomacy, native_probe=native_probe(driver, world), base_knowledge=intelligence,
                         terrain=contract.census.terrain(baseline if baseline is not None else tiles, tiles),
                         native_entity_locations=spatial.locations(world, tiles), native_camera=camera.camera_position(driver),
                         presentation=paint)
            if world == previous:
                (directory / f'{phase}.native.private.json').write_text(json.dumps(raw, indent=2) + '\n')
                (directory / f'{phase}.terrain.private.json').write_text(json.dumps(tiles) + '\n')
                return raw, world, tiles
            previous = world
        except VisionError as fault:
            previous, error = None, fault
        time.sleep(.25)
    raise ProtocolError(f'Original University Probe did not settle at {phase}: {error}')


def contains(box, point):
    return box[0] <= point[0] < box[2] and box[1] <= point[1] < box[3]


def make_point(phase, state):
    return dict(id=phase, after_action=phase, state=state)


def capture(args, case, directory):
    fixture = case['input']['fixture']
    contract.check_input(case['input'])
    knows_ecology = fixture['grant_ecology']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for an independent original University Probe session')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), original.transport.base.ContextVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = UniversityProbeDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        game = driver.work / 'game'
        for path in (game / 'maps').iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = original.base.arid_map()
        (game / 'maps' / 'PLANET.MP').write_bytes(terrain)
        source, edited = load_source(game, knows_ecology)
        original.setup(driver, setup, vision, directory, fixture['reference_rng_seed'])
        original.timing.hold_units(driver)
        prior.attack.opening.wait_turn_complete(driver, vision, directory / 'turn-ready.png')
        raw, held, baseline = observe(driver, vision, directory, 'held', knows_ecology, None)
        points = [make_point('held', held)]
        slot = stage(driver, raw, knows_ecology)
        _, prepared, _ = observe(driver, vision, directory, 'prepared', knows_ecology, baseline)
        points.append(make_point('prepared', prepared))
        turn_control = prepared['presentation']['elements']['turn-complete']['bounds']
        if not contains(turn_control, contract.TURN):
            raise ProtocolError('Original University Probe turn click escaped its measured control')
        driver.arm_after_hold(slot)
        driver.click(*contract.TURN)
        _, notice, _ = observe(driver, vision, directory, 'notice', knows_ecology, baseline)
        before_ack = [json.loads(row) for row in driver.events.read_text().splitlines()]
        if before_ack[:2] != [{'kind': 'started'}, {'kind': 'ready'}]:
            raise ProtocolError('Original University Probe observer did not report its tested arm state')
        points.append(make_point('notice', notice))
        (directory / 'progress.json').write_text(json.dumps(points, indent=2) + '\n')
        if not contains(notice['presentation']['ok']['bounds'], contract.OK):
            raise ProtocolError('Original University Probe notice click escaped its measured control')
        driver.click(*contract.OK)
        _, settled, _ = observe(driver, vision, directory, 'settled', knows_ecology, baseline)
        points.append(make_point('settled', settled))
        events = driver.finish()
        if events[:len(before_ack) - 2] != before_ack[2:]:
            raise ProtocolError('Original University Probe pre-acknowledgment native observations changed')
        settled['probe_tactics'] = contract.normalize(points, events, len(before_ack) - 2, knows_ecology)
        output = {'checkpoints': points}
        validate_reference_output(output, case['input'])
        (directory / 'progress.json').write_text(json.dumps(output, indent=2) + '\n')
        metadata = dict(driver.metadata, map_sha256=hashlib.sha256(terrain).hexdigest(), university_source_sha256=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, edited, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original University Probe fixture')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    rows, common, sources = [], None, {}
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, edited, output = capture(args, case, directory)
        if common is not None and common != metadata:
            raise ProtocolError('Original University Probe branches used differing stock assets or runtimes')
        common = metadata
        sources[case['id']] = edited
        rows.append(dict(id=case['id'], status='ok', output=output))
    contract.check_pair(rows)
    if fingerprint() != initial:
        raise ProtocolError('Original University Probe adapter changed during capture')
    write_response(dict(common, contract=ALGORITHM, profile=contract.PROFILE, adapter_sha256=initial,
                        loaded_source_sha256=sources), rows)


if __name__ == '__main__':
    main()
