#!/usr/bin/env python3
"""Measure a stock Crossfire faction screen before and after original ArrowDown."""

import argparse
import hashlib
from itertools import pairwise
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import faction_setup_original as setup
from ui import spatial
from ui.probe import observe
from ui.vision import VisionError, normalize


CASES = Path(__file__).with_name('cases') / 'crossfire-stock-faction-geometry.json'
SIZE = (1024, 768)
CAPTION = (12, 13, 788, 35)
FOOTERS = ('INFO', 'CHANGE NAME', 'OK', 'CANCEL')
BLACK = (0, 0, 0)


def tight_bounds(image, region, predicate):
    bounds = spatial.measure_bounds(image, region, predicate)
    if any(measured == limit for measured, limit in zip(bounds, region, strict=True)):
        raise VisionError('foreground touches its observation crop')
    return bounds


def element(identity, label, bounds, role, measurement, **state):
    return dict(id=identity, label=label, bounds=bounds, role=role, measurement=measurement, **state)


def bright_ink(pixel):
    red, green, blue = pixel
    return red > 80 and green > 110 and blue > 140


def black_ink(pixel):
    return pixel == BLACK


def roster_name_band(index):
    center = 147 + 19 * index
    return 342, center - 7, 600, center + 8


def roster_name_bounds(image, band):
    left, top, right, bottom = band
    pixel = image.load()
    if (any(black_ink(pixel[left - 1, y]) for y in range(top, bottom - 1))
            or any(black_ink(pixel[right - 1, y]) for y in range(top, bottom))
            or any(black_ink(pixel[x, top]) for x in range(left, right))):
        raise VisionError('stock name has no clear horizontal or upper separation')
    # The next row is either clear or the uninterrupted original checkerboard rail.
    lower_count = sum(black_ink(pixel[x, bottom]) for x in range(left, right))
    if lower_count not in (0, right - left):
        raise VisionError('stock roster name meets an ambiguous lower edge')
    return spatial.measure_bounds(image, band, black_ink)


def second_word_initial(image, band):
    left, top, right, bottom = band
    pixel = image.load()
    columns = [x for x in range(left, right) if any(black_ink(pixel[x, y]) for y in range(top, bottom))]
    try:
        start = next(second for first, second in pairwise(columns) if second - first > 6)
        end = next(first + 1 for first, second in pairwise(columns) if first >= start and second - first > 1)
    except StopIteration as error:
        raise VisionError('stock roster word has no separable initial glyph') from error
    return tuple((x - start, y - top) for x in range(start, end) for y in range(top, bottom)
                 if black_ink(pixel[x, y]))


