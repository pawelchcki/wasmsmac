#!/usr/bin/env python3
"""Replay one normal turn of the pinned original Alien Crossfire TRACE640 save."""

import argparse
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
from state_trace import chiron_preserve_founding_original as founding
from state_trace import chiron_preserve_turn_replay_contract as contract
from ui.vision import VisionError

original, prior, campaign, rover, paint = founding.original, founding.prior, founding.campaign, founding.rover, founding.paint


def fingerprint():
    digest = sha256(founding.fingerprint().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, pre = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'pre_input_seal'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name = 'save-640.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session_name = 'session.private.json'
    session = read_json(private(folder / session_name, source['session_sha256']))
    refs = fixture['primary_records']
    saved = read_json(private(folder / seal['name'], seal['sha256']))['files']
    later = read_json(private(folder / pre['name'], pre['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or receipt['completed_turns'] != 640 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(saved[key]['sha256'] != value for key, value in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                ('my2741.private.json', refs['my2741.private.json']))) or
            any(later[key] != value for key, value in refs.items()) or later[session_name] != source['session_sha256']):
        raise ProtocolError('Original TRACE640 Save fixture or sealed provenance differs')
    records = {name: read_json(private(folder / name, digest)) for name, digest in refs.items()}
    for year in fixture['years']:
        row = records[f'my{year}.private.json']
        if (row['native_turn'], row['year']) != (year - 2100, year):
            raise ProtocolError('Original TRACE640 chronology differs')
        contract.shared.validate_world(contract.shared.comparable_world(row['state']), year, fixture)
    return path, session, records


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
    stem = paint.text(image, (383, 232, 445, 245), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem != save.stem:
        raise VisionError('Original Load does not visibly select TRACE640.SAV')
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
        raise ProtocolError('Original Load Summary does not show the sealed TRACE640 date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def map_locations(frame, vision, year, name):
    image = prior.screenshot(frame, vision)
    hud = prior.map_hud(frame, vision, year)['elements']
    if name == contract.NAME:
        bounds = founding.map_paint.name_glyph_bounds(image, vision.vision, name)
        hud.append(paint.element('map-city-label', 'text', name, bounds, 'glyph-pixels'))
    return hud


def observe(driver, vision, controller, label, frame, raw, year, fixture, sealed):
    world = controller.world(raw)
    contract.shared.validate_world(contract.shared.comparable_world(world), year, fixture)
    base = next((row for row in raw['bases'] if row['owner'] == 1 and
                 [row['x'], row['y']] == contract.ORIGIN), None)
    name = None
    if base is not None:
        with closing(original.NativeMemory(driver)) as memory:
            address = memory.address(rover.production.BASE_TABLE + base['runtime_id'] * rover.production.BASE_STRIDE)
            name = memory.text(address + founding.city.naval.map_anchors.BASE_NAME_OFFSET)
    units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
    rover.production.read_home_bases(driver, units)
    camera = rover.map_camera.camera(driver)
    credits = founding.city.energy.balances(driver)
    if controller.raw() != raw:
        raise ProtocolError('Original TRACE640 world changed while reading a settled checkpoint')
    point = {'id': label, 'native_city_name': name, 'replay': contract.project(world),
             'uninterrupted': contract.project(sealed), 'camera': camera,
             'locations': {'elements': []}}
    comparison = contract.shared.comparison(contract.shared.comparable_world(sealed), contract.shared.comparable_world(world))
    evidence = {'state': world, 'point': point, 'comparison': comparison, 'faction_credits': credits,
                'gaian_units_with_home': units,
                'relative_tile_changes': contract.shared.changed_tiles(sealed['world_tiles'], world['world_tiles'])}
    path = controller.path / f'{label}.private.json'
    campaign.write_json(path, evidence)
    point['locations']['elements'] = map_locations(frame, vision, year, name)
    campaign.write_json(path, evidence)
    return point


def advance(driver, controller, folder, target, click):
    driver.click(*click)
    deadline, before, previous_frame = time.monotonic() + 70, None, None
    frame = folder / 'poll.png'
    samples = []
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        pixel_digest = campaign.digest(frame)
        try:
            raw = controller.raw()
            modal = prior.diplomacy.native_diplomacy(driver)['modal']
        except ProtocolError as error:
            if str(error) != 'invalid position':
                raise
            raw, modal = None, None
        if pixel_digest != previous_frame:
            shot = folder / f'turn-sample-{len(samples):02}.png'
            shutil.copyfile(frame, shot)
            sample = {'frame': shot.name, 'sha256': pixel_digest, 'native_turn': raw['turn'] if raw else None, 'modal': modal}
            if raw is not None:
                sample['native'] = raw
            samples.append(sample)
            previous_frame = pixel_digest
        if raw is not None and raw['turn'] > target:
            raise ProtocolError('Original TRACE640 advanced past the requested year')
        if raw is not None and raw['turn'] == target and not modal and raw == before:
            settled = folder / 'settled-map.png'
            shutil.copyfile(frame, settled)
            campaign.write_json(folder / 'turn-samples.private.json', samples)
            return raw, settled
        before = raw if raw is not None and raw['turn'] == target and not modal else None
        time.sleep(.28)
    campaign.write_json(folder / 'turn-samples.private.json', samples)
    raise ProtocolError('Original TRACE640 did not settle with the one observed input; inspect private samples')


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE640 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Private original TRACE640 copy already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE640 bootstrap terrain differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        state = references['my2741.private.json']['state']
        c = campaign.Campaign(driver, vision, folder, saves)
        if raw != state['native'] or c.context() != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE640 does not restore the sealed ready world')
        frame = folder / 'turn-ready.png'
        prior.opening.wait_turn_complete(driver, vision, frame)
        before = observe(driver, vision, c, 'loaded', frame, raw, 2741, fixture, state)
        click = fixture['end_turn_click']
        element = next(item for item in before['locations']['elements'] if item['id'] == 'turn-complete-label')
        x, y = click
        left, top, right, bottom = element['bounds']
        if not (left <= x < right and top <= y < bottom):
            raise VisionError('Original submitted point is outside the actual Turn Complete label')
        before['input'] = {'control': element['id'], 'click_viewport_point': click}
        raw, frame = advance(driver, c, folder, 642, click)
        terminal = references['my2742.private.json']['state']
        after = observe(driver, vision, c, 'settled', frame, raw, 2742, fixture, terminal)
        after.update(submitted_clicks=1, acknowledgments=0)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'trace': [before, after]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE640 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE640 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE640 artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE640 replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE640 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    output = contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
