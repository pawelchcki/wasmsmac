#!/usr/bin/env python3
"""Measure the original late capital Governor production preference and persistence."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import base_operations_locations_original as reports
from state_trace import workshop_t1070_dome_hurry_shortfall_original as short
from ui import classic_advanced_governor_original as classic
from ui import first_city_governor_modes_original as modes
from ui import ingame_menu_locations_original as menus, map_hud_locations_original as hud
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-governor-production.json'
DOCUMENT = HERE / 'workshop-t1070-dome-governor-production-contract.md'
DEFAULT = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-hurry-shortfall.json'
TURN, CITY, SITE, DOME = short.TURN, short.CITY, short.SITE, short.DOME
OAK, OAK_SITE = short.overlap.OAK, short.overlap.OAK_SITE
dome, workforce, original, grew = short.dome, short.workforce, short.original, short.overlap.grew
prior, replay, campaign, paint, require = short.prior, short.replay, short.campaign, short.paint, short.require
PHASES = ('capital-before', 'map-before-report', 'main-menu', 'headquarters-menu', 'report-open', 'report-capital-selected',
          'settings-initial', 'settings-first-draft', 'report-cancelled', 'settings-after-cancel', 'settings-second-draft',
          'report-applied', 'settings-persisted')


def fingerprint():
    digest = sha256(short.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DEFAULT, *(Path(module.__file__) for module in (reports, classic, modes, menus, hud))):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(short.CASES)
    case, = suite['cases']
    require(spec == {'default_case': case['id'], 'default_archive_sha256': campaign.digest(DEFAULT),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'native_project': DOME, 'governor_option': 'manage-production',
                     'ordinary_turn_advances': 0}, 'Original Governor case differs from the accepted protected source')
    archive = read_json(DEFAULT)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == short.fingerprint(),
            'Original Governor case needs the exact recorded Dome setup')
    accepted = validate_observations(archive, suite)[case['id']]
    source, session, queue, prefix, _ = short.sources(folder, case['input'])
    return source, session, queue, prefix, accepted['trace'][0]


def city_view(image, vision, doctor_art):
    view, detail = short.city_view(image, vision, doctor_art)
    face = paint.bounds(image, modes.COLORS['governor'][0], {(68, 32, 12), (136, 12, 12)})
    view.append(paint.element('governor', 'button', 'Governor', face, 'painted-control', selected=False))
    return view, detail


def map_view(image, vision):
    items, detail = dome.map_view(image, vision, 3171, True)
    box = hud.button_face(image, (0, 521, 130, 555), (20, 539), hud.HUD_BUTTON)
    items.extend((paint.element('menu', 'button', 'MENU', box, 'painted-control'),
                  dome.glyph(image, vision, 'menu-label', (20, 529, 108, 549), hud.ORANGE_TEXT, 'MENU', 'menu')))
    return items, detail


def menu_view(image, menu_vision, headquarters):
    view = menus.observe(image, menu_vision)
    child = view['child']
    if len(view['headers']) != 9 or bool(child) != headquarters or (child and child['parent_index'] != 1):
        raise VisionError('Original HQ menu surface has not settled')
    items = [paint.element('main-menu', 'menu', 'Main menu', view['menu_bounds'], 'painted-frame')]
    for entry in view['headers']:
        identity = 'header-' + str(entry['index'])
        items.extend((paint.element(identity, 'menu-item', entry['label'], entry['bounds'], 'painted-control',
                                    'main-menu', selected=entry['active']),
                      paint.element(identity + '-label', 'text', entry['label'], entry['glyph_bounds'], 'glyph-pixels', identity)))
    if child:
        items.append(paint.element('hq-menu', 'menu', 'Headquarters', child['bounds'], 'painted-frame'))
        for entry in child['rows']:
            identity = ('base-operations' if entry.get('label') == 'BASE OPERATIONS STATUS...'
                        else 'hq-row-' + str(entry['index']))
            label = entry.get('label', '')
            items.append(paint.element(identity, 'menu-item' if label else 'separator', label, entry['bounds'], 'painted-control', 'hq-menu'))
            if entry['glyph_bounds']:
                items.append(paint.element(identity + '-label', 'text', label, entry['glyph_bounds'], 'glyph-pixels', identity))
    return items, {}


def report_view(image, vision, selected):
    items = [paint.element(identity, 'panel', identity.replace('-', ' '), paint.bounds(image, area, {color}),
                           'painted-frame') for identity, (area, color) in reports.PANES.items()]
    items.append(dome.glyph(image, vision, 'report-title', (395, 7, 665, 28), reports.TEXT_BLUE, 'GAIAN BASE OPERATIONS'))
    for identity, kind, area in reports.CONTROLS:
        result = reports.control_geometry(image, vision.vision, identity, kind, area)
        label = result['label']['text']
        if label != identity.upper() or (kind == 'tab' and result['selected'] != (identity == 'production')):
            raise VisionError('Original Gaian production report tab or caption differs')
        state = {'selected': result['selected']} if kind == 'tab' else {}
        items.append(paint.element(identity, kind, label, result['bounds'], 'painted-control', **state))
        items.append(paint.element(identity + '-label', 'text', label, result['label']['bounds'], 'glyph-pixels', identity))
    rows = (('capital', SITE, 0, 'CHILDREN OF EARTH', (255, 0, 0), 'HABITATION DOME', '(0/128) NO MINERALS'),
            ('oak', OAK_SITE, 42, 'RESPLENDENT OAK', reports.TEXT_BLUE, 'STOCKPILE ENERGY', '(0/0) TURNS: 0'))
    for identity, site, y, name, ink, project, status in rows:
        area = (190, 56 if identity == 'capital' else 100, 835, 101 + y)
        active = reports.SELECTED_GREEN in set(image.crop(area).getdata())
        if active != (selected and identity == 'capital'):
            raise VisionError('Original report city row selection has not settled')
        outline = paint.bounds(image, area, {reports.SELECTED_GREEN if active else reports.ROW_EDGE})
        items.extend((paint.element(identity, 'row', name, outline, 'painted-row-frame', 'production-list', selected=active, map_xy=site),
                      dome.glyph(image, vision, identity + '-title', (236, 60 + y, 421, 79 + y), ink, name, identity),
                      dome.glyph(image, vision, identity + '-governor', (242, 79 + y, 379, 98 + y), reports.TEXT_BLUE,
                                 'GOVERNOR OFF', identity),
                      dome.glyph(image, vision, identity + '-project', (485, 68 + y, 628, 90 + y), reports.TEXT_GOLD,
                                 project, identity, alternate='HAHITATION DOME' if identity == 'capital' else None),
                      dome.glyph(image, vision, identity + '-stock', (701, 66 + y, 829, 90 + y), reports.TEXT_GREEN, status, identity)))
    for identity, label, area in (('governor-tab', 'GOVERNOR', (10, 573, 124, 598)),
                                  ('best-bases-tab', 'BEST BASES', (124, 573, 240, 598))):
        result = reports.control_geometry(image, vision.vision, identity, 'tab', area)
        if result['label']['text'] != label or result['selected'] != (identity == 'governor-tab'):
            raise VisionError('Original Governor report lower pane differs')
        items.append(paint.element(identity, 'tab', label, result['bounds'], 'painted-control', selected=result['selected']))
        items.append(paint.element(identity + '-label', 'text', label, result['label']['bounds'], 'glyph-pixels', identity))
    for index, label in enumerate(classic.operations.GOVERNOR_BUTTONS):
        top = 602 + 22 * index
        identity = label.lower().replace(' ', '-')
        result = reports.control_geometry(image, vision.vision, identity, 'button', (10, top - 1, 239, top + 21))
        if result['label']['text'] != label:
            raise VisionError('Original Governor command caption differs')
        items.extend((paint.element(identity, 'button', label, result['bounds'], 'painted-control'),
                      paint.element(identity + '-label', 'text', label, result['label']['bounds'], 'glyph-pixels', identity)))
    return items, {'selected_capital': selected, 'report_project_cost_minerals': 128}


def settings_view(image, vision, production_checked):
    editor = classic.base.edit.editor
    items = [paint.element('settings-title-panel', 'panel', 'Settings title panel',
                           paint.bounds(image, (176, 136, 848, 166), {editor.OUTLINE}), 'painted-frame'),
             paint.element('settings-options', 'panel', 'Settings options panel',
                           paint.bounds(image, (177, 168, 843, 595), {editor.OUTLINE}), 'painted-frame'),
             dome.glyph(image, vision, 'settings-title', (325, 136, 704, 166), paint.BLUE,
                        'GOVERNOR SETTINGS FOR CHILDREN OF EARTH', 'settings-title-panel')]
    checked = []
    for index, label in enumerate(classic.OPTION_LABELS):
        top = 173 + 22 * index
        marker = (183, top, 204, top + 20)
        state = image.getpixel((795, top + 8)) in editor.SELECTED
        marker_on = classic.base.edit.LIGHT in set(image.crop(marker).getdata())
        expected = production_checked if index == 4 else 3 <= index <= 17
        if state != marker_on or state != expected:
            raise VisionError(f'Original Governor Settings check differs at {label}')
        if state:
            checked.append(index)
        identity = 'manage-production' if index == 4 else 'option-' + str(index)
        box = paint.bounds(image, marker, classic.base.edit.CHECK if state else classic.base.edit.DARK_CHECK)
        row = paint.bounds(image, (205, top, 842, top + 21), editor.SELECTED if state else editor.NORMAL)
        text = classic.base.hq.text(image, vision.vision, (209 if index < 5 else 225, top + 2, 835, top + 20),
                                    {classic.base.edit.BLACK}, label, classic.OCR_ALTERNATES.get(index))
        items.extend((paint.element(identity + '-row', 'row', label, row, 'painted-control', 'settings-options', checked=state),
                      paint.element(identity, 'checkbox', label, box, 'painted-check-box', identity + '-row', checked=state),
                      paint.element(identity + '-label', 'text', label, text['bounds'], 'glyph-pixels', identity + '-row')))
    for identity, label, box, ink in (('ok', 'OK', (180, 603, 510, 631), (320, 607, 370, 626)),
                                      ('cancel', 'CANCEL', (512, 603, 842, 631), (627, 607, 719, 626))):
        items.extend(dome.city.control(image, vision, identity, label, box, ink))
    return items, {'checked_option_indices': checked, 'production_checked': production_checked, 'governor_active': False}


def native_cities(driver, world, with_report):
    cities = {}
    with closing(original.NativeMemory(driver)) as memory:
        for name, city, site in (('capital', CITY, SITE), ('oak', OAK, OAK_SITE)):
            row, = (entry for entry in world['native']['bases'] if entry['runtime_id'] == city)
            address = memory.address(grew.BASE_TABLE + grew.BASE_STRIDE * city)
            data = memory.read(address, grew.BASE_STRIDE)
            resource = grew.contract.decode_base(data)
            require((resource['owner'], resource['x'], resource['y'], resource['mask'], resource['specialists']) ==
                    (1, *site, row['worked_mask'], row['specialists']), 'Original resource read differs from typed native city')
            offset = modes.BYTE_OFFSET
            cities[name] = {'slot': city, 'tile_xy': site, 'governor_bytes': list(data[offset - 3:offset + 1]),
                            'resources': resource}
        if with_report:
            selection = memory.image_word(reports.REPORT_WINDOW + reports.REPORT_SELECTION_OFFSET, signed=True)
        else:
            selection = None
    return cities, selection


def branch_route(driver, vision, menu_vision, accepted):
    try:
        dome.route(driver, vision)
    except workforce.QueueReady:
        pass
    else:
        raise ProtocolError('Original queued Dome checkpoint did not open')
    established = accepted['trace'][:5]
    require(vision.trace[:-1] == established[:-1] and
            vision.trace[-1] == {key: value for key, value in established[-1].items() if key != 'input'} and
            all(vision.worlds[row['world']] == accepted['worlds'][row['world']] for row in vision.trace),
            'Original Governor branch did not repeat the accepted Dome queue')
    template = replay.screenshot(vision.path / 'dome-queued.png', vision).crop((625, 636, 640, 658))

    def point(index, painter, modal):
        phase = PHASES[index]
        row = vision.observe(driver, phase, painter, modal=modal)
        world = vision.worlds[row['world']]
        row['native_cities'], row['report_selection_code'] = native_cities(driver, world, index >= 4)
        campaign.write_json(vision.path / f'{phase}.private.json', {'state': world, 'observation': row})
        return row

    def click(row, control, xy):
        short.click(driver, vision, row, control, xy)

    def report_point(index, selected):
        return point(index, lambda image: report_view(image, vision, selected), 1)

    def settings_point(index, checked):
        return point(index, lambda image: settings_view(image, vision, checked), 2)

    first = len(vision.trace)
    row = point(0, lambda image: city_view(image, vision, template), 0)
    click(row, 'close-city', [648, 524])
    row = point(1, lambda image: map_view(image, vision), 0)
    click(row, 'menu', [60, 540])
    row = point(2, lambda image: menu_view(image, menu_vision, False), 0)
    click(row, 'header-1', [25, 376])
    row = point(3, lambda image: menu_view(image, menu_vision, True), 1)
    click(row, 'base-operations', [281, 570])
    row = report_point(4, False)
    click(row, 'capital', [300, 75])
    row = report_point(5, True)
    click(row, 'advanced-settings', [121, 722])
    row = settings_point(6, True)
    click(row, 'manage-production', [194, 271])
    row = settings_point(7, False)
    click(row, 'cancel', [676, 616])
    row = report_point(8, True)
    click(row, 'advanced-settings', [121, 722])
    row = settings_point(9, True)
    click(row, 'manage-production', [194, 271])
    row = settings_point(10, False)
    click(row, 'ok', [343, 616])
    row = report_point(11, True)
    click(row, 'advanced-settings', [121, 722])
    settings_point(12, False)
    return vision.trace[first:]


def verify(trace, worlds, baseline):
    require(tuple(row['id'] for row in trace) == PHASES and len(worlds) == 3, 'Original Governor route phases or world scope differ')
    root = trace[0]
    require(root['world'] == baseline['world'] and root['native_cities']['capital']['resources'] == baseline['native_resources'],
            'Original Governor branch differs from the accepted Dome city')
    settled = worlds[root['world']]
    for index, row in enumerate(trace):
        modal = row['modal']
        expected = {**settled, 'all_faction_diplomacy': {**settled['all_faction_diplomacy'], 'modal': modal}}
        capital = {**root['native_cities']['capital'], 'governor_bytes': [65 if index < 11 else 64, 190, 223, 0]}
        require(worlds[row['world']] == expected and row['native_cities'] == {**root['native_cities'], 'capital': capital}
                and (row['native_turn'], row['queue'], row['all_faction_energy'], row['camera']) ==
                (TURN, root['queue'], root['all_faction_energy'], root['camera']),
                'Original Governor changed something outside the observed preference and modal flags')
    return {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': DOME, 'mineral_stock': 0, 'mineral_surplus': 0,
            'governor_active': False, 'production_checked_initial': True, 'production_checked_after_cancel': True,
            'production_checked_after_ok': False, 'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-partial-next').exists(),
            'The older original Dome checkout is visible')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), workforce.WorkforceVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        menu_vision = menus.glyphs.IngameMenuVision()
        cleanup.callback(menu_vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = dome.verify_wine_mapping(driver, source, prefix)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = dome.load_read_only(driver, vision, directory, source)
        require(loaded == accepted['load'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        trace = branch_route(driver, vision, menu_vision, accepted)
        worlds = {row['world']: vision.worlds[row['world']] for row in trace}
        outcome = verify(trace, worlds, baseline)
        require(isolation == accepted['isolation'] == dome.verify_wine_mapping(driver, source, prefix)
                and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'replayed_queue_checkpoints': [row['id'] for row in accepted['trace'][:5]],
                  'trace': trace, 'worlds': worlds, 'outcome': outcome}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared original TRACE1070 overlapping worker tile case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1070 artifacts require owner-only permissions')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original TRACE1070 Governor production adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Governor production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