def read_screen(observer, image, roster):
    if image.size != SIZE:
        raise VisionError('wrong physical Crossfire viewport')
    caption = observer.region(image, CAPTION)
    if caption != 'CHOOSE YOUR FACTIONS':
        raise VisionError('original faction heading is absent')
    if not 0 <= roster['selected'] < 7 or roster['random']:
        raise VisionError('original stock roster has no selected faction')
    elements = [element('caption', caption, tight_bounds(image, CAPTION, bright_ink), 'caption', 'glyph-pixels')]
    unresolved = []
    for index, (left, expected) in enumerate(zip((12, 206, 400, 594), FOOTERS, strict=True)):
        region = (left, 279, left + 185, 292)
        label = observer.region(image, region, black=True)
        if label != expected:
            raise VisionError(f'original faction footer did not read as {expected}')
        # The measured text extends to the bottom of the OCR band. Leave a
        # margin above the separate horizontal border of the original face.
        glyph_region = (left, 277, left + 185, 294)
        elements.append(element(f'footer-{index}-label', label, tight_bounds(image, glyph_region, black_ink),
                                'text', 'glyph-pixels'))

    # The Classic rail primitive is a probe for paint on this Crossfire
    # frame. A rail match must enclose the independently observed labels.
    try:
        panel = spatial.measure_modal_outline(image, (0, 0, 808, 320))
    except VisionError:
        panel = None
    if panel is not None and all(
            panel[0] <= row['bounds'][0] and panel[1] <= row['bounds'][1]
            and row['bounds'][2] <= panel[2] and row['bounds'][3] <= panel[3]
            for row in elements):
        elements.append(element('faction-panel', caption, panel, 'frame', 'contiguous-visible-frame'))
    else:
        panel = None

    cybernetic_initial = None
    for index, item in enumerate(roster['items']):
        name, _, _ = item.partition('|')
        expected = normalize(name)
        band = roster_name_band(index)
        try:
            label = observer.region(image, band, black=True)
            if label != expected:
                # OCR reads the original Caretakers C as G. Verify the actual
                # initial against the same font on the independently read row.
                if (expected, label) != ('MANIFOLD CARETAKERS', 'MANIFOLD GARETAKERS') or not cybernetic_initial:
                    raise VisionError('slot label paint does not match the same native roster item')
                if second_word_initial(image, band) != cybernetic_initial:
                    raise VisionError('Caretakers initial differs from the original Cybernetic C')
                label = expected
            bounds = roster_name_bounds(image, band)
            if label == 'THE CYBERNETIC CONSCIOUSNESS':
                cybernetic_initial = second_word_initial(image, band)
        except VisionError:
            unresolved.append(index)
            continue
        elements.append(element(f'roster-{index}-label', label, bounds, 'text', 'glyph-pixels',
                                selected=index == roster['selected'], selection_source='original-native-roster'))
    return {'native_roster': roster, 'unresolved_roster_label_slots': unresolved,
            'faction_panel_outline_observed': panel is not None,
            'locations': {'space': spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': elements}}


def settled(driver, observer, path, prior=None):
    previous = None
    deadline = time.monotonic() + 40
    last_error = 'no captured frame'
    while time.monotonic() < deadline:
        driver.snapshot(path)
        try:
            with observer.vision.Image.open(path) as screenshot:
                image = screenshot.convert('RGB')
            memory = setup.NativeMemory(driver)
            try:
                roster = setup.FactionControls(memory).roster()
            finally:
                memory.close()
            if prior is not None:
                if roster['items'] != prior['items'] or roster['selected'] != prior['selected'] + 1:
                    raise VisionError('waiting for the next native faction without a roster change')
            current = read_screen(observer, image, roster)
            if current == previous:
                return current
            previous = current
            last_error = 'faction measurements have not settled'
        except (VisionError, ProtocolError) as error:
            previous = None
            last_error = str(error)
        time.sleep(0.2)
    raise VisionError(f'{path.name}: {last_error}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('expected the declared stock Crossfire faction case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    observer = setup.FactionVision()
    driver = None
    try:
        # OriginalDriver copies the supplied stock installation and sets its
        # normal private display configuration. No faction profile is generated.
        driver = setup.OriginalDriver(args.assets, args.wine, work)
        driver.reset()
        route = []
        for index, label in enumerate(case['input']['menu']):
            menu, controls = observe(driver, observer.vision, work / f'menu-{index}.png',
                                     60 if index == 0 else 30, startup=index == 0)
            matches = [control for control in controls if control['text'] == label]
            if len(matches) != 1:
                raise ProtocolError(f'cannot reach stock setup via {label}: {menu}')
            control, = matches
            point = [control['x'], control['y']]
            route.append({'id': f'prefix-{index}', 'menu': menu, 'original_click': {'control': label, 'point': point}})
            driver.click(*point)
        initial = settled(driver, observer, work / 'initial.png')
        if initial['native_roster']['selected'] >= 6:
            raise ProtocolError('initial native selection has no next faction')
        driver.key(case['input']['key'])
        changed = settled(driver, observer, work / 'next.png', initial['native_roster'])
        metadata = dict(driver.metadata, contract=case['algorithm'],
                        adapter_sha256=hashlib.sha256(bytes.fromhex(setup.fingerprint())
                                                      + Path(spatial.__file__).read_bytes()
                                                      + Path(__file__).read_bytes()).hexdigest(),
                        ocr_version=observer.vision.version, ocr_model_sha256=observer.vision.model_sha256)
    finally:
        if driver is not None:
            driver.close()
        observer.vision.close()
    write_response(metadata, [{'id': case['id'], 'status': 'ok', 'output': {
        'space': spatial.VIEWPORT_SPACE, 'size': list(SIZE), 'route': route,
        'trace': [{'id': 'initial-faction', **initial, 'key_input': case['input']['key']},
                  {'id': 'next-faction', **changed}],
    }}])


if __name__ == '__main__':
    main()
