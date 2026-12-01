"""Verify the original continuation after MY2600 retirement and the T500 save."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-retirement-continuation-replay.json'
PREFIX = Path(__file__).with_name('observations') / 'smacx-gog-2.0-ai-mandatory-retirement-replay.json'


def projection(prefix):
    return {**prefix, 'trace': [{k: v for k, v in point.items() if k != 'unit_count'} for point in prefix['trace']]}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original continuation viewport differs')
    require(output['highest_close']['click_viewport_point'] == fixture['actions']['highest-close'],
            'Original Replay entry differs from its measured Highest Score control')
    replay, chooser, selected, resumed, advanced, saved = output['trace']
    require([point['id'] for point in output['trace']] == ['replay-final', 'game-over', 'wait-selected',
                                                          'resumed-MY2600', 'MY2601', 'save-T500'],
            'Original continuation checkpoint order differs')
    require(replay['context'] == {'turn': 500, 'modal_flag': 1, 'human_mask': 2, 'alive_mask': 135, 'base_count': 30}
            and replay['settled_world'] == 'unknown base population', 'Original historical Replay boundary differs')
    for checkpoint, selected_row, action in ((chooser, 'good', 'wait-option'), (selected, 'wait', 'confirm-wait')):
        require(checkpoint['native_turn'] == 500 and checkpoint['modal'] == 1 and
                checkpoint['selected'] == selected_row and checkpoint['action']['click_viewport_point'] == fixture['actions'][action],
                'Original Game Over selected row or action differs')
    for checkpoint, turn in ((resumed, 500), (advanced, 501), (saved, 501)):
        require((checkpoint['native_turn'], checkpoint['modal']) == (turn, 0) and
                [slot['id'] for slot in checkpoint['factions']] == list(range(1, 8)), 'Original continued world clock or roster differs')
    require(resumed['matches_terminal_world_except_modal'] and saved['native_world_preserved'] and
            saved['save'] == {'name': 'TRACE500.SAV', 'native_turn': 501, 'year': 2601, 'completed_turns': 500},
            'Original continuation save does not follow one settled extra turn')
    return output
