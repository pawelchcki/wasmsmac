#!/usr/bin/env python3
"""Load a sealed original campaign save and observe the next ten normal turns."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_believer_reload_contract as contract
from state_trace import ai_opening_original as opening, diplomacy_live_original as diplomacy
from state_trace import original_campaign_longitudinal as campaign, original_campaign_reload as reload
from ui import map_hud_locations_original as hud
from ui.vision import VisionError


original, paint, pods, workshop, persistence = reload.original, reload.paint, reload.pods, reload.workshop, reload.persistence
YEAR_OFFSET = 2100


def adapter_sha256():
    value = sha256((original.fingerprint() + paint.fingerprint()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(campaign.__file__), Path(reload.__file__),
                 Path(hud.__file__), Path(opening.__file__), Path(diplomacy.__file__), Path(pods.__file__), Path(pods.stock.__file__),
                 Path(workshop.__file__), Path(workshop.stock.__file__), Path(workshop.audio.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def private_source(path, digest):
    if path.stat().st_mode & 0o077 or campaign.digest(path) != digest:
        raise ProtocolError(f'Original private replay input failed its receipt: {path.name}')
    return path


def load_inputs(folder, fixture):
    source = fixture['save']
    campaign_input = fixture['campaign']
    receipt = read_json(private_source(folder / 'save-270.private.json', source['receipt_sha256']))
    session = read_json(private_source(folder / 'session.private.json', campaign_input['session_sha256']))
    save = private_source(folder / source['name'], source['sha256'])
    if (save.stat().st_size != source['byte_count'] or
            tuple(receipt[key] for key in ('sha256', 'byte_count', 'native_turn')) !=
            tuple(source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or Path(receipt['path']).name != save.name or
            session['source_sha256'] != campaign_input['source_sha256'] or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            session['map_sha256'] != campaign_input['map_sha256'] or session['seed'] != campaign_input['seed'] or
            session['viewport'] != campaign_input['viewport']):
        raise ProtocolError('Original replay save or primary campaign premises differ')
    worlds = {}
    for year in fixture['years']:
        reference = read_json(private_source(folder / f'my{year}.private.json', fixture['primary_receipt_sha256'][str(year)]))
        if (reference['year'], reference['native_turn'], reference['state']['native']['turn']) != (year, year-YEAR_OFFSET, year-YEAR_OFFSET):
            raise ProtocolError('Original uninterrupted world receipt has the wrong native calendar')
        worlds[year] = reference['state']
    return save, receipt, session, worlds


def screenshot(path, vision):
    with vision.Image.open(path) as opened:
        return opened.convert('RGB')


def glyph(image, vision, identity, area, color, label, parent=None, compact=False, alternate=None):
    actual = paint.text(image, area, color, vision.vision, compact=compact)
    if actual not in (label, alternate):
        raise VisionError(f'Original {identity} reads {actual!r}, expected {label!r}')
    return paint.element(identity, 'text', label, paint.bounds(image, area, {color}), 'glyph-pixels', parent)


def load_selector(image, before, vision, filename):
    if image.size != (1024, 768) or before.size != image.size:
        raise ProtocolError('Original replay load is outside the declared viewport')
    shell = paint.shell(image, before, (327, 131, 703, 565))
    title = glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector')
    elements = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'), title,
                paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                              'contiguous-visible-frame', 'selector')]
    for identity, top, label in (('parent', 186, '..'), ('auto', 208, 'AUTO'), ('file', 230, filename)):
        selected = image.getpixel((650, top + 6)) in paint.SELECTED_FILL
        expect_selection = identity == 'file'
        if selected != expect_selection:
            raise VisionError('Original replay selector focus differs')
        row = f'entry-{identity}'
        icon = paint.bounds(image, (363, top - 1, 381, top + 17), paint.ICON)
        ink_area = (382, 230, 485, 247) if selected else (382, top + 1, 485, top + 16)
        if identity == 'parent':
            label_ink = paint.element(f'{row}-label', 'text', label, paint.bounds(image, ink_area, {paint.BLUE}),
                                      'glyph-pixels', row)
        else:
            label_ink = glyph(image, vision, f'{row}-label', ink_area, paint.NAVY if selected else paint.BLUE,
                              label, row, compact=selected, alternate='TRACE270.5A¥' if selected else None)
            if selected:
                # Restrict the measured glyphs to the interior of the painted row.
                label_ink['bounds'] = paint.bounds(image, (382, 231, 485, 245), {paint.NAVY})
        row_bounds = (paint.bounds(image, (357, top - 2, 666, top + 18), paint.SELECTED_FILL) if selected else
                      paint.union([icon, label_ink['bounds']]))
        elements.extend((paint.element(row, 'option', label, row_bounds, 'painted-row', 'selector', selected=selected),
                         paint.element(f'{row}-icon', 'image', f'{label} icon', icon, 'painted-icon', row), label_ink))
    elements.extend((paint.element('filename', 'textbox', 'Filename', paint.bounds(image, (359, 473, 666, 498), {paint.BLUE}),
                                  'painted-frame', 'selector'),
                     paint.element('filename-selection', 'text-selection', filename,
                                   paint.bounds(image, (365, 479, 480, 493), {paint.BLUE}),
                                   'painted-highlight', 'filename', selected=True)))
    return elements + paint.buttons(image, vision.vision, False)


def click(driver, elements, identity):
    left, top, right, bottom = next(record['bounds'] for record in elements if record['id'] == identity)
    driver.click((left + right) // 2, (top + bottom) // 2)


def load_save(driver, vision, artifacts, save, fixture):
    fresh_path = artifacts / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, fresh_path, 45, 1)
    background = screenshot(fresh_path, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = artifacts / 'load-selector.png'
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    selected = artifacts / 'load-selected.png'
    driver.snapshot(selected)
    selector = load_selector(screenshot(selected, vision), background, vision, save.name)
    click(driver, selector, 'ok')
    frame = artifacts / 'load-summary.png'
    persistence.wait_text(driver, vision, frame, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(screenshot(frame, vision), background, 'load-summary', vision.vision)['elements']
    requested = fixture['years'][0]
    if next(row['label'] for row in summary if row['id'] == 'mission-year') != f'MISSION YEAR {requested}':
        raise ProtocolError('Original Load confirmation changed the requested native date')
    click(driver, summary, 'ok')
    world = original.stable(driver, vision, artifacts / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return world, {'fresh_native_turn': fresh['turn'], 'requested_year': requested, 'fresh_process': True,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selector}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def advance(driver, vision, folder, context, year):
    name = f'my{year}'
    pods.stock.prepare_round(driver, vision, folder, name + '-review')
    original.timing.hold_units(driver)
    opening.wait_turn_complete(driver, vision, folder / (name + '-preturn.png'))
    driver.click(890, 584)
    frame = folder / (name + '-advance.png')
    deadline, before, acknowledged = time.monotonic() + 75, None, 0
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        with vision.Image.open(frame) as shot:
            if vision.close_known_prompt(driver, shot):
                acknowledged += 1
                shutil.copyfile(frame, folder / f'{name}-ack-{acknowledged}.png')
                before = None
                continue
        try:
            raw = context.raw()
        except ProtocolError as fault:
            if str(fault) != 'invalid position':
                raise
            time.sleep(.4)
            continue
        if raw['turn'] > year - YEAR_OFFSET:
            raise ProtocolError('Original replay advanced beyond the requested native year')
        if raw['turn'] == year - YEAR_OFFSET and not diplomacy.native_diplomacy(driver)['modal']:
            if raw == before:
                return raw, acknowledged
            before = raw
        time.sleep(.4)
    raise ProtocolError(f'Original replay did not settle at MY{year}')


def map_hud(frame, vision, year):
    image = screenshot(frame, vision)
    return {'size': list(image.size), 'space': 'viewport-pixels-top-left', 'elements': [
        glyph(image, vision, 'mission-year', (785, 725, 901, 741), hud.TEAL_TEXT, f'MISSION YEAR {year}'),
        glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE'),
    ]}


def base_evidence(driver, identity, traces):
    rows = [point['new_jerusalem']['replay'] for point in traces]
    with closing(original.NativeMemory(driver)) as memory:
        base_table = memory.address(0x0097D040) + 308 * identity['native_slot']
        if memory.text(base_table + 19) != identity['name']:
            raise ProtocolError('Original typed base name differs from New Jerusalem')
        return {str(project): opening.project_name(memory, project) for project in sorted({row['project'] for row in rows})}


def capture(args, fixture, artifacts):
    save, receipt, session, references = load_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original replay')
    with ExitStack() as cleanup:
        observer, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(observer.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, artifacts)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original replay runtime or assets differ from the sealed source campaign')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original replay save directory already has an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original map startup differs from the primary campaign')
        (maps / 'PLANET.MP').write_bytes(terrain)
        workshop.setup(driver, observer, vision, artifacts, fixture['campaign']['seed'])
        raw, load = load_save(driver, vision, artifacts, save, fixture)
        context, points = campaign.Campaign(driver, vision, artifacts, saves), []
        for index, year in enumerate(fixture['years']):
            acknowledged = 0
            if index:
                raw, acknowledged = advance(driver, vision, artifacts, context, year)
            replay = context.world(raw)
            if context.raw() != raw:
                raise ProtocolError('Original replay world changed while its checkpoint was sampled')
            frame = context.screen(f'my{year}-map')
            painted = map_hud(frame, vision, year)
            campaign.write_json(artifacts / f'my{year}.private.json', {'state': replay, 'hud': painted})
            observation = contract.capture_year(year, references[year], replay, painted, fixture['target'])
            points.append({**observation, 'ordinary_replay_acknowledgments': acknowledged})
            campaign.write_json(artifacts / 'progress.private.json', {'trace': points})
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'target': fixture['target'],
                  'load': load, 'trace': points, 'project_names': base_evidence(driver, fixture['target'], points),
                  'original_save': {'id': 'primary-save', 'filename': save.name, 'controls': receipt['viewport_controls'],
                                    'filename_field_bounds': receipt['filename_field_bounds'],
                                    'painted_filename_ink_bounds': receipt['painted_filename_ink_bounds']}}
        for path in (save, copied):
            private_source(path, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=vision.vision.version,
                    ocr_model_sha256=vision.vision.model_sha256), contract.validate(output, fixture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)):
        raise ProtocolError('Undeclared original New Jerusalem replay case')
    if args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Expected owner-only original replay inputs')
    case, = request['cases']
    initial = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original campaign replay directory: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if adapter_sha256() != initial:
        raise ProtocolError('Original replay recorder changed while active')
    metadata.update(contract=case['algorithm'], adapter_sha256=initial, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'], primary_receipt_sha256=case['input']['primary_receipt_sha256'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
