#!/usr/bin/env python3
"""Trace the original TRACE950 Hive Planetary Energy Grid construction window."""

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
from state_trace import ai_hive_supercollider_replay_original as known
from state_trace import original_campaign_extract as extract
from state_trace import t930_children_of_earth_hab_complex_original as hab
from state_trace import t940_labs_allocation_original as labs
from state_trace import t950_hive_energy_grid_contract as contract
from ui.vision import VisionError

original, prior, campaign = labs.original, labs.prior, labs.campaign
orbital, aero, paint, city, rover = labs.orbital, labs.aero, labs.paint, labs.city, labs.rover


def fingerprint():
    result = sha256((known.fingerprint() + labs.fingerprint()).encode())
    for path in (SOURCE, contract.CASES, Path(contract.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def sources(folder, fixture):
    pin = fixture['source_seal']
    manifest = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE950 input differs from its seal')
        return prior.private_source(folder / name, digest)

    pin, settings = fixture['save'], fixture['campaign']
    save = sealed(pin['name'], pin['sha256'])
    receipt = read_json(sealed('save-950.private.json', pin['receipt_sha256']))
    session = read_json(sealed('session.private.json', settings['session_sha256']))
    world_pin, auth_pin = fixture['source_world'], fixture['source_authorization']
    world = read_json(sealed(world_pin['name'], world_pin['sha256']))['state']
    auth = read_json(sealed(auth_pin['name'], auth_pin['sha256']))
    city_spec, project = fixture['city'], fixture['project']
    matching = [row for row in world['queues'] if row['tile'] == city_spec['tile_xy'] and row['owner'] == city_spec['owner_slot']]
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [950, 3051] or
            any(session[k] != settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            world['native']['turn'] != pin['native_turn'] or len(matching) != 1 or
            (matching[0]['base_slot'], matching[0]['project'], matching[0]['minerals']) !=
            (city_spec['initial_native_slot'], project['queue_id'], 1) or
            (auth['native_turn'], auth['original_catalogue_id'], auth['original_catalogue_label'], auth['installed_at']) !=
            (950, -project['queue_id'], project['name'], None) or
            manifest[auth['checkpoint']]['sha256'] != auth['checkpoint_sha256'] or
            auth['original_source'] != session['executable_sha256']):
        raise ProtocolError('Original TRACE950 or uninterrupted authorization source differs')
    return save, session, world


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader):
        super().__init__(path, fixture, {}, {}, reader)
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        aero.shared.validate_world(aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        settings, project = self.fixture['city'], self.fixture['project']
        registry = known.projects.project_registry(driver)
        installed = registry[project['registry_index']]
        at_site, = (row for row in world['queues'] if row['tile'] == settings['tile_xy'])
        sites, _ = aero.route.census.city_roster(driver, raw)
        site_by_slot = {row['native_slot']: row for row in sites}
        focus = site_by_slot[at_site['base_slot']]
        if (focus['name'], focus['owner_slot']) != (settings['name'], at_site['owner']):
            raise ProtocolError('Original initial project site identity differs')
        with closing(original.NativeMemory(driver)) as memory:
            if prior.opening.project_name(memory, project['queue_id']) != original.token(project['name']):
                raise ProtocolError('Original Planetary Energy Grid native ID/title does not match')
            project_label = prior.opening.project_name(memory, at_site['project'])
        grid = world['world_tiles']
        row, = (row for row in grid['tiles'] if row[1:3] == settings['tile_xy'])
        counts = {table: Counter(row['owner'] for row in raw[table]) for table in ('bases', 'units')}
        credits = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        if (controller.raw() != raw or known.projects.project_registry(driver) != registry or
                city.energy.balances(driver) != credits):
            raise VisionError('Original world or project registry changed during inspection')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'],
                 'city': {**focus, **{name: at_site[name] for name in ('project', 'minerals', 'waiting')},
                          'project_label': project_label},
                 'site_tile': {'tile_xy': settings['tile_xy'], **dict(zip(grid['tile_columns'], row, strict=True))},
                 'project': {**project, 'location_slot': installed, 'assignment': site_by_slot[installed] if installed >= 0 else None},
                 'registry_locations': list(registry),
                 'queued_sites': [site_by_slot[q['base_slot']] for q in world['queues'] if q['project'] == project['queue_id']],
                 'research': aero.route.route.research.research_rows(raw), 'faction_credits': credits,
                 'faction_counts': {str(p['id']): {table: count[p['id']] for table, count in counts.items()} for p in raw['players']},
                 'world_sha256': extract.world_hash(world),
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(grid['tiles'])}, 'locations': {'elements': elements}, **details}
        if 'aisite' in point:
            candidates = [s for s in sites if s['name'].upper() == point['aisite'] and s['owner_slot'] == 2]
            if len(candidates) != 1:
                raise VisionError('Painted Hive build notice does not bind to one actual Hive city')
            point['notice_city'], = candidates
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'all_city_sites': sites})
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def advance(self, driver, point, target):
        if (point['modal'] != 0 or point['native_turn'] != target - 1 or
                point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
            raise ProtocolError('Original Planetary Energy Grid replay is not on the expected idle map')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 85, None, None
        seen = set()
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original Planetary Energy Grid replay advanced beyond its next turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    image = prior.screenshot(frame, self)
                    items, details, ack = hab.build_notice(image, self)
                    has_project_quote = details['notice_style'] == 'project'
                    title = (400, 184, 649, 212) if has_project_quote else (400, 258, 649, 281)
                    items.insert(0, prior.glyph(image, self, 'title', title, paint.BLUE, 'OPERATIONS DIRECTOR'))
                    if has_project_quote:
                        quote = paint.bounds(image, (382, 216, 851, 397), {paint.BLUE})
                        items.append(paint.element('project-quotation', 'text', 'Project quotation', quote,
                                                   'glyph-pixels'))
                    identity = (details['aisite'], details['ai_project'])
                    if identity in seen:
                        raise VisionError('Duplicate original notice')
                    key = f'notice-{target}-{len(seen) + 1}'
                    shutil.copyfile(frame, self.path / f'{key}.png')
                    notice = self.record(driver, key, items, {'toward_native_turn': target, **details})
                except VisionError:
                    if time.monotonic() - pending > 6:
                        key = f'unknown-pending-{target}'
                        shutil.copyfile(frame, self.path / f'{key}.png')
                        self.record(driver, key, [], {'toward_native_turn': target})
                        return None
                    time.sleep(.28)
                    continue
                if notice['modal'] != 1:
                    raise ProtocolError('Original Hive notice did not match a live modal')
                if details['ai_project'] == self.fixture['project']['name'].upper():
                    if notice['project']['assignment'] != notice['notice_city']:
                        raise ProtocolError('Original Planetary Energy Grid notice and native location disagree')
                seen.add(identity)
                self.events.append(key)
                orbital.pointer(driver, notice, 'ok', ack)
                time.sleep(.45)
                pending, stable = None, None
            elif raw['turn'] == target:
                if raw == stable:
                    return self.ready_map(driver, f'MY{2100 + target}', 2100 + target)
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original next turn did not settle')


def capture(args, fixture, folder):
    save, session, source = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE950 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE950 restored a different native world')
        point = trace.ready_map(driver, 'MY3051', 3051)
        if (point['city']['native_slot'], point['city']['owner_slot'], point['city']['project'], point['city']['minerals'],
                point['project']['location_slot']) != (1, 2, -106, 1, -1):
            raise ProtocolError('Original Planetary Energy Grid baseline differs')
        for year in fixture['years'][1:]:
            point = trace.advance(driver, point, year - 2100)
            if point is None:
                break
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'end': 'settled' if point else 'unrelated-interruption'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE950 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Planetary Energy Grid replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE950 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'],
                    source_authorization=case['input']['source_authorization'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
