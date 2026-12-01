#!/usr/bin/env python3
"""Measure original TRACE980 Probability Sheath Apply and Oak production."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import t980_tachyon_field_original as source
from state_trace import t980_probability_rover_apply_contract as contract
from ui import datalinks_locations_original as links
from ui import transcendence_projects_original as payments
from ui.vision import VisionError

CASES = contract.CASES
REFERENCE = SOURCE.with_name('observations') / 'smacx-gog-2.0-t980-tachyon-field.json'
original, prior, campaign = source.original, source.prior, source.campaign
oracle, orbital, rover, aero = source.oracle, source.orbital, source.rover, source.aero
paint, rocky = source.paint, source.rocky


def fingerprint():
    digest = sha256(source.fingerprint().encode())
    for file in (SOURCE, CASES, REFERENCE, *(Path(m.__file__) for m in (links, payments, contract))):
        digest.update(file.read_bytes())
    return digest.hexdigest()


def read_reference(fixture):
    if sha256(REFERENCE.read_bytes()).hexdigest() != fixture['draft_reference_sha256']:
        raise ProtocolError('Original Probability Sheath draft reference differs')
    reference = read_json(REFERENCE)
    if reference['repeat'] != 2:
        raise ProtocolError('Original Probability Sheath draft reference was not repeated')
    row, = reference['observations']
    return {p['id']: p for p in row['output']['trace']}


def match_prefix(point, reference):
    expected = reference[point['id']]
    keys = ('workshop_draft', 'draft_armor', 'workshop_preview', 'locations', 'world_sha256')
    if any(point[k] != expected[k] for k in keys):
        raise ProtocolError(f"Original {point['id']} differs from the accepted draft reference")


def full_world(trace, point):
    return read_json(trace.path / f"{point['id']}.private.json")['state']


def prototype_delta(earlier, later):
    a, b = [{row['slot']: row for row in world['prototype_registry']} for world in (earlier, later)]
    return {'added': [b[key] for key in sorted(b.keys() - a.keys())],
            'removed': [a[key] for key in sorted(a.keys() - b.keys())],
            'changed': [{'before': a[key], 'after': b[key]} for key in sorted(a.keys() & b.keys()) if a[key] != b[key]]}


def text_within_mapping(memory, address):
    # A legitimate C string near a writable mapping boundary can be shorter than the common 128-byte read.
    ceiling = next((end for start, end, flags in memory.mappings if start <= address < end and 'rw' in flags), None)
    if ceiling is None:
        raise ProtocolError('Original production label is outside owned writable mappings')
    content = memory.read(address, min(ceiling - address, 128))
    if b'\0' not in content:
        raise ProtocolError('Original production label did not terminate in its mapped range')
    return source.design.read_name(content)


def picker_rows(memory, address, count):
    head, _, length = struct.unpack('<IIi', memory.read(address + 8, 12))
    if length != count:
        raise VisionError('Original late picker list is still preparing its options')
    result, seen = [], set()
    for _ in range(count):
        if not head or head in seen:
            raise ProtocolError('Original late production list ended early')
        seen.add(head)
        identity, data, head = struct.unpack('<iII', memory.read(head + 4, 12))
        name = text_within_mapping(memory, memory.word(data + 4))
        result.append((identity, name))
    return result


def production_picker(driver, image, trace, base_slot, focus=None):
    picker, widgets = aero.picker, aero.city.widgets
    with closing(original.NativeMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW) or
                not memory.word(root + widgets.WIN_VISIBLE) & 1):
            raise VisionError('Original Oak production picker is still opening')
        owner, base, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        columns, rows, count, width, height, _, _, capacity = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        expected_base = memory.address(rover.production.BASE_TABLE + base_slot * rover.production.BASE_STRIDE)
        if (owner, base, columns, rows, width, height, capacity) != (1, expected_base, 5, 4, 135, 108, 20):
            raise ProtocolError('Original Oak picker window or grid registration differs')
        if not 0 <= selected < count <= 128 or not 0 <= first < count:
            raise VisionError('Original Oak picker indices are still preparing')
        lists = [picker_rows(memory, root + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
    options = [{'native_id': identity, 'label': label, 'details': [line1, line2]}
               for (identity, label), (_, line1), (_, line2) in zip(*lists, strict=True)]
    if focus is not None and options[selected]['native_id'] != focus:
        raise VisionError('Original new design is not focused')
    items = []
    for index, option in enumerate(options[first:first + capacity], first):
        area = aero.city.naval.native_cell_region(index - first)
        x, y, right, _ = area
        identity = f'option-{index}'
        focused = image.getpixel((x + 5, y + 2)) == picker.FOCUS_COLOR
        if focused != (index == selected):
            raise VisionError('Original Oak production paint and native focus disagree')
        label = option['label']
        label_area = (x + 3, y + 4, right - 2, y + 33)
        title_palette = picker.TITLE_COLORS | {(218, 134, 119)}
        if option['native_id'] == 72:
            colors = [color for color in title_palette if color in image.crop(label_area).getdata()]
            painted = [paint.text(image, label_area, color, trace.vision) for color in colors]
            if 'SHARD ROVER' not in painted:
                raise VisionError(f'Original new design title is not verified: {painted}')
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['native_id'], selected=focused),
                      paint.element(identity + '-label', 'text', label, paint.bounds(image, label_area, title_palette),
                                    'glyph-pixels', identity)))
        for i, caption in enumerate(option['details'], 1):
            if caption:
                top, bottom = ((y + 81, y + 94), (y + 94, y + 105))[i - 1]
                box = paint.bounds(image, (x + 2, top, right - 2, bottom), {picker.DETAIL_COLOR})
                items.append(paint.element(f'{identity}-detail-{i}', 'text', caption, box, 'glyph-pixels', identity))
        if focused:
            items.append(paint.element(identity + '-focus', 'selection-highlight', label,
                                       paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', identity))
    for identity, area in picker.FOOTER:
        x, y, right, bottom = area
        items.extend(aero.city.control(image, trace, identity, identity.upper(), area, (x + 5, y + 3, right - 5, bottom - 2)))
    return items, {'catalogue': {'options': options, 'selected_index': selected, 'first_index': first, 'visible_capacity': capacity}}


def applied_view(driver, trace, image):
    items, details = source.design_surface(driver, trace, image)
    items.append(prior.glyph(image, trace, 'prototype-quote', (420, 242, 610, 258), (255, 0, 0),
                             'PROTOTYPE COST: 120!'))
    details['prototype_quote_minerals'] = 120
    return items, details


def quote_view(image, trace, focus):
    items = [prior.glyph(image, trace, 'hurry-title', (394, 306, 634, 329), paint.BLUE, 'OPERATIONS DIRECTOR')]
    body = ((209, 336, 824, 357), (209, 357, 824, 379))
    first, second = (paint.text(image, box, paint.BLUE, trace.vision) for box in body)
    match = re.fullmatch(r'RESPLENDENT OAK CAN COMPLETE SHARD ROVER RAPIDLY AT AN ENERGY COST OF (\d+)\. WE HAVE', first)
    reserve = re.fullmatch(r'(\d+) ENERGY CREDITS IN RESERVE\.', second)
    if not match or not reserve or int(reserve[1]) != 0 or int(match[1]) == 0:
        raise VisionError('Original zero-reserve quote does not name the active Oak design')
    for index, (area, text) in enumerate(zip(body, (first, second), strict=True), 1):
        items.append(paint.element(f'hurry-line-{index}', 'text', text, paint.bounds(image, area, {paint.BLUE}),
                                   'glyph-pixels'))
    controls = links.color_bands(image, (208, 383, 814, 464), paint.spatial.CONTROL_FILL, minimum_width=390)
    if len(controls) != 3:
        raise VisionError(f'Original shortage quote controls are still settling: {controls}')
    for (identity, title), face in zip((('never-mind', 'NEVER MIND.'), ('partial', 'MAKE PARTIAL PAYMENT.'), ('ok', 'OK')),
                                       controls, strict=True):
        x, y, right, bottom = face
        selected = image.getpixel((right - 16, y + 6)) in paint.SELECTED_FILL
        if identity != 'ok' and selected != (identity == focus):
            raise VisionError('Original zero-reserve Hurry focus differs')
        area = (480, y+2, 544, bottom-2) if identity == 'ok' else (x+3, y+2, right-8, bottom-2)
        flags = {} if identity == 'ok' else {'selected': selected}
        items.extend(aero.city.control(image, trace, identity, title, face, area, **flags))
    return items, {'quote': {'cost': int(match[1]), 'reserve': int(reserve[1])}, 'quote_focus': focus,
                   'quote_options': ['never-mind', 'partial']}


def partial_view(image, trace):
    measured = payments.payment_amount(image, trace.vision, 0, 0, True)
    return measured['elements'], {'payment_range': measured['range'], 'payment_value': measured['value']}


def verify_unchanged_underlying_world(trace, start, applied, before, queued, target):
    expected = aero.canonical_world(start)
    expected['prototype_registry'] = sorted([*expected['prototype_registry'], target], key=lambda row: row['slot'])
    if expected != aero.canonical_world(full_world(trace, applied)):
        raise ProtocolError('Original Apply changed other native data beyond adding the design')
    expected = aero.canonical_world(full_world(trace, before))
    base, = (row for row in expected['native']['bases'] if row['runtime_id'] == before['city']['native_slot'])
    queue, = (row for row in expected['queues'] if row['base_slot'] == before['city']['native_slot'])
    base['project_id'] = queue['project'] = target['slot']
    if expected != aero.canonical_world(full_world(trace, queued)):
        raise ProtocolError('Original Oak confirmation changed other native records beyond the active project')
    first = read_json(trace.path / f"{before['id']}.facilities.private.json")
    later = read_json(trace.path / f"{queued['id']}.facilities.private.json")
    oak, = (row for row in first['city_energy'] if row['native_slot'] == before['city']['native_slot'])
    if oak['economy_total'] != 6:
        raise ProtocolError('Original Oak begins with a different stored economy readout')
    oak['economy_total'] = 5
    if first != later:
        raise ProtocolError('Original Oak queue changed more than the observed stored economy field across the energy census')


def run_route(driver, trace, fixture):
    reference = read_reference(fixture)
    point = trace.ready_map(driver, 'MY3081', 3081)
    if point['world_sha256'] != reference['MY3081']['world_sha256']:
        raise ProtocolError('Original loaded world does not match the previous source')
    start = full_world(trace, point)
    source.key(driver, point, 'u')
    opened = trace.measured(driver, 'workshop-open', lambda im: source.design_surface(driver, trace, im))
    match_prefix(opened, reference)
    oracle.click_center(driver, opened, 'armor')
    picker = trace.measured(driver, 'workshop-armor-picker', lambda im: source.design_surface(driver, trace, im, True))
    match_prefix(picker, reference)
    oracle.click_center(driver, picker, 'cell-1-0')
    draft = trace.measured(driver, 'workshop-armor-draft', lambda im: source.design_surface(driver, trace, im))
    match_prefix(draft, reference)
    oracle.click_center(driver, draft, 'apply')
    applied = trace.measured(driver, 'workshop-after-apply', lambda im: applied_view(driver, trace, im))
    after = full_world(trace, applied)
    delta = prototype_delta(start, after)
    applied['registry_delta'] = delta
    if not delta['added']:
        return 'apply-returned-no-new-native-design'
    if len(delta['added']) != 1:
        raise ProtocolError('Original Apply added multiple registry rows at the bounded stage')
    target, = delta['added']
    want = draft['workshop_draft']
    if (target['slot'], target['chassis'], target['weapon'], target['armor'], target['reactor'], target['abilities']) != (
            want['slot'], want['chassis_id'], want['weapon_id'], want['armor_id'], want['reactor_id'], want['ability_flags']):
        raise ProtocolError('Original registry addition does not bind to the applied draft')
    oracle.click_center(driver, applied, 'done')
    point = trace.ready_map(driver, 'workshop-returned-map', 3081, world_map=True)
    before = trace.show_oak(driver, point, 'oak-before-change', True)
    orbital.pointer(driver, before, 'change', (187, 724))
    slot = fixture['city']['native_slot']

    def catalogue(image, target_focus=None):
        items, state = production_picker(driver, image, trace, slot, target_focus)
        rows = state['catalogue']['options']
        matching = [i for i, row in enumerate(rows) if row['native_id'] == target['slot']]
        state['applied_design_indices'] = matching
        return items, state

    opening = trace.measured(driver, 'oak-picker', catalogue)
    if not opening['applied_design_indices']:
        return 'design-applied-and-not-offered-at-oak'
    index, = opening['applied_design_indices']
    if not any(row['id'] == f'option-{index}' for row in opening['locations']['elements']):
        source.key(driver, opening, 'Home')

        def first_page(image):
            items, state = catalogue(image)
            if state['catalogue']['first_index'] != 0:
                raise VisionError('Original Oak Home is still changing the active page')
            return items, state
        opening = trace.measured(driver, 'oak-picker-home', first_page)
    if not any(row['id'] == f'option-{index}' for row in opening['locations']['elements']):
        return 'design-applied-off-page'
    oracle.click_center(driver, opening, f'option-{index}')
    focused = trace.measured(driver, 'oak-applied-design-focused', lambda im: catalogue(im, target['slot']))

    def queued_view(image):
        items, extra = rocky.view(image, trace, True)
        items.append(prior.glyph(image, trace, 'active-design', (10, 636, 136, 655), (53, 61, 115),
                                 'SHARD ROVER', parent='production-pane'))
        return items, extra

    oracle.click_center(driver, focused, 'ok')
    queued = trace.measured(driver, 'oak-applied-design-queued', queued_view)
    if (queued['city']['project'], queued['city']['minerals'], queued['faction_credits']['player:1']) != (
            target['slot'], before['city']['minerals'], 0):
        raise ProtocolError('Original Oak queue confirmation or zero reserve differs')
    verify_unchanged_underlying_world(trace, start, applied, before, queued, target)
    oracle.click_center(driver, queued, 'hurry')
    quote = trace.measured(driver, 'oak-hurry-prompt', lambda im: quote_view(im, trace, 'never-mind'))
    oracle.click_center(driver, quote, 'partial')
    focused = trace.measured(driver, 'oak-hurry-partial-focus', lambda im: quote_view(im, trace, 'partial'))
    oracle.click_center(driver, focused, 'ok')
    partial = trace.measured(driver, 'oak-hurry-partial-result', lambda im: partial_view(im, trace))
    oracle.click_center(driver, partial, 'cancel')
    returned = trace.measured(driver, 'oak-hurry-canceled', queued_view)
    if (returned['modal'] != 0 or returned['world_sha256'] != queued['world_sha256'] or
            returned['city'] != queued['city'] or returned['faction_credits'] != queued['faction_credits']):
        raise ProtocolError('Original zero-only payment Cancel changed the sampled world')
    return 'design-queued-and-zero-partial-canceled'


def capture(args, fixture, folder):
    save, session, witness = source.sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = oracle.Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE980 runtime differs from its sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE980 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != witness['native']:
            raise ProtocolError('Original TRACE980 restored a different native world')
        end = run_route(driver, trace, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    if args.inputs.stat().st_mode & 0o077 or (not args.pilot and load_request() != probe_request(suite)):
        raise ProtocolError('Original TRACE980 Apply requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE980 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE980 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE980 Probability Sheath Apply: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE980 Apply reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'],
                    draft_reference_sha256=case['input']['draft_reference_sha256'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
