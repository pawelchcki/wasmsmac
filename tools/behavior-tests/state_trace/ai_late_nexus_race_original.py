#!/usr/bin/env python3
"""Replay the original late Command Nexus race between Hive and Peacekeepers."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover
from state_trace import ai_late_dust_expiry_original as dust, ai_late_nexus_race_contract as contract
from state_trace import ai_project_chain_replay_original as projects
from ui.vision import VisionError

original, prior, campaign, paint, shared = rover.original, rover.prior, rover.campaign, rover.paint, contract.shared


def fingerprint():
    digest = sha256((dust.fingerprint() + projects.adapter_sha256()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal = (fixture[key] for key in ('save', 'campaign', 'primary_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-590.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2691 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late Command Nexus source identity differs')
    manifest = read_json(private(folder / seal['name'], seal['sha256']))
    initial = {save['name']: save['sha256'], 'save-590.private.json': save['receipt_sha256'],
               'session.private.json': source['session_sha256'], 'my2691.private.json': fixture['primary_world_sha256']['2691']}
    if any(manifest['files'][name]['sha256'] != digest for name, digest in initial.items()):
        raise ProtocolError('Original late Command Nexus starting seal differs')
    for name, digest in fixture['primary_modal_receipts'].items():
        private(folder / name, digest)
    worlds = {year: read_json(private(folder / f'my{year}.private.json',
                                    fixture['primary_world_sha256'][str(year)]))['state'] for year in fixture['years']}
    return path, session, worlds


def native_projects(driver, base_slots):
    with closing(original.NativeMemory(driver)) as memory:
        name = memory.text(memory.image_word(prior.opening.FACILITY_DEFINITIONS + 71 * 48))
        registry = projects.registry
        slots = struct.unpack(f'<{registry.CAPACITY}i',
                              memory.read(memory.address(registry.PROJECT_LOCATIONS), 4 * registry.CAPACITY))
        base = rover.production
        name_offset = rover.city.naval.map_anchors.BASE_NAME_OFFSET
        names = [memory.text(memory.address(base.BASE_TABLE + base.BASE_STRIDE * slot) + name_offset)
                 for slot in base_slots]
    if name != 'The Command Nexus':
        raise ProtocolError('Original Command Nexus registry label differs')
    return name, slots, names


def authorization(image, vision):
    elements = [prior.glyph(image, vision, 'title', (450, 259, 574, 283), paint.BLUE, 'NETFLASH!')]
    first, second = (386, 288, 848, 310), (386, 310, 651, 331)
    line = paint.text(image, first, paint.BLUE, vision.vision)
    name = paint.text(image, second, paint.BLUE, vision.vision)
    if 'BROTHER LAL OF THE PEACEKEEPERS HAS AUTHORIZED A SECRET PROJECT' not in line or 'THE COMMAND NEXUS' not in name:
        raise VisionError('Original authorization does not identify Lal and the Command Nexus')
    elements.extend((prior.glyph(image, vision, 'authorization', first, paint.BLUE, line),
                     paint.element('project-name', 'text', 'The Command Nexus',
                                   paint.bounds(image, second, {paint.BLUE}), 'glyph-pixels')))
    elements.extend(rover.city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)))
    return elements, (511, 432)


def completion(image, vision):
    elements = [prior.glyph(image, vision, 'title', (418, 226, 605, 248), paint.BLUE, 'OPERATIONS DIRECTOR')]
    message_region = (384, 452, 847, 478)
    message = paint.text(image, message_region, paint.BLUE, vision.vision)
    candidates = ('NEW JERUSALEM (HIVE) BUILDS THE COMMAND NEXUS.',
                  'MORGAN INDUSTRIES (PEACEKEEPERS) BUILDS THE COMMAND NEXUS.')
    if message not in candidates:
        raise VisionError('Original completion does not identify a tracked Command Nexus city')
    elements.extend((prior.glyph(image, vision, 'message', message_region, paint.BLUE, message),
                     paint.element('description', 'text', 'Project description',
                                   paint.bounds(image, (385, 249, 845, 450), {paint.BLUE}), 'glyph-pixels')))
    elements.extend(rover.city.control(image, vision, 'ok', 'OK', (179, 486, 845, 511), (478, 489, 548, 507)))
    return elements, (511, 498)


class RaceVision(dust.DustVision):
    def __init__(self, path, fixture, menu):
        super().__init__(path, fixture, menu)
        self.pending_toward = None

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        queues = {(row['owner'], tuple(row['tile'])): row for row in world['queues']}
        rivals = [queues[city] for city in contract.RIVALS]
        rival_slots = [row['base_slot'] for row in rivals]
        name, assignments, names = native_projects(driver, rival_slots)
        location = assignments[contract.PROJECT_INDEX]
        if controller.raw() != raw or native_projects(driver, rival_slots) != (name, assignments, names):
            raise ProtocolError('Original Command Nexus world changed during a checkpoint')
        owners = [{'native_slot': row['id'], 'alive': row['alive'], 'is_human': row['is_human']} for row in raw['players']]
        installed = next((row for row in world['queues'] if row['base_slot'] == location), None)
        modal = world['all_faction_diplomacy']['modal']
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal, 'pending_toward': self.pending_toward if modal else None,
                 'rivals': [{'native_slot': row['base_slot'], 'owner_slot': row['owner'], 'tile_xy': row['tile'],
                              'name': city_name, 'project': row['project'], 'minerals': row['minerals'],
                              'waiting': row['waiting']} for row, city_name in zip(rivals, names, strict=True)],
                 'project': {'index': contract.PROJECT_INDEX, 'name': name, 'location_slot': location,
                             'tile_xy': installed['tile'] if installed else None,
                             'owner_slot': installed['owner'] if installed else None},
                 'factions': owners, 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'project_assignments': assignments, 'observation': point,
                                                                 'faction_credits': rover.city.energy.balances(driver)})
        self.trace.append(point)
        print(f"Observed original {key}: native {raw['turn']}, location={location}, rivals={point['rivals']}", file=sys.stderr, flush=True)
        return point

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        for label, reader in (('lal-authorizes-nexus', authorization), ('command-nexus-completion', completion)):
            try:
                items, xy = reader(rgb, self)
            except VisionError:
                continue
            if any(point['id'] == label for point in self.trace):
                raise ProtocolError('Original Command Nexus notice stayed open after measured OK')
            rgb.save(self.path / f'{label}.png')
            point = self.record(driver, label, items, {})
            rover.city.click(driver, point, 'ok', xy)
            return True
        return super().close_known_prompt(driver, image)


def run_route(driver, vision, controller):
    vision.map(driver, 'loaded', 2691)
    for year in vision.fixture['years'][1:]:
        vision.pending_toward = year
        prior.advance(driver, vision, vision.path, controller, year)
        vision.pending_toward = None
        vision.map(driver, f'MY{year}', year)


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = RaceVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late Command Nexus runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late Command Nexus game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late Command Nexus map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = dust.load(driver, vision, folder, save, fixture)
        if raw != references[2691]['native']:
            raise ProtocolError('Original late Command Nexus reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        run_route(driver, vision, controller)
        comparisons = {}
        for year, reference in references.items():
            phase = 'loaded' if year == 2691 else f'MY{year}'
            observed = read_json(folder / f'{phase}.private.json')['state']
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original late Command Nexus requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Solar Collector replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late Command Nexus artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Command Nexus race: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Command Nexus observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
