#!/usr/bin/env python3
"""Measure original capital Governor off and the reopened city workforce."""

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
from state_trace import workshop_t1070_dome_governor_enable_original as enable
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t1070-dome-governor-off.json'
DOCUMENT = HERE / 'workshop-t1070-dome-governor-off-contract.md'
ENABLED = HERE / 'observations/smacx-gog-2.0-workshop-t1070-dome-governor-enable.json'
TURN, CITY, SITE, DOME = enable.TURN, enable.CITY, enable.SITE, enable.DOME
short, dome, workforce, original = enable.short, enable.dome, enable.workforce, enable.original
prior, replay, campaign, paint, require, menus = enable.prior, enable.replay, enable.campaign, enable.paint, enable.require, enable.menus
PHASES = ('enable-capital-after', 'off-immediate', 'off-map', 'off-reopened-capital')


def fingerprint():
    digest = sha256(enable.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, ENABLED):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(enable.CASES)
    case, = suite['cases']
    require(spec == {'enable_case': case['id'], 'enable_archive_sha256': campaign.digest(ENABLED),
                     'source_save_sha256': case['input']['source_save_sha256'], 'source_native_turn': TURN,
                     'capital_tile': SITE, 'native_project': DOME, 'manage_production': False, 'manage_citizens': True,
                     'ordinary_turn_advances': 0}, 'Original Governor off scenario differs from the accepted protected source')
    record = read_json(ENABLED)
    require(record['repeat'] == 2 and record['reference']['adapter_sha256'] == enable.fingerprint(),
            'Original Governor off needs the exact recorded enable reference')
    enabled = validate_observations(record, suite)[case['id']]
    source, session, queue, prefix, settings = enable.sources(folder, case['input'])
    return source, session, queue, prefix, (settings, enabled)


def map_view(image, vision):
    rows, _ = dome.former.earlier.probe.map_paint(image, vision, 3171)
    ink = (16, 228, 0)
    rows.extend((
        dome.glyph(image, vision, 'map-capital-label', (469, 326, 586, 343), ink, 'CHILDREN OF EARTH',
                   alternate='CHILDRERI OF EARTH'),
        dome.glyph(image, vision, 'map-project-label', (467, 342, 588, 357), ink, '(HABITATION DOME)',
                   alternate='(HABITATION DOME}'),
    ))
    return rows, {}


def off_city(image, vision, before, art, hovered):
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
    rows.extend(workforce.doctor_portraits(image, art, 6))
    scope, face = enable.pre.modes.COLORS['governor']
    colors = face if hovered else {(68, 32, 12), (136, 12, 12)}
    bounds = paint.bounds(image, scope, colors)
    if bounds != [430, 73, 594, 91] or list(short.tooltips.tooltip_frames(image, before)):
        raise VisionError('Original Governor-off face or tooltip has not settled')
    rows.append(paint.element('governor', 'button', 'Governor', bounds, 'painted-control', highlighted=hovered))
    return rows, {**production, 'painted_workforce_resources': {'nutrient_intake': 30, 'nutrient_surplus': 2,
                                                                'psych_output': 12, 'growth_turns': 21}}


