#!/usr/bin/env python3
"""Observe fresh original TRACE640 turns, project installation and city control."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_solar_flares_original as solar
from state_trace import ai_project_chain_replay_original as projects
from state_trace import chiron_preserve_turn_replay_original as replay
from state_trace import hive_datalinks_morgan_replay_contract as contract
from ui.vision import VisionError

original, prior, campaign, rover, paint = replay.original, replay.prior, replay.campaign, replay.rover, replay.paint


def fingerprint():
    upstream = replay.fingerprint() + solar.fingerprint() + projects.adapter_sha256()
    digest = sha256(upstream.encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_notice(image, vision):
    try:
        return 'solar-flares', solar.announcement(image, vision)
    except VisionError:
        pass
    caption, message = 'OPERATIONS DIRECTOR', 'THE HIVE (HIVE) BUILDS THE PLANETARY DATALINKS.'
    try:
        elements = [prior.glyph(image, vision, 'caption', (385, 147, 647, 168), paint.BLUE, caption),
                    prior.glyph(image, vision, 'message', (382, 454, 850, 481), paint.BLUE, message)]
    except VisionError:
        return None, []
    elements.append(paint.element('description', 'text', 'Project description',
                                  paint.bounds(image, (382, 172, 854, 401), {paint.BLUE}), 'glyph-pixels'))
    elements.extend(rover.city.control(image, vision, 'ok', 'OK', (179, 483, 845, 513), (478, 489, 548, 506)))
    return 'datalinks-built', elements


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.points = []

    def record(self, identity, raw, frame, elements, pending=None, acknowledgment=None):
        world = self.controller.world(raw)
        contract.shared.validate_world(contract.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        assignments = projects.project_registry(self.driver)
        listed = contract.cities(world)
        with closing(original.NativeMemory(self.driver)) as memory:
            for city in listed:
                address = memory.address(rover.production.BASE_TABLE + city['native_slot'] * rover.production.BASE_STRIDE)
                if city['name'] != memory.text(address + replay.founding.city.naval.map_anchors.BASE_NAME_OFFSET):
                    raise ProtocolError('Original watched city lacks the recorded name')
            project_name = prior.opening.project_name(memory, contract.DATALINKS['native_project_id'])
        if project_name != original.token(contract.DATALINKS['name']):
            raise ProtocolError('Original facilities table does not identify The Planetary Datalinks')
        credits = replay.founding.city.energy.balances(self.driver)
        camera = rover.map_camera.camera(self.driver)
        flare, intakes = solar.native_values(self.driver, raw)
        if self.controller.raw() != raw or projects.project_registry(self.driver) != assignments:
            raise ProtocolError('Original native replay checkpoint changed during readback')
        point = {'id': identity, 'native_turn': raw['turn'], 'pending_toward': pending,
                 'modal': world['all_faction_diplomacy']['modal'], 'flare_word': flare,
                 'project_location_slot': assignments[contract.DATALINKS['registry_index']], 'cities': listed,
                 'city_tile_units': contract.units(world), 'camera': camera, 'selection': world['active_selection'],
                 'factions': [{'native_slot': row['id'], 'is_human': row['is_human'], 'alive': row['alive']}
                              for row in raw['players']], 'locations': {'elements': elements}}
        if acknowledgment is not None:
            point['acknowledgment'] = {'control': 'ok', 'click_viewport_point': acknowledgment}
        shutil.copyfile(frame, self.folder / f'{identity}.png')
        campaign.write_json(self.folder / f'{identity}.private.json', {'state': world, 'point': point,
            'project_registry': assignments, 'city_intakes': intakes, 'faction_credits': credits, 'camera': camera})
        self.points.append(point)
        return point

    def advance(self, target):
        ready = self.folder / f'advance-{target}-ready.png'
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original needs an unobserved unit order before Turn Complete')
        prior.opening.wait_turn_complete(self.driver, self.vision, ready)
        click = self.fixture['end_turn_click']
        element = prior.map_hud(ready, self.vision, 2099 + target)['elements'][1]
        x, y = click
        left, top, right, bottom = element['bounds']
        if not (left <= x < right and top <= y < bottom):
            raise VisionError('Original submitted point is outside the actual Turn Complete label')
        self.points[-1]['input'] = {'control': element['id'], 'click_viewport_point': click}
        self.driver.click(*click)
        pending_name = self.folder / f'advance-{target}-poll.png'
        deadline, previous, seen = time.monotonic() + 55, None, set()
        while time.monotonic() < deadline:
            self.driver.snapshot(pending_name)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(self.driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Fresh original advanced too far')
            if modal:
                image = prior.screenshot(pending_name, self.vision)
                identity, elements = read_notice(image, self.vision)
                if identity is not None and identity not in seen:
                    ok = next(item for item in elements if item['id'] == 'ok')
                    left, top, right, bottom = ok['bounds']
                    point = [(left + right) // 2, (top + bottom) // 2]
                    self.record(identity, raw, pending_name, elements, 2100 + target, point)
                    self.driver.click(*point)
                    seen.add(identity)
                previous = None
            elif raw['turn'] == target:
                if raw == previous:
                    year = 2100 + target
                    name = None if year == 2743 else 'Chiron Preserve'
                    elements = replay.map_locations(pending_name, self.vision, year, name)
                    self.record(f'MY{year}', raw, pending_name, elements)
                    return
                previous = raw
            time.sleep(.3)
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json', self.controller.world(self.controller.raw()))
        raise ProtocolError('Fresh original encountered an unverified pending screen or did not settle')


def capture(args, fixture, folder):
    save, session, references = replay.sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Fresh original TRACE640 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Fresh original has unexpected save files')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Fresh original TRACE640 bootstrap terrain differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = replay.load(driver, vision, folder, save, fixture)
        if raw != references['my2741.private.json']['state']['native']:
            raise ProtocolError('Fresh original TRACE640 native load differs from its save')
        trace = Trace(driver, vision, folder, saves, fixture)
        frame = folder / 'reloaded-map.png'
        trace.record('MY2741', raw, frame, replay.map_locations(frame, vision, 2741, 'Chiron Preserve'))
        for target in fixture['turn_targets']:
            trace.advance(target)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'project': contract.DATALINKS, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('TRACE640 late replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE640 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE640 artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private fresh original late TRACE640 replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE640 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
