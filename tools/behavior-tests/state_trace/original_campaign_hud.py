#!/usr/bin/env python3
"""Measure original campaign HUD paint from private settled frames."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace import original
from state_trace.original_campaign_longitudinal import digest, write_json
from ui import save_load_locations_original as paint
from ui.vision import VisionError


YEAR_FRAME = re.compile(r'my(\d{4})-map\.png')
VIEWPORT = (1024, 768)
MISSION_YEAR = (784, 726, 900, 741)
TURN_COMPLETE = (835, 576, 966, 592)
YEAR_COLOR = (60, 148, 124)
TURN_COLOR = (228, 104, 24)


def measure(image, ocr, year):
    if image.size != VIEWPORT:
        raise ValueError('Original campaign HUD at unexpected resolution')
    result = []
    for identity, region, color, expected in (
            ('mission-year', MISSION_YEAR, YEAR_COLOR, f'MISSION YEAR {year}'),
            ('turn-complete', TURN_COMPLETE, TURN_COLOR, 'TURN COMPLETE')):
        try:
            bounds = paint.bounds(image, region, {color})
        except VisionError:
            result.append(dict(id=identity, bounds=None, painted_label=None, agrees_with_expected=None))
            continue
        try:
            label = paint.text(image, region, color, ocr)
        except VisionError:
            label = None
        result.append(dict(id=identity, bounds=bounds, painted_label=label,
                           agrees_with_expected=label == expected if label else None))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--through', type=int, required=True)
    args = parser.parse_args()
    root = args.campaign.resolve()
    if root.stat().st_mode & 0o077:
        raise ValueError('Expected owner-only original campaign directory')
    frame_refs = []
    vision = original.transport.base.ContextVision()
    try:
        for path in sorted(root.iterdir()):
            match = YEAR_FRAME.fullmatch(path.name)
            if not match or int(match[1]) > args.through:
                continue
            year = int(match[1])
            receipt = json.loads((root / f'my{year}.private.json').read_bytes())
            if receipt['year'] != year or receipt['state']['native']['turn'] + 2100 != year:
                raise ValueError(f'Original map frame does not have a matching native receipt for MY{year}')
            with vision.Image.open(path) as screenshot:
                elements = measure(screenshot.convert('RGB'), vision.vision, year)
            frame_refs.append(dict(year=year, source=path.name, sha256=digest(path), elements=elements))
    finally:
        vision.vision.close()
    if [frame['year'] for frame in frame_refs] != list(range(2101, args.through + 1)):
        raise ValueError('Original settled frame calendar is incomplete')
    result = dict(through=args.through, space='viewport-pixels-top-left', size=list(VIEWPORT), frames=frame_refs)
    write_json(root / f'hud-through-{args.through}.private.json', result)
    print(dict(Counter((element['id'], element['agrees_with_expected']) for frame in frame_refs
                       for element in frame['elements'])))


if __name__ == '__main__':
    main()
