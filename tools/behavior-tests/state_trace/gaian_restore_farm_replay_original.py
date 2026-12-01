#!/usr/bin/env python3
"""Measure the original TRACE800 Farm restoration and second Formers birth."""

import argparse
from contextlib import ExitStack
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
from state_trace import gaian_plant_fungus_replay_original as previous
from state_trace import gaian_restore_farm_replay_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = previous.original, previous.prior, previous.campaign
rover, paint, route = previous.rover, previous.paint, previous.route


def fingerprint():
    digest = sha256(previous.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / row['name'], row['sha256']))['files']
             for tip, row in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE800 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('800', source['name'], source['sha256'])
    receipt = read_json(sealed('800', 'save-800.private.json', source['receipt_sha256']))
    session = read_json(sealed('800', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 800 or receipt['year'] != 2901 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE800 save or session receipt differs')
    worlds = {key: read_json(sealed('810', row['name'], row['sha256'])) for key, row in fixture['world_sources'].items()}
    direct = {}
    for key, group in fixture['direct_sources'].items():
        entries = {kind: read_json(sealed('810', row['name'], row['sha256'])) for kind, row in group.items()}
        if entries['native']['source_checkpoint_sha256'] != group['world']['sha256']:
            raise ProtocolError('Original Farm evidence is not bound to its uninterrupted world')
        direct[key] = entries['native']
    entry = fixture['primary_cycle']
    cycle = read_json(sealed('810', entry['name'], entry['sha256']))
    birth = fixture['direct_sources']['MY2902']['native']
    if (len(cycle['checkpoints']) != 16 or
            cycle['second_birth'] != {'source': birth['name'], 'sha256': birth['sha256']}):
        raise ProtocolError('Original Plant/Remove/Farm cycle and second birth provenance differ')
    return save, session, worlds, direct, cycle


def farm_menu(image, menu):
    elements = previous.terraform(image, menu)
    rows = [element for element in elements if element['id'] == 'terrain-0'
            and element['label'] == 'CULTIVATE FARM (4 TURNS)' and element.get('enabled')]
    if len(rows) != 1:
        raise VisionError('Original Cultivate Farm is not visibly available')
    return elements


def actor_rows(rows):
    return [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'design_id': row['prototype_id'],
             'name': row['prototype_name'], 'tile_xy': [row['x'], row['y']], 'home_base_slot': row['home_base_id'],
             'order': row['order_code'], 'movement_spent': row['movement_spent'], 'work': row['work'],
             'damage': row['damage']} for row in rows]


class Trace(previous.Trace):
    def __init__(self, driver, vision, menu, folder, saves, fixture, refs, direct, cycle):
        super().__init__(driver, vision, menu, folder, saves, fixture, refs, {})
        self.farm_direct = direct
        self.prior_farm, = (point['tile'] for point in cycle['checkpoints'] if point['id'] == 'arrived')

    def formers(self, raw):
        design, home = self.fixture['design'], self.fixture['city']
        records = [dict(row) for row in raw['units'] if row['owner'] == 1 and row['prototype_id'] == design['prototype_id']]
        rover.production.read_home_bases(self.driver, records)
        actors = actor_rows(records)
        if any((row['home_base_slot'], row['name']) != (home['native_slot'], design['name']) for row in actors):
            raise ProtocolError('Original TRACE800 Formers home or design differs')
        return actors

    def actor(self, raw):
        worker, = (row for row in self.formers(raw) if row['tile_xy'] == [0, 32])
        return worker

    def record(self, identity, raw, frame, elements):
        if identity == 'MY2902':
            elements = elements + route.formers_hud(prior.screenshot(frame, self.vision), self.vision)
        if identity == 'MY2904':
            elements = elements + [prior.glyph(prior.screenshot(frame, self.vision), self.vision, 'farm',
                                               (142, 663, 207, 680), route.HUD, 'FARM')]
        actors = self.formers(raw)
        point = super().record(identity, raw, frame, elements)
        point['formers'] = actors
        point['whole_target_matches_pre_plant_farm'] = (
            {key: value for key, value in point['route_tiles'][-1].items() if key != 'tile_xy'} == self.prior_farm)
        if identity in self.farm_direct:
            native = self.farm_direct[identity]
            point['uninterrupted_formers'] = actor_rows(native['fungicidal_formers'])
            tile, = (row['native_terrain'] for row in native['route_terrain_and_occupants'] if row['tile'] == [0, 32])
            point['uninterrupted_target'] = tile
        raw_path = self.folder / (identity + '.private.json')
        campaign.write_json(self.folder / (identity + '.formers.private.json'),
                            {'checkpoint_sha256': campaign.digest(raw_path), 'actors_with_home': actors,
                             'uninterrupted_focus': self.farm_direct.get(identity)})
        return point

    def hold_new_formers(self, point):
        selection = point['selection']
        candidate = [row for row in point['formers'] if row['native_slot'] == selection['selected_native_slot']]
        if selection['mode'] != 1 or len(candidate) != 1:
            return False
        birth, = candidate
        if (birth['tile_xy'], birth['order'], birth['movement_spent'], birth['work']) != ([0, 38], 0, 0, 0):
            return False
        original.base.raw_key(self.driver, 'h')
        point['hold_command'] = {'key': 'h', 'actor': birth['native_slot'], 'tile_xy': birth['tile_xy']}
        time.sleep(.35)
        self.observe('second-former-held', self.map_view, lambda raw: (
            self.controller.context() == {'mode': 0, 'selected_native_slot': -1} and
            {**birth, 'order': 2} in self.formers(raw)))
        return True

    def run(self):
        point = self.points[-1]
        actor = point['actor']
        if (point['selection'], actor['order'], actor['movement_spent']) != (
                {'mode': 1, 'selected_native_slot': actor['native_slot']}, 0, 0):
            return 'unrelated-interruption'
        if point['route_tiles'][-1]['items'] & (previous.FARM | previous.FUNGUS):
            raise ProtocolError('Original TRACE800 Cultivate Farm target is already developed')
        self.pointing(point, 'menu', (60, 539))
        point = self.observe('root-menu', lambda image: previous.root_menu(image, self.menu))
        self.pointing(point, 'terraform', (27, 447))
        point = self.observe('terraform-menu', lambda image: farm_menu(image, self.menu))
        self.pointing(point, 'terrain-0', (315, 11))
        self.observe('assigned', self.map_view, lambda raw: any(
            row['owner'] == 1 and row['prototype_id'] == 70 and row['order_code'] == 4 and row['work'] == 2
            and [row['x'], row['y']] == [0, 32] for row in raw['units']))
        if not self.advance(802) or not self.hold_new_formers(self.points[-1]):
            return 'unrelated-interruption'
        for target in (803, 804):
            if not self.advance(target):
                return 'unrelated-interruption'
            if self.points[-1]['route_tiles'][-1]['items'] & previous.FARM:
                return 'farm-restored'
        return 'MY2904'


def capture(args, fixture, folder):
    save, session, refs, direct, cycle = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = campaign.CampaignVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE800 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE800 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE800 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.load(driver, vision, folder, save, fixture)
        if raw != refs['MY2901']['state']['native']:
            raise ProtocolError('Original TRACE800 restored a different native world')
        trace = Trace(driver, vision, menu, folder, saves, fixture, refs, direct, cycle)
        frame = folder / 'reloaded-map.png'
        trace.record('MY2901', raw, frame, trace.map_view(prior.screenshot(frame, vision)))
        end = trace.run()
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE800 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE800 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE800 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Cultivate Farm restoration replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE800 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'], primary_cycle=case['input']['primary_cycle'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
