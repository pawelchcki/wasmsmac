#!/usr/bin/env python3
"""Measure original breakthrough and directed-research card paint in private frames."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace import original
from state_trace.original_campaign_longitudinal import digest, write_json
from ui import save_load_locations_original as paint, spatial
from ui import workshop_research_auto_design_original as work
from ui.vision import VisionError


def glyph(image, ocr, region, color, required=False):
    bounds = paint.bounds(image, region, {color})
    try:
        label = paint.text(image, region, color, ocr)
    except VisionError:
        if required:
            raise
        label = None
    return dict(painted_label=label, bounds=bounds)


def chooser(image, ocr):
    pixels = image.load()
    caption = None
    for top, end in work.audio.bands(range(20, 220), lambda y: any(
            pixels[x, y] == work.CARD_BLUE for x in range(391, 640))):
        region = (390, top, 640, end)
        label = glyph(image, ocr, region, work.CARD_BLUE)
        if label['painted_label'] == 'SELECT RESEARCH GOAL':
            caption = label
            break
    if caption is None:
        raise VisionError('Original directed research caption was not verified')
    straight = []
    for y in range(caption['bounds'][3] + 1, 745):
        runs = list(work.NESTED.runs(range(34, 990), lambda x: pixels[x, y] in work.NESTED.FRAME, (170, 480)))
        if len(runs) >= 2 and max(x2 - x1 for x1, x2 in runs) - min(x2 - x1 for x1, x2 in runs) <= 8:
            straight.append((y, runs))
    cards = []
    row = 0
    previous_border = caption['bounds'][3]
    while len(straight) > 1:
        (top, uppers), (bottom, lowers) = straight[:2]
        if top - previous_border > 35:
            break
        if uppers != lowers or not 245 <= bottom - top <= 430:
            raise VisionError('Original directed research cards lack matching painted border strokes')
        straight = straight[2:]
        previous_border = bottom
        for column, (left, right) in enumerate(uppers):
            region = (left + 5, top + 5, right - 4, top + 29)
            try:
                title = glyph(image, ocr, region, work.TEAL)
            except VisionError:
                title = None
            if title is not None:
                lines = [title]
                second = (region[0], top + 33, region[2], top + 46)
                try:
                    lines.append(glyph(image, ocr, second, work.TEAL))
                except VisionError:
                    pass
                if len(lines) > 1:
                    title = dict(painted_label=' '.join(line['painted_label'] for line in lines)
                                 if all(line['painted_label'] for line in lines) else None,
                                 bounds=paint.union([line['bounds'] for line in lines]), lines=lines)
                cards.append(dict(row=row, column=column, card_bounds=[left, top, right, bottom + 1], title=title))
        row += 1
    if not cards:
        raise VisionError('Original directed research chooser did not paint any technology titles')
    return dict(view='research-chooser', caption=caption, cards=cards)


def breakthrough(image, ocr):
    heading = glyph(image, ocr, (314, 97, 711, 126), work.BLUE, required=True)
    if heading['painted_label'] != 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!':
        raise VisionError('Original breakthrough announcement caption differs')
    candidates = []
    for color in ((232, 212, 140), (109, 140, 212), (218, 134, 119), (88, 140, 44)):
        try:
            value = glyph(image, ocr, (273, 129, 751, 174), color)
        except VisionError:
            continue
        if value['painted_label']:
            candidates.append(value)
    if len(candidates) != 1:
        raise VisionError('Original breakthrough title has no unique observed foreground label')
    ok_region = paint.bounds(image, (250, 648, 773, 670), spatial.CONTROL_FILL)
    left, top, right, bottom = ok_region
    center = (left + right) // 2
    ok = glyph(image, ocr, (center - 80, top + 3, center + 80, bottom - 3), (0, 0, 0), required=True)
    if ok['painted_label'] != 'OK':
        raise VisionError('Original breakthrough confirmation glyph differs')
    ok['control_bounds'] = ok_region
    return dict(view='breakthrough', headline=heading, title=candidates[0], ok=ok)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--checkpoint', required=True)
    parser.add_argument('--view', required=True, choices=('chooser', 'breakthrough'))
    args = parser.parse_args()
    root = args.campaign.resolve()
    if root.stat().st_mode & 0o077 or not args.checkpoint.replace('-', '').isalnum():
        raise ValueError('Original research measurement requires an owner-only artifact scope')
    path = root / (args.checkpoint + '.png')
    vision = original.transport.base.ContextVision()
    try:
        with vision.Image.open(path) as frame:
            image = frame.convert('RGB')
        if image.size != (1024, 768):
            raise ValueError('Original research frame at unexpected client size')
        observe = chooser if args.view == 'chooser' else breakthrough
        result = observe(image, vision.vision)
        result.update(source=path.name, frame_sha256=digest(path), size=list(image.size), space='viewport-pixels-top-left')
        write_json(root / (args.checkpoint + '.elements.private.json'), result)
        print(json.dumps(result), flush=True)
    finally:
        vision.vision.close()


if __name__ == '__main__':
    main()
