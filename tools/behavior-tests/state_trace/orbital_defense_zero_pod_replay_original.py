#!/usr/bin/env python3
"""Measure the original TRACE920 Orbital Attack View zero-pod guard."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_record, load_request, probe_request, write_response
from state_trace import ai_hive_hydroponics_replay_original as hydro
from state_trace import base_operations_locations_original as geometry
from state_trace import orbital_defense_zero_pod_replay_contract as contract
from ui import classic_hq_reports_original as reports, spatial
from ui.vision import VisionError

CASES, ROUTE = contract.CASES, contract.ROUTE
orbital = hydro.orbital
original, prior, campaign = hydro.original, hydro.prior, hydro.campaign
paint, city, rover = hydro.paint, hydro.city, hydro.rover
ATTACK_FILL = {(136, 12, 12), (32, 8, 6)}
REPORT_ROWS = {(120, 164, 212), (104, 140, 196), (103, 91, 181), (28, 80, 99)}


def fingerprint():
    result = sha256(hydro.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__), Path(geometry.__file__), Path(reports.__file__), Path(spatial.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def ground(world):
    return {**world, 'all_faction_diplomacy': {key: value for key, value in world['all_faction_diplomacy'].items()
                                              if key != 'modal'}}


def source_inputs(folder, fixture):
    private = prior.private_source
    save, source = (fixture[key] for key in ('save', 'campaign'))
    seal = fixture['source_seal']
    files = read_json(private(folder / seal['name'], seal['sha256']))['files']

    def sealed(name, digest):
        if files[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE920 file differs from its sealed input')
        return private(folder / name, digest)

    path = sealed(save['name'], save['sha256'])
    receipt = read_json(sealed('save-920.private.json', save['receipt_sha256']))
    session = read_json(sealed('session.private.json', source['session_sha256']))
    direct = fixture['source_at_save']
    world = read_json(sealed(direct['name'], direct['sha256']))
    report = fixture['source_at_report']
    report_world = read_json(sealed(report['name'], report['sha256']))
    audit = fixture['uninterrupted_audit']
    comparison = read_json(private(folder / audit['name'], audit['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [920, 3021] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            world['native_turn'] != save['native_turn'] or world['year'] != 3021 or
            comparison['native_turn'] != save['native_turn'] or comparison['historical_start_save_sha256'] != save['sha256'] or
            comparison['checkpoints'][0]['world_sha256'] != report['sha256'] or ground(world['state']) != ground(report_world) or
            comparison['original_actions'] != [fixture['input_controls'][phase][1] for phase in ROUTE[:-1]]):
        raise ProtocolError('Original TRACE920 save or uninterrupted survey identity differs')
    return path, session, report_world, comparison


def report_control(image, trace, key, label, area, selected=None):
    role = 'tab' if selected is not None else 'button'
    layout = geometry.control_geometry(image, trace.vision, key, role, area)
    if layout['label']['text'] != label or layout.get('selected') != selected:
        raise VisionError(f'Original orbital {key} paint or focus differs: {layout}')
    flags = {'selected': selected} if selected is not None else {}
    return [paint.element(key, role, label, layout['bounds'], 'painted-control', **flags),
            paint.element(key + '-label', 'text', label, layout['label']['bounds'], 'glyph-pixels', key)]


def report_header(image, trace, attack):
    items = [prior.glyph(image, trace, 'title', (350, 8, 676, 29), hydro.BLUE, 'GAIAN SATELLITE SURVEY')]
    for key, label, area, selected in (
            ('satellite-summary', 'SATELLITE SUMMARY', (190, 30, 512, 53), not attack),
            ('orbital-attack-view', 'ORBITAL ATTACK VIEW', (512, 30, 834, 53), attack),
            ('datalinks', 'DATALINKS', (263, 509, 512, 532), None),
            ('close', 'CLOSE', (512, 509, 762, 532), None)):
        items.extend(report_control(image, trace, key, label, area, selected))
    items.extend(paint.element(f'report-icon-{row["index"]}', 'button', f'Satellite Survey footer report icon {row["index"] + 1}',
                               row['bounds'], 'painted-control', selected=row['selected']) for row in reports.report_icons(image, 4))
    emblem = spatial.measure_bounds(image, (277, 594, 346, 661), lambda rgb: rgb not in {(0, 0, 0), (13, 23, 36)})
    items.append(paint.element('report-emblem', 'image', 'Satellite Survey emblem', emblem, 'painted-art'))
    return items


def summary_view(image, trace):
    common, details = hydro.survey(image, trace)
    header = report_header(image, trace, False)
    covered = {item['id'] for item in header}
    return [*header, *(item for item in common if item['id'] not in covered)], details


def attack_view(image, trace, phase):
    items = report_header(image, trace, True)
    denied = phase == 'denied'
    # The globe rotates. Its painted frame remains an independently measured location.
    if denied:
        border = paint.bounds(image, (220, 163, 804, 174), {(73, 108, 61)})
        items.append(paint.element('globe-frame-top', 'frame', 'Visible top of globe frame', border, 'painted-frame'))
    else:
        border = paint.bounds(image, (220, 163, 804, 385), {(73, 108, 61)})
        items.append(paint.element('globe-frame', 'frame', 'Orbital globe frame', border, 'painted-frame'))
    for key, label, box in (
            ('faction-heading', 'SELECT FACTION TARGET', (26, 569, 228, 595)),
            ('satellite-heading', 'SELECT SATELLITE TARGET', (792, 569, 1003, 595))):
        items.append(prior.glyph(image, trace, key, box, hydro.BLUE, label))
    faction = phase != 'attack-opened'
    satellite = faction and phase != 'hive-focused'
    items.extend(report_control(image, trace, 'hive-target', 'HIVE', (11, 598, 238, 621), faction))
    if faction:
        items.extend(report_control(image, trace, 'lab-target', 'SKY HYDROPONICS LAB', (786, 598, 1013, 621), satellite))
    elif not REPORT_ROWS.isdisjoint(image.crop((788, 599, 1011, 619)).getdata()):
        raise VisionError('Original satellite target appeared before faction focus')
    if any(not REPORT_ROWS.isdisjoint(image.crop(box).getdata())
           for box in ((13, 621, 236, 757), (788, 621, 1011, 757))):
        raise VisionError('Original orbital view contains additional visible target rows')
    if satellite and not denied:
        area = (264, 476, 760, 498)
        items.append(paint.element('attack', 'button', 'Attack!', paint.bounds(image, area, ATTACK_FILL), 'painted-control'))
        items.append(prior.glyph(image, trace, 'attack-label', (459, 479, 565, 495), (0, 0, 0), 'ATTACK!', 'attack'))
    elif not satellite and not ATTACK_FILL.isdisjoint(image.crop((265, 477, 759, 497)).getdata()):
        raise VisionError('Original Attack! appeared before satellite focus')
    if denied:
        items.extend((prior.glyph(image, trace, 'notice-title', (394, 292, 630, 313), paint.BLUE, 'OPERATIONS DIRECTOR'),
                      prior.glyph(image, trace, 'notice-message', (382, 320, 847, 344), paint.BLUE, contract.NOTICE)))
        items.extend(city.control(image, trace, 'ok', 'OK', (179, 451, 845, 477), (484, 457, 540, 472)))
    return items, {'selected_tab': 'orbital-attack-view', 'target_faction_slot': 2 if faction else None,
                   'target_satellite': 'Sky Hydroponics Lab' if satellite else None}


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader):
        super().__init__(path, fixture, {}, {}, reader)
        self.initial = None
        self.ground = None

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        modal = world['all_faction_diplomacy']['modal']
        expected = contract.MODALS[ROUTE.index(key)]
        if modal != expected:
            raise VisionError(f'Original orbital {key} modal is {modal}, expected {expected}')
        hydro.shared.validate_world(hydro.shared.comparable_world(world), 3021, self.fixture)
        stable_world = ground(world)
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        projects = orbital.aero.route.projects.projects.project_registry(driver)
        dust, intakes = orbital.aero.route.dust.native_values(driver, raw)
        if controller.raw() != raw or city.energy.balances(driver) != credits:
            raise VisionError('Original orbital native snapshot has not settled')
        supplemental = {'camera': camera, 'faction_credits': credits, 'projects': list(projects), 'dust_word': dust,
                        'all_city_intakes': intakes}
        if self.initial is None:
            self.initial = stable_world, supplemental
            roster, facilities = orbital.aero.route.census.city_roster(driver, raw)
            self.ground = {'native_payload_sha256': hash_record(stable_world), 'camera': camera,
                           'faction_credits': credits, 'project_registry_locations': list(projects), 'dust_word': dust,
                           'all_city_intakes_sha256': hash_record(intakes), 'city_sites': roster, 'facilities': facilities,
                           'factions': orbital.aero.route.route.research.research_rows(raw),
                           'actor_sites': [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'],
                                            'design_id': row['prototype_id'], 'tile_xy': [row['x'], row['y']]}
                                           for row in raw['units']], 'native_selection': world['active_selection'],
                           'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']),
                                             'actors': len(raw['units']), 'tiles': len(world['world_tiles']['tiles'])}}
        if (stable_world, supplemental) != self.initial:
            raise ProtocolError(f'Original Orbital Attack View changed the observed native world at {key}')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal,
                 'ground_sha256': hash_record(stable_world), 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, **supplemental})
        self.trace.append(point)
        return point

    def run(self, driver):
        def trigger(point):
            key, xy = self.fixture['input_controls'][point['id']]
            orbital.pointer(driver, point, key, xy)

        current = self.ready_map(driver, 'loaded-map', 3021)
        for key in ROUTE[1:-1]:
            trigger(current)
            if key in ('main-menu', 'hq-menu'):
                measure = lambda image: orbital.menu_view(image, self.reader, key == 'hq-menu')
            elif key.startswith('summary-'):
                measure = lambda image: summary_view(image, self)
            else:
                measure = lambda image: attack_view(image, self, key)
            current = self.measured(driver, key, measure)
        trigger(current)
        self.ready_map(driver, 'returned-map', 3021)


def capture(args, fixture, folder):
    save, session, source, audit = source_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE920 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE920 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE920 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE920 restored a different native world')
        trace.run(driver)
        prior.private_source(copied, fixture['save']['sha256'])
        primary_rows = [[int(c['ocr']) if index != 3 else '0/0' for index, c in enumerate(row['counters'])]
                        for row in audit['painted_satellite_rows']]
        fresh = trace.initial[0]
        source_diplomacy, fresh_diplomacy = (point['all_faction_diplomacy'] for point in (source, fresh))
        diplomacy_matches = all(value == fresh_diplomacy[key] for key, value in source_diplomacy.items()
                                if key not in ('peer_slot', 'modal'))
        source_delta = {'changed_tiles': hydro.shared.changed_tiles(source['world_tiles'], fresh['world_tiles']),
                        'diplomacy_peer_slots': [source_diplomacy['peer_slot'], fresh_diplomacy['peer_slot']],
                        'other_ground_matches': diplomacy_matches and
                        all(value == fresh[key] for key, value in source.items() if key not in ('world_tiles', 'all_faction_diplomacy'))}
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'ground': trace.ground, 'uninterrupted_ground_comparison': source_delta,
            'uninterrupted_painted_satellite_rows': primary_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE920 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE920 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE920 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original orbital guard replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE920 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], uninterrupted_audit=case['input']['uninterrupted_audit'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
