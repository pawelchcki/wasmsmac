#!/usr/bin/env python3
"""Record independent original custom Reactor edits with Cancel and Apply/No outcomes."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_quantum_draft_cancel_original as working
from state_trace import workshop_t1180_quantum_two_projects_original as pair
from ui import workshop_heavy_artillery_original as names
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-named-reactor'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
DRAFT_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-draft-cancel.json'
prior, dome, protected, stock = working.prior, working.dome, working.protected, working.stock
original, campaign, paint, require = working.original, working.campaign, working.paint, working.require
NEW_SLOT, OLD_SLOT = 74, 72
NEW_RECIPE = {'slot': NEW_SLOT, 'name': 'Aster Scout', 'chassis': 0, 'weapon': 0, 'armor': 0,
              'reactor': 2, 'capacity': 0, 'cost': 4, 'abilities': 262144, 'obsolete': 0, 'flags': 263, 'prototyped': True}


def fingerprint():
    digest = sha256((working.fingerprint() + pair.fingerprint() + names.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DRAFT_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, _ = working.accepted(spec)
    archive = read_json(DRAFT_ARCHIVE)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == working.fingerprint() and
            campaign.digest(DRAFT_ARCHIVE) == spec['base_draft_archive_sha256'],
            'Original named draft requires the exact protected Quantum working archive')
    return source_spec, validate_observations(archive, read_json(working.CASES))[spec['base_draft_case']]


def naming(image, vision, typed=None):
    ocr = vision.vision
    if typed is not None:
        details, items = names.name_paint(image, ocr, typed.upper())
        return items, {'name_editor': details}
    special = names.SPECIAL
    mark = (120, 164, 212)
    items = [paint.element('name-dialog', 'dialog', 'Unit name', special.dialog_outline(image, (164, 320, 859, 450)), 'painted-outline'),
             paint.element('name-heading', 'panel', 'Name prompt', paint.bounds(image, (174, 333, 850, 359), {special.OUTLINE}),
                           'painted-frame', 'name-dialog'),
             dome.glyph(image, vision, 'name-heading-label', (357, 337, 662, 356), special.BLUE,
                        'WHAT SHALL WE CALL THIS UNIT TYPE?', 'name-heading'),
             paint.element('name-field', 'field', 'Name', paint.bounds(image, (177, 364, 846, 399), {special.OUTLINE}),
                           'painted-frame', 'name-dialog', focused=True),
             dome.glyph(image, vision, 'name-label', (180, 370, 230, 391), mark, 'NAME:', 'name-field')]
    selected = paint.bounds(image, (229, 369, 843, 392), {names.FIELD_SELECTION})
    label, ink = prior.fusion.COMPONENT.read_ink(image, selected, special.BLACK, ocr)
    if label not in vision.spec['working_preview_titles'] or ink is None:
        raise VisionError(f'Original name editor default name is not within the measured scope: {label}')
    items.extend((paint.element('name-selection', 'text-selection', label, selected, 'painted-selection', 'name-field', selected=True),
                  paint.element('default-name', 'text', label, ink, 'glyph-pixels', 'name-selection')))
    items.extend(names.sea.painted_button(image, ocr, 'name-ok', (179, 409, 510, 432), 'name-dialog'))
    items.extend(names.sea.painted_button(image, ocr, 'name-cancel', (512, 409, 842, 432), 'name-dialog'))
    return items, {'name_editor': {'value': label, 'selected_default': True}}


def current_draft(driver, reactor, prior_shape, names_allowed):
    time.sleep(.65)
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline:
        with closing(original.NativeMemory(driver)) as memory:
            if memory.image_word(stock.MODAL_STATE, signed=True) == 1:
                value = stock.read_draft(memory, 1)
                if value['reactor_id'] == reactor:
                    require({k: v for k, v in value.items() if k != 'custom_name'} ==
                            {**{k: v for k, v in prior_shape.items() if k != 'custom_name'}, 'reactor_id': reactor},
                            'Original Reactor selection changed a different native draft component')
                    require(value['custom_name'] in names_allowed, 'Original draft name differs from the measured case inputs')
                    return value
        time.sleep(.25)
    raise ProtocolError('Original named Reactor draft did not settle')


def named_roster(image, vision, items, fields):
    cell, = (row for row in fields['roster'] if row['id'] == 'roster-3')
    face, = (item for item in items if item['id'] == cell['id'])
    l, t, r, _ = face['bounds']
    label, ink = prior.fusion.COMPONENT.read_ink(image, (l + 3, t + 2, r - 2, t + 15),
                                                 prior.nested.ROSTER_GLYPH, vision.vision)
    if label != '11. ASTER':
        raise VisionError(f'Original reopened Aster roster label differs: {label}')
    cell['label'] = face['label'] = label
    glyph, = (item for item in items if item['id'] == 'roster-3-label')
    glyph.update(label=label, bounds=ink)


def named_card(driver, vision, identity, draft, status, *, reopened=False):
    def measure(image, state):
        level = state['reactor_id']
        reactor = 'QUANTUM CHAMBER' if level == 3 else 'FUSION REACTOR'
        spec = {'name': state['custom_name'].upper(), 'status': status, 'cost': 48 if level == 3 else 32,
                'reactor': reactor, 'draft': False}
        items, fields = prior.workshop(driver, image, vision, state, spec)
        if level == 3:
            fields['preview_readouts'] = working.preview_readouts(image, vision, level)
        else:
            ink = stock.WORKSHOP_TEXT
            elements = [dome.glyph(image, vision, 'land-movement', (248, 246, 344, 259), ink, 'LAND 1', 'chassis'),
                        dome.glyph(image, vision, 'data-reactor', (371, 328, 430, 344), ink, 'R:2', 'workshop', alternate='R: 2'),
                        dome.glyph(image, vision, 'stats-summary', (412, 421, 611, 443), ink, '1-1T-1*2 TRANCE', 'workshop')]
            fields['preview_readouts'] = {'land_movement': 1, 'data_reactor': 'R:2', 'stats_summary': '1-1T-1*2 TRANCE',
                                          'locations': prior.prior.location_set(elements)}
        if reopened:
            named_roster(image, vision, items, fields)
        return items, fields
    return vision.read_point(driver, identity, 1, measure, draft)


def offer(image, vision, focus):
    title = 'PRODUCTION CHIEF'
    panel_color = {(49, 78, 44)}
    items = [paint.element('prompt-title-panel', 'panel', title, paint.bounds(image, (176, 294, 847, 320), panel_color),
                           'painted-frame'),
             dome.glyph(image, vision, 'prompt-title', (395, 297, 627, 315), paint.BLUE, title, 'prompt-title-panel'),
             paint.element('prompt-body-panel', 'panel', 'Production upgrade decision',
                           paint.bounds(image, (176, 321, 847, 446), panel_color), 'painted-frame')]
    read_ink = prior.fusion.COMPONENT.read_ink
    lines = ('SHALL I UPGRADE ALL FUTURE TRANCE SCOUT INFANTRY (1-1T-1 TRANCE) PRODUCTION TO THE ASTER SCOUT',
             '(1-1T-1*2 TRANCE) MODEL AT NO COST?')
    for i, (text, area) in enumerate(zip(lines, ((180, 325, 840, 345), (180, 346, 840, 365)), strict=True), 1):
        label, box = read_ink(image, area, paint.BLUE, vision.vision)
        if label.replace(' | ', ' I ').replace('}', ')') != text:
            raise VisionError(f'Original named Fusion production offer differs: {label}')
        items.append(paint.element(f'prompt-line-{i}', 'text', text, box, 'glyph-pixels', 'prompt-body-panel'))
    for identity, caption, y in (('yes', 'YES.', 376), ('no', 'NO.', 398), ('yes-all', 'YES TO ALL.', 420)):
        selected = image.getpixel((800, y + 9)) in paint.SELECTED_FILL
        if selected != (focus == identity):
            raise VisionError('Original named Fusion production offer focus differs')
        colors = paint.SELECTED_FILL if selected else {(103, 91, 181), (28, 80, 99)}
        box = paint.bounds(image, (178, y, 843, y + 20), colors)
        label, ink = read_ink(image, (183, y + 2, 300, y + 18), paint.BLACK, vision.vision)
        if label != caption and (identity, label) != ('yes', 'YOS.'):
            raise VisionError(f'Original named Fusion production offer choice differs: {label}')
        items.extend((paint.element(identity, 'option', caption, box, 'painted-control', 'prompt-body-panel', selected=selected),
                      paint.element(f'{identity}-label', 'text', caption, ink, 'glyph-pixels', identity)))
    items.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 450, 843, 470), (485, 453, 535, 469)))
    return items, {'production_offer': {'old_design': OLD_SLOT, 'target_design': NEW_SLOT, 'energy_quote': 0, 'focus': focus}}


def apply_branch(driver, vision, changed, map_view):
    origin, sealed = vision.origin, vision.sealed
    registry = origin['prototype_registry']

    def expect_registry(old_changes):
        recipes = sorted([*({**row, **old_changes} if row['slot'] == OLD_SLOT else row for row in registry), NEW_RECIPE],
                         key=lambda row: row['slot'])
        vision.origin = {**origin, 'prototype_registry': recipes}
        vision.sealed = {**sealed, 'prototype_registry': recipes}

    def record_registry(row):
        row['trance_recipes'] = [recipe for recipe in vision.worlds[row['id']]['prototype_registry']
                                if recipe['slot'] in (OLD_SLOT, NEW_SLOT)]
        return row

    prior.attach_click(driver, changed, 'apply')
    expect_registry({'obsolete': 2})
    default = record_registry(vision.read_point(driver, 'named-apply-offer', 2, lambda im, _: offer(im, vision, 'yes'), changed['draft']))
    prior.attach_click(driver, default, 'no', [222, 408])
    no = record_registry(vision.read_point(driver, 'named-apply-no-focused', 2, lambda im, _: offer(im, vision, 'no'), changed['draft']))
    prior.attach_click(driver, no, 'ok', [511, 460])
    expect_registry({'obsolete': 0, 'flags': 13})
    examining = 'EXAMINING PREVIOUS DESIGN'
    post = record_registry(named_card(driver, vision, 'named-apply-no-confirmed', changed['draft'], examining))
    prior.attach_click(driver, post, 'done')
    closed = record_registry(vision.read_point(driver, 'named-apply-workshop-done', 0, map_view))
    prior.attach_key(driver, closed, 'design-workshop', 'u')

    def roster(image, draft):
        items, fields = prior.workshop(driver, image, vision, draft,
                                       {**working.DEFAULT, 'status': 'DESIGNING NEW UNIT (SLOT #12)'})
        named_roster(image, vision, items, fields)
        return items, fields

    reopened = record_registry(vision.read_point(driver, 'named-apply-workshop-reopened', 1, roster,
                                                  {**working.INITIAL, 'slot': 75}))
    prior.attach_click(driver, reopened, 'roster-3')
    record_registry(named_card(driver, vision, 'named-apply-design-reopened', changed['draft'], examining, reopened=True))
    return 'named-apply-design-reopened'


def route(driver, vision, baseline, spec):
    def map_view(image, _):
        return pair.map_view(driver, vision, image)

    def card(name, draft, details, readouts=False, variant=False):
        def measure(image, observed):
            if variant:
                label, box = prior.fusion.COMPONENT.read_ink(image, (369, 204, 655, 226), stock.WORKSHOP_TEXT, vision.vision)
                if label not in spec['working_preview_titles']:
                    raise VisionError(f'Original accepted Quantum working title differs: {label}')
                items, fields = prior.workshop(driver, image, vision, observed, {**details, 'name': label})
                items = [element for element in items if element['id'] != 'preview-name']
                del fields['preview']['name']
                fields['preview']['title_varies_between_captures'] = True
                campaign.write_json(vision.path / f'{name}-title.private.json', {'title': label, 'bounds': box, 'size': working.SIZE})
            else:
                items, fields = prior.workshop(driver, image, vision, observed, details)
            if readouts:
                fields['preview_readouts'] = working.preview_readouts(image, vision, observed['reactor_id'])
            return items, fields
        return vision.read_point(driver, name, 1, measure, draft)

    def select_trance(row):
        identity, = [item['id'] for item in row['roster'] if item['label'] == '9. TRANCE']
        prior.attach_click(driver, row, identity)

    loaded = vision.read_point(driver, 'loaded-map', 0, map_view)
    prior.attach_key(driver, loaded, 'design-workshop', 'u')
    start = card('workshop-default-draft', working.INITIAL, working.DEFAULT)
    select_trance(start)
    fission = card('fission-trance', working.FISSION, working.TRANCE, True)
    prior.attach_click(driver, fission, 'reactor')
    picker = vision.read_point(driver, 'fission-picker', 2, lambda im, observed: prior.picker(im, vision.vision, observed), working.FISSION)
    prior.attach_click(driver, picker, 'reactor-3')
    original_quantum = card('quantum-working-draft', working.QUANTUM, working.WORKING, True, True)
    for observed, expected in zip((loaded, start, fission, picker, original_quantum), baseline['trace'][:5], strict=True):
        require({k: observed[k] for k in expected if k != 'input'} == {k: v for k, v in expected.items() if k != 'input'},
                'Original named route changed the accepted Quantum draft prefix')
    prior.attach_click(driver, original_quantum, 'rename')
    name = spec['custom_name']
    editor = vision.read_point(driver, 'reactor-name-edit-opened', 2, lambda im, _: naming(im, vision), working.QUANTUM)
    subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '65', '--', name], env=driver.env,
                   stderr=driver.log, check=True, timeout=14)
    editor['input'] = {'control': 'name-field', 'kind': 'type', 'text': name}
    typed = vision.read_point(driver, 'reactor-name-typed', 2, lambda im, _: naming(im, vision, name), working.QUANTUM)
    prior.attach_click(driver, typed, 'name-ok')
    named = current_draft(driver, 3, working.QUANTUM, {name, name.upper()})
    confirmed = named_card(driver, vision, 'named-quantum-draft', named, 'NEW DESIGN BASED ON OLD')
    prior.attach_click(driver, confirmed, 'reactor')
    component = vision.read_point(driver, 'named-reactor-picker', 2, lambda im, observed: prior.picker(im, vision.vision, observed), named)
    fusion, = [row for row in component['reactor_options'] if row['reactor_id'] == spec['second_reactor_id']]
    require(fusion['label'] == 'FUSION REACTOR' and fusion['available'] and not fusion['selected'],
            'Original Fusion Reactor is unavailable on the named working draft')
    prior.attach_click(driver, component, 'reactor-2')
    second = current_draft(driver, 2, named, {name})
    changed = named_card(driver, vision, 'fusion-after-named-quantum', second, 'DESIGNING NEW UNIT (SLOT #11)')
    if spec['terminal_action'] == 'apply-no':
        return apply_branch(driver, vision, changed, map_view)
    prior.attach_click(driver, changed, 'cancel')
    away = vision.read_point(driver, 'named-draft-cancelled', 0, map_view)
    prior.attach_key(driver, away, 'design-workshop', 'u')
    reopened = card('named-draft-workshop-reopened', working.INITIAL, working.DEFAULT)
    select_trance(reopened)
    restored = card('named-draft-fission-reopened', working.FISSION, working.TRANCE, True)
    prior.attach_click(driver, restored, 'cancel')
    vision.read_point(driver, 'named-draft-final-map', 0, map_view)
    return 'named-draft-final-map'


def capture(args, spec, directory):
    source_spec, baseline = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197], 'working_preview_titles': spec['working_preview_titles']}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == baseline['load'] and isolation == baseline['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        try:
            final = route(driver, vision, baseline, spec)
        except (ProtocolError, VisionError):
            driver.snapshot(directory / 'stopped.png')
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            campaign.write_json(directory / 'stopped-world.private.json', world)
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        start = vision.worlds['loaded-map']['prototype_registry']
        end = vision.worlds[final]['prototype_registry']
        require(all(entry['slot'] != NEW_SLOT for entry in start), 'Original source unexpectedly contains the authored design')
        if spec['terminal_action'] == 'cancel':
            require(start == end and len({row['native_world_sha256'] for row in vision.trace}) == 1,
                    'Original Cancel left a committed registry or world change')
            result = {'working_draft_slot_remained_unregistered': NEW_SLOT}
        else:
            recipe, = (row for row in end if row['slot'] == NEW_SLOT)
            require(recipe == NEW_RECIPE, 'Original registered named design differs after Done and reopen')
            result = {'registered_named_recipe': recipe}
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace,
                  'replayed_checkpoints': [row['id'] for row in baseline['trace'][:5]],
                  'registered_recipes': prior.source_recipes(vision.worlds[final]), **result}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 named Reactor draft case')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original named Reactor artifacts require owner-only permissions')
    before = fingerprint()
    metadata, outputs = None, []
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        source, output = capture(args, case['input'], directory)
        require(metadata is None or metadata == source, 'Original cancel and Apply loaded different source or runtime pins')
        metadata = source
        require(fingerprint() == before, 'Original named Reactor source changed during capture')
        outputs.append({'id': case['id'], 'status': 'ok', 'output': output})
    write_response(dict(metadata, adapter_sha256=before, contract=request['cases'][0]['algorithm']), outputs)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 named Reactor capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
