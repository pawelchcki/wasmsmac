#!/usr/bin/env python3
"""Measure a fresh original TRACE740 Hive Supercollider replay."""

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
from state_trace import ai_hive_supercollider_replay_contract as contract
from state_trace import ai_project_chain_replay_original as projects
from state_trace import children_of_earth_heat_wave_expiry_original as reload
from ui.vision import VisionError

CASES = contract.CASES
original, prior, deployment = reload.original, reload.prior, reload.deployment
campaign, rover, paint, city, shared = reload.campaign, reload.rover, reload.paint, reload.city, reload.shared


def fingerprint():
    digest = sha256((reload.fingerprint() + projects.adapter_sha256()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {name: read_json(private(folder / row['name'], row['sha256']))
             for name, row in fixture['primary_seals'].items()}
    manifests = {'save': seals['save']['files'],
                 'phases': {Path(row['path']).name: row for row in seals['phases']['sources']}}

    def sealed(kind, name, digest):
        if manifests[kind][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE740 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('save', source['name'], source['sha256'])
    receipt = read_json(sealed('save', 'save-740.private.json', source['receipt_sha256']))
    session = read_json(sealed('save', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 740 or receipt['year'] != 2841 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE740 save or session receipt differs')
    references = {}
    for phase, entries in fixture['phase_sources'].items():
        result = {key: read_json(sealed('phases', row['name'], row['sha256'])) for key, row in entries.items()}
        if 'project' in result and result['project']['checkpoint_sha256'] != entries['world']['sha256']:
            raise ProtocolError('Original project assignment is not bound to its uninterrupted world')
        references[phase] = result
    return save, session, references


def secrets_notice(image, vision):
    return [prior.glyph(image, vision, 'title', (395, 259, 630, 283), paint.BLUE, 'SECRETS OF THE MANIFOLDS'),
            prior.glyph(image, vision, 'message-1', (180, 289, 846, 310), paint.BLUE,
                        'HIVE RESEARCHERS HAVE DISCOVERED THE SECRETS OF THE MANIFOLDS! THE DISCOVERY HAS STIMULATED A'),
            prior.glyph(image, vision, 'message-2', (180, 310, 385, 328), paint.BLUE, 'BURST OF HIVE RESEARCH.'),
            *city.control(image, vision, 'ok', 'OK', (179, 339, 845, 366), (485, 344, 539, 359))]


def supercollider_notice(image, vision):
    return [prior.glyph(image, vision, 'title', (415, 245, 619, 281), paint.BLUE, 'OPERATIONS DIRECTOR'),
            prior.glyph(image, vision, 'build-message', (385, 409, 837, 430), paint.BLUE,
                        'PROLETARIAN KNOT (HIVE) BUILDS THE SUPERCOLLIDER.'),
            paint.element('description', 'text', 'Project description',
                          paint.bounds(image, (385, 281, 843, 363), {paint.BLUE}), 'glyph-pixels'),
            *city.control(image, vision, 'ok', 'OK', (179, 439, 845, 466), (485, 444, 539, 459))]


NOTICES = {
    743: ('secrets-notice', 'after-secrets', secrets_notice, (511, 352)),
    744: ('supercollider-notice', 'after-supercollider', supercollider_notice, (511, 452)),
}


def hive_research(raw, owner):
    player, = (row for row in raw['players'] if row['id'] == owner)
    return {'target_id': player['research_target'], 'accumulated': player['research_accumulated'],
            'watched_owned_tech_ids': [tech for tech in player['owned_tech_ids'] if tech in (83, 84, 86)]}


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.points = references, []

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        slots = projects.project_registry(self.driver)
        focus = self.fixture['city']
        project = self.fixture['project']
        queue, = (row for row in world['queues'] if row['base_slot'] == focus['native_slot'])
        if (queue['owner'], queue['tile']) != (focus['owner_slot'], focus['tile_xy']):
            raise ProtocolError('Original Proletarian Knot native city identity differs')
        with closing(original.NativeMemory(self.driver)) as memory:
            address = memory.address(rover.production.BASE_TABLE + queue['base_slot'] * rover.production.BASE_STRIDE)
            if (memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET) != focus['name'] or
                    prior.opening.project_name(memory, project['queue_id']) != original.token(project['name'])):
                raise ProtocolError('Original Supercollider or city native name differs')
        location = slots[project['registry_index']]
        assignment = None
        if location >= 0:
            row, = (b for b in raw['bases'] if b['runtime_id'] == location)
            assignment = {'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'tile_xy': [row['x'], row['y']]}
        camera = rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if (self.controller.raw() != raw or projects.project_registry(self.driver) != slots or
                city.energy.balances(self.driver) != credits):
            raise ProtocolError('Original TRACE740 world, assignments or treasury changed while sampled')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('bases', 'units')}
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'],
                 'city': {**focus, 'project': queue['project'], 'minerals': queue['minerals'], 'waiting': queue['waiting']},
                 'project': {**project, 'location_slot': location, 'assignment': assignment},
                 'registry_locations': list(slots),
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]}
                              for p in raw['players']],
                 'faction_credits': credits,
                 'hive_research': hive_research(raw, focus['owner_slot']),
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point}
        ref = self.references.get(identity)
        if ref is not None:
            base = ref['world'].get('state', ref['world'])
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
            references = [row for row in base['queues'] if row['tile'] == focus['tile_xy']]
            first, = references
            point['uninterrupted_focus'] = {'queue': first['project'], 'minerals': first['minerals'],
                                            'hive_research': hive_research(base['native'], focus['owner_slot'])}
            if 'project' in ref:
                point['uninterrupted_focus'].update(location_slot=ref['project']['project_location_slot'],
                                                     registry_matches=list(slots) == ref['project']['raw_location_slots'])
                receipt['uninterrupted_project_registry'] = ref['project']['raw_location_slots']
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        return self.record(identity, raw, frame, prior.map_hud(frame, self.vision, 2100 + raw['turn'])['elements'])

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE740 is awaiting a different unit input')
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        _, label = prior.map_hud(ready, vision, 2099 + target)['elements']
        click = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= click[0] < right and top <= click[1] < bottom):
            raise VisionError('Original TRACE740 Turn Complete input misses the freshly measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, previous, acknowledged = time.monotonic() + 55, None, False
        notice = NOTICES.get(target)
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
                raise ProtocolError('Original TRACE740 advanced too far')
            if modal:
                previous = None
                if notice is not None and not acknowledged and raw['turn'] in (target - 1, target):
                    identity, _, inspect, xy = notice
                    try:
                        elements = inspect(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record(identity, raw, poll, elements)
                        if point['modal'] != 1:
                            raise ProtocolError('Original TRACE740 notice no longer has a live modal')
                        city.click(driver, point, 'ok', xy)
                        point['acknowledgment'] = point.pop('input')
                        acknowledged = True
            elif raw['turn'] == target:
                if acknowledged and previous is None:
                    try:
                        self.map_point(notice[1], raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == previous:
                    self.map_point(f'MY{2100 + target}', raw, poll)
                    return
                previous = raw
            time.sleep(.3)
        stalled = self.controller.raw()
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json',
                            {'registry_locations': projects.project_registry(driver), 'state': self.controller.world(stalled)})
        raise ProtocolError('Original TRACE740 stopped at an unverified pending screen or unstable world')


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE740 runtime differs from its sealed original')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(p.is_file() and p.suffix.casefold() == '.sav' for p in saves.iterdir()):
            raise ProtocolError('Original TRACE740 private fixture already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE740 setup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = deployment.load(driver, vision, folder, save, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references)
        trace.map_point('loaded', raw, folder / 'reloaded-map.png')
        if raw != references['loaded']['world']['state']['native']:
            raise ProtocolError('Original TRACE740 loaded native world differs from the original Save prefix')
        for target in range(742, 745):
            trace.advance(target)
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
        raise ProtocolError('Original TRACE740 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE740 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE740 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Hive Supercollider replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE740 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
