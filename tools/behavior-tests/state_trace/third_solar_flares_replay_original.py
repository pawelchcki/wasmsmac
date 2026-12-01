#!/usr/bin/env python3
"""Observe the original TRACE660 Solar Flares countdown and city intake."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_solar_flares_original as solar
from state_trace import chiron_preserve_turn_replay_original as route
from state_trace import third_solar_flares_replay_contract as contract
from ui.vision import VisionError

original, prior, campaign, rover, paint = route.original, route.prior, route.campaign, route.rover, route.paint


def fingerprint():
    digest = sha256((route.fingerprint() + solar.fingerprint()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, earlier, later = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'later_seal'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-660.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    first_manifest, later_manifest = (read_json(private(folder / seal['name'], seal['sha256']))['files']
                                       for seal in (earlier, later))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 660 or receipt['year'] != 2761 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(first_manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256'])))):
        raise ProtocolError('Original TRACE660 Save or runtime provenance differs')
    references = {}
    for year in fixture['years']:
        pieces = fixture['primary_years'][str(year)]
        manifest = first_manifest if year == 2761 else later_manifest
        if any(manifest[pieces[key]['name']]['sha256'] != pieces[key]['sha256'] for key in ('world', 'flare')):
            raise ProtocolError('Original TRACE660 Solar Flares source seal differs')
        world, flare = (read_json(private(folder / pieces[key]['name'], pieces[key]['sha256'])) for key in ('world', 'flare'))
        if any((row['year'], row['native_turn']) != (year, year - 2100) for row in (world, flare)):
            raise ProtocolError('Original TRACE660 Solar Flares source clocks differ')
        if year != 2761 and flare['checkpoint_sha256'] != pieces['world']['sha256']:
            raise ProtocolError('Original TRACE660 stored city intake source differs')
        references[year] = {'world': world['state'], 'flare': flare, 'phase': pieces['flare_phase']}
    return path, session, references


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    stem = paint.text(image, (382, 231, 444, 246), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem != save.stem:
        raise VisionError('Original Load does not visibly select TRACE660.SAV')
    shell = paint.shell(image, backdrop, (327, 131, 703, 565))
    selected = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                              'contiguous-visible-frame', 'selector'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    year = fixture['years'][0]
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Load Summary does not show the sealed TRACE660 date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def report(driver, vision, controller, raw, frame, year, fixture, reference):
    world = controller.world(raw)
    contract.shared.validate_world(contract.shared.comparable_world(world), year, fixture)
    flare, cities = solar.native_values(driver, raw)
    credits = rover.city.energy.balances(driver)
    camera = rover.map_camera.camera(driver)
    units = [{'native_slot': u['runtime_id'], 'owner_slot': u['owner'], 'design_id': u['prototype_id'],
              'tile_xy': [u['x'], u['y']]} for u in raw['units']]
    focus = fixture['focus']
    with closing(original.NativeMemory(driver)) as memory:
        address = memory.address(rover.production.BASE_TABLE + focus['native_slot'] * rover.production.BASE_STRIDE)
        city_name = memory.text(address + rover.city.naval.map_anchors.BASE_NAME_OFFSET)
    if city_name != focus['name']:
        raise ProtocolError('Original TRACE660 focal city identity differs')
    if (controller.raw() != raw or solar.native_values(driver, raw) != (flare, cities) or
            rover.city.energy.balances(driver) != credits):
        raise ProtocolError('Original TRACE660 native readbacks changed while sampling')
    elements = prior.map_hud(frame, vision, year)['elements']
    picture = prior.screenshot(frame, vision)
    try:
        label = route.founding.map_paint.name_glyph_bounds(picture, vision.vision, city_name)
    except VisionError:
        pass
    else:
        elements.append(paint.element('city-map-label', 'text', city_name, label, 'glyph-pixels'))
    uninterrupted = reference['flare']
    earlier_cities = [dict(native_slot=c['slot'], owner_slot=c['owner'], tile_xy=c['tile'], **c['intake'])
                      for c in uninterrupted['city_stored_intakes']]
    point = {'id': f'MY{year}', 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
             'selection': world['active_selection'], 'flare_word': flare, 'city_intakes': cities,
             'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive']} for p in raw['players']],
             'faction_credits': credits, 'stored_energy_by_faction': contract.energy_totals(cities),
             'units': units, 'camera': camera, 'locations': {'elements': elements},
             'uninterrupted': {'phase': reference['phase'], 'flare_word': uninterrupted['stored_flare_word'],
                 'same_owner_and_tile_by_slot': contract.city_sites(cities) == contract.city_sites(earlier_cities),
                 'stored_energy_by_faction': contract.energy_totals(earlier_cities)}}
    sealed_world = reference['world']
    comparison = contract.shared.comparison(contract.shared.comparable_world(sealed_world), contract.shared.comparable_world(world))
    campaign.write_json(controller.path / f'MY{year}.private.json', {'state': world, 'point': point, 'comparison': comparison,
        'uninterrupted_intakes': earlier_cities,
        'relative_tile_changes': contract.shared.changed_tiles(sealed_world['world_tiles'], world['world_tiles'])})
    return point


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE660 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE660 game copy already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE660 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        first_year, *next_years = fixture['years']
        if raw != references[first_year]['world']['native']:
            raise ProtocolError('Original TRACE660 loaded a different sealed native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        first = report(driver, vision, controller, raw, folder / 'reloaded-map.png', first_year, fixture, references[first_year])
        trace = [first]
        for year in next_years:
            if controller.context() != {'mode': 0, 'selected_native_slot': -1}:
                raise ProtocolError('Original TRACE660 requires an unrelated unit order before Turn Complete')
            samples = folder / f'advance-to-{year}'
            samples.mkdir(mode=0o700)
            ready = samples / 'ready.png'
            prior.opening.wait_turn_complete(driver, vision, ready)
            _, label = prior.map_hud(ready, vision, year - 1)['elements']
            x, y = fixture['end_turn_click']
            left, top, right, bottom = label['bounds']
            if not (left <= x < right and top <= y < bottom):
                raise VisionError('Original TRACE660 turn point misses its measured label')
            trace[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': [x, y], 'toward_native_turn': year - 2100}
            raw, frame = route.advance(driver, controller, samples, year - 2100, [x, y])
            trace.append(report(driver, vision, controller, raw, frame, year, fixture, references[year]))
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE660 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE660 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE660 artifacts must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE660 Solar Flares replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE660 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
