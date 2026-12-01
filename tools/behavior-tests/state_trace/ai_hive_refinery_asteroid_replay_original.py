#!/usr/bin/env python3
"""Measure the original TRACE830 refinery and first original interruptions."""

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
from state_trace import ai_hive_living_refinery_replay_original as route
from state_trace import ai_hive_refinery_asteroid_replay_contract as contract
from state_trace import ai_late_asteroid_original as dust
from state_trace import manufacturing_warrens_epidemic_replay_original as census
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = route.original, route.prior, route.campaign
paint, city, projects = route.paint, route.city, route.projects
shared = projects.shared


def fingerprint():
    digest = sha256((route.fingerprint() + census.fingerprint() + dust.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / row['name'], row['sha256']))['files']
             for tip, row in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE830 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('830', source['name'], source['sha256'])
    receipt = read_json(sealed('830', 'save-830.private.json', source['receipt_sha256']))
    session = read_json(sealed('830', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 830 or receipt['year'] != 2931 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE830 save or session receipt differs')
    worlds = {key: read_json(sealed('840', item['name'], item['sha256']))
              for key, item in fixture['world_sources'].items()}
    projects = {key: read_json(sealed('840', item['name'], item['sha256']))
                for key, item in fixture['direct_projects'].items()}
    dusts = {key: read_json(sealed('840', item['name'], item['sha256']))
             for key, item in fixture['direct_dust'].items()}
    item = fixture['primary_audit']
    audit = read_json(sealed('840', item['name'], item['sha256']))
    if any(row['source_checkpoint_sha256'] != fixture['world_sources'][key]['sha256']
           for key, row in projects.items()) or any(
               row['checkpoint_sha256'] != fixture['world_sources'][key]['sha256'] for key, row in dusts.items()):
        raise ProtocolError('Original TRACE830 direct readings are not bound to their primary native worlds')
    return save, session, worlds, projects, dusts, audit


def refinery_notice(image, vision):
    elements = [prior.glyph(image, vision, 'title', (400, 205, 624, 225), paint.BLUE, 'OPERATIONS DIRECTOR'),
                prior.glyph(image, vision, 'build-message', (383, 455, 848, 478), paint.BLUE,
                            'SOCIETY GRID (HIVE) BUILDS THE LIVING REFINERY.'),
                paint.element('description', 'text', 'Project description',
                              paint.bounds(image, (382, 236, 843, 435), {paint.BLUE}), 'glyph-pixels')]
    return elements + city.control(image, vision, 'ok', 'OK', (179, 485, 845, 512), (485, 490, 539, 505))


def asteroid_notice(image, vision):
    elements = [prior.glyph(image, vision, 'title', (415, 245, 625, 281), paint.BLUE, 'CHIEF PLANETOLOGIST'),
                prior.glyph(image, vision, 'asteroid-message', (383, 289, 848, 308), paint.BLUE,
                            'MAJOR ASTEROID STRIKE NEAR HERO’S WAYPOINT! MASSIVE CASUALTIES!',
                            alternate="MAJOR ASTEROID STRIKE NEAR HERO'S WAYPOINT! MASSIVE CASUALTIES!"),
                prior.glyph(image, vision, 'dust-message', (383, 309, 848, 332), paint.BLUE,
                            'DUST CLOUDS WILL REDUCE GLOBAL ENERGY PRODUCTION FOR NEXT TEN'),
                prior.glyph(image, vision, 'duration-tail', (383, 331, 848, 352), paint.BLUE, 'YEARS.')]
    return elements + city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439))


EVENTS = {'refinery-completion': (refinery_notice, (511, 498)), 'asteroid': (asteroid_notice, (511, 432))}


