"""Validate the bounded original TRACE750 research timeline and scene anchors."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-hive-late-research-replay.json'
MODALS = ('progenitor-psych', 'research-chooser')
ROUTE = (*(f'MY{y}' for y in range(2851, 2858)), *MODALS, 'after-research',
         *(f'MY{y}' for y in range(2858, 2862)))


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2851),
            'Original TRACE750 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original TRACE750 checkpoint lifecycle differs')
    points = {point['id']: point for point in trace}
    baseline = trace[0]
    stock = baseline['research']
    hive_inventory = stock[1]['owned_tech_ids']
    human_inventory = stock[0]['owned_tech_ids']
    require(len(hive_inventory) == 86 and 88 in hive_inventory and 78 not in human_inventory,
            'Original TRACE750 initial ownership differs')
    for point in trace:
        clock = int(point['id'][2:]) - 2100 if point['id'].startswith('MY') else 758
        require((point['native_turn'], point['modal']) == (clock, int(point['id'] in MODALS)),
                'Original TRACE750 native clock or modal differs')
        records = point['research']
        require([row['owner_slot'] for row in records] == list(range(1, 8)) and
                [row['owner_slot'] for row in records if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original TRACE750 faction scope differs')
        require(records[1]['target_id'] == 88 and records[1]['owned_tech_ids'] == hive_inventory and
                records[2:] == stock[2:], 'Original TRACE750 rival technology ownership or target differs')
        require(records[0]['owned_tech_ids'] == (human_inventory if clock < 758 else sorted([*human_inventory, 78])),
                'Original TRACE750 Gaian ownership differs')
        require(point['headquarters'] == baseline['headquarters'] and point['registry_locations'] == baseline['registry_locations']
                and point['installed_projects'] == baseline['installed_projects'],
                'Original TRACE750 headquarters or project location differs')
    for year in fixture['years'][:-1]:
        point = points[f'MY{year}']
        require(point['turn_input'] == {'control': 'turn-complete', 'click_viewport_point': fixture['end_turn_click'],
                                       'toward_native_turn': year - 2099},
                'Original TRACE750 lacks the measured Turn Complete input')
    require(points['progenitor-psych']['research_click'] == {'control': 'ok', 'click_viewport_point': [512, 658]} and
            points['research-chooser']['research_click'] == {'control': 'card-0-4', 'click_viewport_point': [879, 278]},
            'Original TRACE750 research controls differ')
    require([(points[name]['research'][0]['target_id'], points[name]['research'][0]['accumulated'])
             for name in (*MODALS, 'after-research', 'MY2861')] == [(-1, 110), (-1, 110), (68, 0), (68, 18)],
            'Original TRACE750 Gaian award or target differs')
    return output
