#!/usr/bin/env python3
"""Observe an original former's Special Ability eligibility across a package change."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_named_reactor_original as named
from state_trace import workshop_t770_fungicidal_formers_original as former
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-role-ability'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
BASE_ARCHIVE = HERE / 'observations' / f'smacx-gog-2.0-{named.STEM}.json'
prior, dome, protected, stock = named.prior, named.dome, named.protected, named.stock
original, campaign, paint, require = named.original, named.campaign, named.paint, named.require
working, pair = named.working, named.pair
special, geometry, component = former.special, former.geometry, prior.fusion.COMPONENT
SIZE = working.SIZE
FORMER = prior.expected_draft(69, 1, 18, 0, 3, 8192)
FORMER_RECIPE = {'slot': 69, 'name': 'Fungicidal Quantum Formers', 'chassis': 1, 'weapon': 18, 'armor': 0,
                 'reactor': 3, 'capacity': 0, 'cost': 6, 'abilities': 8192, 'obsolete': 0, 'flags': 133, 'prototyped': True}


def fingerprint():
    digest = sha256((named.fingerprint() + former.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, BASE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, archive = read_json(named.CASES), read_json(BASE_ARCHIVE)
    case = next(row for row in suite['cases'] if row['id'] == named.STEM)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == named.fingerprint() and
            (campaign.digest(BASE_ARCHIVE), case['input']['source_save_sha256']) ==
            (spec['base_archive_sha256'], spec['source_save_sha256']), 'Original role experiment needs the exact named-case world')
    source, _ = named.accepted(case['input'])
    return source, validate_observations(archive, suite)[case['id']]


def roster_card(image, vision, items, fields):
    card, = (row for row in fields['roster'] if row['id'] == 'roster-1')
    face, = (row for row in items if row['id'] == card['id'])
    l, t, r, _ = face['bounds']
    label, ink = component.read_ink(image, (l + 3, t + 2, r - 2, t + 15), prior.nested.ROSTER_GLYPH, vision.vision)
    if label != '6. FUNGICIDA':
        raise VisionError(f'Original Former roster caption differs: {label}')
    card['label'] = face['label'] = label
    glyph, = (row for row in items if row['id'] == 'roster-1-label')
    glyph.update(label=label, bounds=ink)
    return items, fields


def role_card(driver, image, vision, draft):
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            face = geometry.geometry.card_frame(client)
            if tuple(face) not in cards:
                raise VisionError(f'Original Workshop card lost its painted appearance: {identity}')
            items.append(paint.element(identity, 'card', caption, face, 'native-rect-and-paint', 'workshop'))
        elif identity in buttons:
            if buttons[identity] != client:
                raise VisionError(f'Original Workshop button and native rectangles differ: {identity}')
            l, t, r, b = client
            items.extend((paint.element(identity, 'button', caption, client, 'native-rect-and-paint', 'workshop'),
                          dome.glyph(image, vision, f'{identity}-label', (l + 3, t + 2, r - 3, b - 2),
                                     paint.BLACK, caption, identity)))
        else:
            items.append(paint.element(identity, 'button', caption, client, 'native-rect', 'workshop', visible=False))
    color = stock.WORKSHOP_TEXT
    preview_lines, amount, complete = [], None, None
    for top, bottom in ((204, 225), (225, 241), (241, 257), (257, 273)):
        area = (379, top, 644, bottom)
        label, box = component.read_ink(image, area, color, vision.vision)
        red, red_box = component.read_ink(image, area, (255, 0, 0), vision.vision)
        for text, extent in ((label, box), (red, red_box)):
            if not text:
                continue
            quote = re.fullmatch(r'COST\s*:?\s*(\d+)\s*[!I]?', text)
            if quote is not None:
                # The narrow numeric mask disambiguates the original 8/6 glyphs.
                if red_box is None:
                    offset = top - 225
                    amount = stock.read_quote(image.crop((0, offset, *image.size)), vision.vision)
                    text = f'COST: {amount}'
                else:
                    amount = int(quote[1])
                items.append(paint.element('preview-cost', 'text', text, extent, 'glyph-pixels', 'workshop'))
            elif text.startswith('PROTOTYPE'):
                complete = text
                items.append(paint.element('preview-prototype', 'text', text, extent, 'glyph-pixels', 'workshop'))
            elif top < 241:
                preview_lines.append(text)
                items.append(paint.element(f'preview-name-{len(preview_lines)}', 'text', text, extent, 'glyph-pixels', 'workshop'))
    if not preview_lines or amount is None or complete is None:
        raise VisionError(f'Original role preview labels are incomplete: {preview_lines}, {amount}, {complete}')
    for identity, area, ink, parent in (
        ('status', (350, 649, 678, 674), color, 'workshop'),
        ('chassis-label', (248, 233, 344, 248), stock.PICKER_LABEL, 'chassis'),
        ('chassis-movement', (248, 246, 344, 259), color, 'chassis'),
        ('equipment-label-1', (248, 321, 344, 333), stock.PICKER_LABEL, 'weapon-slot'),
        ('equipment-label-2', (248, 333, 344, 343), stock.PICKER_LABEL, 'weapon-slot'),
        ('equipment-summary', (248, 343, 344, 359), color, 'weapon-slot'),
        ('reactor-power', (680, 246, 777, 258), color, 'reactor'),
        ('ability-1-name', (680, 318, 775, 343), color, 'ability-1'),
        ('ability-1-detail', (680, 342, 775, 356), stock.PICKER_LABEL, 'ability-1'),
        ('ability-2-name', (680, 413, 775, 445), color, 'ability-2'),
    ):
        try:
            label, box = component.read_ink(image, area, ink, vision.vision)
        except VisionError:
            label, box = None, paint.bounds(image, area, {ink})
        if identity == 'chassis-label' and label == 'SPEECER':
            label = 'SPEEDER'
        if box:
            items.append(paint.element(identity, 'text', label, box, 'glyph-pixels', parent))
    items.append(dome.glyph(image, vision, 'title', (380, 580, 651, 616), color, 'DESIGN WORKSHOP', 'workshop'))
    roster, options = prior.roster(image, vision.vision)
    items.extend(roster)
    return items, {'preview': {'name': ' '.join(preview_lines), 'cost_minerals': amount, 'prototype_text': complete},
                   'roster': options, 'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}


def abilities(image, vision):
    ocr, pixels = vision.vision, image.load()
    try:
        outline = special.dialog_outline(image, (192, 90, 832, 650))
    except VisionError:
        outline = special.dialog_outline(image, (181, 90, 842, 650))
    left, top, right, bottom = outline
    scrolling = right - left > 626
    title = special.glyph(image, ocr, 'title', (404, top + 9, 612, top + 27), special.BLUE, 'title-panel')
    if title['label'] != 'SELECT SPECIAL ABILITY':
        raise VisionError('Original Special Ability picker has not opened')
    spans = list(special.NESTED.runs(range(top + 35, bottom - 38), lambda y: pixels[left + 14, y] in
                                    paint.spatial.CONTROL_FILL, (15, 17)))
    if not spans:
        raise VisionError('Original Special Ability picker has no measured options')
    items = [paint.element('dialog', 'dialog', title['label'], outline, 'painted-outline'),
             paint.element('title-panel', 'panel', 'Dialog title panel',
                           paint.bounds(image, (left + 4, top + 4, right - 4, top + 32), {special.OUTLINE}),
                           'painted-frame', 'dialog'), title,
             paint.element('choices', 'list', 'Ability choices',
                           paint.bounds(image, (left + 8, top + 35, right - 8, bottom - 38), {special.OUTLINE}),
                           'painted-frame', 'dialog')]
    choices = []
    for index, (y1, y2) in enumerate(spans):
        identity = f'option-{index}'
        split = 580 if scrolling else 630
        area = (left + 15, y1 + 1, split, y2)
        hovered = special.NESTED.measure_glyph(image, area, (144, 184, 228)) is not None
        ink = (144, 184, 228) if hovered else special.BLACK
        try:
            text, box = component.read_ink(image, area, ink, ocr)
        except VisionError:
            text = stock.read_label(stock.label_mask(image, area, ink, ocr), ocr)
            box = paint.bounds(image, area, {ink})
        text = text.replace('POLYMORPHIE ENCRYPTION', 'POLYMORPHIC ENCRYPTION').replace('VS. ALR ATTACKS', 'VS. AIR ATTACKS')
        label = paint.element(f'{identity}-label', 'text', text, box, 'glyph-pixels', identity)
        selected = pixels[610, y1 + 4] in paint.SELECTED_FILL
        face = paint.bounds(image, (left + 8, y1, right - 8, y2), paint.spatial.CONTROL_FILL)
        items.extend((paint.element(identity, 'option', label['label'], face, 'painted-control', 'choices',
                                    row=index, selected=selected, hovered=hovered), label))
        cost_area = (split, y1 + 1, right - (35 if scrolling else 16), y2)
        try:
            cost, cost_box = component.read_ink(image, cost_area, ink, ocr)
        except VisionError:
            cost, cost_box = None, paint.bounds(image, cost_area, {ink})
        if cost_box is not None:
            cost = cost.replace('}', ')') if cost is not None else None
            items.append(paint.element(f'{identity}-cost', 'text', cost, cost_box, 'glyph-pixels', identity))
        choices.append({'id': identity, 'label': label['label'], 'selected': selected, 'cost': cost})
    items.extend(special.buttons(image, ocr, (
        ('ok', (left + 8, bottom - 34, 511, bottom - 6), (332, bottom - 27, 382, bottom - 10)),
        ('cancel', (511, bottom - 34, right - 8, bottom - 6), (617, bottom - 27, 710, bottom - 10)))))
    empty_row = None
    if scrolling:
        if len(choices) == 11:
            band = (left + 16, spans[-1][0] + 19, right - 35, spans[-1][1] + 19)
            fills = {(0, 0, 0), (13, 18, 15)}
            if set(image.crop(band).getdata()) != fills:
                raise VisionError('Original final visible ability row does not show the measured empty background')
            empty_row = paint.bounds(image, band, fills)
            items.append(paint.element('empty-row', 'region', 'Empty ability row', empty_row, 'painted-background', 'choices'))
        l, r = right - 34, right - 15
        spans = (('scroll-up', 'button', 'Scroll up', top + 39, top + 61),
                 ('scroll-thumb', 'scrollbar', 'Scroll thumb', top + 61, bottom - 65),
                 ('scroll-down', 'button', 'Scroll down', bottom - 65, bottom - 44))
        items.extend(paint.element(identity, role, label, paint.bounds(image, (l, start, r, end), {(53, 61, 115)}),
                                   'painted-control', 'choices') for identity, role, label, start, end in spans)
    return items, {'ability_options': choices, 'ability_scrollbar_visible': scrolling, 'empty_last_row_visible': empty_row is not None}


def equipment(image, vision):
    layout = former.weapon_layout(image, vision)
    items = [paint.element('picker', 'panel', 'Weapon picker', layout['frame'], 'visible-painted-frame')]
    for identity, role, bounds in (('weapon-scroll-up', 'button', (793, 190, 822, 213)),
                                   ('weapon-scroll-thumb', 'scrollbar', (793, 213, 822, 478)),
                                   ('weapon-scroll-down', 'button', (793, 478, 822, 503))):
        face = paint.bounds(image, bounds, {(53, 61, 115), (17, 50, 79)})
        items.append(paint.element(identity, role, None, face, 'painted-control', 'picker'))
    options = []
    for cell in layout['cells']:
        identity = f"cell-{cell['row']}-{cell['column']}"
        label = {'TERRAFGRMING UNIT': 'TERRAFORMING UNIT'}.get(cell['label'], cell['label'])
        choices = bool(cell['glyphs'])
        items.append(paint.element(identity, 'option' if choices else 'unlabelled-cell', label, cell['bounds'],
                                   'visible-painted-frame', 'picker', selected=cell['highlighted'],
                                   row=cell['row'], column=cell['column'], clipped=cell['clipped']))
        for i, glyph in enumerate(cell['glyphs']):
            items.append(paint.element(f'{identity}-label-{i}', 'text', glyph['label'], glyph['bounds'], 'glyph-pixels', identity))
        options.append({'id': identity, 'label': label, 'selected': cell['highlighted']})
    return items, {'equipment_options': options}


def draft_after(driver, vision, identity, weapon):
    time.sleep(.65)
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline:
        with closing(original.NativeMemory(driver)) as memory:
            if memory.image_word(stock.MODAL_STATE, signed=True) == 1:
                draft = stock.read_draft(memory, 1)
                if draft['weapon_id'] == weapon:
                    require({key: draft[key] for key in ('chassis_id', 'armor_id', 'reactor_id')} ==
                            {key: FORMER[key] for key in ('chassis_id', 'armor_id', 'reactor_id')},
                            'Original role edit unexpectedly changed a different component')
                    return vision.read_point(driver, identity, 1, lambda im, observed: role_card(driver, im, vision, observed), draft)
        time.sleep(.25)
    raise ProtocolError(f'Original role choice did not reach expected equipment {weapon}')


def route(driver, vision, baseline):
    as_map = lambda im, _: pair.map_view(driver, vision, im)
    as_abilities = lambda im, _: abilities(im, vision)
    as_equipment = lambda im, _: equipment(im, vision)

    def opening(image, draft):
        return roster_card(image, vision, *prior.workshop(driver, image, vision, draft, working.DEFAULT))

    def choose(row, field, prefix):
        ids = [option['id'] for option in row[field] if (option['label'] or '').startswith(prefix)]
        require(len(ids) == 1, f'Original picker has no unique visible control for {prefix}: {row[field]}')
        prior.attach_click(driver, row, ids[0])

    loaded = vision.read_point(driver, 'loaded-map', 0, as_map)
    require({k: v for k, v in loaded.items() if k != 'input'} ==
            {k: v for k, v in baseline['trace'][0].items() if k != 'input'}, 'Original saved world differs from the accepted protected anchor')
    require(FORMER_RECIPE in vision.worlds['loaded-map']['prototype_registry'], 'Original protected source lacks the same installed Former')
    prior.attach_key(driver, loaded, 'design-workshop', 'u')
    opened = vision.read_point(driver, 'workshop-opened', 1, opening, working.INITIAL)
    prior.attach_click(driver, opened, 'roster-1')
    # Actual selection changes this registered row's raw flags in the original.
    for witness in (vision.sealed, vision.origin):
        witness['prototype_registry'] = [{**entry, 'flags': 5} if entry['slot'] == FORMER['slot'] else entry
                                         for entry in witness['prototype_registry']]
    installed = draft_after(driver, vision, 'registered-former', 18)
    require(installed['draft'] == FORMER, 'Actually selected original Former recipe differs')
    prior.attach_click(driver, installed, 'ability-1')
    valid = vision.read_point(driver, 'former-ability-picker', 2, as_abilities, FORMER)
    require(any(opt['label'].startswith('FUNGICIDE TANKS') for opt in valid['ability_options']) and
            [opt['label'] for opt in valid['ability_options'] if opt['selected']] == ['NO SPECIAL ABILITY'],
            'Original installed Former picker differs from its measured selectable Fungicide and default focus')
    prior.attach_click(driver, valid, 'cancel')
    before = draft_after(driver, vision, 'former-picker-cancelled', 18)
    prior.attach_click(driver, before, 'weapon-slot')
    packages = vision.read_point(driver, 'former-equipment-picker', 2, as_equipment, FORMER)
    label, weapon = 'LASER', 1
    choose(packages, 'equipment_options', label)
    changed = draft_after(driver, vision, 'changed-equipment', weapon)
    require(changed['draft'] == {**FORMER, 'slot': 74, 'weapon_id': 1, 'ability_flags': 0} and
            changed['preview']['cost_minerals'] == 40, 'Original Laser branch differs from the measured draft and quote')
    prior.attach_click(driver, changed, 'ability-1')
    filtered = vision.read_point(driver, 'changed-ability-picker', 2, as_abilities, changed['draft'])
    require(filtered['ability_scrollbar_visible'], 'Original Laser ability list differs from the measured scrollable view')
    observed = [option['label'] for option in filtered['ability_options']]
    for i in (1, 2):
        prior.attach_click(driver, filtered, 'scroll-down')
        next_page = vision.read_point(driver, f'changed-ability-picker-scroll-{i}', 2, as_abilities, changed['draft'])
        previous = [option['label'] for option in filtered['ability_options']]
        current = [option['label'] for option in next_page['ability_options']]
        require(current[:len(previous) - 1] == previous[1:], 'Original Laser ability scroll changed more than one initial row')
        observed.extend(current[len(previous) - 1:])
        filtered = next_page
    require(len(observed) == 13 and filtered['empty_last_row_visible'], 'Original Laser ability list differs from its measured extent')
    require(all(not value.startswith('FUNGICIDE TANKS') for value in observed), 'Original Laser ability list unexpectedly offers Fungicide Tanks')
    prior.attach_click(driver, filtered, 'cancel')
    before_return = draft_after(driver, vision, 'changed-picker-cancelled', weapon)
    prior.attach_click(driver, before_return, 'weapon-slot')
    tools = vision.read_point(driver, 'changed-equipment-picker', 2, as_equipment, changed['draft'])
    choose(tools, 'equipment_options', 'TERRAFORMING UNIT')
    returned = draft_after(driver, vision, 'former-equipment-restored', 18)
    require(returned['draft'] == {**FORMER, 'slot': 74, 'ability_flags': 0} and
            returned['preview']['cost_minerals'] == 40, 'Original equipment return differs from the measured no-ability draft')
    prior.attach_click(driver, returned, 'ability-1')
    again = vision.read_point(driver, 'former-ability-picker-reopened', 2, as_abilities, returned['draft'])
    choose(again, 'ability_options', 'FUNGICIDE TANKS')
    focused = vision.read_point(driver, 'fungicide-focused', 2, as_abilities, returned['draft'])
    require(any(opt['selected'] and opt['label'].startswith('FUNGICIDE TANKS') for opt in focused['ability_options']),
            'Original restored Fungicide row did not acquire selection')
    prior.attach_click(driver, focused, 'ok')
    restored = draft_after(driver, vision, 'fungicide-restored', 18)
    require(restored['draft'] == {**FORMER, 'slot': 74} and restored['preview']['cost_minerals'] == 48,
            'Original confirmation differs from the measured restored ability')
    prior.attach_click(driver, restored, 'cancel')
    away = vision.read_point(driver, 'cancelled-map', 0, as_map)
    prior.attach_key(driver, away, 'design-workshop', 'u')
    reopened = vision.read_point(driver, 'workshop-reopened', 1, opening, working.INITIAL)
    prior.attach_click(driver, reopened, 'roster-1')
    final = draft_after(driver, vision, 'registered-former-reopened', 18)
    require(final['draft'] == FORMER and len({row['native_world_sha256'] for row in vision.trace}) == 2,
            'Original uncommitted equipment experiment modified its registered design or guarded world')
    return {'changed_equipment': label, 'changed_equipment_id': weapon, 'selected_registered_flags': 5,
            'observed_laser_ability_labels': observed}


def capture(args, spec, directory):
    source_spec, baseline = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197]}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
        backups = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == baseline['load'] and isolation == baseline['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, backups)
        try:
            measured = route(driver, vision, baseline)
        except (ProtocolError, VisionError):
            driver.snapshot(directory / 'stopped.png')
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            with closing(original.NativeMemory(driver)) as memory:
                draft = stock.read_draft(memory, 1) if memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1 else None
            campaign.write_json(directory / 'stopped-world.private.json', {'world': world, 'draft': draft})
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(backups.iterdir()) == [backups / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, 'registered_former': FORMER_RECIPE, **measured}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 role case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original role-case artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original role case changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 role and ability capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
