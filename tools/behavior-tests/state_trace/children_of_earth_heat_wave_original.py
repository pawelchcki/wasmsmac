#!/usr/bin/env python3
"""Observe the original TRACE710 Heat Wave and stored city intakes."""

import argparse
from collections import Counter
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
from state_trace import children_of_earth_heat_wave_contract as contract
from state_trace import recon_speeder_deployment_original as deployment
from ui.vision import VisionError

original, prior, campaign = deployment.original, deployment.prior, deployment.campaign
rover, paint, city = deployment.rover, deployment.paint, deployment.city


def fingerprint():
    digest = sha256((deployment.fingerprint() + solar.fingerprint()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(contract.solar.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def primary_phases(folder, fixture):
    private = prior.private_source
    seal = fixture['later_seal']
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    result = {}
    for phase, entries in fixture['phase_sources'].items():
        data = {}
        for kind, file in entries.items():
            if manifest[file['name']]['sha256'] != file['sha256']:
                raise ProtocolError('Original Heat Wave private phase seal differs')
            data[kind] = read_json(private(folder / file['name'], file['sha256']))
        if 'intakes' in data and data['intakes']['checkpoint_sha256'] != entries['world']['sha256']:
            raise ProtocolError('Original Heat Wave primary intake is not bound to its native world')
        result[phase] = data
    return result


def notice_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (420, 259, 609, 283), paint.BLUE, 'CHIEF PLANETOLOGIST'),
             prior.glyph(image, vision, 'message', (382, 287, 847, 310), paint.BLUE,
                         'HEAT WAVE AT CHILDREN OF EARTH! +1 ENERGY IN EVERY SQUARE FOR'),
             prior.glyph(image, vision, 'duration', (382, 310, 847, 332), paint.BLUE, 'NEXT 10 YEARS!')]
    return items + city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440))


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.points = references, []

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        contract.shared.validate_world(contract.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        flare, cities = solar.native_values(self.driver, raw)
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
        rover.production.read_home_bases(self.driver, units)
        actor, = (unit for unit in units if unit['prototype_id'] == self.fixture['actor']['design_id'])
        focus = self.fixture['children']
        with closing(original.NativeMemory(self.driver)) as memory:
            address = memory.address(rover.production.BASE_TABLE + focus['native_slot'] * rover.production.BASE_STRIDE)
            if memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET) != focus['name']:
                raise ProtocolError('Original Heat Wave named city differs from its native slot')
        credits = city.energy.balances(self.driver)
        camera = rover.map_camera.camera(self.driver)
        if self.controller.raw() != raw or solar.native_values(self.driver, raw) != (flare, cities):
            raise ProtocolError('Original Heat Wave native intake changed during a checkpoint')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('bases', 'units')}
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'flare_word': flare,
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]}
                              for p in raw['players']], 'city_intakes': cities,
                 'stored_energy_by_faction': contract.solar.energy_totals(cities),
                 'speeder': {'native_slot': actor['runtime_id'], 'owner_slot': actor['owner'], 'design_id': actor['prototype_id'],
                             'tile_xy': [actor['x'], actor['y']], 'home_base_slot': actor['home_base_id'],
                             'order': actor['order_code'], 'movement_spent': actor['movement_spent']},
                 'locations': {'elements': elements}}
        evidence = {'state': world, 'point': point, 'faction_credits': credits, 'gaian_units_with_home': units}
        record = self.references.get(identity)
        if record is not None:
            base = record['world']
            earlier = base.get('state', base)
            shared = contract.shared
            evidence['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(earlier), shared.comparable_world(world))
            evidence['uninterrupted_tile_changes'] = shared.changed_tiles(earlier['world_tiles'], world['world_tiles'])
            if 'intakes' in record:
                values = record['intakes']
                reported = [{'native_slot': row['slot'], 'owner_slot': row['owner'], 'tile_xy': row['tile'], **row['intake']}
                            for row in values['city_stored_intakes']]
                pairs = zip(reported, cities, strict=True)
                point['uninterrupted_intake'] = {'flare_word': values['stored_flare_word'],
                    'same_city_sites': contract.solar.city_sites(reported) == contract.solar.city_sites(cities),
                    'different_city_slots': [now['native_slot'] for previous, now in pairs if previous != now]}
                evidence['uninterrupted_city_intakes'] = reported
        frozen_frame = self.folder / f'{identity}.png'
        if frozen_frame != frame:
            shutil.copyfile(frame, frozen_frame)
        campaign.write_json(self.folder / f'{identity}.private.json', evidence)
        self.points.append(point)
        return point

    def record_map(self, identity, raw, frame):
        elements = prior.map_hud(frame, self.vision, 2100 + raw['turn'])['elements']
        return self.record(identity, raw, frame, elements)

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original Heat Wave replay needs an unrelated unit order')
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        click = self.fixture['end_turn_click']
        _, label = prior.map_hud(ready, vision, 2099 + target)['elements']
        x, y = click
        left, top, right, bottom = label['bounds']
        if not (left <= x < right and top <= y < bottom):
            raise VisionError('Original Heat Wave Turn Complete input misses the measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, previous, acknowledged = time.monotonic() + 55, None, False
        while time.monotonic() < deadline:
            driver.snapshot(poll)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original Heat Wave replay advanced too far')
            if modal:
                if target == 716 and not acknowledged:
                    try:
                        controls = notice_view(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record('heat-wave-notice', raw, poll, controls)
                        city.click(driver, point, 'ok', (511, 432))
                        point['acknowledgment'] = point.pop('input')
                        acknowledged = True
                previous = None
            elif raw['turn'] == target:
                if acknowledged and previous is None:
                    self.record_map('heat-wave-after-ack', raw, poll)
                if raw == previous:
                    self.record_map(f'MY{2100 + target}', raw, poll)
                    return
                previous = raw
            time.sleep(.3)
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json', self.controller.world(self.controller.raw()))
        raise ProtocolError('Original Heat Wave replay encountered an unverified pending screen or did not settle')


def capture(args, fixture, folder):
    save, session, reference, market_reference = deployment.sources(args.inputs, fixture)
    references = primary_phases(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), deployment.Vision(folder, fixture, market_reference)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original Heat Wave runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Heat Wave game copy already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original Heat Wave initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = deployment.load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original Heat Wave replay loaded a different sealed native world')
        deployment.run_route(driver, vision, fixture)
        deployment.contract.validate({'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
            'load': loaded, 'trace': vision.trace, 'changed_fields': deployment.changed_fields(vision.worlds)}, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references)
        point = trace.record('deployed', trace.controller.raw(), folder / 'east.png', vision.trace[-1]['locations']['elements'])
        if point['selection'] != {'mode': 1, 'selected_native_slot': 94}:
            raise ProtocolError('Original Heat Wave first turn requires the actual deployed Recon Speeder')
        original.base.raw_key(driver, 'h')
        point['hold_input'] = {'key': 'h', 'actor': 94}
        held = folder / 'held.png'
        prior.opening.wait_turn_complete(driver, vision, held)
        trace.record_map('held', trace.controller.raw(), held)
        for year in fixture['heat_years'][1:]:
            trace.advance(year - 2100)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original Heat Wave replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Heat Wave replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Heat Wave artifacts must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Children of Earth Heat Wave: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Heat Wave observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
