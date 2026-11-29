#!/usr/bin/env python3
"""Observe original compact Politics choices and next-turn activation."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_workshop_viewport_original as map_paint
from ui import crossfire_social_viewport_original as compact
from ui import workshop_tooltips_original as tips


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-social-politics-viewport.json'
LARGE = UI.parent / 'state_trace/observations/smacx-gog-2.0-social-politics-activation.json'
SOCIAL, SETUP, PAINT = compact.SOCIAL, compact.SETUP, compact.PAINT
RATINGS = (
    (0, 2, 0, 0, -1, -1, 0, 1, 0, 0, 0),
    (0, 0, 2, 0, -1, 1, 0, 1, 0, 0, 0),
)
POLICIES = (('FRONTIER', 'POLICE STATE'), ('SIMPLE',), ('SURVIVAL',), ('NONE',))
FILLS = {False: {(28, 80, 99), (103, 91, 181)}, True: {(104, 140, 196), (120, 164, 212)}}


def policy_grid(image, vision, selected_models, tooltip):
    grid = []
    for row, (name, options) in enumerate(zip((pair[0] for pair in PAINT.POLICIES), POLICIES, strict=True)):
        top = 37 + row * 73
        cells = []
        for slot in range(4):
            left = 25 + slot * 148
            region = (left, top + 24, left + 149, top + 47)
            color = image.getpixel((left + 9, top + 31))
            selected = color in FILLS[True]
            enabled = selected or color in FILLS[False]
            if selected != (selected_models[row] == slot) or enabled != (slot < len(options)):
                raise SETUP.VisionError('Original compact policy plate does not match native selection')
            tile = None
            colors = PAINT.FRAME
            if enabled:
                colors = colors | FILLS[selected]
                tile = SETUP.text(image, vision, (left + 5, top + 27, left + 145, top + 43),
                                  {PAINT.DARK}, options[slot])
                tile.update(plate_bounds=PAINT.bounds(image, region, FILLS[selected]), selected=selected)
            cells.append({'slot': slot, 'enabled': enabled, 'selected': selected,
                          'option_bounds': PAINT.bounds(image, region, colors),
                          'modifier_frame': PAINT.bounds(image, (left, top + 47, left + 149, top + 69), PAINT.FRAME),
                          'modifier_glyphs': PAINT.bands(image, (left + 4, top + 49, left + 145, top + 67),
                                                         PAINT.ICON | PAINT.FILL[0] | PAINT.LOCK_CHECKED),
                          'option': tile})
        heading_box = (247, top + 3, 402, top + 22)
        occluded = tooltip is not None and tips.overlaps(tooltip, heading_box)
        heading = None if occluded else SETUP.text(image, vision, heading_box, {PAINT.TEAL}, name)
        grid.append({'policy': name, 'heading': heading, 'heading_occluded': occluded,
                     'frame': PAINT.bounds(image, (23, top, 622, top + 71), PAINT.FRAME), 'cells': cells})
    return grid


def society(image, vision, draft_ratings, current_ratings):
    rows = []
    # The painted society omits the native Talent slot.
    native_indexes = (0, 1, 2, 4, 5, 6, 7, 8, 9, 10)
    for index, ((name, _), native_index) in enumerate(zip(compact.RATINGS, native_indexes, strict=True)):
        top = 61 + 22 * index
        value = draft_ratings[native_index]
        change = value - current_ratings[native_index]
        color = (0, 255, 0) if change > 0 else (255, 0, 0) if change < 0 else PAINT.DARK
        rows.append({
            'label': SETUP.text(image, vision, (661, top + 2, 743, top + 20), {PAINT.DARK}, name),
            'value': dict(SETUP.text(image, vision, (746, top + 2, 770, top + 20), {color},
                                     f'{value:+d}' if value else '0'), color=list(color)),
            'icon': PAINT.bounds(image, (632, top + 1, 660, top + 21), PAINT.ICON),
            'plate': PAINT.bounds(image, (625, top, 772, top + 23), compact.prefs.spatial.CONTROL_FILL),
        })
    return {'heading': SETUP.text(image, vision, (648, 41, 755, 59), {PAINT.TEAL}, 'SOCIETY'),
            'frame': PAINT.bounds(image, (622, 36, 773, 284), PAINT.FRAME), 'ratings': rows}


def panel(image, vision, draft, current_ratings, baseline, action):
    footer = [PAINT.button(image, vision, face, ink, label) for label, face, ink in (
        ('OK', (149, 345, 318, 373), (214, 348, 257, 368)),
        ('RESET', (318, 345, 482, 373), (366, 348, 433, 368)),
        ('CANCEL', (482, 345, 645, 373), (529, 348, 604, 368)),
    )]
    frames = [frame for frame in tips.tooltip_frames(image, baseline) if frame[1] < 80] if baseline else []
    if len(frames) > 1 or (action == 'police-state' and not frames):
        raise SETUP.VisionError('Original Politics explanatory tooltip has not settled')
    tooltip = frames[0] if frames else None
    elements = tips.tooltip_elements(image, vision, tooltip, {}, 'politics-options') if tooltip else []
    for element in elements:
        element['text_sha256'] = sha256(element.pop('label').encode('ascii')).hexdigest()
    return {'panel_frame': PAINT.bounds(image, (18, 33, 781, 337), {(73, 108, 61)}),
            'footer': footer, 'tooltip': elements, 'policies': policy_grid(image, vision, draft['models'], tooltip),
            'society': society(image, vision, draft['ratings'], current_ratings),
            'allocations': compact.layout.read_allocations(image, vision),
            'lower_panel': compact.layout.lower_panel(image, vision)}


def observe(driver, image, vision, step, opening_world, opening_allocations, baseline):
    opened, draft, factions = SOCIAL.read_social(driver)
    world = compact.prefs.original.native(driver)
    model, pending, current = step.get('draft'), step['pending'], step['current']
    gaian = factions['1']
    if (opened != (model is not None) or world['turn'] != step['turn']
            or gaian['energy'] != 110 + step['turn'] or gaian['models'] != [current, 0, 0, 0]
            or gaian['pending_models'] != [pending, 0, 0, 0] or gaian['upheaval_cost_paid'] != 0
            or gaian['ratings'] != list(RATINGS[current]) or gaian['pending_ratings'] != list(RATINGS[pending])):
        raise SETUP.VisionError('Original compact Politics state has not settled')
    current_allocations = compact.allocation.allocations(driver)
    if current_allocations['1'] != opening_allocations['1']:
        raise ProtocolError(f"Original compact Politics changed human allocations at {step['id']}")
    if step['turn'] == 1 and (current_allocations != opening_allocations or world != opening_world):
        raise ProtocolError(f"Original compact Politics changed the first-year world at {step['id']}")
    state = {'id': step['id'], 'world': world, 'allocations': current_allocations, 'factions': factions, 'draft': draft}
    if model is None:
        return dict(state, paint=map_paint.read_map(image, vision, 2100 + step['turn']))
    if draft != {'models': [model, 0, 0, 0], 'ratings': list(RATINGS[model])}:
        raise SETUP.VisionError('Original compact Politics draft has not settled')
    tree = compact.registry.read_trees(driver)
    for node in [*tree['widgets'], *tree['allocation_widgets'], tree['allocation_owner']]:
        node['native_client_bounds'] = node.pop('viewport_bounds')
    if step['view'] == 'tour':
        return dict(state, registration=tree, paint=compact.read_panel(image, vision, step, tree['allocation_locks']))
    if tree['selected_policies'][0] != ('frontier', 'police-state')[model]:
        raise SETUP.VisionError('Original compact Politics selection field has not settled')
    return dict(state, registration=tree,
                paint=panel(image, vision, draft, gaian['ratings'], baseline, step.get('action')))


def perform(driver, name, previous):
    if name in ('e', 'h'):
        compact.prefs.original.base.raw_key(driver, name)
        return
    if name == 'continue':
        bounds, = (item['bounds'] for item in previous['paint']['elements'] if item['id'] == 'tour-continue')
    elif name == 'police-state':
        bounds = previous['paint']['policies'][0]['cells'][1]['option']['plate_bounds']
    else:
        bounds, = (item['plate_bounds'] for item in previous['paint']['footer'] if item['label'] == name.upper())
    SETUP.click(driver, bounds)
    compact.layout.controls.action(driver, ['move', 19, 19])


def capture(args, step_case, folder):
    spec = step_case['input']
    if spec['viewport'] != list(SETUP.SIZE):
        raise ProtocolError('Expected a physical original compact Politics viewport')
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(compact.prefs.sink.private_sink(folder))
        driver = compact.SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = compact.prefs.sink.SINK
        vision = compact.prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = compact.SMALL.device(driver)
        sources = SOCIAL.prepare_game(driver, spec['profile'])
        original = read_json(LARGE)
        if sources != original['reference']['sources']:
            raise ProtocolError('Original compact Politics source does not match the verified large route')
        compact.SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        opening = compact.prefs.original.native(driver)
        human, = [row for row in opening['players'] if row['is_human']]
        if (human['id'], human['owned_tech_ids'], opening['turn']) != (1, [43], 1):
            raise ProtocolError('Original compact Politics source did not yield the declared technology')
        allocations = compact.allocation.allocations(driver)
        trace = []
        baseline = None
        for step in spec['steps']:
            if action := step.get('action'):
                perform(driver, action, trace[-1])
            frame = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, opening, allocations, baseline)))
            if step['id'] == 'social':
                with vision.Image.open(frame) as shot:
                    baseline = shot.convert('RGB')
        if compact.SMALL.device(driver) != desktop:
            raise ProtocolError('Original compact Politics changed the display')
        fingerprint = sha256(LARGE.read_bytes()).hexdigest()
        source = dict(driver.metadata, sources=sources, activation_reference_sha256=fingerprint,
                      ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        output = {'space': compact.prefs.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                  'desktop': desktop, 'trace': trace}
        return source, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact Politics trace')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-politics-', dir=args.artifacts))
    source, output = capture(args, case, folder)
    files = (Path(__file__), CASES, LARGE, Path(compact.__file__), Path(compact.layout.__file__),
             Path(map_paint.__file__), Path(compact.allocation.__file__),
             Path(compact.layout.controls.__file__), Path(tips.__file__))
    fingerprint = sha256(b''.join(path.read_bytes() for path in files)
                         + (SOCIAL.fingerprint() + compact.prefs.fingerprint()
                            + compact.registry.fingerprint()).encode()).hexdigest()
    write_response(dict(source, contract=case['algorithm'], adapter_sha256=fingerprint),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