def tile_rows(world):
    grid = world['world_tiles']
    return {tuple(row[1:3]): dict(zip(grid['tile_columns'], row, strict=True)) for row in grid['tiles']}


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, worlds, primary_projects, primary_dust, audit):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.worlds, self.primary_projects, self.primary_dust, self.audit = worlds, primary_projects, primary_dust, audit
        self.points, self.events, self.previous_world = [], [], None

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        sites, _ = census.city_roster(self.driver, raw)
        terrain = tile_rows(world)
        project, origin = self.fixture['project'], self.fixture['city']
        focus = next((row for row in sites if row['tile_xy'] == origin['tile_xy']), None)
        if focus is not None and (focus['name'], focus['owner_slot']) != (origin['name'], origin['owner_slot']):
            raise ProtocolError('Original TRACE830 Society Grid site identity differs')
        queue = next((row for row in world['queues'] if row['tile'] == origin['tile_xy']), None)
        slots = projects.projects.project_registry(self.driver)
        location = slots[project['registry_index']]
        assignment = next((row for row in sites if row['native_slot'] == location), None)
        with closing(original.NativeMemory(self.driver)) as memory:
            if prior.opening.project_name(memory, project['queue_id']) != original.token(project['name']):
                raise ProtocolError('Original Living Refinery project definition differs')
        cloud, intakes = dust.native_values(self.driver, raw)
        camera = projects.rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if (self.controller.raw() != raw or projects.projects.project_registry(self.driver) != slots or
                dust.native_values(self.driver, raw) != (cloud, intakes)):
            raise ProtocolError('Original TRACE830 world changed during readback')
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'],
                 'cities': sites, 'society_grid': focus, 'society_queue': queue,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']),
                                   'actors': len(raw['units']), 'tiles': len(terrain)},
                 'society_tile': {'tile_xy': origin['tile_xy'], **terrain[tuple(origin['tile_xy'])]},
                 'registry_locations': list(slots), 'refinery_assignment_slot': location, 'refinery_assignment': assignment,
                 'dust_word': cloud, 'research': route.research.research_rows(raw), 'faction_credits': credits,
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point, 'all_city_intakes': intakes}
        if identity in self.worlds:
            ref = self.worlds[identity]
            ref = ref.get('state', ref)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(ref), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(ref['world_tiles'], world['world_tiles'])
            observation = self.primary_projects[identity]
            primary_queue, = (row for row in observation['city_queues_and_names'] if row['tile'] == origin['tile_xy'])
            point['uninterrupted_focus'] = {'native_turn': ref['native']['turn'],
                                            'modal': ref['all_faction_diplomacy']['modal'],
                                            'queue': primary_queue['project'], 'minerals': primary_queue['minerals'],
                                            'location_slot': observation['project_location_slot']}
        if identity in self.primary_dust:
            point['uninterrupted_dust_word'] = self.primary_dust[identity]['stored_dust_cloud_word']
        if identity == 'asteroid' and self.previous_world is not None:
            before_world, old_sites = self.previous_world
            old = tile_rows(before_world)
            point['contour_changes'] = [
                {'tile_xy': list(xy), 'before': old[xy]['contour'], 'after': tile['contour']}
                for xy, tile in sorted(terrain.items()) if old[xy]['contour'] != tile['contour']]
            available = {tuple(row['tile_xy']) for row in sites}
            point['removed_city_sites'] = [row for row in old_sites if tuple(row['tile_xy']) not in available]
            expected = self.audit['environmental_notice']['changed_contour_tiles']
            point['uninterrupted_contour_sites_match'] = (
                [r['tile_xy'] for r in point['contour_changes']] == [r['tile'] for r in expected])
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.previous_world = (world, sites)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        return self.record(identity, raw, frame, prior.map_hud(frame, self.vision, 2100 + raw['turn'])['elements'])

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1} or prior.diplomacy.native_diplomacy(driver)['modal']:
            return False
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        _, label = prior.map_hud(ready, vision, 2099 + target)['elements']
        xy = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= xy[0] < right and top <= xy[1] < bottom):
            raise VisionError('Original TRACE830 Turn Complete misses its measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': xy, 'toward_native_turn': target}
        driver.click(*xy)
        frame = self.folder / f'advance-{target}-poll.png'
        deadline, stable, pending = time.monotonic() + 55, None, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE830 advanced past the watched turn')
            if modal:
                stable = None
                pending = pending or time.monotonic()
                image = prior.screenshot(frame, vision)
                for key, (observe, click) in EVENTS.items():
                    if key in self.events:
                        continue
                    try:
                        elements = observe(image, vision)
                    except VisionError:
                        continue
                    point = self.record(key, raw, frame, elements)
                    if point['modal'] != 1:
                        raise ProtocolError('Original continuation paint no longer has a live modal')
                    city.click(driver, point, 'ok', click)
                    point['acknowledgment'] = point.pop('input')
                    self.events.append(key)
                    pending = None
                    break
                if pending is not None and time.monotonic() - pending > 6:
                    self.record('unrelated-interruption', raw, frame, [])
                    return False
            elif raw['turn'] == target:
                pending = None
                if raw == stable:
                    self.map_point(f'MY{2100 + target}', raw, frame)
                    return True
                stable = raw
            time.sleep(.3)
        self.record('unsettled', self.controller.raw(), frame, [])
        return False


def capture(args, fixture, folder):
    save, session, refs, projs, dusts, audit = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE830 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE830 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE830 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.replay.load(driver, vision, folder, save, fixture)
        if raw != refs['MY2931']['state']['native']:
            raise ProtocolError('Original TRACE830 restored a different native world')
        trace = Trace(driver, vision, folder, saves, fixture, refs, projs, dusts, audit)
        trace.map_point('MY2931', raw, folder / 'reloaded-map.png')
        end = 'MY2940'
        for year in fixture['years'][1:]:
            if not trace.advance(year - 2100):
                end = 'unrelated-interruption'
                break
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'events': trace.events, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE830 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE830 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE830 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Living Refinery completion / asteroid replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE830 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
