#!/usr/bin/env python3
"""Measure the original TRACE760 campaign and its actual epidemic notice."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_late_research_replay_original as route
from state_trace import manufacturing_warrens_epidemic_replay_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
original, prior, deployment = route.original, route.prior, route.deployment
campaign, rover, paint, city, shared = route.campaign, route.rover, route.paint, route.city, route.shared


def fingerprint():
    digest = sha256(route.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seal = fixture['primary_seal']
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE760 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed(source['name'], source['sha256'])
    receipt = read_json(sealed('save-760.private.json', source['receipt_sha256']))
    session = read_json(sealed('session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 760 or receipt['year'] != 2861 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE760 save or session receipt differs')
    worlds = {key: read_json(sealed(row['name'], row['sha256'])) for key, row in fixture['world_sources'].items()}
    item = fixture['primary_notice_reads']
    notice = read_json(sealed(item['name'], item['sha256']))
    if (notice['checkpoint_sha256'] != fixture['world_sources']['epidemic-notice']['sha256'] or
            notice['previous_settled_sha256'] != fixture['world_sources']['MY2869']['sha256'] or
            len(notice['cities']) != 46 or notice['native_turn'] != 770):
        raise ProtocolError('Original primary epidemic reads do not bind the painted notice and preceding city census')
    return save, session, worlds, notice


def epidemic_notice(image, vision):
    radius_area = (383, 310, 848, 332)
    radius_text = paint.text(image, radius_area, paint.BLUE, vision.vision)
    radius = re.fullmatch(r'ALL BASES WITHIN (\d{1,2}) SQUARES OF MANUFACTURING WARRENS AFFECTED,', radius_text)
    if radius is None:
        raise VisionError('Original Manufacturing Warrens radius statement differs')
    items = [
        prior.glyph(image, vision, 'title', (415, 259, 608, 280), paint.BLUE, 'OPERATIONS DIRECTOR'),
        prior.glyph(image, vision, 'origin-message', (383, 289, 848, 311), paint.BLUE,
                    'PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT MANUFACTURING WARRENS!'),
        prior.glyph(image, vision, 'reported-radius', radius_area, paint.BLUE, radius_text),
        prior.glyph(image, vision, 'facility-exception', (383, 331, 848, 352), paint.BLUE,
                    'EXCEPT THOSE WITH HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES!'),
        prior.glyph(image, vision, 'radius-description', (383, 351, 848, 373), paint.BLUE,
                    '(RADIUS OF EFFECT EQUALS HALF BASE’S POPULATION).',
                    alternate="(RADIUS OF EFFECT EQUALS HALF BASE'S POPULATION)."),
        *city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)),
    ]
    return items, int(radius[1])


def city_roster(driver, raw):
    sites, facilities = [], []
    with closing(original.NativeMemory(driver)) as memory:
        for base in raw['bases']:
            slot = base['runtime_id']
            address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
            name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
            bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
            sites.append({'native_slot': slot, 'owner_slot': base['owner'], 'name': name,
                          'tile_xy': [base['x'], base['y']], 'population': base['population']})
            facilities.append({'native_slot': slot, 'installed': [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]})
    return sites, facilities


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references, original_notice):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.original_notice, self.points = references, original_notice, []

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        sites, facilities = city_roster(self.driver, raw)
        focus = self.fixture['origin_city']
        origin, = (row for row in sites if row['native_slot'] == focus['native_slot'])
        if len(sites) != 46 or any(origin[key] != value for key, value in focus.items()):
            raise ProtocolError('Original TRACE760 city census or Manufacturing Warrens identity differs')
        camera = rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if self.controller.raw() != raw or city.energy.balances(self.driver) != credits:
            raise ProtocolError('Original TRACE760 world changed during readback')
        counts = Counter(unit['owner'] for unit in raw['units'])
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'],
                 'faction_credits': credits,
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'research_target': p['research_target'], 'research_accumulated': p['research_accumulated'],
                               'playable_actor_count': counts[p['id']]} for p in raw['players']],
                 'cities': sites, 'origin': origin,
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point, 'installed_facilities': facilities,
                   'native_actor_counts': dict(counts), 'actor_positions': route.positions(raw)}
        ref = self.references.get(identity)
        if ref is not None:
            base = ref.get('state', ref)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
            old = {row['runtime_id']: row for row in base['native']['bases']}
            same = len(old) == len(sites) and all(row['native_slot'] in old and
                (old[row['native_slot']]['owner'], [old[row['native_slot']]['x'], old[row['native_slot']]['y']]) ==
                (row['owner_slot'], row['tile_xy']) for row in sites)
            point['uninterrupted_city_comparison'] = {'same_slots_owners_tiles': same,
                'different_population_slots': [{'native_slot': row['native_slot'],
                                                'uninterrupted': old[row['native_slot']]['population'],
                                                'fresh': row['population']} for row in sites
                                               if row['native_slot'] in old and row['population'] != old[row['native_slot']]['population']]}
        if identity == 'epidemic-notice':
            point['origin_installed_facility_ids'] = next(row['installed'] for row in facilities
                                                          if row['native_slot'] == focus['native_slot'])
            source = self.original_notice
            receipt['uninterrupted_notice_cities'] = source['cities']
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        return self.record(identity, raw, frame, prior.map_hud(frame, self.vision, 2100 + raw['turn'])['elements'])

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1} or prior.diplomacy.native_diplomacy(driver)['modal']:
            raise ProtocolError('Original TRACE760 is awaiting an unrelated control')
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        _, label = prior.map_hud(ready, vision, 2099 + target)['elements']
        click = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= click[0] < right and top <= click[1] < bottom):
            raise VisionError('Original TRACE760 Turn Complete misses its measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, prior_world, acknowledged = time.monotonic() + 55, None, False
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
                raise ProtocolError('Original TRACE760 advanced too far')
            if modal:
                prior_world = None
                if not acknowledged and raw['turn'] in (target - 1, target):
                    try:
                        elements, radius = epidemic_notice(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record('epidemic-notice', raw, poll, elements)
                        if point['modal'] != 1:
                            raise ProtocolError('Original TRACE760 epidemic paint no longer has a live modal')
                        point['painted_radius_squares'] = radius
                        city.click(driver, point, 'ok', (511, 432))
                        point['acknowledgment'] = point.pop('input')
                        acknowledged = True
            elif raw['turn'] == target:
                if acknowledged and prior_world is None:
                    try:
                        self.map_point('after-epidemic', raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == prior_world:
                    self.map_point(f'MY{2100 + target}', raw, poll)
                    return
                prior_world = raw
            time.sleep(.3)
        stalled = self.controller.raw()
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json',
                            {'state': self.controller.world(stalled), 'city_roster': city_roster(driver, stalled)})
        raise ProtocolError('Original TRACE760 stopped at an unverified pending screen or unstable world')


def capture(args, fixture, folder):
    save, session, references, original_notice = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE760 runtime differs from its sealed original')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(p.is_file() and p.suffix.casefold() == '.sav' for p in saves.iterdir()):
            raise ProtocolError('Original TRACE760 private fixture already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE760 setup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = deployment.load(driver, vision, folder, save, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references, original_notice)
        trace.map_point('MY2861', raw, folder / 'reloaded-map.png')
        if raw != references['MY2861']['state']['native']:
            raise ProtocolError('Original TRACE760 loaded native world differs from the original Save prefix')
        for year in fixture['years'][1:]:
            trace.advance(year - 2100)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE760 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE760 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE760 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Manufacturing Warrens epidemic replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE760 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    scoped = contract.validate(contract.repeated_scope(output), case['input'])
    campaign.write_json(folder / 'full-probe-output.private.json', {'reference': metadata, 'output': output})
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': scoped})
    write_response(metadata, [{'id': case['id'], 'output': scoped, 'status': 'ok'}])


if __name__ == '__main__':
    main()
