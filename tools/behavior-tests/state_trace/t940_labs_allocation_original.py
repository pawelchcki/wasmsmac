#!/usr/bin/env python3
"""Measure original TRACE940 Social Engineering allocation and Laboratory Status."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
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
from state_trace import original_campaign_extract as extract
from state_trace import t940_labs_allocation_contract as contract
from state_trace import t940_oak_robotic_assembly_original as oak
from ui import laboratory_locations_original as labs
from ui import social_energy_allocation_original as budget
from ui.vision import VisionError

orbital, aero, original, prior = oak.orbital, oak.aero, oak.original, oak.prior
campaign, paint, city, rover = oak.campaign, oak.paint, oak.city, oak.rover


def fingerprint():
    result = sha256(oak.fingerprint().encode())
    for module in (extract, contract, budget, budget.tree, labs, labs.research):
        result.update(Path(module.__file__).read_bytes())
    for path in (SOURCE, contract.CASES):
        result.update(path.read_bytes())
    return result.hexdigest()


def source_inputs(folder, fixture):
    pin = fixture['source_seal']
    seal = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def checked(name, digest):
        if seal[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE940 allocation input differs from its seal')
        return prior.private_source(folder / name, digest)

    pin, settings, witness = (fixture[key] for key in ('save', 'campaign', 'primary_world'))
    save = checked(pin['name'], pin['sha256'])
    receipt = read_json(checked('save-940.private.json', pin['receipt_sha256']))
    session = read_json(checked('session.private.json', settings['session_sha256']))
    world = read_json(checked(witness['name'], witness['sha256']))['state']
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [940, 3041] or
            any(session[k] != settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            world['native']['turn'] != pin['native_turn']):
        raise ProtocolError('Original TRACE940 allocation save identity differs')
    return save, session, world


def city_labs(driver, raw):
    rows = []
    with closing(original.NativeMemory(driver)) as memory:
        for base in raw['bases']:
            slot = base['runtime_id']
            address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
            observed = oak.resources.decode_base(memory.read(address, rover.production.BASE_STRIDE))
            if any(observed[k] != base[k] for k in ('x', 'y', 'owner', 'population')):
                raise VisionError('Original city Labs rows changed during the observer read')
            rows.append({'native_slot': slot, 'owner_slot': observed['owner'],
                         'tile_xy': [observed['x'], observed['y']], 'labs_total': observed['labs_total'],
                         'specialist_codes': base['doctor_codes']})
    return rows


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader, laboratory):
        super().__init__(path, fixture, {}, {}, reader)
        self.laboratory = laboratory
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        visible, draft, policies = budget.SOCIAL.read_social(driver)
        allocations = budget.allocations(driver)
        credits = city.energy.balances(driver)
        stored = city_labs(driver, raw)
        camera = rover.map_camera.camera(driver)
        aero.shared.validate_world(aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        if controller.raw() != raw or budget.SOCIAL.read_social(driver) != (visible, draft, policies):
            raise VisionError('Original Labs native sample is still changing')
        if any(credits[f'player:{owner}'] != row['energy'] for owner, row in policies.items()):
            raise VisionError('Original Social Engineering treasury and all-player readings disagree')
        research = aero.route.route.research.research_rows(raw)
        if 'estimate' in details and research[0]['accumulated'] != details['estimate']['accumulated']:
            raise VisionError('Painted Laboratory Summary differs from original native accumulation')
        totals = {str(owner): sum(row['labs_total'] for row in stored if row['owner_slot'] == owner)
                  for owner in range(1, 8)}
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'allocations': allocations,
                 'social_visible': visible, 'social_draft': draft, 'research': research, 'faction_credits': credits,
                 'city_labs_totals': totals, 'world_sha256': extract.world_hash(aero.canonical_world(world)),
                 'policy_sha256': extract.world_hash(policies),
                 'gaian_city_labs': [row for row in stored if row['owner_slot'] == 1],
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])}, 'locations': {'elements': elements},
                 **details}
        if key in ('MY3041', 'canceled', 'committed', 'MY3042'):
            point['city_labs'] = stored
        evidence = {'state': world, 'point': point, 'all_city_labs': stored, 'native_policies': policies}
        campaign.write_json(self.path / f'{key}.private.json', evidence)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def open_hq(self, driver, point, name, menu_label):
        orbital.pointer(driver, point, 'menu', (60, 539))
        main = self.measured(driver, name + '-main', lambda image: orbital.menu_view(image, self.reader, False))
        orbital.pointer(driver, main, 'hq', (27, 375))
        hq = self.measured(driver, name + '-hq', lambda image: orbital.menu_view(image, self.reader, True))
        row, = (item for item in hq['locations']['elements'] if item['role'] == 'option' and item['label'] == menu_label)
        left, top, right, bottom = row['bounds']
        orbital.pointer(driver, hq, row['id'], ((left + right) // 2, (top + bottom) // 2))

    def report(self, image, year):
        values = self.laboratory.report(image)
        items = [prior.glyph(image, self, 'title', (405, 581, 704, 603), labs.BLUE,
                             f'GAIAN LABORATORY SUMMARY, M.Y. {year}')]
        items.extend(city.control(image, self, 'close', 'CLOSE', (512, 508, 762, 534), (605, 511, 667, 529)))
        for identity, area, palette in (
                ('list-pane', (4, 568, 242, 762), {labs.FRAME}),
                ('summary-pane', (265, 578, 760, 680), {labs.FRAME}),
                ('progress-pane', (780, 569, 1019, 762), {labs.FRAME}),
                ('lab-values', (390, 600, 730, 622), {labs.GREEN})):
            is_pane = identity.endswith('-pane')
            items.append(paint.element(identity, 'pane' if is_pane else 'text', identity.replace('-', ' '),
                                       paint.bounds(image, area, palette), 'painted-frame' if is_pane else 'glyph-pixels'))
        return items, {'estimate': values}

    def show_labs(self, driver, point, name):
        self.open_hq(driver, point, name, 'LABORATORIES STATUS...')
        active = self.measured(driver, name, lambda image: self.report(image, 2100 + point['native_turn']))
        orbital.pointer(driver, active, 'close', (636, 520))
        return self.ready_map(driver, name + '-closed', 2100 + point['native_turn'])

    def social(self, driver, name):
        def measure(image):
            opened, draft, _ = budget.SOCIAL.read_social(driver)
            if not opened or draft is None:
                raise VisionError('Original Social Engineering allocator is not open')
            tree = budget.tree.read_trees(driver)
            values = budget.painted_allocations(image, self, {'percentages': budget.allocations(driver),
                                                              'locks': tree['allocation_locks']})
            for widget in tree['allocation_widgets']:
                lane, role = widget['id'].split('-', 1)
                if not widget['subtree_visible'] or values[lane][role] != widget['viewport_bounds']:
                    raise VisionError('Original native and painted allocation widget locations differ')
            items = []
            for kind, row in values.items():
                for part, role in (('increase', 'button'), ('decrease', 'button'), ('lock', 'check-button'),
                                   ('bar_track', 'bar'), ('bar_fill', 'bar')):
                    if row[part]:
                        attributes = ({'selected': part in row['highlighted_arrows']} if part in ('increase', 'decrease')
                                      else {'selected': row['locked']} if part == 'lock' else {})
                        items.append(paint.element(f'{kind}-{part}', role, f'{kind} {part}', row[part],
                                                   'painted-control', **attributes))
                label = row['caption']
                items.append(paint.element(f'{kind}-caption', 'text', label['text'], label['bounds'], 'glyph-pixels'))
            native_footer = {widget['id']: widget for widget in tree['widgets'] if widget['id'] in ('cancel', 'ok', 'reset')}
            for key, box in budget.tree.button_search().items():
                if key in native_footer:
                    left, top, right, bottom = box
                    controls = city.control(image, self, key, key.upper(), box, (left + 3, top + 3, right - 3, bottom - 3))
                    if not native_footer[key]['subtree_visible'] or controls[0]['bounds'] != native_footer[key]['viewport_bounds']:
                        raise VisionError('Original native and painted Social Engineering footer locations differ')
                    items.extend(controls)
            return items, {'lanes': values, 'native_widget_registry_count': tree['allocation_owner_entry_count']}
        return self.measured(driver, name, measure)

    def one_turn(self, driver, point):
        if point['modal'] or point['selection'] != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original Labs continuation needs an idle map')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / 'advance-poll.png'
        deadline, stable, pending = time.monotonic() + 85, None, None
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
            if raw['turn'] > 942:
                raise ProtocolError('Original Labs trace advanced past its bounded turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    items, details, ack = oak.route.build_notice(prior.screenshot(frame, self), self)
                except VisionError:
                    if time.monotonic() - pending > 6:
                        shutil.copyfile(frame, self.path / 'unexpected.png')
                        self.record(driver, 'unexpected', [], {})
                        return None
                    time.sleep(.28)
                    continue
                identity = details['aisite'], details['ai_project']
                if identity in seen:
                    raise ProtocolError('Original AI notice already acknowledged')
                seen.add(identity)
                key = f'hive-notice-{len(seen)}'
                shutil.copyfile(frame, self.path / f'{key}.png')
                notice = self.record(driver, key, items, details)
                self.events.append(key)
                orbital.pointer(driver, notice, 'ok', ack)
                time.sleep(.45)
                pending, stable = None, None
            elif raw['turn'] == 942:
                if stable == raw:
                    return self.ready_map(driver, 'MY3042', 3042)
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original next Labs turn did not settle')


def run_route(driver, trace):
    start = trace.ready_map(driver, 'MY3041', 3041)
    point = trace.show_labs(driver, start, 'lab-before')
    trace.open_hq(driver, point, 'social-first', 'SOCIAL ENGINEERING...')
    opened = trace.social(driver, 'social-open')
    expected_world = deepcopy(aero.canonical_world(trace.worlds[0]))
    oak_row, = (base for base in expected_world['native']['bases']
                if (base['owner'], base['x'], base['y']) == (1, 4, 38))
    if oak_row['doctor_codes'] != [3, 1, 3, 3, 1]:
        raise ProtocolError('Original loaded Oak specialist codes differ')
    oak_row['doctor_codes'] = [3, 1, 1, 1, 1]
    if opened['world_sha256'] != extract.world_hash(expected_world):
        raise ProtocolError('Original Social Engineering opening changed more than Oak specialist codes')
    orbital.pointer(driver, opened, 'labs-increase', (748, 719))
    draft = trace.social(driver, 'cancel-draft')
    contract.check_increase(opened, draft)
    orbital.pointer(driver, draft, 'cancel', (670, 525))
    restored = trace.ready_map(driver, 'canceled', 3041)
    if restored['allocations'] != start['allocations']:
        raise ProtocolError('Original Cancel did not restore the loaded allocations')
    point = trace.show_labs(driver, restored, 'lab-canceled')
    trace.open_hq(driver, point, 'social-second', 'SOCIAL ENGINEERING...')
    reopened = trace.social(driver, 'reopened')
    if reopened['allocations'] != start['allocations']:
        raise ProtocolError('Original reopened rates differ from the loaded rates')
    orbital.pointer(driver, reopened, 'labs-increase', (748, 719))
    draft = trace.social(driver, 'commit-draft')
    contract.check_increase(reopened, draft)
    orbital.pointer(driver, draft, 'ok', (350, 525))
    point = trace.ready_map(driver, 'committed', 3041)
    if point['allocations'] != draft['allocations']:
        raise ProtocolError('Original OK did not retain the selected rates')
    point = trace.show_labs(driver, point, 'lab-committed')
    point = trace.one_turn(driver, point)
    if point is None:
        return 'unexpected-original-interruption'
    trace.show_labs(driver, point, 'lab-settled')
    return 'settled-laboratory-status'


def capture(args, fixture, folder):
    save, session, world = source_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        laboratory = labs.research.ProgressVision()
        trace = Trace(folder, fixture, reader, laboratory)
        for observer in (setup, reader, laboratory, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE940 allocation runtime differs from its source')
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
            raise ProtocolError('Original TRACE940 allocation startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != world['native']:
            raise ProtocolError('Original TRACE940 restored a different native world')
        end = run_route(driver, trace)
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE940 Labs replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE940 Labs replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE940 Labs captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Social Engineering Labs replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE940 Labs observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], primary_world=case['input']['primary_world'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
