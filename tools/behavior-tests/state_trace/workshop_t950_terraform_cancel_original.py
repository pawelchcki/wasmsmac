#!/usr/bin/env python3
"""Observe an original Military Command Nexus clearing active Soil Enricher work."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t950_condenser_original as branch
from ui import classic_military_nexus_original as nexus
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-terraform-cancel.json'
DOCUMENT = HERE / 'workshop-t950-terraform-cancel-contract.md'
soil, stock, original, prior = branch.soil, branch.stock, branch.original, branch.prior
replay, campaign, paint, city, glyph = branch.replay, branch.campaign, branch.paint, branch.city, branch.glyph
SITE, SIZE, PREFIX_COUNT = soil.SITE, soil.SIZE, 9
TURN, ORDER = 956, 5
NEXUS = 'MILITARY COMMAND NEXUS...'
ROWS = ((0, 'COLONY POD', 'EXPANSION/NEW BASES', 1, 0), (1, 'FORMERS', 'PLANTING/TERRAFORMING', 1, 0),
        (64, 'RECON SPEEDER', 'COMBAT, 2/2/2 (*2)', 2, 0), (65, 'RECON ROVER', None, 5, 0),
        (67, 'FUSION SPEEDER PROBE TEAM', 'COVERT OPS, 2/2 (*2)', 1, 0),
        (70, 'FUNGICIDAL FUSION FORMERS', 'TERRAFORM, 1/2 (*2)', 2, 0), (71, 'RECON TANK', 'ASSAULT, 2/1/3 (*2)', 1, 0),
        (72, 'SUPER FORMERS', 'TERRAFORM, 1/1', 1, 1))


def fingerprint():
    digest = sha256(soil.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, branch.SOIL_ARCHIVE, Path(branch.__file__), Path(nexus.__file__),
                 Path(nexus.hq.__file__), Path(nexus.controls.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(directory, spec):
    suite = read_json(soil.CASES)
    case, = suite['cases']
    if (spec['soil_case'], spec['soil_archive_sha256'], spec['source_save_sha256'], spec['shared_field_checkpoints'],
        spec['work_tile'], spec['starting_native_turn'], spec['ending_native_turn'], spec['cancelled_order_code']) != (
            case['id'], campaign.digest(branch.SOIL_ARCHIVE), case['input']['source_save_sha256'], PREFIX_COUNT,
            SITE, TURN, TURN + 1, ORDER):
        raise ProtocolError('Original TRACE950 cancellation fixture differs from the accepted Soil Enricher source')
    archive = read_json(branch.SOIL_ARCHIVE)
    if archive['repeat'] != 2 or archive['reference']['adapter_sha256'] != soil.fingerprint():
        raise ProtocolError('Original TRACE950 cancellation requires the repeat-backed Soil Enricher source')
    private, birth = soil.sources(directory, case['input'])
    return private, birth, validate_observations(archive, suite)[case['id']]


def menus(image, vision, reader, submenu):
    source = soil.menus
    if submenu:
        observed = source.observe(image, reader)
        headers, root, child = observed['headers'], observed['menu_bounds'], observed['child']
        if not child or child['parent_index'] != 1 or len(child['rows']) != 18:
            raise VisionError('Original TRACE950 Headquarters menu is not open')
    else:
        raw = reader.headers(image)
        if not raw or len(raw) != 9 or any(row['active'] for row in raw):
            raise VisionError('Original TRACE950 unselected parent menu is not open')
        headers, child = source.header_locations(image, raw), None
        root = paint.bounds(image, (4, 345, 134, 512), source.HEADER_BACKGROUND)
    items = [paint.element('main-menu', 'panel', 'Menu', root, 'painted-frame')]
    for row in headers:
        identity = 'hq' if row['index'] == 1 else f"menu-{row['index']}"
        items.extend((paint.element(identity, 'option', row['label'], row['bounds'], 'painted-control', 'main-menu',
                                    selected=row['active']),
                      paint.element(identity + '-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', identity)))
    if child:
        items.append(paint.element('hq-submenu', 'panel', 'HQ', child['bounds'], 'painted-control', 'hq'))
        for row in child['rows']:
            label = row.get('label')
            identity = 'military-command-nexus' if label == NEXUS else f"hq-{row['index']}"
            if not label:
                items.append(paint.element(identity, 'separator', None, row['bounds'], 'painted-control', 'hq-submenu'))
                continue
            enabled = row['tone'] == 'light'
            items.extend((paint.element(identity, 'option', label, row['bounds'], 'painted-control', 'hq-submenu', enabled=enabled),
                          paint.element(identity + '-label', 'text', label, row['glyph_bounds'], 'glyph-pixels', identity)))
            if row['right_glyph_bounds']:
                items.append(paint.element(identity + '-shortcut', 'text', None, row['right_glyph_bounds'], 'glyph-pixels', identity))
        if not any(row['id'] == 'military-command-nexus' and row['enabled'] for row in items):
            raise VisionError('Original TRACE950 Military Command Nexus is not an available menu item')
    return items, {}


def report(image, vision, selected):
    hq = nexus.hq
    items = [paint.element(key, 'panel', label, paint.bounds(image, box, hq.FRAME), 'painted-frame')
             for key, label, box in (
                 ('heading', 'Report heading', (188, 4, 836, 31)), ('units', 'Visible unit roster', (188, 29, 837, 505)),
                 ('footer', 'Report footer', (261, 506, 763, 533)), ('summary', 'Nexus summary', (263, 578, 763, 682)),
                 ('filters', 'Unit Types', (2, 566, 244, 763)), ('automation', 'Automate Units', (778, 566, 1022, 764)))]
    items.extend((glyph(image, vision, 'title', (420, 6, 610, 28), hq.BLUE, 'GAIAN SECURITY NEXUS', 'heading'),
                  glyph(image, vision, 'summary-title', (429, 582, 677, 602), hq.BLUE, 'GAIAN SECURITY NEXUS, M.Y. 3056', 'summary'),
                  glyph(image, vision, 'filters-title', (76, 573, 170, 594), hq.BLUE, 'UNIT TYPES', 'filters'),
                  glyph(image, vision, 'automation-title', (830, 573, 975, 595), hq.BLUE, 'AUTOMATE UNITS', 'automation'),
                  paint.element('summary-emblem', 'image', 'Gaian faction emblem', nexus.spatial.measure_bounds(
                      image, (277, 594, 346, 661), lambda rgb: rgb not in {(0, 0, 0), (13, 23, 36)}),
                                'painted-icon', 'summary')))
    for key, box, parent in (('datalinks', (263, 509, 512, 532), 'footer'), ('close', (512, 509, 762, 532), 'footer'),
                             ('select-all', (784, 598, 1014, 620), 'automation'), ('automate-units', (784, 620, 1014, 642), 'automation'),
                             ('cancel-orders', (784, 642, 1014, 664), 'automation')):
        measured = nexus.controls.control_geometry(image, vision.vision, key, 'button', box)
        label = measured['label']['text']
        if label != key.replace('-', ' ').upper():
            raise VisionError('Original TRACE950 Nexus button caption differs')
        items.extend((paint.element(key, 'button', label, measured['bounds'], 'painted-control', parent),
                      paint.element(key + '-label', 'text', label, measured['label']['bounds'], 'glyph-pixels', key)))
    for (key, label, _, top, bottom), tally in zip(nexus.FILTERS, ('8-0-0', '0-0-0', '0-0-0', '6-1-0', '14-1-0'), strict=True):
        focus = hq.BRIGHT in set(image.crop((11, top, 125, bottom)).getdata())
        if focus != (key == 'all'):
            raise VisionError('Original TRACE950 preview Nexus filter differs')
        color = hq.BRIGHT if focus else hq.GREEN
        title = glyph(image, vision, key + '-filter-label', (11, top, 125, bottom), color, label, key)
        counts = glyph(image, vision, key + '-filter-tally', (185, top, 239, bottom), color, tally, key)
        items.extend((paint.element(key, 'option', label, paint.union([title['bounds'], counts['bounds']]),
                                    'painted-label-and-tally', 'filters', selected=focus), title, counts))
    for icon in hq.report_icons(image, 5):
        slot = icon['index']
        items.append(paint.element(f'report-icon-{slot}', 'option', 'Military Command Nexus' if slot == 5 else None,
                                   icon['bounds'], 'painted-icon', selected=icon['selected']))
    pixels = image.load()
    edges = [(y, pixels[350, y]) for y in range(31, 502) if pixels[350, y] in nexus.RANK_COLORS and
             all(pixels[x, y] == pixels[350, y] for x in (390, 560, 701))]
    if len(edges) != 2 * len(ROWS):
        raise VisionError('Original TRACE950 Nexus row count differs')
    roster = []
    for (top, color), (bottom, edge), (design, name, role, active, project) in zip(edges[::2], edges[1::2], ROWS, strict=True):
        focus = color == nexus.controls.SELECTED_GREEN
        if bottom - top != 40 or color != edge or focus != (selected and design == 72):
            raise VisionError('Original TRACE950 Nexus row outline or focus differs')
        identity = f'design-{design}'
        name_alt = {'COLONY POD': 'COLONY POX', 'FORMERS': '-FORMERS', 'RECON ROVER': '-RECON ROVER'}.get(name)
        items.extend((paint.element(identity, 'row', name, paint.bounds(image, (190, top, 834, bottom + 1), {color}),
                                    'painted-roster-row', 'units', selected=focus),
                      glyph(image, vision, identity + '-name', (250, top + 8, 517, top + 29), hq.GREEN, name, identity,
                            alternate=name_alt),
                      paint.element(identity + '-flag', 'image', 'Gaian flag',
                                    paint.bounds(image, (196, top + 2, 213, top + 22), nexus.FLAG_COLORS), 'painted-flag', identity),
                      paint.element(identity + '-sprite', 'image', name, nexus.spatial.measure_bounds(
                          image, (201, top + 4, 247, bottom), lambda rgb: max(rgb) > 100 and rgb not in nexus.FLAG_COLORS),
                                    'painted-unit', identity)))
        role_box = (517, top + 8, 666, top + 29)
        if role:
            items.append(glyph(image, vision, identity + '-role', role_box, hq.GREEN, role, identity))
        else:
            items.append(paint.element(identity + '-role', 'text', None, paint.bounds(image, role_box, {hq.GREEN}), 'glyph-pixels', identity))
        for key, caption, ink, x1, x2 in (('active', f'{active} ACTIVE,', hq.BRIGHT, 668, 724),
                                           ('production', f'{project} PROD,', hq.GREEN, 723, 774),
                                           ('lost', '0 LOST', (255, 0, 0), 770, 824)):
            items.append(glyph(image, vision, identity + '-' + key, (x1, top + 8, x2, top + 29), ink, caption, identity,
                               alternate=caption.rstrip(',')))
        roster.append({'design': design, 'name': name, 'active': active, 'production': project, 'lost': 0, 'selected': focus})
    return items, {'visible_nexus_roster': roster}


def cancelled_map(image, vision):
    items, _ = stock.map_view(image, vision, TURN + 2100, True)
    items.extend(stock.preset.artillery.menu_button(image, vision.vision))
    ink = stock.earlier.probe.UNIT_INK
    for identity, area, color, label in (
            ('unit-name', (12, 638, 138, 655), ink, 'SUPER FORMERS'), ('unit-home', (12, 668, 138, 682), ink, 'RESPLENDENT OAK'),
            ('unit-moves', (12, 682, 138, 696), (255, 0, 0), 'ALREADY MOVED'), ('unit-orders', (12, 695, 138, 709), ink, 'NO ORDERS'),
            ('tile-terrain', (144, 637, 239, 651), ink, 'FLAT & ARID'), ('tile-improvement', (144, 666, 240, 680), ink, 'FARM')):
        items.append(glyph(image, vision, identity, area, color, label))
    return items, {}


def route(driver, vision, reader, birth, baseline):
    def observe(phase, painter, modal=0, turn=TURN):
        return soil.observe(driver, vision, phase, painter, turn, modal=modal)

    def click(point, key, xy):
        branch.click(driver, point, key, xy)

    choice = branch.shared_route(driver, vision, reader, birth, baseline)
    click(choice, 'soil-enricher', (254, 31))
    current = observe('soil-enricher-issued', lambda image: soil.map_view(image, vision, TURN, 'working', 4))
    expected = baseline['trace'][:PREFIX_COUNT]
    if (vision.trace[len(birth['trace']):-1] != expected[:-1] or
            current != {key: value for key, value in expected[-1].items() if key != 'input'}):
        raise ProtocolError('Original TRACE950 cancellation did not reproduce the accepted active work')
    first = len(vision.trace) - 1
    original.base.raw_key(driver, 'F7')
    current['input'] = {'control': 'military-command-nexus-shortcut', 'key': 'F7'}
    current = observe('nexus-shortcut-observed', lambda image: soil.map_view(image, vision, TURN, 'working', 4))
    click(current, 'map-menu', (60, 539))
    current = observe('nexus-root-menu', lambda image: menus(image, vision, reader, False))
    click(current, 'hq', (27, 375))
    current = observe('hq-menu', lambda image: menus(image, vision, reader, True), modal=1)
    click(current, 'military-command-nexus', (260, 630))
    current = observe('nexus-report', lambda image: report(image, vision, False), modal=1)
    click(current, 'design-72', (425, 351))
    current = observe('nexus-former-selected', lambda image: report(image, vision, True), modal=1)
    if (current['worker']['order_code'], current['worker']['work'], current['work_site_unit_slots']) != (ORDER, 4, [395]):
        raise ProtocolError('Original TRACE950 team and active work differ before cancellation')
    click(current, 'cancel-orders', (898, 653))
    current = observe('orders-cleared', lambda image: report(image, vision, True), modal=1)
    click(current, 'close', (637, 521))
    current = observe('returned-after-cancel', lambda image: cancelled_map(image, vision))
    click(current, 'turn-complete', (890, 583))
    current = observe('956-uhq-power', lambda image: soil.notice(image, vision, 'uhq-power'), modal=1)
    click(current, 'ok', (511, 432))
    observe('next-year-after-cancel', lambda image: soil.map_view(image, vision, TURN + 1, 'ready'), turn=TURN + 1)
    return vision.trace[first:]


def verify(trace, baseline):
    points = {row['id']: row for row in trace}
    first, last = trace[0], trace[-1]
    focused, cleared, returned = (points[key] for key in ('nexus-former-selected', 'orders-cleared', 'returned-after-cancel'))
    original_world = first['world']
    for point in (points['nexus-shortcut-observed'], points['nexus-root-menu'], points['hq-menu'], points['nexus-report'], focused):
        if point['world'] != {**original_world, 'diplomacy': {**original_world['diplomacy'], 'modal': point['modal']}}:
            raise ProtocolError('Original TRACE950 Nexus menu, report or selection changed native world')
    if points['nexus-shortcut-observed']['locations'] != first['locations']:
        raise ProtocolError('Original TRACE950 shortcut changed the visible working map')
    actor = {**first['worker'], 'order_code': 0}
    native = focused['world']['native']
    only_order_changed = {**native, 'units': [actor if unit == first['worker'] else unit for unit in native['units']]}
    if (cleared['world'] != {**focused['world'], 'native': only_order_changed} or
            returned['world'] != {**original_world, 'native': only_order_changed} or cleared['worker'] != actor or
            focused['locations'] != cleared['locations'] or focused['visible_nexus_roster'] != cleared['visible_nexus_roster']):
        raise ProtocolError('Original TRACE950 Nexus cancellation changed more than the chosen unit order')
    for point in (points['nexus-report'], focused, cleared):
        census = Counter(unit['prototype_id'] for unit in point['world']['native']['units'] if unit['owner'] == 1)
        drawn = {row['design']: row['active'] for row in point['visible_nexus_roster']}
        if census != drawn:
            raise ProtocolError('Original TRACE950 Nexus printed roster disagrees with the native Gaian unit census')
    if (last['worker'], last['world']['selection'], last['native_turn']) != (
            {**actor, 'runtime_id': 384, 'movement_spent': 0}, {'mode': 1, 'selected_native_slot': 384}, TURN + 1):
        raise ProtocolError('Original TRACE950 cancelled actor or retained work differs after the next turn')
    for point in trace:
        if (point['work_tile'], point['work_site_viewport_point'], point['capital'], point['native_design_registry']) != (
                first['work_tile'], [576, 288], first['capital'], first['native_design_registry']) or (
                point['oak'], point['oak_native_minerals'], point['all_faction_energy']['player:1']) != (
                    {**first['oak'], 'minerals': 3 + int(point is last)},
                    {**first['oak_native_minerals'], 'minerals_stored': 3 + int(point is last)}, 0):
            raise ProtocolError('Original TRACE950 cancellation tile or city mineral scope differs')
    uninterrupted, = (point['worker'] for point in baseline['trace'] if point['id'] == 'my3057')
    return {'tile': SITE, 'work_site_viewport_point': last['work_site_viewport_point'], 'viewport_size': SIZE,
            'before_cancel': first['worker'], 'after_cancel': cleared['worker'], 'next_turn': last['worker'],
            'same_original_turn_without_cancellation': uninterrupted}


def capture(args, spec, directory):
    (save, session, primary), birth, baseline = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 cancellation replay')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        cleanup.callback(setup.vision.close)
        vision = stock.FormerVision(directory)
        cleanup.callback(vision.vision.close)
        reader = soil.menus.glyphs.IngameMenuVision()
        cleanup.callback(reader.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 stock runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['source_save_sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, stock.TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        if loaded != birth['load']:
            raise ProtocolError('Original TRACE950 did not repeat the measured original Load')
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, reader, birth, baseline)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = stock.hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        if {**comparison, 'tiles_exact': observed['world_tiles'] == primary['world_tiles']} != birth['primary_comparison']:
            raise ProtocolError('Original TRACE950 copied load exceeds its accepted source differences')
        outcome = verify(trace, baseline)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'replayed_birth_checkpoints': [row['id'] for row in birth['trace']],
                  'replayed_field_checkpoints': [row['id'] for row in baseline['trace'][:PREFIX_COUNT]],
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=expected, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE950 Terraform cancellation case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 cancellation adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 cancellation failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
