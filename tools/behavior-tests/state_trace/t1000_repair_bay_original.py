#!/usr/bin/env python3
"""Measure the original TRACE1000 Repair Bay Workshop eligibility and Apply."""

import argparse
import ctypes
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import t1000_repair_bay_contract as contract
from state_trace import t980_probability_rover_apply_original as predecessor
from ui import workshop_police_chassis_eligibility_original as abilities
from ui import workshop_research_auto_design_original as layout
from ui.vision import VisionError

source = predecessor.source
original, prior, campaign = source.original, source.prior, source.campaign
oracle, rover, aero, paint = source.oracle, source.rover, source.aero, source.paint
CASES = contract.CASES
BLUE = source.design.WORKSHOP_TEXT
RED = (255, 0, 0)
COMPONENT_SPELLINGS = {'SPEECER': 'SPEEDER', 'NEECLEJET': 'NEEDLEJET', 'SATLING LASER': 'GATLING LASER',
                       'CHACGS GUN': 'CHAOS GUN', 'PLASMA SHARC': 'PLASMA SHARD'}


def require(condition, message):
    if not condition:
        raise ProtocolError(message)


def fingerprint():
    digest = sha256(predecessor.fingerprint().encode())
    for path in (SOURCE, CASES, *(Path(m.__file__) for m in (abilities, layout, contract))):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def inputs(folder, fixture):
    pin = fixture['source_seal']
    seal = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def sealed(name, digest):
        require(seal[name]['sha256'] == digest, f'Original seal disagrees for {name}')
        return prior.private_source(folder / name, digest)

    pin, settings = fixture['save'], fixture['campaign']
    save = sealed(pin['name'], pin['sha256'])
    receipt = read_json(sealed('save-1000.private.json', pin['receipt_sha256']))
    session = read_json(sealed('session.private.json', settings['session_sha256']))
    pin_world, award = fixture['source_world'], fixture['award']
    world = read_json(sealed(pin_world['name'], pin_world['sha256']))['state']
    award_world = read_json(sealed(award['name'], award['sha256']))
    audit = read_json(sealed(award['receipt']['name'], award['receipt']['sha256']))
    sealed(award['frame']['name'], award['frame']['sha256'])
    require(audit['award']['frame'] == award['frame'] and audit['new_owned_technology_id'] == award['technology_id'] and
            {entry['text'] for entry in audit['award']['unlocks']} >= {'REPAIR BAY', 'CARRIER DECK', 'DEEP PRESSURE HULL'} and
            {'name': award['name'], 'sha256': award['sha256']} in audit['all_original_worlds'],
            'Original Nanometallurgy award audit does not bind to the source frame and world')
    require(save.stat().st_size == pin['byte_count'] and Path(receipt['path']).name == save.name and
            all(receipt[k] == pin[k] for k in ('sha256', 'byte_count', 'native_turn')) and
            [receipt[k] for k in ('completed_turns', 'year')] == [1000, 3101] and
            all(session[k] == settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) and
            session['source_sha256'] == campaign.digest(Path(campaign.__file__)), 'Original TRACE1000 source differs')
    require(world['native']['turn'] == pin['native_turn'] and
            (len(world['native']['bases']), len(world['native']['units'])) == (40, 633) and
            all(award['technology_id'] in next(p for p in sample['native']['players'] if p['id'] == 1)['owned_tech_ids']
                for sample in (award_world, world)), 'Original save or Nanometallurgy ownership differs')
    return save, session, world


