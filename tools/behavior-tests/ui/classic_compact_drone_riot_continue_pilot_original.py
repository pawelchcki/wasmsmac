#!/usr/bin/env python3
"""Extend the accepted Classic Drone Riot Details prefix through live tour controls."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-drone-riot-continue-pilot.json'
PREFIX_CASE = 'ui/cases/classic-compact-drone-riot-help.json'
PREFIX_RECORD = 'ui/observations/smac-gog-classic-compact-drone-riot-help.json'
HIGHLIGHT = (132, 192, 200)
FOLLOWUP_SECONDS = 20
MAX_DIAGNOSTIC_FRAMES = 8


def text_from_palette(image, ocr, bounds, colors, scales):
    from ui.laboratory_locations_original import text_from_palette as read_text

    return read_text(image, ocr, bounds, colors, scales)


def load_prefix(root, spec):
    suite = read_json(root / PREFIX_CASE)
    record = read_json(root / PREFIX_RECORD)
    case, = suite['cases']
    if case['id'] != spec['prefix_case']:
        raise ProtocolError('Drone Riot Continue requires the accepted Help case')
    output = validate_observations(record, suite)[case['id']]
    if output['size'] != spec['viewport']:
        raise ProtocolError('Drone Riot Continue requires the accepted physical viewport')
    return record['reference'], case['input'], output


def element(paint, identity):
    matches = [item for item in paint['elements'] if item['id'] == identity]
    if len(matches) != 1:
        raise VisionError(f'Original tour requires exactly one {identity}')
    return matches[0]


def verify_checkpoint(live, expected, first=False):
    keys = ('paint', 'world', 'camera')
    if canonical({key: live[key] for key in keys}) != canonical({key: expected[key] for key in keys}):
        raise VisionError('Original Drone Riot checkpoint differs from the accepted paint, world or camera')
    if first:
        button = element(live['paint'], 'continue-tour')
        glyph = element(live['paint'], 'continue-tour-label')
        if button['label'] != 'CONTINUE' or glyph['label'] != 'CONTINUE' or glyph['parent'] != button['id']:
            raise VisionError('Accepted original first page lacks the verified Continue face and label')
        return button['bounds']
    return None


class AmbiguousGuide(VisionError):
    """Conflicting guide paint must never authorize a click."""


def scopes_for(first):
    guide = element(first['paint'], 'guide')['bounds']
    return (
        {'guide': [guide[0] - 4, 0, guide[2] + 8, 600],
         'left_columns': range(guide[0] - 4, guide[0] + 7),
         'right_columns': range(guide[2] - 7, guide[2] + 7)},
        # The parent observed the next guide on the right. These columns
        # only constrain discovery. All output and click bounds come from paint.
        {'guide': [350, 0, 800, 600],
         'left_columns': range(354, 370), 'right_columns': range(783, 798)},
        {'guide': [454, 0, 800, 600],
         'left_columns': range(457, 473), 'right_columns': range(778, 797)},
    )


def glyph_measurement(image, ocr, box, colors):
    pixels = image.load()
    left, top, right, bottom = box
    occupied = [(x, y) for y in range(top, bottom) for x in range(left, right) if pixels[x, y] in colors]
    if not occupied:
        return None
    xs, ys = zip(*occupied)
    bounds = [min(xs), min(ys), max(xs) + 1, max(ys) + 1]
    x1, y1, x2, y2 = bounds
    mask = bytes(pixels[x, y] in colors for y in range(y1, y2) for x in range(x1, x2))
    result = {'bounds': bounds, 'mask_sha256': sha256(mask).hexdigest()}
    try:
        text, _ = text_from_palette(image, ocr, bounds, colors, (2, 3, 4))
        return {**result, 'text': text, 'reading': 'ocr-consensus'}
    except VisionError:
        return {**result, 'reading': 'unavailable'}


def text_bands(image, ocr, scope, colors):
    left, top, right, bottom = scope
    pixels = image.load()
    groups = []
    for y in range(top, bottom):
        if sum(pixels[x, y] in colors for x in range(left, right)) < 4:
            continue
        if not groups or y - groups[-1][-1] > 2:
            groups.append([])
        groups[-1].append(y)
    return [glyph_measurement(image, ocr, (left, group[0], right, group[-1] + 1), colors)
            for group in groups if len(group) >= 5]


def control_faces(image, scope, colors):
    from PIL import Image, ImageDraw

    left, top, _, _ = scope
    crop = image.crop(scope)
    mask = Image.new('L', crop.size)
    mask.putdata([int(pixel in colors) for pixel in crop.getdata()])
    faces = []
    for y in range(mask.height):
        for x in range(mask.width):
            if mask.getpixel((x, y)) != 1:
                continue
            ImageDraw.floodfill(mask, (x, y), 2)
            bounds = mask.point(lambda value: 255 if value == 2 else 0).getbbox()
            mask = mask.point(lambda value: 0 if value == 2 else value)
            x1, y1, x2, y2 = bounds
            if (0 < x1 < x2 < mask.width and 0 < y1 < y2 < mask.height
                    and x2 - x1 >= 32 and 12 <= y2 - y1 <= 25):
                faces.append([left + x1, top + y1, left + x2, top + y2])
    return faces


def guide_rail_pairs(image, scope, colors):
    pixels = image.load()
    _, top, _, bottom = scope['guide']

    def candidates(columns):
        for x in columns:
            runs = []
            for y in range(top, bottom):
                if pixels[x, y] not in colors:
                    continue
                if not runs or y - runs[-1][-1] > 6:
                    runs.append([])
                runs[-1].append(y)
            for run in runs:
                # A city horizontal stroke can contribute an isolated pixel
                # at the end of an otherwise continuous guide rail.
                supported = [i for i in range(len(run) - 1) if run[i + 1] == run[i] + 1]
                if not supported:
                    continue
                start, end = supported[0], supported[-1] + 1
                height = run[end] - run[start] + 1
                ink = end - start + 1
                if height >= 75 and ink * 4 >= height * 3:
                    yield [x, run[start], x + 1, run[end] + 1], ink

    pairs = []
    for left, left_ink in candidates(scope['left_columns']):
        for right, right_ink in candidates(scope['right_columns']):
            if abs(left[1] - right[1]) <= 12 and abs(left[3] - right[3]) <= 12:
                pairs.append((left_ink + right_ink, left, right))
    # Multiple columns through one thick outline describe the same frame.
    # Retain separate vertical placements for independent footer checks.
    representatives = []
    for _, left, right in sorted(pairs, key=lambda pair: (pair[0], pair[2][2] - pair[1][0]), reverse=True):
        if any(abs(left[1] - old[0][1]) <= 12 and abs(left[3] - old[0][3]) <= 12
               for old in representatives):
            continue
        representatives.append([left, right])
    return representatives


def read_controls(image, ocr, scope, palette):
    controls = []
    for face in control_faces(image, scope, palette.NORMAL | palette.SELECTED):
        a, b, c, d = face
        glyph = glyph_measurement(image, ocr, (a + 4, b + 2, c - 4, d - 2), {palette.BLACK})
        controls.append({'bounds': face, 'glyph': glyph})
    return controls


def read_guide(image, ocr, scope, palette, rails):
    left, right = rails
    bounds = [left[0], min(left[1], right[1]), right[2], max(left[3], right[3])]
    x1, y1, x2, y2 = bounds
    # Footer plates sit above the measured lower ends of the guide rails.
    # Scan both halves without assuming their y positions or assigning labels.
    footer = (x1 + 3, max(y1 + 30, y2 - 60), x2 - 3, min(y2 + 3, scope['guide'][3]))
    controls = read_controls(image, ocr, footer, palette)
    labels = guide_labels({'controls': controls})
    if {'CONTINUE', 'END TOUR'} <= labels:
        # A wider city outline can enclose the narrow guide's two faces.
        # Associate them only with rails that flank the painted footer.
        if min(face['bounds'][0] for face in controls) - x1 > 45 or (
                x2 - max(face['bounds'][2] for face in controls) > 45):
            raise VisionError('Tutorial footer sits too far inside the candidate outline')
    text_bottom = min((control['bounds'][1] for control in controls), default=y2 - 4)
    lines = text_bands(image, ocr, (x1 + 7, y1 + 3, x2 - 7, text_bottom), {palette.BLUE, HIGHLIGHT})
    if not lines:
        raise VisionError('Original follow-up guide does not paint supported text above the footer')
    return {'bounds': bounds, 'bounds_basis': 'paired-painted-outline-rails',
            'search_bounds': scope['guide'], 'outline_rail_bounds': rails,
            'lines': lines, 'controls': controls}


def choose_control(guide):
    by_label = {}
    for control in guide['controls']:
        glyph = control['glyph']
        if glyph and glyph['reading'] == 'ocr-consensus':
            by_label.setdefault(glyph['text'], []).append(control)
    if 'CONTINUE' in by_label:
        if len(guide['controls']) != 2 or any(len(by_label.get(label, [])) != 1
                                               for label in ('CONTINUE', 'END TOUR')):
            return None
        advance, end = (by_label[label][0] for label in ('CONTINUE', 'END TOUR'))
        left, right = advance['bounds'], end['bounds']
        if left[2] <= right[0] and abs(left[1] - right[1]) <= 2 and abs(left[3] - right[3]) <= 2:
            return {'label': 'CONTINUE', **advance}
        return None
    if len(guide['controls']) == 1:
        for label in ('END TOUR', 'CLOSE'):
            if label in by_label:
                return {'label': label, **by_label[label][0]}
    return None


def guide_labels(guide):
    return {(face['glyph'] or {}).get('text') for face in guide['controls']} & {'CONTINUE', 'END TOUR', 'CLOSE'}


def read_placed_guide(image, ocr, scopes, palette):
    candidates = []
    for scope in scopes:
        for rails in guide_rail_pairs(image, scope, {palette.OUTLINE}):
            try:
                candidates.append(read_guide(image, ocr, scope, palette, rails))
            except VisionError:
                continue
    classified = [guide for guide in candidates if guide_labels(guide)]
    if len(classified) == 1:
        return classified[0]
    if len(classified) > 1:
        raise AmbiguousGuide('Original follow-up guide placement is ambiguous')
    # Preserve a unique unreadable two-face guide as unavailable. Ordinary
    # city and HUD controls with readable non-tutorial captions do not qualify.
    unreadable = [guide for guide in candidates if len(guide['controls']) == 2 and
                  all((face['glyph'] or {}).get('reading') != 'ocr-consensus' for face in guide['controls'])]
    if len(unreadable) == 1:
        return unreadable[0]
    if len(unreadable) > 1:
        raise AmbiguousGuide('Multiple unreadable guide placements')
    raise VisionError('No supported tutorial footer on either guide placement')


def read_city_tabs(image, ocr, city):
    """Report confirmed tab glyphs and focus paint without requiring a tab."""
    tabs = []
    source = city.CITY
    for label, x in zip(source.TAB_LABELS, (204, 334, 464), strict=True):
        glyph = glyph_measurement(image, ocr, (x + 17, 235, x + 113, 252), {city.VIEW.rules.BLACK})
        if glyph is None or glyph.get('text') != label:
            tabs.append({'label': label, 'reading': 'unavailable', 'glyph': glyph})
            continue
        selected = image.getpixel((x + 6, 244)) in source.original_city.city.SELECTED_TAB
        tabs.append({'label': label, 'reading': 'verified', 'glyph': glyph, 'selected': selected})
    focused = [tab['label'] for tab in tabs if tab.get('selected')]
    return {'tabs': tabs, 'selected_tab': focused[0] if len(focused) == 1 else None}


def content_identity(guide):
    return [line['mask_sha256'] for line in guide['lines']]


def settle_followup(driver, ocr, target, phase, read):
    """Retain private samples separately from the normalized settled result."""
    deadline = time.monotonic() + FOLLOWUP_SECONDS
    latest = target / f'{phase}-latest.png'
    diagnostic = target / f'{phase}-samples.json'
    samples = []
    previous = None
    while time.monotonic() < deadline:
        driver.snapshot(latest)
        try:
            with ocr.Image.open(latest) as source:
                if source.size != (800, 600):
                    raise ProtocolError('Original follow-up viewport changed')
                observed = read(source.convert('RGB'))
            entry = {'state': 'candidate', 'observation': observed}
        except VisionError as error:
            observed = None
            entry = {'state': 'unavailable', 'reason': str(error)}
        if not samples or samples[-1] != entry:
            if len(samples) < MAX_DIAGNOSTIC_FRAMES:
                shutil.copyfile(latest, target / f'{phase}-sample-{len(samples):02}.png')
                samples.append(entry)
                diagnostic.write_text(canonical(samples) + '\n')
        if observed is not None and observed == previous:
            shutil.copyfile(latest, target / f'{phase}.png')
            return observed
        previous = observed
        time.sleep(.2)
    raise VisionError(f'Original follow-up did not settle at {phase}; inspect private samples and latest frame')


def capture(args, folder, spec, accepted):
    reference, prefix_spec, frozen = load_prefix(UI.parent, spec)
    classic = accepted.CLASSIC
    prior = {point['id']: point for point in frozen['trace']}
    _, _, _, _, help_reference = accepted.frozen_boundary(prefix_spec)
    origin, target = folder / 'source', folder / '800'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as cleanup:
        ocr = classic.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Drone Riot Continue needs the accepted OCR model and version')
        save, stages, count, source_meta = classic.source_save.source_capture(args, ocr, origin, prefix_spec)
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        cleanup.callback(driver.close)
        for metadata in (source_meta, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Drone Riot Continue differs from the accepted runtime or assets')
        if (count, len(stages)) != (frozen['source']['launch_checkpoints'], frozen['source']['save_checkpoints']):
            raise ProtocolError('Drone Riot Continue differs from the accepted save prefix')
        digest = sha256(save.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / classic.original_map.FILE
        if copied.exists():
            raise ProtocolError('Drone Riot Continue private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        accepted.datalinks.load_conquer(driver, ocr, target)
        memory = accepted.readers.camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        trace = []

        def state():
            world = classic.saved.scenario.state(driver)
            if canonical(world) != canonical(prior['result']['world']):
                raise ProtocolError('Original tour changed the accepted scenario projection')
            return {'world': world, 'camera': accepted.readers.camera.read_camera(memory)}

        def record(name, point, observed, action=None, bounds=None):
            step = {'id': name, **observed}
            if point is not None:
                step.update(input_viewport_point=point, action=action, input_control_bounds=bounds)
            trace.append(step)
            (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')

        def known(name, reader, control=None, action=None):
            point = accepted.click_measured(driver, control) if control is not None else None

            def read(image):
                live = {**state(), 'paint': reader(image)}
                verify_checkpoint(live, prior[name], first=name == 'result')
                return live

            observed = classic.settling.settle(driver, ocr, target / f'{name}.png', read)
            record(name, point, observed, action, control)
            return observed

        start = known('map', lambda image: classic.original_map.read_hud(image, ocr, False, False))
        menu = known('menu', lambda image: classic.read_menu(image, False),
                     element(start['paint'], 'menu')['bounds'], 'MENU')
        heading, = [item for item in menu['paint']['headers'] if item['label'] == prefix_spec['heading']]
        help_menu = known('help', lambda image: accepted.read_help(image, help_reference, prefix_spec['command']),
                          heading['bounds'], 'HELP')
        base, = [item for item in prior['result']['world']['bases'] if item['name'] == prefix_spec['opened_city']]
        first = known('result', lambda image: accepted.read_result(image, ocr, help_menu['paint'], base),
                      help_menu['paint']['command']['bounds'], prefix_spec['command'])
        scopes = scopes_for(first)
        palette = accepted.paint.editor
        # Keep the accepted first-page reader authoritative. Its measured
        # guide and footer delimit the content signature for transition checks.
        x1, y1, x2, _ = element(first['paint'], 'guide')['bounds']
        footer_top = element(first['paint'], 'continue-tour')['bounds'][1]
        with ocr.Image.open(target / 'result.png') as frame:
            first_lines = text_bands(frame.convert('RGB'), ocr, (x1 + 7, y1 + 3, x2 - 7, footer_top),
                                     {palette.BLUE, HIGHLIGHT})
        trace[-1]['live_topic_lines'] = first_lines
        (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
        first_identity = content_identity({'lines': first_lines})
        if not first_identity:
            raise VisionError('Accepted first-page paint did not yield a generic text signature')
        control = {'bounds': verify_checkpoint(first, prior['result'], first=True), 'label': 'CONTINUE'}
        last_identity = first_identity
        stop = 'action_limit'

        for turn in range(spec['max_tour_clicks']):
            name = f'tour-action-{turn + 1:02}'
            point = accepted.click_measured(driver, control['bounds'])

            def read_followup(image):
                live = state()
                try:
                    guide = read_placed_guide(image, ocr, scopes, palette)
                except AmbiguousGuide:
                    raise
                except VisionError:
                    # Only allow the city-exit input after the actual city
                    # matches the independently accepted End Tour boundary.
                    city = accepted.read_ended_tour(image, ocr, base)
                    verify_checkpoint({**live, 'paint': city}, prior['tour-ended'])
                    for scope in scopes:
                        x1, y1, x2, y2 = scope['guide']
                        faces = read_controls(image, ocr, (x1, y1, x2, y2), palette)
                        if guide_labels({'controls': faces}):
                            raise VisionError('A guide control remains over the city')
                    return {**live, 'surface': 'tour-ended-city', 'paint': city}
                next_control = choose_control(guide)
                new_footer = (control['label'] == 'CONTINUE' and next_control is not None
                              and next_control['label'] != 'CONTINUE')
                if content_identity(guide) == last_identity and not new_footer:
                    raise VisionError('Original guide still paints the preceding topic')
                return {**live, 'surface': 'guide', 'guide': guide,
                        'city_tabs': read_city_tabs(image, ocr, accepted.city)}

            try:
                observed = settle_followup(driver, ocr, target, name, read_followup)
            except VisionError as error:
                record(name, point, {'surface': 'unavailable', 'reason': 'followup_unresolved'}, control['label'], control['bounds'])
                raise ProtocolError(str(error)) from error
            record(name, point, observed, control['label'], control['bounds'])
            if observed['surface'] == 'tour-ended-city':
                known('returned-map', lambda image: accepted.read_returned_map(image, ocr),
                      element(observed['paint'], 'close-city')['bounds'], 'OK')
                stop = 'returned-map'
                break
            last_identity = content_identity(observed['guide'])
            control = choose_control(observed['guide'])
            if control is None:
                stop = 'action_unavailable'
                break

        if any(sha256(path.read_bytes()).digest() != digest for path in (save, copied)):
            raise ProtocolError('Drone Riot Continue changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': frozen['space'], 'size': frozen['size'], 'source': frozen['source'],
                          'stop_reason': stop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Drone Riot Continue case')
    # Import the accepted recorder from the integration checkout, never from
    # the separate evidence checkout used while preparing this pilot.
    from ui import classic_compact_drone_riot_help_original as accepted

    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-drone-riot-continue-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'], accepted)
    digest = sha256(accepted.fingerprint().encode())
    for path in (Path(__file__), CASES, UI.parent / PREFIX_CASE, UI.parent / PREFIX_RECORD):
        digest.update(path.read_bytes())
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=digest.hexdigest()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
