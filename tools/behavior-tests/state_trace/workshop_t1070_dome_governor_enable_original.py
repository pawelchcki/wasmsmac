#!/usr/bin/env python3
"""Measure immediate original capital Governor execution with production management off."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

from PIL import ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1070_dome_governor_production_original as pre
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-governor-enable.json'
DOCUMENT = HERE / 'workshop-t1070-dome-governor-enable-contract.md'
SETTINGS = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-governor-production.json'
TURN, CITY, SITE, DOME = pre.TURN, pre.CITY, pre.SITE, pre.DOME
short, dome, workforce, original = pre.short, pre.dome, pre.workforce, pre.original
prior, replay, campaign, paint, require, menus = pre.prior, pre.replay, pre.campaign, pre.paint, pre.require, pre.menus
PHASES = ('settings-persisted', 'enable-report', 'enable-map', 'enable-capital-before', 'enable-capital-after')
FARMS = (
    (9, [2, 36], [608, 149], [601, 136, 628, 163]),
    (10, [2, 40], [608, 245], [601, 232, 628, 259]),
    (11, [38, 40], [416, 245], [409, 232, 436, 259]),
    (12, [38, 36], [416, 149], [409, 136, 436, 163]),
)
TIP = (433, 58, 591, 72)


def fingerprint():
    digest = sha256(pre.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SETTINGS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(pre.CASES)
    case, = suite['cases']
    require(spec == {'settings_case': case['id'], 'settings_archive_sha256': campaign.digest(SETTINGS),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'native_project': DOME, 'manage_production': False, 'manage_citizens': True,
                     'ordinary_turn_advances': 0}, 'Original Governor enable scenario differs from the accepted protected source')
    archive = read_json(SETTINGS)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == pre.fingerprint(),
            'Original Governor enable scenario needs the exact recorded settings reference')
    baseline = validate_observations(archive, suite)[case['id']]
    source, session, queue, prefix, _ = pre.sources(folder, case['input'])
    return source, session, queue, prefix, baseline


def active_city(image, vision, before, doctor_art):
    rows, production = dome.city_view(image, vision, True)
    colors = {(49, 78, 44), (35, 59, 34)}
    rows.extend((
        paint.element('resource-map', 'panel', 'City resource map',
                      paint.bounds(image, workforce.RESOURCE_MAP_SCOPE, colors), 'painted-frame'),
        paint.element('citizen-strip', 'panel', 'Citizens', paint.bounds(image, (260, 620, 702, 689), colors), 'painted-frame'),
        dome.glyph(image, vision, 'nutrient-intake', (451, 329, 513, 345), (116, 156, 56), '030-028', compact=True),
        dome.glyph(image, vision, 'nutrient-surplus', (723, 329, 770, 345), (184, 192, 96), '+002'),
        dome.glyph(image, vision, 'psych-output', (686, 487, 706, 500), (116, 192, 160), '12'),
        dome.glyph(image, vision, 'growth-estimate', (198, 227, 290, 245), (68, 100, 160), 'GROWTH:21TURNS', compact=True),
    ))
    rows.extend(workforce.doctor_portraits(image, doctor_art, 6))
    scope, colors = pre.modes.COLORS['governor']
    box = paint.bounds(image, scope, colors)
    rows.append(paint.element('governor', 'button', 'Governor', box, 'painted-control', highlighted=True))
    frames = list(short.tooltips.tooltip_frames(image, before))
    if frames != [TIP]:
        raise VisionError('Original city Governor tooltip has not settled')
    tooltip = short.tooltips.tooltip_elements(image, vision.vision, TIP, {}, 'governor')
    if tooltip[0]['label'] != 'TURNS THE GOVERNOR ON OR OFF':
        raise VisionError('Original city Governor tooltip text differs')
    rows.extend(tooltip)
    return rows, {**production, 'painted_workforce_resources': {'nutrient_intake': 30, 'nutrient_surplus': 2,
                                                                'psych_output': 12, 'growth_turns': 21}}


def removed_markers(vision, before, after):
    old, new = (replay.screenshot(vision.path / f"{row['id']}.png", vision) for row in (before, after))
    difference = ImageChops.difference(old, new)
    for bit, xy, point, expected in FARMS:
        start, end = before['radius'][bit], after['radius'][bit]
        require(start['worked'] and not end['worked'] and start['tile_xy'] == xy and start['tile_viewport_point'] == point,
                'Original Governor-released tile differs from the native radius')
        x, y = point
        left, top = x - 22, y - 20
        bounds = difference.crop((left, top, x + 23, y + 21)).getbbox()
        require(bounds is not None, 'Original Governor release did not have local pixel changes')
        measured = [v + o for v, o in zip(bounds, (left, top, left, top), strict=True)]
        require(measured == expected, 'Original released resource marker bounds differ')
        before['locations']['elements'].append(paint.element(f'farm-{bit}-resource-marker', 'image', 'Worked Farm resource marker',
                                                              measured, 'paired-painted-difference', 'resource-map', map_xy=xy))


def branch_route(driver, vision, menu_vision, accepted, baseline):
    prefix = pre.branch_route(driver, vision, menu_vision, accepted)
    require(prefix == baseline['trace'] and all(vision.worlds[row['world']] == baseline['worlds'][row['world']] for row in prefix),
            'Original Governor enable did not repeat the accepted settings route')
    settings = prefix[-1]
    require(settings['native_cities']['capital']['governor_bytes'] == [64, 190, 223, 0]
            and 3 in settings['checked_option_indices'] and 4 not in settings['checked_option_indices'],
            'Original city Governor preconditions differ')
    short.click(driver, vision, settings, 'cancel', [676, 616])

    def point(name, painter, modal=0):
        row = vision.observe(driver, name, painter, modal=modal)
        world = vision.worlds[row['world']]
        row['native_cities'], row['report_selection_code'] = pre.native_cities(driver, world, modal > 0)
        if name in PHASES[3:]:
            city_resources, row['radius'] = workforce.native_tiles(driver, world, row['capital'])
            require(city_resources == row['native_cities']['capital']['resources'], 'Original independent capital resource reads differ')
        campaign.write_json(vision.path / f'{name}.private.json', {'state': world, 'observation': row})
        return row

    report = point(PHASES[1], lambda im: pre.report_view(im, vision, True), 1)
    short.click(driver, vision, report, 'close', [636, 520])
    landing = point(PHASES[2], lambda im: pre.map_view(im, vision))
    world = vision.worlds[landing['world']]
    xy = dome.known.flight.projection(SITE, landing['camera'], world['native']['map']['width'])
    require(xy == [528, 312], 'Original capital tile anchor differs')
    landing['capital_viewport_point'] = xy
    index = driver.message_sequence
    driver.click(*xy)
    receipt = read_json(vision.path / f'control-message-{index}.json')
    require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin'], receipt['target']['title']) ==
            (True, xy, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original capital opening receipt differs')
    landing['input'] = {'control': 'capital-map-tile', 'click_viewport_point': xy, 'messages': receipt['messages'],
                        'window_title': receipt['target']['title']}
    art = replay.screenshot(vision.path / 'dome-queued.png', vision).crop((625, 636, 640, 658))
    before = point(PHASES[3], lambda im: pre.city_view(im, vision, art))
    require(before['native_cities'] == settings['native_cities'] and before['world'] == baseline['trace'][0]['world'],
            'Original Governor enable received a different city state')
    short.click(driver, vision, before, 'governor', [511, 82])
    inactive = replay.screenshot(vision.path / f'{PHASES[3]}.png', vision)
    after = point(PHASES[4], lambda im: active_city(im, vision, inactive, art))
    removed_markers(vision, before, after)
    return [settings, report, landing, before, after]


def verify(trace, worlds, baseline):
    settings, report, landing, before, after = trace
    require(tuple(row['id'] for row in trace) == PHASES and tuple(row['modal'] for row in trace) == (2, 1, 0, 0, 0)
            and len(worlds) == 4, 'Original Governor execution route or modal state differs')
    for row in trace[:-1]:
        require(worlds[row['world']] == baseline['worlds'][row['world']] and row['native_cities'] == settings['native_cities'],
                'Original re-opening route changed the accepted pre-enable city state')
    old = worlds[before['world']]
    base = {**before['capital'], 'workers': 8, 'specialists': 6, 'worked_mask': 511, 'doctor_codes': [1] * 6}
    expected_world = {**old, 'native': {**old['native'], 'bases': [base if row['runtime_id'] == CITY else row for row in old['native']['bases']]}}
    require(after['capital'] == base and worlds[after['world']] == expected_world, 'Original Governor changed unrelated typed world fields')
    initial = before['native_cities']['capital']['resources']
    updated = {**initial, 'mask': 511, 'specialists': 6, 'nutrient_intake': 30, 'nutrient_intake_2': 30,
               'nutrient_surplus': 2, 'psych_total': 12}
    capital = {**before['native_cities']['capital'], 'governor_bytes': [64, 190, 223, 128], 'resources': updated}
    require(after['native_cities'] == {**before['native_cities'], 'capital': capital}, 'Original Governor execution resource read differs')
    require(all((row['native_turn'], row['all_faction_energy'], row['queue'], row['camera']) ==
                (TURN, before['all_faction_energy'], before['queue'], before['camera']) for row in trace),
            'Original Governor changed the queue, treasuries or map camera')
    cleared = {bit for bit, *_ in FARMS}
    require(after['radius'] == [{**tile, 'worked': False} if i in cleared else tile for i, tile in enumerate(before['radius'])],
            'Original Governor radius changed outside the four observed farms')
    return {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': DOME, 'mineral_stock': 0, 'mineral_surplus': 0,
            'governor_active': True, 'manages_production': False, 'workers_before': 12, 'workers_after': 8,
            'specialists_before': 2, 'specialists_after': 6, 'released_tile_bits': sorted(cleared), 'observed_turn': TURN,
            'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-governor-next').exists(),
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
        trace = branch_route(driver, vision, menu_vision, accepted, baseline)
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
    require(fingerprint() == before, 'Original TRACE1070 Governor enable adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Governor enable failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