def load(driver, trace, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, trace, frame, 45, 1)
    backdrop = prior.screenshot(frame, trace)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, trace, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, trace)
    name = ''.join(paint.text(image, region, paint.NAVY, trace.vision, compact=True)
                   for region in ((382, 231, 423, 246), (424, 231, 452, 246)))
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or name != save.stem:
        raise VisionError(f'Original Load does not visibly select TRACE1000.SAV ({name!r})')
    shell = paint.shell(image, backdrop, (327, 131, 703, 565))
    selected = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
                prior.glyph(image, trace, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                              'contiguous-visible-frame', 'selector'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, trace.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, trace, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, trace), backdrop, 'load-summary', trace.vision)['elements']
    year = fixture['years'][0]
    require(next(item['label'] for item in summary if item['id'] == 'mission-year') == f'MISSION YEAR {year}',
            'Original Load Summary does not show the sealed TRACE1000 date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, trace, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def measured(trace, driver, key, read):
    return trace.measured(driver, key, lambda image: read(image, trace.path / f'{key}.png'))


def numeric_quote(image, ocr, area, ink):
    set_variable = ocr.tess.TessBaseAPISetVariable
    set_variable.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p)
    set_variable.restype = ctypes.c_int
    if not set_variable(ocr.handle, b'tessedit_char_whitelist', b'0123456789'):
        raise VisionError('Original Workshop numeric OCR could not be configured')
    ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, 8)
    try:
        return int(paint.text(image, area, ink, ocr, compact=True))
    finally:
        set_variable(ocr.handle, b'tessedit_char_whitelist', b'')
        ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, 7)


def workshop_controls(driver, image, ocr):
    geometry = layout.geometry
    window, native = geometry.native_bounds(driver)
    x, y, _, _ = window['client_bounds']
    cards = geometry.painted_cards(image.load())
    buttons = geometry.painted_buttons(image, image.load(), ocr)
    if len(cards) != len(geometry.geometry.CARDS) or geometry.geometry.BUTTONS - set(buttons) not in (set(), {'apply'}):
        raise VisionError('Original Workshop control layout is incomplete')
    controls = {}
    for key, rect in native.items():
        area = geometry.geometry.translate_rect(rect, x, y)
        card = key in geometry.geometry.CARDS
        enabled = card or key in buttons
        if card:
            area = geometry.geometry.card_frame(area)
            if tuple(area) not in cards:
                raise VisionError('Original painted Workshop card does not match the live rect')
        elif enabled:
            if buttons[key] != area:
                raise VisionError('Original painted Workshop button does not match the live rect')
        else:
            face = paint.bounds(image, area, {BLUE, (104, 140, 196)})
            if face != area:
                raise VisionError('Original disabled Apply face does not match the live rect')
        controls[key] = (area, enabled)
    return window, controls


