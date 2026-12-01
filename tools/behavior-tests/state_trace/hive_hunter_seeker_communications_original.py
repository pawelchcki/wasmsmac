#!/usr/bin/env python3
"""Observe original TRACE690 site control, project installation and notices."""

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
from state_trace import ai_project_chain_replay_original as projects
from state_trace import hive_hunter_seeker_communications_contract as contract
from state_trace import third_solar_flares_replay_original as route
from ui.vision import VisionError

original, prior, campaign, rover, paint = route.original, route.prior, route.campaign, route.rover, route.paint


def fingerprint():
    digest = sha256((route.fingerprint() + projects.adapter_sha256()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, world = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'source_world'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-690.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    saved = read_json(private(folder / world['name'], world['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 690 or receipt['year'] != 2791 or saved['native_turn'] != save['native_turn'] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                (world['name'], world['sha256'])))):
        raise ProtocolError('Original TRACE690 Save or native-world source differs')
    return path, session, saved['state']


def notice(image, vision):
    reports = (
        ('prometheus-house-of-martyrs', (420, 259, 609, 283), 'OPERATIONS DIRECTOR', (382, 287, 847, 310),
         'PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT HOUSE OF MARTYRS! ALL', 432),
        ('hunter-seeker-built', (393, 209, 627, 231), 'OPERATIONS DIRECTOR', (380, 456, 850, 483),
         'PROLETARIAN KNOT (HIVE) BUILDS THE HUNTER-SEEKER ALGORITHM.', 498),
        ('peacekeepers-eliminated', (420, 259, 609, 283), 'SECURITY CHIEF', (382, 287, 847, 310),
         'THE HIVE HAS ERADICATED THE PEACEKEEPERS! BROTHER LAL HAS BEEN', 432),
        ('communications-restored', (420, 259, 609, 283), 'OPERATIONS DIRECTOR', (382, 287, 847, 310),
         'SUNSPOT ACTIVITY HAS ENDED; OUR COMMUNICATIONS HAVE BEEN', 432),
    )
    for key, title_area, title, body_area, body, y in reports:
        try:
            elements = [prior.glyph(image, vision, 'title', title_area, paint.BLUE, title),
                        prior.glyph(image, vision, 'message', body_area, paint.BLUE, body)]
        except VisionError:
            continue
        if key == 'hunter-seeker-built':
            elements.append(paint.element('description', 'text', 'Project description',
                                          paint.bounds(image, (382, 227, 852, 401), {paint.BLUE}), 'glyph-pixels'))
        if key == 'prometheus-house-of-martyrs':
            elements.append(prior.glyph(image, vision, 'radius-line', (382, 310, 849, 332), paint.BLUE,
                                        'BASES WITHIN 5 SQUARES OF HOUSE OF MARTYRS AFFECTED, EXCEPT THOSE'))
            elements.append(paint.element('remaining-message', 'text', 'Additional event text',
                                          paint.bounds(image, (382, 330, 850, 373), {paint.BLUE}), 'glyph-pixels'))
        if key in ('peacekeepers-eliminated', 'communications-restored'):
            second = 'CAPTURED AND INTERROGATED.' if key == 'peacekeepers-eliminated' else 'RESTORED.'
            elements.append(prior.glyph(image, vision, 'message-line-2', (382, 310, 847, 332), paint.BLUE, second))
        elements.extend(rover.city.control(image, vision, 'ok', 'OK', (179, y - 14, 845, y + 15), (478, y - 9, 548, y + 9)))
        return key, elements, [511, y]
    return None, [], None


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.points = []

    def record(self, identity, raw, frame, elements, pending=None, acknowledgment=None):
        world = self.controller.world(raw)
        contract.shared.validate_world(contract.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        assignments = projects.project_registry(self.driver)
        fixture = self.fixture
        queues = contract.shared.slots(world['queues'], 'base_slot')
        watched = fixture['watched_cities']
        cities = []
        with closing(original.NativeMemory(self.driver)) as memory:
            for base in raw['bases']:
                x, y = base['x'], base['y']
                if [x, y] not in watched.values():
                    continue
                slot = base['runtime_id']
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                name = memory.text(address + rover.city.naval.map_anchors.BASE_NAME_OFFSET)
                if watched.get(name) != [x, y]:
                    raise ProtocolError('Original TRACE690 site name does not match the live original base')
                queue = queues[slot]
                cities.append({'native_slot': slot, 'owner_slot': base['owner'], 'tile_xy': [x, y], 'name': name,
                               'population': base['population'], 'workers': base['workers'], 'project': queue['project'],
                               'minerals': queue['minerals'], 'waiting': queue['waiting']})
            native_project_name = prior.opening.project_name(memory, fixture['project']['native_project_id'])
        if native_project_name != original.token(fixture['project']['name']):
            raise ProtocolError('Original TRACE690 Hunter-Seeker project definition differs')
        tiles = world['world_tiles']
        target = watched['Morgan Antimatter']
        native_tile, = (dict(zip(tiles['tile_columns'], row, strict=True)) for row in tiles['tiles'] if row[1:3] == target)
        at_site = [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'tile_xy': [row['x'], row['y']],
                    'design_id': row['prototype_id'], 'name': row['prototype_name']} for row in raw['units']
                   if [row['x'], row['y']] == target]
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('units', 'bases')}
        credits = rover.city.energy.balances(self.driver)
        camera = rover.map_camera.camera(self.driver)
        if (self.controller.raw() != raw or projects.project_registry(self.driver) != assignments or
                rover.city.energy.balances(self.driver) != credits):
            raise ProtocolError('Original TRACE690 world or project assignments changed while sampled')
        point = {'id': identity, 'native_turn': raw['turn'], 'pending_year': pending,
                 'modal': world['all_faction_diplomacy']['modal'], 'camera': camera,
                 'project_location_slot': assignments[fixture['project']['registry_index']], 'tracked_cities': cities,
                 'rival_site_tile': {'tile_xy': target, 'territory_owner_slot': native_tile['territory_owner_slot'],
                                     'occupant_slot': native_tile['occupant_slot'], 'items': native_tile['items']},
                 'rival_site_units': at_site,
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]}
                              for p in raw['players']], 'locations': {'elements': elements}}
        if acknowledgment is not None:
            point['acknowledgment'] = {'control': 'ok', 'click_viewport_point': acknowledgment}
        shutil.copyfile(frame, self.folder / f'{identity}.png')
        campaign.write_json(self.folder / f'{identity}.private.json', {'state': world, 'point': point,
            'project_registry': assignments, 'faction_credits': credits})
        self.points.append(point)
        return point

    def record_map(self, raw, frame, year):
        elements = prior.map_hud(frame, self.vision, year)['elements']
        self.record(f'MY{year}', raw, frame, elements)

    def advance(self, target):
        ready = self.folder / f'advance-{target}-ready.png'
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE690 needs an unrelated unit order before Turn Complete')
        year = 2100 + target
        prior.opening.wait_turn_complete(self.driver, self.vision, ready)
        click = self.fixture['end_turn_click']
        _, label = prior.map_hud(ready, self.vision, year - 1)['elements']
        x, y = click
        left, top, right, bottom = label['bounds']
        if not (left <= x < right and top <= y < bottom):
            raise VisionError('Original TRACE690 turn input misses the measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        self.driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, previous, seen = time.monotonic() + 55, None, set()
        while time.monotonic() < deadline:
            self.driver.snapshot(poll)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(self.driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE690 advanced too far')
            if modal:
                identity, elements, point = notice(prior.screenshot(poll, self.vision), self.vision)
                if identity is not None and identity not in seen:
                    ok, = (item for item in elements if item['id'] == 'ok')
                    ox, oy = point
                    l, t, r, b = ok['bounds']
                    if not (l <= ox < r and t <= oy < b):
                        raise VisionError('Original TRACE690 acknowledgment misses the measured OK')
                    self.record(identity, raw, poll, elements, year, point)
                    self.driver.click(*point)
                    seen.add(identity)
                previous = None
            elif raw['turn'] == target:
                if raw == previous:
                    self.record_map(raw, poll, year)
                    return
                previous = raw
            time.sleep(.3)
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json', self.controller.world(self.controller.raw()))
        raise ProtocolError('Original TRACE690 encountered an unverified pending screen or did not settle')


def capture(args, fixture, folder):
    save, session, reference = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE690 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE690 game copy already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE690 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original TRACE690 loaded a different sealed native world')
        trace = Trace(driver, vision, folder, saves, fixture)
        trace.record_map(raw, folder / 'reloaded-map.png', fixture['years'][0])
        for year in fixture['years'][1:]:
            trace.advance(year - 2100)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'project': fixture['project'], 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE690 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE690 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE690 artifacts must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE690 Hunter-Seeker and communications: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE690 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    projection = contract.stable_projection(output)
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(projection, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
