"""Validate measured original Civil Disorder controls from T1150."""

from pathlib import Path

from state_trace.original_campaign_extract import SHA256
from state_trace.original_campaign_verify import require

CASE = 'citizen-gaian-my3251'
RECORD = Path('state_trace/post-retirement-location-evidence/citizen-gaian-my3251-riot-layouts.json')
ARCHIVE_SHA256 = '5bba62f1377c6b66ec778e9fab81eb927a5f157b6454e701b30d0abd17ec20e4'
PRIOR_SHA256 = 'da46865ac038c2ddd8c48083aeabac49dab28267433467bef8bd3a485f1e7b0b'
ELEMENT_IDS = ('notice', 'notice-title', 'notice-image', 'riot-line', 'riot-continuation', 'zoom',
               'zoom-label', 'proceed', 'proceed-label', 'no-popup', 'no-popup-label', 'ok', 'ok-label')


def activated_control(stage):
    return 'proceed' if '-proceed-offer-' in stage else 'ok'


def validate(record, archive):
    require(record['schema_version'] == 1 and record['case'] == CASE
            and record['viewport_size'] == archive['coordinates']['viewport_size'] == [1024, 768]
            and record['archive_sha256'] == ARCHIVE_SHA256 and record['prior_archive_sha256'] == PRIOR_SHA256,
            'Original riot layout scope differs')
    stages = {row['id']: row for row in archive['route']}
    actions = {row['index']: row for row in archive['original_inputs']}
    frames = {row['index']: row['before_frame'] for row in archive['audit']['click_frames']}
    layouts = record['layouts']
    require([row['stage'] for row in layouts] == archive['audit']['riots'] and len(layouts) == 20,
            'Original riot layout phase inventory differs')
    for row in layouts:
        checkpoint = row['stage']
        index = row['original_action_index']
        source = row['before_frame']
        require(stages[checkpoint]['original_input_index'] == index and source == frames[index]
                and source['sha256'] == stages[checkpoint]['source']['frame_sha256']
                and SHA256.fullmatch(row['matched_prior_frame_sha256']), 'Original riot pre-click frame differs')
        require(tuple(el['id'] for el in row['paint']) == ELEMENT_IDS, 'Original riot paint inventory differs')
        elements = {el['id']: el for el in row['paint']}
        control = elements[activated_control(checkpoint)]
        x, y = actions[index]['point']
        left, top, right, bottom = control['bounds']
        require(control['role'] == 'button' and left <= x < right and top <= y < bottom,
                'Original riot point did not hit its actual measured control')
        for element in elements.values():
            left, top, right, bottom = element['bounds']
            require(0 <= left < right <= 1024 and 0 <= top < bottom <= 768
                    and SHA256.fullmatch(element['region_rgb_sha256']), 'Original riot paint region differs')
        proceed_selected = activated_control(checkpoint) == 'ok'
        require(elements['proceed']['selected'] is proceed_selected and elements['zoom']['selected'] is not proceed_selected,
                'Original riot selection paint differs')