def workshop(driver, trace, image):
    modal, draft, _ = source.design_snapshot(driver)
    if modal != 1 or draft is None:
        raise VisionError('Original Workshop is not visible')
    window, bounds = workshop_controls(driver, image, trace.vision)
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identifier, (area, enabled) in bounds.items():
        x, y, right, bottom = area
        role = 'button' if identifier in layout.geometry.geometry.BUTTONS else 'card'
        ink, region = ((0, 0, 0), (x+3, y+2, right-3, bottom-2)) if role == 'button' else (BLUE, (x+4, y+3, right-4, y+20))
        label = layout.glyph(image, trace.vision, f'{identifier}-label', region, ink, identifier)
        attributes = {'enabled': enabled} if role == 'button' else {}
        items.extend((paint.element(identifier, role, label['label'], area, 'native-rect-and-paint', 'workshop',
                                    **attributes), label))
    items.extend(layout.workshop_footer(image, trace.vision))
    for identifier, region in (('preview-name', (376, 199, 648, 224)), ('design-stats', (415, 418, 613, 443))):
        items.append(layout.glyph(image, trace.vision, identifier, region, BLUE, 'workshop'))
    names = [entry['label'] for entry in items if entry['id'] == 'preview-name']
    wrap = 16 if draft['ability_flags'] == 1 << 21 else 0
    if wrap:
        second = layout.glyph(image, trace.vision, 'preview-name-second-line', (376, 224, 648, 238), BLUE, 'workshop')
        items.append(second)
        names.append(second['label'])
    area = (455, 222 + wrap, 580, 242 + wrap)
    ink = RED if RED in image.crop(area).getdata() else BLUE
    if ink == RED:
        material = numeric_quote(image, trace.vision, (522, 225 + wrap, 550, 241 + wrap), ink)
    else:
        text = paint.text(image, area, BLUE, trace.vision)
        match = re.fullmatch(r'COST: (\d+)', text)
        if match is None:
            raise VisionError(f'Original Workshop material quote is unclear: {text}')
        material = int(match[1])
    quotes = {'material': material, 'material_red': ink == RED}
    items.append(paint.element('material-quote', 'text', f'COST: {material}' + ('!' if ink == RED else ''),
                               paint.bounds(image, area, {ink}), 'glyph-pixels', 'workshop'))
    area = (415, 242 + wrap, 609, 259 + wrap)
    if RED in image.crop(area).getdata():
        prior.glyph(image, trace, 'prototype-heading', (415, 242 + wrap, 553, 259 + wrap), RED, 'PROTOTYPE COST:')
        prototype = numeric_quote(image, trace.vision, area, RED)
        quotes['prototype'] = prototype
        quotes['prototype_complete_paint'] = False
        items.append(paint.element('prototype-quote', 'text', f'PROTOTYPE COST: {prototype}!',
                                   paint.bounds(image, area, {RED}), 'glyph-pixels', 'workshop'))
    else:
        items.append(prior.glyph(image, trace, 'prototype-state', area, BLUE, 'PROTOTYPE COMPLETE', parent='workshop'))
        quotes['prototype_complete_paint'] = True
    if wrap:
        items.append(prior.glyph(image, trace, 'selected-ability-label', (678, 320, 777, 340), BLUE,
                                 'REPAIR BAY:', parent='ability-1'))
    return items, {'workshop_draft': draft, 'preview_name': ' '.join(names), 'quotes': quotes}


def component_picker(driver, trace, image, kind):
    modal, draft, _ = source.design_snapshot(driver)
    if modal != 2 or draft is None:
        raise VisionError('Original component picker is not visible')
    render = source.design.read_render(image, modal, trace.vision)
    items = source.coast.picker_locations(image, trace.vision, kind, draft, render)
    for item in items:
        if item['label'] in COMPONENT_SPELLINGS:
            item['label'] = COMPONENT_SPELLINGS[item['label']]
    if kind == 'chassis':
        for item in items:
            if item['role'] == 'option':
                item['selected'] = (item['row'], item['column']) == divmod(draft['chassis_id'], 5)
    elif kind == 'weapon':
        for item in items:
            if item['role'] == 'option':
                item['selected'] = (item['row'], item['column']) == divmod(draft['weapon_id'], 5)
    return items, {'workshop_draft': draft}


