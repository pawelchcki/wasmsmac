"""Measure supplemental original T1120 notice chrome from protected frames."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t1120_extract import MARKETS, NUTRIENT, PRIOR_PATH, SOCIETY


CAMPAIGN = PRIOR_PATH.with_name('citizen-gaian-my3221.json')
CAMPAIGN_SHA = 'b44ac96c384ad94f90b4f656b8dba0b5fa7bd483b251ec56bada88682d43a07d'
CASE = 'citizen-gaian-my3221'
RECORD = Path('state_trace/post-retirement-location-evidence') / f'{CASE}-notice-layouts.json'
TITLES = {stage: 'CHIEF ECONOMIST' for stage in MARKETS} | {
    stage: 'OPERATIONS DIRECTOR' for stage in SOCIETY
} | {NUTRIENT: 'CHIEF PLANETOLOGIST'}
VIEWPORT = [1024, 768]


def route_notices(campaign):
    links = {item['stage']: item['index'] for item in campaign['input_control_links'] if item['stage'] in TITLES}
    journal = {row['index']: row for row in campaign['original_inputs']}
    return [(stage, journal[links[stage['id']]]) for stage in campaign['route'] if stage['id'] in TITLES]


def expected_frames(stage):
    scene = stage['source']['frame_sha256']
    clicked = stage['source']['ack_before_frame_sha256']
    return [(scene, ['scene', 'pre-action'])] if scene == clicked else [(scene, ['scene']), (clicked, ['pre-action'])]


def measure(image, vision, title, reader):
    paint = reader.paint
    face, glyph = reader.city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (485, 422, 536, 441),
                                      parent='notice')
    elements = (
        paint.element('notice', 'dialog', title, paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)}),
                      'outline-pixels'),
        reader.glyph(image, vision, 'notice-title', (397, 260, 631, 282), paint.BLUE, title, 'notice'),
        paint.element('notice-image', 'image', None, paint.bounds(image, (177, 286, 378, 408), {(30, 53, 30)}),
                      'frame-pixels', 'notice'),
        face, glyph,
    )
    return [{key: value for key, value in element.items() if key in
             ('id', 'label', 'bounds', 'role', 'measurement', 'parent') and value is not None}
            for element in elements]


def project(campaign, frame_root, action_root):
    from PIL import Image
    from state_trace import workshop_t1070_dome_queue_original as reader

    vision = reader.DomeVision(frame_root)
    notices = []
    for stage, action in route_notices(campaign):
        identity, index = stage['id'], action['index']
        scene = frame_root / f'{identity}.png'
        clicked = action_root / f'action-{index}-before.png'
        frames = []
        for digest, purposes in expected_frames(stage):
            source = scene if 'scene' in purposes else clicked
            require(sha256(source.read_bytes()).hexdigest() == digest, f'Original notice frame differs at {identity}')
            if purposes == ['scene', 'pre-action']:
                require(sha256(clicked.read_bytes()).hexdigest() == digest, f'Original pre-action frame differs at {identity}')
            with Image.open(source) as opened:
                require(list(opened.size) == VIEWPORT, 'Original viewport differs')
                paint = measure(opened.convert('RGB'), vision, TITLES[identity], reader)
            frames.append({'sha256': digest, 'purposes': purposes, 'paint': paint})
        notices.append({'stage': identity, 'action_index': index, 'frames': frames})
    result = {'schema_version': 1, 'source_archive_sha256': CAMPAIGN_SHA, 'viewport_size': VIEWPORT, 'notices': notices}
    validate(result, campaign)
    return result


def validate(record, campaign):
    require(record.keys() == {'schema_version', 'source_archive_sha256', 'viewport_size', 'notices'}
            and record['schema_version'] == 1 and record['source_archive_sha256'] == CAMPAIGN_SHA
            and record['viewport_size'] == VIEWPORT and len(record['notices']) == len(TITLES),
            'Supplemental original notice scope differs')
    for notice, (stage, action) in zip(record['notices'], route_notices(campaign), strict=True):
        identity = stage['id']
        require((notice['stage'], notice['action_index']) == (identity, action['index']), 'Original notice order differs')
        require([(row['sha256'], row['purposes']) for row in notice['frames']] == expected_frames(stage),
                'Supplemental original frame references differ')
        original_ok, = [item['bounds'] for item in stage['paint'] if item['id'] == 'ok']
        for frame in notice['frames']:
            dialog, title, art, ok, glyph = frame['paint']
            require([item['id'] for item in frame['paint']] == ['notice', 'notice-title', 'notice-image', 'ok', 'ok-label']
                    and title['label'] == dialog['label'] == TITLES[identity] and ok['bounds'] == original_ok
                    and glyph['label'] == ok['label'] == 'OK'
                    and [row['parent'] for row in (title, art, ok, glyph)] == ['notice', 'notice', 'notice', 'ok'],
                    'Original notice paint or control differs')
            for item in frame['paint']:
                x0, y0, x1, y1 = item['bounds']
                require(0 <= x0 < x1 <= VIEWPORT[0] and 0 <= y0 < y1 <= VIEWPORT[1], 'Original rectangle is out of bounds')
            x, y = action['point']
            x0, y0, x1, y1 = ok['bounds']
            require(x0 <= x < x1 and y0 <= y < y1, 'Original acknowledgment misses its measured button')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-frames', type=Path, required=True)
    parser.add_argument('--action-frames', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    content = CAMPAIGN.read_bytes()
    require(sha256(content).hexdigest() == CAMPAIGN_SHA, 'Frozen T1120 campaign differs')
    result = project(json.loads(content), args.stage_frames, args.action_frames)
    data = (json.dumps(result, indent=2) + '\n').encode()
    with args.out.open('xb') as destination:
        destination.write(data)
    print(sha256(data).hexdigest())


if __name__ == '__main__':
    main()