def branch_route(driver, vision, menu_vision, accepted, baseline):
    settings, enabled = baseline
    prefix = enable.branch_route(driver, vision, menu_vision, accepted, settings)
    require(prefix == enabled['trace'] and all(vision.worlds[row['world']] == enabled['worlds'][row['world']] for row in prefix),
            'Original Governor off did not repeat the accepted enable route')
    active = prefix[-1]
    require(active['native_cities']['capital']['governor_bytes'] == [64, 190, 223, 128] and active['capital']['worked_mask'] == 511,
            'Original Governor off preconditions differ')
    reference = replay.screenshot(vision.path / f"{active['id']}.png", vision)
    tooltip_baseline = replay.screenshot(vision.path / 'enable-capital-before.png', vision)
    art = replay.screenshot(vision.path / 'dome-queued.png', vision).crop((625, 636, 640, 658))
    short.click(driver, vision, active, 'governor', [511, 82])

    def point(name, painter, city):
        row = vision.observe(driver, name, painter)
        world = vision.worlds[row['world']]
        row['native_cities'], _ = enable.pre.native_cities(driver, world, False)
        if city:
            resources, row['radius'] = workforce.native_tiles(driver, world, row['capital'])
            require(resources == row['native_cities']['capital']['resources'], 'Original independent capital resource reads differ')
            image = replay.screenshot(vision.path / f'{name}.png', vision)
            panel, = (element for element in row['locations']['elements'] if element['id'] == 'resource-map')
            region = tuple(panel['bounds'])
            require(ImageChops.difference(reference.crop(region), image.crop(region)).getbbox() is None,
                    'Original resource map pixels changed after Governor off')
            row['resource_map_matches_enabled'] = True
        campaign.write_json(vision.path / f'{name}.private.json', {'state': world, 'observation': row})
        return row

    immediate = point(PHASES[1], lambda im: off_city(im, vision, tooltip_baseline, art, True), True)
    require(immediate['world'] == active['world'] and immediate['native_cities']['capital']['governor_bytes'] == [64, 190, 223, 0],
            'Original Governor off did not preserve the workforce before reopening')
    short.click(driver, vision, immediate, 'close-city', [648, 524])
    landing = point(PHASES[2], lambda im: map_view(im, vision), False)
    xy = dome.known.flight.projection(SITE, landing['camera'], vision.worlds[landing['world']]['native']['map']['width'])
    require(xy == [528, 312], 'Original capital tile anchor differs')
    landing['capital_viewport_point'] = xy
    index = driver.message_sequence
    driver.click(*xy)
    receipt = read_json(vision.path / f'control-message-{index}.json')
    require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin'], receipt['target']['title']) ==
            (True, xy, [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"), 'Original capital reopening receipt differs')
    landing['input'] = {'control': 'capital-map-tile', 'click_viewport_point': xy, 'messages': receipt['messages'],
                        'window_title': receipt['target']['title']}
    reopened = point(PHASES[3], lambda im: off_city(im, vision, tooltip_baseline, art, False), True)
    return [active, immediate, landing, reopened]


def verify(trace, worlds, baseline):
    active, immediate, landing, reopened = trace
    _, enabled = baseline
    require(tuple(row['id'] for row in trace) == PHASES and len(worlds) == 1 and
            worlds[active['world']] == enabled['worlds'][enabled['trace'][-1]['world']],
            'Original Governor off route or complete typed world differs')
    old = active['native_cities']
    inactive = {**old, 'capital': {**old['capital'], 'governor_bytes': [64, 190, 223, 0]}}
    for row in trace:
        require((row['native_turn'], row['modal'], row['all_faction_energy'], row['queue'], row['camera']) ==
                (TURN, 0, active['all_faction_energy'], active['queue'], active['camera']),
                'Original Governor off changed the turn, queue, treasuries or map camera')
    require(all(row['native_cities'] == inactive for row in trace[1:]) and immediate['radius'] == reopened['radius'] == active['radius'],
            'Original Governor off or reopening changed the native workforce or resources')
    return {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': DOME, 'mineral_stock': 0, 'mineral_surplus': 0,
            'governor_active': False, 'workers_retained': 8, 'doctors_retained': 6, 'work_mask_retained': 511,
            'farm_bits_left_unworked': [bit for bit, *_ in enable.FARMS], 'reopened_same_workforce': True,
            'observed_turn': TURN, 'ordinary_turn_advances': 0}


def capture(args, spec, directory):
    source, session, accepted, prefix, baseline = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(not Path('/tmp/wasmsmac-workshop-original-dec02-t1070-dome-governor-enable-next').exists(),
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
    require(fingerprint() == before, 'Original TRACE1070 Governor off adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1070 Governor off failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