def ability_picker(driver, trace, image):
    modal, draft, _ = source.design_snapshot(driver)
    if modal != 2 or draft is None:
        raise VisionError('Original ability picker is not visible')
    special, ocr = abilities.SPECIAL, trace.vision
    outline = special.dialog_outline(image, (192, 150, 832, 620))
    _, top, _, bottom = outline
    title = special.glyph(image, ocr, 'title', (404, top + 9, 612, top + 27), special.BLUE, 'title-panel')
    if title['label'] != 'SELECT SPECIAL ABILITY':
        raise VisionError('Original ability picker title is absent')
    rows = list(special.NESTED.runs(range(top + 35, bottom - 38), lambda y: image.getpixel((213, y)) in
                                   paint.spatial.CONTROL_FILL, (15, 17)))
    if not rows:
        raise VisionError('Original ability picker has no measured options')
    items = [paint.element('dialog', 'dialog', title['label'], outline, 'painted-outline'),
             paint.element('title-panel', 'panel', 'Dialog title panel',
                           paint.bounds(image, (204, top + 4, 820, top + 32), {special.OUTLINE}), 'painted-frame', 'dialog'),
             title,
             paint.element('choices', 'list', 'Ability choices',
                           paint.bounds(image, (207, rows[0][0] - 4, 815, rows[-1][1] + 3), {special.OUTLINE}),
                           'painted-frame', 'dialog')]
    for index, (upper, lower) in enumerate(rows):
        identity = f'option-{index}'
        area = (214, upper + 1, 610, lower)
        hovered = special.NESTED.measure_glyph(image, area, abilities.HOVER_INK) is not None
        ink = abilities.HOVER_INK if hovered else special.BLACK
        label = special.glyph(image, ocr, f'{identity}-label', area, ink, identity)
        if label['label'] == 'POLYMORPHIE ENCRYPTION: X2 COST TO SUBVERT':
            label['label'] = 'POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT'
        focus_colors = abilities.aircraft.abilities.SELECTED_FILL
        selected = image.getpixel((610, upper + 4)) in focus_colors
        face = paint.bounds(image, (208, upper, 813, lower), paint.spatial.CONTROL_FILL)
        items.extend((paint.element(identity, 'option', label['label'], face, 'painted-control', 'choices',
                                    row=index, selected=selected, hovered=hovered), label))
        if selected:
            items.append(paint.element(f'{identity}-focus', 'selection-highlight', label['label'],
                                       paint.bounds(image, (211, upper, 811, lower), focus_colors),
                                       'painted-highlight', identity))
        cost, cost_ink = abilities.aircraft.COMPONENT.read_ink(image, (680, upper + 1, 808, lower), ink, ocr)
        if cost_ink is not None:
            items.append(paint.element(f'{identity}-cost', 'text', cost, cost_ink, 'glyph-pixels', identity))
    items.extend(special.buttons(image, ocr, (
        ('ok', (208, bottom - 34, 511, bottom - 6), (332, bottom - 27, 382, bottom - 10)),
        ('cancel', (511, bottom - 34, 815, bottom - 6), (617, bottom - 27, 710, bottom - 10)),
    )))
    return items, {'workshop_draft': draft}


def find_option(point, name):
    matches = [item['id'] for item in point['locations']['elements'] if item['role'] == 'option'
               and source.design_name((item['label'] or '').split(':', 1)[0]) == source.design_name(name)]
    require(len(matches) <= 1, f'Original picker has multiple {name} rows')
    return matches[0] if matches else None


def run_route(driver, trace, sealed_registry):
    start = trace.ready_map(driver, 'MY3101', 3101)
    original_world = predecessor.full_world(trace, start)
    baseline = aero.canonical_world(original_world)
    require(baseline['prototype_registry'] == sealed_registry, 'Loaded original registry differs from the sealed source')
    slot_set = {row['slot'] for row in baseline['prototype_registry']}
    start['registry_count'] = len(slot_set)
    start['gaian_registry_slots'] = sorted(slot for slot in slot_set if 64 <= slot < 128)
    source.key(driver, start, 'u')

    def full(id):
        return measured(trace, driver, id, lambda image, _: workshop(driver, trace, image))

    draft = full('workshop-open')
    fresh_slot = draft['workshop_draft']['slot']
    require(64 <= fresh_slot < 128 and fresh_slot not in slot_set, 'Original initial Gaian Workshop draft is not vacant')
    if draft['workshop_draft']['chassis_id'] != 3:
        oracle.click_center(driver, draft, 'chassis')
        picker = measured(trace, driver, 'chassis-picker', lambda image, _: component_picker(driver, trace, image, 'chassis'))
        foil = find_option(picker, 'Foil')
        if foil is None:
            return 'foil-unavailable'
        oracle.click_center(driver, picker, foil)
        draft = full('foil-draft')
    if draft['workshop_draft']['weapon_id'] != 19:
        oracle.click_center(driver, draft, 'weapon-slot')
        picker = measured(trace, driver, 'equipment-picker', lambda image, _: component_picker(driver, trace, image, 'weapon'))
        transport = find_option(picker, 'Troop Transport')
        if transport is None:
            return 'transport-unavailable'
        oracle.click_center(driver, picker, transport)
        draft = full('transport-draft')
    require([draft['workshop_draft'][key] for key in ('slot', 'chassis_id', 'weapon_id', 'ability_flags')] ==
            [fresh_slot, 3, 19, 0], 'Original fresh Workshop Transport draft differs')
    oracle.click_center(driver, draft, 'ability-1')
    picker = measured(trace, driver, 'ability-picker', lambda image, _: ability_picker(driver, trace, image))
    repair = find_option(picker, 'Repair Bay')
    if repair is None:
        return 'repair-bay-unavailable'
    row = next(item['row'] for item in picker['locations']['elements'] if item['id'] == repair)
    require(next(item['row'] for item in picker['locations']['elements'] if item.get('selected')) == 0,
            'Original Repair Bay picker does not start at no ability')
    for selected in range(1, row + 1):
        source.key(driver, picker, 'Down')
        picker = measured(trace, driver, f'ability-focus-{selected}', lambda image, _: ability_picker(driver, trace, image))
        require(next(item['row'] for item in picker['locations']['elements'] if item.get('selected')) == selected,
                'Original ability focus differs after Down')
    oracle.click_center(driver, picker, 'ok')
    after_repair = full('repair-bay-draft')
    current = after_repair['workshop_draft']
    require(current['slot'] == fresh_slot and current['ability_flags'] != 0 and 'REPAIR' in after_repair['preview_name'],
            'Original Repair Bay choice did not update the vacant draft')
    for point in trace.trace:
        require(aero.canonical_world(predecessor.full_world(trace, point)) == baseline,
                f'Original world changed before Apply at {point["id"]}')
    require(contract.elements(after_repair)['apply']['enabled'] is True, 'Original vacant draft cannot be applied')
    oracle.click_center(driver, after_repair, 'apply')
    applied = full('repair-bay-applied')
    world = aero.canonical_world(predecessor.full_world(trace, applied))
    delta = predecessor.prototype_delta(baseline, world)
    (inserted,) = delta['added']
    require(not delta['changed'] and not delta['removed'] and inserted['slot'] == fresh_slot and
            contract.elements(applied)['apply']['enabled'] is False,
            'Original Apply did not preserve all existing design identities')
    component_keys = {'chassis': 'chassis_id', 'weapon': 'weapon_id', 'armor': 'armor_id',
                      'reactor': 'reactor_id', 'abilities': 'ability_flags'}
    require(all(inserted[native] == current[draft] for native, draft in component_keys.items()),
            'Original installed design does not match the observed Repair Bay draft')
    applied['registry_delta'] = delta
    applied['registry_count'] = len(world['prototype_registry'])
    expected = {**baseline, 'prototype_registry': sorted([*baseline['prototype_registry'], inserted], key=lambda row: row['slot'])}
    require(world == expected, 'Original Repair Bay Apply changed another native world record')
    oracle.click_center(driver, applied, 'done')
    returned = trace.ready_map(driver, 'workshop-closed', 3101)
    require(aero.canonical_world(predecessor.full_world(trace, returned)) == expected,
            'Original Repair Bay registry or world changed after Done')
    return 'repair-bay-added-and-workshop-closed'


def capture(args, fixture, folder):
    save, session, witness = inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = oracle.Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        require(all(driver.metadata[k] == session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Original TRACE1000 runtime differs from its sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        require(not any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()),
                'Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == fixture['campaign']['map_sha256'], 'Original TRACE1000 startup map differs')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, trace, folder, save, fixture)
        require(raw == witness['native'], 'Original TRACE1000 restored a different native world')
        end = run_route(driver, trace, witness['prototype_registry'])
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'trace': trace.trace, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    require(not args.inputs.stat().st_mode & 0o077 and (args.pilot or load_request() == probe_request(suite)),
            'Original TRACE1000 requires its owner-only fixture')
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient space for fresh private original')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original raw captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE1000 Repair Bay capture: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    require(fingerprint() == digest, 'Original TRACE1000 reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'], award=case['input']['award'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
