"""Project and validate the owner-sealed original Crossfire T1090–T1100 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import validate_workers
from state_trace.post_retirement_t1010_extract import original_grid

MANIFEST_SHA = 'd20be699493030ec4661bdf91cde8e7e244e0da32f630d55e13f4c9a8aee7d8f'
FOLLOW_ON_SHA = 'e5e3a68363b893a43155188d527553cfad1ca7dfb96f3dfbecf6ed85cce23a51'
TAR_SHA = '090a2e3e37bf70b2e2f1b3aa4bedd66e294df61dc062654537799139ab2e8798'
MARKET_AUDIT = 'campaign-my3201-hive-market-original-t1100-audit.private.json'
MARKET_AUDIT_SHA = '553a86ef020bc0a7a0eae8b492674ab781da328e17d078009311fc9a341b142e'
SAVE_NAMED = 'campaign-my3201-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '4458173b65c68e21bbadd35edf57e5ef9ef86af7ffa0272efe5c1c60a971231b'
SAVE_BEFORE = 'campaign-my3201-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '941893793253bb74643d7bf9cc501dac76c5a5a71cf398263b01f10da1c9499d'
SAVE_HANDOFF = 'campaign-my3191-original-t1100-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'e941f6d66167199baf4ccd3db1b77eaa020fda5039f8831eab817c113d9ae496'
NAMED = {'campaign-my3191-t1090-verified-map': (1091, 0, 40, 1953),
 'campaign-my3192-capital-riot-proceed-offer-t1100': (1092, 1, 40, 1983),
 'campaign-my3192-capital-riot-proceed-selected-t1100': (1092, 1, 40, 1983),
 'campaign-my3192-hive-market-initiative-notice-t1100': (1091, 1, 40, 1983),
 'campaign-my3193-capital-riot-proceed-offer-t1100': (1093, 1, 40, 2011),
 'campaign-my3193-capital-riot-proceed-selected-t1100': (1093, 1, 40, 2011),
 'campaign-my3193-hive-market-initiative-notice-t1100': (1092, 1, 40, 2011),
 'campaign-my3194-capital-riot-proceed-offer-t1100': (1094, 1, 40, 2010),
 'campaign-my3194-capital-riot-proceed-selected-t1100': (1094, 1, 40, 2010),
 'campaign-my3194-hive-market-initiative-notice-t1100': (1093, 1, 40, 2010),
 'campaign-my3195-capital-riot-proceed-offer-t1100': (1095, 1, 40, 2014),
 'campaign-my3195-capital-riot-proceed-selected-t1100': (1095, 1, 40, 2014),
 'campaign-my3195-hive-huddling-of-the-people-geosynchronous-survey-pod-t1100': (1094, 1, 40, 2014),
 'campaign-my3195-hive-market-initiative-notice-t1100': (1094, 1, 40, 2014),
 'campaign-my3195-original-frictionless-surfaces-award-t1100': (1095, 1, 40, 2014),
 'campaign-my3195-original-post-frictionless-surfaces-research-route-t1100': (1095, 1, 40, 2014),
 'campaign-my3195-original-secrets-human-brain-selected-t1100': (1095, 0, 40, 2014),
 'campaign-my3196-capital-riot-proceed-offer-t1100': (1096, 1, 40, 2014),
 'campaign-my3196-capital-riot-proceed-selected-t1100': (1096, 1, 40, 2014),
 'campaign-my3196-hive-market-initiative-notice-t1100': (1095, 1, 40, 2048),
 'campaign-my3197-capital-riot-proceed-offer-t1100': (1097, 1, 40, 2023),
 'campaign-my3197-capital-riot-proceed-selected-t1100': (1097, 1, 40, 2023),
 'campaign-my3197-hive-market-initiative-notice-t1100': (1096, 1, 40, 2024),
 'campaign-my3198-capital-riot-proceed-offer-t1100': (1098, 1, 37, 1623),
 'campaign-my3198-capital-riot-proceed-selected-t1100': (1098, 1, 37, 1623),
 'campaign-my3198-hive-market-initiative-notice-t1100': (1097, 1, 40, 2037),
 'campaign-my3198-original-proletarian-knot-asteroid-strike-t1100': (1098, 1, 37, 1623),
 'campaign-my3199-capital-riot-proceed-offer-t1100': (1099, 1, 37, 1643),
 'campaign-my3199-capital-riot-proceed-selected-t1100': (1099, 1, 37, 1643),
 'campaign-my3199-hive-market-initiative-notice-t1100': (1098, 1, 37, 1643),
 'campaign-my3200-capital-riot-proceed-offer-t1100': (1100, 1, 37, 1674),
 'campaign-my3200-capital-riot-proceed-selected-t1100': (1100, 1, 37, 1674),
 'campaign-my3200-hive-market-initiative-notice-t1100': (1099, 1, 37, 1674),
 'campaign-my3201-capital-riot-proceed-offer-t1100': (1101, 1, 37, 1674),
 'campaign-my3201-capital-riot-proceed-selected-t1100': (1101, 1, 37, 1674),
 'campaign-my3201-hive-market-initiative-notice-t1100': (1100, 1, 37, 1675),
 'campaign-my3201-t1100-verified-map': (1101, 0, 37, 1674),
 'save-1100-confirmed': (1101, 0, 37, 1674),
 'save-1100-named': (1101, 1, 37, 1674)}
SETTLED_COUNTS = ((40, 1953),
 (40, 1983),
 (40, 2011),
 (40, 2010),
 (40, 2014),
 (40, 2014),
 (40, 2023),
 (37, 1623),
 (37, 1643),
 (37, 1674),
 (37, 1674))
INPUTS = [{'index': 4287, 'action': 'click', 'point': [437, 512], 'native_year': 3191},
 {'index': 4288, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3191},
 {'index': 4290, 'action': 'click', 'point': [511, 432], 'native_year': 3192},
 {'index': 4292, 'action': 'click', 'point': [511, 452], 'native_year': 3192},
 {'index': 4293, 'action': 'click', 'point': [675, 482], 'native_year': 3192},
 {'index': 4295, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3192},
 {'index': 4297, 'action': 'click', 'point': [511, 432], 'native_year': 3193},
 {'index': 4299, 'action': 'click', 'point': [511, 452], 'native_year': 3193},
 {'index': 4300, 'action': 'click', 'point': [675, 482], 'native_year': 3193},
 {'index': 4302, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3193},
 {'index': 4304, 'action': 'click', 'point': [511, 432], 'native_year': 3194},
 {'index': 4306, 'action': 'click', 'point': [511, 452], 'native_year': 3194},
 {'index': 4307, 'action': 'click', 'point': [675, 482], 'native_year': 3194},
 {'index': 4309, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3194},
 {'index': 4311, 'action': 'click', 'point': [511, 432], 'native_year': 3194},
 {'index': 4313, 'action': 'click', 'point': [511, 432], 'native_year': 3195},
 {'index': 4315, 'action': 'click', 'point': [511, 452], 'native_year': 3195},
 {'index': 4316, 'action': 'click', 'point': [675, 482], 'native_year': 3195},
 {'index': 4318, 'action': 'click', 'point': [512, 658], 'native_year': 3195},
 {'index': 4319, 'action': 'click', 'point': [512, 244], 'native_year': 3195},
 {'index': 4321, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3195},
 {'index': 4323, 'action': 'click', 'point': [511, 432], 'native_year': 3196},
 {'index': 4325, 'action': 'click', 'point': [511, 452], 'native_year': 3196},
 {'index': 4326, 'action': 'click', 'point': [675, 482], 'native_year': 3196},
 {'index': 4328, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3196},
 {'index': 4330, 'action': 'click', 'point': [511, 432], 'native_year': 3197},
 {'index': 4332, 'action': 'click', 'point': [511, 452], 'native_year': 3197},
 {'index': 4333, 'action': 'click', 'point': [675, 482], 'native_year': 3197},
 {'index': 4335, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3197},
 {'index': 4337, 'action': 'click', 'point': [511, 432], 'native_year': 3198},
 {'index': 4339, 'action': 'click', 'point': [511, 432], 'native_year': 3198},
 {'index': 4341, 'action': 'click', 'point': [511, 452], 'native_year': 3198},
 {'index': 4342, 'action': 'click', 'point': [675, 482], 'native_year': 3198},
 {'index': 4344, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3198},
 {'index': 4346, 'action': 'click', 'point': [511, 432], 'native_year': 3199},
 {'index': 4348, 'action': 'click', 'point': [511, 452], 'native_year': 3199},
 {'index': 4349, 'action': 'click', 'point': [675, 482], 'native_year': 3199},
 {'index': 4351, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3199},
 {'index': 4353, 'action': 'click', 'point': [511, 432], 'native_year': 3200},
 {'index': 4355, 'action': 'click', 'point': [511, 452], 'native_year': 3200},
 {'index': 4356, 'action': 'click', 'point': [675, 482], 'native_year': 3200},
 {'index': 4358, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3200},
 {'index': 4360, 'action': 'click', 'point': [511, 432], 'native_year': 3201},
 {'index': 4362, 'action': 'click', 'point': [511, 452], 'native_year': 3201},
 {'index': 4363, 'action': 'click', 'point': [675, 482], 'native_year': 3201}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1090, 1091, 3191, 329560, '36725510b674a37107c202cde78bb1905db2859c848d9247cbcd4a476bd16f33'),
 (1100, 1101, 3201, 314152, '2c294d1f65782bc288e32fe749c6769a204777faf4d8a8850f3ffd50b7da0251'))
SAVE_HASHES = {1090: '279580b9f8bff1ec0aef8ec4c69a2a17bd2950fc7e33ee6801bfd27a838bc23c',
 1100: '669f5c67962e59ee820b5cb9c0ca028e55a17b47e6dd0f3ead714f575c1143ec'}
TERMINAL_HASH = '7d80ebd8ff741e7a6c84abb5e02b6e397f144c09789cd989784187c7e3a7e235'
LABELS = {'14': 'Frictionless Surfaces', '48': 'Secrets of the Human Brain', '88': 'Transcendent Thought'}
LABS = (((14, 231), (88, 919)),
 ((14, 242), (88, 0)),
 ((14, 253), (88, 9668)),
 ((14, 264), (88, 8595)),
 ((48, 0), (88, 7709)),
 ((48, 11), (88, 6763)),
 ((48, 22), (88, 5673)),
 ((48, 31), (88, 4634)),
 ((48, 40), (88, 2179)),
 ((48, 49), (88, 10660)),
 ((48, 58), (88, 8152)))
MARKET_ACKS = (4290, 4297, 4304, 4313, 4323, 4330, 4337, 4346, 4353, 4360)
MARKET_TREASURIES = (144431, 148287, 152233, 156187, 159996, 166183, 169942, 173101, 176454, 179916)
MARKET_SETTLED_VALUES = ((1110, 1072, 140474),
 (1111, 1072, 144431),
 (1112, 1072, 148287),
 (1113, 1072, 152233),
 (1114, 1072, 156187),
 (1115, 1072, 162116),
 (1116, 1072, 166253),
 (1117, 1112, 169942),
 (1118, 1112, 173101),
 (1119, 1112, 176454),
 (1120, 1112, 179986))
START = 'campaign-my3191-t1090-verified-map'
FINAL = 'campaign-my3201-t1100-verified-map'
NAMED_SAVE_STAGE = 'save-1100-named'
CONFIRMED_SAVE_STAGE = 'save-1100-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3191.json'
PRIOR_ARCHIVE_SHA = '30f075fd25af24e9f5dd75bd800ab99362876f90bcbf77aa66a419276d8a903e'
PRIOR_NAMED = 'save-1090-named'
PRIOR_FRAME_SHA = 'a1ed4bb6075c75dcd619f3149195068a65710ec4871e6537e2a7c42311672aae'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3191-original-four-digit-save-named.private.json',
 'sha256': '19f3fbd931284709536442ca32bbc59f01c713fa17439abf30711896a68578ce'}
CURRENT_FRAME_SHA = '4d959479bdaa59fb29ea5b0e9dce27b7e2b0925dff5318036861e9ea11ec2e11'
CONFIRM_FRAME_SHA = '1d90196c45b2b0e5539b0a31aad110579dbb3404a777e05b0e24ee6c52accaaa'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1100' for year in range(3192, 3202))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3192, 3202)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
ASTEROID_AUDIT = 'campaign-my3201-original-proletarian-knot-asteroid-dust-t1100-audit.private.json'
ASTEROID_AUDIT_SHA = '7340bb7c74d9e041fe9d0f05bf53ebf07aac1fc1aa1e51db4278a8c3c3f1f584'
SCIENCE = 'campaign-my3195-original-frictionless-surfaces-and-secrets-of-the-human-brain-t1100-audit.private.json'
SCIENCE_SHA = 'd7f310e55c5bc395044a2ffc0e634f4ba66d85d1a6cd27c4b1579fe85e1ac5d4'
SCIENCE_STAGES = {'before': 'MY3194',
 'award': 'campaign-my3195-original-frictionless-surfaces-award-t1100',
 'actual_chooser': 'campaign-my3195-original-post-frictionless-surfaces-research-route-t1100',
 'selected': 'campaign-my3195-original-secrets-human-brain-selected-t1100',
 'settled': 'MY3195',
 'following_settled': 'MY3196'}

ASTEROID = 'campaign-my3198-original-proletarian-knot-asteroid-strike-t1100'
HUDDLING = 'campaign-my3195-hive-huddling-of-the-people-geosynchronous-survey-pod-t1100'
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (4339, ASTEROID, 'ok'),
         (4318, SCIENCE_STAGES['award'], 'ok'), (4319, SCIENCE_STAGES['actual_chooser'], 'offer-0'))
ORDER = ('MY3191', START, *(key for year in range(3192, 3202) for key in (
    *((HUDDLING,) if year == 3195 else ()), MARKETS[year - 3192], *((ASTEROID,) if year == 3198 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1100', f'campaign-my{year}-capital-riot-proceed-selected-t1100',
    *((SCIENCE_STAGES[k] for k in ('award', 'actual_chooser', 'selected')) if year == 3195 else ()),
    f'MY{year}',
)), NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE, FINAL)


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    links = sorted(LINKS)
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]

def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T1100 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 174
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1100 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1100.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1100 follow-on receipt')
    proof = sealed(proof_name)
    actions = scoped_actions(proof['original_actions'])
    journal = {entry['index']: entry for entry in actions}
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': source_label_year(identity),
                   'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, frame_key='frame_sha256'):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data[frame_key] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        current['source'][f'{suffix}_sha256'] = files[name]['sha256']
        return data

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{y}' for y in range(3191, 3202)}, 'Unexpected T1100 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, frame_name(stem), sealed(name), [])

    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, f'Original receipt digest differs: {name}')
        return sealed(name)

    market = pinned(MARKET_AUDIT, MARKET_AUDIT_SHA)
    require(market['unmeasured_native_turns'] == []
            and market['actual_team_slots'] == [f'player:{i}' for i in range(1, 8)]
            and len(market['points']) == 11 and len(market['market_notice_stages']) == 10,
            'Original Market observation coverage differs')
    points = {p['original_world']['name']: p for p in (*market['points'], *market['market_notice_stages'])}
    for identity in MARKET_READS:
        current = stages[identity]
        stem = source_stem(identity)
        data = witness(identity, 'market-campaign', stem=stem)
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA,
                'Original Market source or clock differs')
        current['market_witness'] = {key: data[key] for key in (
            'faction_market_native_fields', 'faction_energy', 'original_installed_headquarters', 'actual_diplomacy_context')}
        if identity == FINAL:
            continue
        point = points[stem + '.private.json']
        require(point['measured_market'] == {'name': stem + '.market-campaign.private.json',
                                            'sha256': current['source']['market-campaign_sha256']}
                and point['original_world']['sha256'] == current['source']['checkpoint_sha256']
                and point['original_frame'] == {'name': frame_name(identity), 'sha256': current['source']['frame_sha256']}
                and (point['all_faction_market'], point['all_faction_treasury'], point['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters']),
                'Original Market audit point differs from native witness')
        if identity in MARKETS:
            ack = point['original_acknowledgment']
            index = MARKET_ACKS[MARKETS.index(identity)]
            input_frame = ack['original_before_frame']
            require(point['painted_OK'] == NOTICE_OK and ack['point'] == journal[index]['point'] == [511, 432]
                    and ack['input_index'] == index and input_frame['name'] == f'action-{index}-before.png'
                    and SHA256.fullmatch(input_frame['sha256']), 'Original Market acknowledgment differs')
            if input_frame['name'] in files:
                sealed(input_frame['name'], binary=True)
                require(files[input_frame['name']]['sha256'] == input_frame['sha256'], 'Original Market input frame differs')
            current['source'].update(market_notice_audit_sha256=MARKET_AUDIT_SHA,
                                     ack_before_frame_sha256=input_frame['sha256'])
            current['displayed_market_deadline_year'] = point['painted_deadline']
            current['paint'] = notice_paint(point['painted_headlines'], NOTICE_OK)


    audit = pinned(ASTEROID_AUDIT, ASTEROID_AUDIT_SHA)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'science': project_science(pinned(SCIENCE, SCIENCE_SHA), stages, worlds, files, sealed, journal),
        'asteroid': project_asteroid(audit, market, stages, worlds, raw, files, sealed, journal),
    }
    for year in range(3192, 3202):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1100'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3201']
    data = witness('MY3201', 'dust-cloud', stem='my3201')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1101, 3201), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3201', 'living-refinery-and-aerospace', stem='my3201', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3201.private.json' and data['source_frame'] == 'my3201-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1101, 3201), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3191-my3201.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3191, 3201)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3191, 3202)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, FINAL):
        name = identity + '.terminal.private.json'
        require(identity != FINAL or files[name]['sha256'] == TERMINAL_HASH, 'Original final terminal digest differs')
        terminal, source = sealed(name), stages[identity]['source']
        turn, modal, cities, units = NAMED[identity]
        require(terminal['world'] == raw[identity]
                and all(terminal['context'][k] == v for k, v in
                        {'turn': turn, 'modal_flag': modal, 'human_mask': 2, 'alive_mask': 7,
                         'base_count': cities, 'unit_count': units}.items())
                and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
                and terminal['frame_sha256'] == source['frame_sha256']
                and terminal['original_executable_sha256'] == executable, 'Original terminal witness differs')
        source['terminal_source_sha256'] = files[name]['sha256']

    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        require(edge['save']['source'] == f'TRACE{turn}.SAV'
                and edge['receipt']['source'] == f'save-{turn}.private.json', 'Original save names differ')
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
        if turn == 1090:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4287])]
            result['seam_input'] = seam_input()
        if turn == 1100:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
            result['save_cadence'] = project_cadence(audit, receipt, files, sealed)
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                                               'owner_reported_tar_sha256': TAR_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc

def validate(doc):
    """Check normalized T1100 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1100 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1100 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1100 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3191])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1100 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1100 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint if p['id'] in ('mission-year', 'turn-complete')} == {
                ('mission-year', f"MISSION YEAR {stage['year']}"), ('turn-complete', 'TURN COMPLETE')},
                'Original settled HUD differs')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(p['id']) for p in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(p['id']): {
                    'acquired': sorted(set(p['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': p['research_target'],
                } for p, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players

    for identity, world in worlds.items():
        native = world['native']
        require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and [p['id'] for p in native['players']] == list(range(1, 8))
                and [p['id'] for p in native['players'] if p['is_human']] == [1]
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Invalid native world, grid digest or faction roster')
        registry = {entry['slot'] for entry in world['prototype_registry']}
        require(len(registry) == len(world['prototype_registry'])
                and all(unit['prototype_id'] in registry for unit in native['units']), 'Invalid prototype references')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                    f'Invalid native {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y, owner = actor['x'], actor['y'], actor['owner']
                require(native_tile(x, y) and owner in range(8)
                        and (actor['runtime_id'], owner, [x, y])
                        == (location['native_slot'], location['owner'], location['tile'])
                        and 0 <= location['tile_visibility_mask'] <= 255, 'Native actor location differs')
        require(len(world['queues']) == len(native['bases']), 'Incomplete native city queues')
        for queue, city in zip(world['queues'], native['bases'], strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'],
                        city['raw_minerals']) and isinstance(queue['waiting'], list), 'Native city queue differs')

    reject_glyph_matrices(doc)


    audits = doc['audit']
    require(audits.keys() == {'market', 'science', 'asteroid', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1100 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_science(audits['science'], stages, worlds)
    validate_asteroid(audits['asteroid'], stages, worlds)
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3191']['world']
            and stages[FINAL]['world'] == stages['MY3201']['world'], 'Original continuation seam differs')
    validate_asteroid_intakes(stages['MY3201']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3201']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3191 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [14] if o == 1 and offset == 4 else [] for o in range(1, 8)},
                'Original annual research differs')

def validate_markets(stages, worlds, audit):
    require(audit == {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)}
            and {key for key, stage in stages.items() if 'market_witness' in stage} == set(MARKET_READS),
            'Original Market endpoint inventory differs')
    for key in MARKET_READS:
        stage = stages[key]
        data = stage['market_witness']
        world = worlds[stage['world']]
        fields = data['faction_market_native_fields']
        require(fields.keys() == {f'player:{i}' for i in range(1, 8)}
                and all(v.keys() == {'deadline_turn', 'stake'} and all(type(n) is int for n in v.values())
                        for v in fields.values()) and data['faction_energy'] == energies(world)
                and data['faction_energy']['player:1'] == 0
                and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
                'Original Market channels, treasury or modality differ')
        hqs = data['original_installed_headquarters']
        require(len(hqs) == 2 and {(h['owner'], h['native_base_slot'], tuple(h['tile']), h['name']) for h in hqs}
                == {(1, 38 if stage['native']['turn'] < 1098 else 35, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3211, 3221), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1072 if year < 3217 else 1112}
                and data['faction_energy']['player:2'] == treasury
                and stage['source']['market_notice_audit_sha256'] == MARKET_AUDIT_SHA
                and SHA256.fullmatch(stage['source']['ack_before_frame_sha256'])
                and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and any(str(year) in p['label'] and p['bounds'] == [389, 333, 718, 348] for p in stage['paint']),
                'Original Market notice paint or due date differs')
    for key, (deadline, stake, treasury) in zip(SETTLED_MARKETS, MARKET_SETTLED_VALUES, strict=True):
        readback = stages[key]['market_witness']
        require(readback['faction_market_native_fields']['player:2'] == {'deadline_turn': deadline, 'stake': stake}
                and readback['faction_energy']['player:2'] == treasury, 'Original annual Market readback differs')
    for key in ('MY3201', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 179986
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1120, 'stake': 1112},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3201
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
        row('filename-caret', 'Filename caret', glyph['observed_separate_caret']),
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1101, 1100, 'my3201.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 114
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1100.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1100.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4366,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1091, 1090, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3191']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3201']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3201.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1101
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4366 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1100-before.png', before['original_before_sha256']),
                         ('save-1100-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4366-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1100], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1100], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 114, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4366,
        'original_confirm_before_frame': {'name': 'action-4366-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4366 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1100.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4287, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1090 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1090]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1090.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1090 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1090]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4287 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1090],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1090.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1100 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1090 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1100 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


def source_ref(files, ref):
    name = ref['name']
    require(Path(name).name == name and files[name]['sha256'] == ref['sha256']
            and ('bytes' not in ref or files[name]['bytes'] == ref['bytes']),
            f'Original source reference differs: {name}')
    return ref


def match_boundary(files, identity, stage, checkpoint, frame=None):
    require(source_ref(files, checkpoint)['name'] == source_stem(identity) + '.private.json'
            and checkpoint['sha256'] == stage['source']['checkpoint_sha256'],
            'Original stage checkpoint link differs')
    if frame is not None:
        require(source_ref(files, frame)['name'] == frame_name(identity)
                and frame['sha256'] == stage['source']['frame_sha256'], 'Original stage frame link differs')


def measured(identity, point):
    return row(identity, point['text'], point['bounds']) | {
        key: point[key] for key in ('raw_ocr', 'transcription') if key in point
    }


def science_paint(audit):
    receipt = audit['award']['paint']
    award = [measured('heading', receipt['heading']), measured('technology', receipt['technology']),
             measured('advance', receipt['unit_advance']), measured('linked-technology', receipt['linked_technology']),
             row('ok', 'OK', receipt['OK_bounds'])]
    receipt = audit['actual_chooser']['paint']
    offer, = receipt['actual_offers']
    chooser = [measured('heading', receipt['heading']),
               row('offer-0', offer['title']['text'], offer['card_border_bounds'])
               | {'visually_focused': offer['visually_focused']}, measured('offer-title-0', offer['title']),
               *(measured(f'offer-preview-0-{i}', p) for i, p in enumerate(offer['actual_previews']))]
    return award, chooser


def research_rows(players):
    fields = ('id', 'alive', 'owned_tech_ids', 'research_target', 'research_accumulated')
    return [{key: player[key] for key in fields} for player in players]



def project_science(audit, stages, worlds, files, sealed, journal):
    for phase, identity in SCIENCE_STAGES.items():
        entry, stage = audit[phase], stages[identity]
        match_boundary(files, identity, stage, entry['checkpoint'], entry['frame'])
        native = stage['native']
        players = worlds[stage['world']]['native']['players']
        human = players[0]
        require(research_rows(entry['all_faction_research']) == research_rows(players)
                and (entry['human_owned_technologies'], entry['human_research_target'], entry['human_accumulated_labs'])
                    == (human['owned_tech_ids'], human['research_target'], human['research_accumulated'])
                and (entry['native_turn'], entry['original_modal'], entry['total_bases'], entry['total_actors'])
                    == tuple(native[k] for k in ('turn', 'modal', 'base_count', 'unit_count')),
                'Original research event native boundary differs')
        stage['source']['research_event_sha256'] = SCIENCE_SHA
    for phase, key, index in (('award', 'original_acknowledgement', 4318),
                              ('actual_chooser', 'original_selection', 4319)):
        entry = audit[phase][key]
        frame = source_ref(files, entry['before_frame'])
        require(entry['action_index'] == index and entry['point'] == journal[index]['point']
                and frame['name'] == f'action-{index}-before.png'
                and frame['sha256'] == audit[phase]['frame']['sha256'], 'Original research input frame differs')
        sealed(frame['name'], binary=True)
        stages[SCIENCE_STAGES[phase]]['source']['ack_before_frame_sha256'] = frame['sha256']
    for phase, paint in zip(('award', 'actual_chooser'), science_paint(audit), strict=True):
        stages[SCIENCE_STAGES[phase]]['paint'] = paint
    result = {'source_sha256': SCIENCE_SHA, 'stages': SCIENCE_STAGES,
              'original_sources': {phase: {k: audit[phase][k] for k in ('checkpoint', 'frame')}
                                   for phase in SCIENCE_STAGES},
              'original_inputs': {'award': audit['award']['original_acknowledgement'],
                                  'actual_chooser': audit['actual_chooser']['original_selection']}}
    validate_science(result, stages, worlds)
    return result


def validate_science(audit, stages, worlds):
    require(audit['source_sha256'] == SCIENCE_SHA and audit['stages'] == SCIENCE_STAGES
            and audit['original_sources'].keys() == SCIENCE_STAGES.keys()
            and set(audit['original_inputs']) == {'award', 'actual_chooser'},
            'Original research event inventory differs')
    initial = None
    for (phase, identity), (turn, modal, target, labs) in zip(SCIENCE_STAGES.items(), (
        (1094, 0, 14, 264), (1095, 1, -1, 275), (1095, 1, -1, 275),
        (1095, 0, 48, 0), (1095, 0, 48, 0), (1096, 0, 48, 11),
    ), strict=True):
        stage = stages[identity]
        players = worlds[stage['world']]['native']['players']
        human = players[0]
        ownership = set(human['owned_tech_ids'])
        if phase == 'before':
            initial = ownership
        refs = audit['original_sources'][phase]
        require(refs['checkpoint']['name'] == source_stem(identity) + '.private.json'
                and refs['frame']['name'] == frame_name(identity)
                and refs['checkpoint']['sha256'] == stage['source']['checkpoint_sha256']
                and refs['frame']['sha256'] == stage['source']['frame_sha256'], 'Original research source differs')
        require((stage['native']['turn'], stage['native']['modal'], human['research_target'],
                 human['research_accumulated']) == (turn, modal, target, labs)
                and 14 not in initial and ownership == (initial if phase == 'before' else initial | {14})
                and stage['source']['research_event_sha256'] == SCIENCE_SHA, 'Original research phase differs')
    award = stages[SCIENCE_STAGES['award']]
    chooser = stages[SCIENCE_STAGES['actual_chooser']]
    require(award['world'] == chooser['world'] and award['source']['frame_sha256'] != chooser['source']['frame_sha256']
            and all(s['source']['ack_before_frame_sha256'] == s['source']['frame_sha256'] for s in (award, chooser)),
            'Original award and chooser sources differ')
    for phase, index, point, stage in (('award', 4318, [512, 658], award),
                                        ('actual_chooser', 4319, [512, 244], chooser)):
        entry = audit['original_inputs'][phase]
        require((entry['action_index'], entry['point'], entry['before_frame']['name'],
                 entry['before_frame']['sha256']) ==
                (index, point, f'action-{index}-before.png', stage['source']['frame_sha256']),
                'Original research input differs')
    require([(p['label'], p['bounds']) for p in award['paint']] == [
        ('OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', [321, 104, 701, 116]),
        ('FRICTIONLESS SURFACES', [354, 136, 672, 167]), ('CLOAKING DEVICE', [256, 474, 353, 488]),
        ('QUANTUM POWER', [517, 372, 611, 385]), ('OK', [252, 649, 772, 669])],
        'Original research award paint differs')
    require([(p['label'], p['bounds'], p['visually_focused']) for p in chooser['paint'] if 'visually_focused' in p]
            == [('SECRETS OF THE HUMAN BRAIN', [343, 143, 679, 651], True)]
            and [(p['label'], p['bounds']) for p in chooser['paint'] if p['id'].startswith('offer-preview-')]
                == [('FUNDAMENTALIST', [458, 583, 565, 593]), ('HYPNOTIC TRANCE', [460, 599, 561, 612]),
                    ('CENTAURI EMPATHY', [455, 615, 567, 628]), ('NEURAL GRAFTING', [463, 631, 559, 644])],
            'Original sole research chooser paint differs')


ASTEROID_STAGES = ('MY3197', MARKETS[6], ASTEROID, 'MY3198', 'MY3199', 'MY3200', 'MY3201')
MAX_STAGES = ('MY3195', MARKETS[4], 'campaign-my3196-capital-riot-proceed-offer-t1100', 'MY3196')
WEATHER_STAGES = ('MY3197', 'MY3198', 'MY3199', 'MY3200', 'MY3201')
REFINERY_STAGES = ('MY3191', ASTEROID, 'MY3201')
FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
PRIOR_INVENTORY = {'name': 'campaign-my3191-original-four-digit-save-before.private.json',
                   'sha256': 'f9596629bbd3b478b2989dc4fdbb42430ae8705bfef9fc1e794af4cf6fc9b505', 'bytes': 15855}
CONTOUR = TILE_COLUMNS.index('contour')
CLIMATE = TILE_COLUMNS.index('climate')


def verify_terrain(before, after, audit):
    changes = {tuple(p['tile']): p for p in audit['sampled_contour_changes']}
    changed = {tile for tile, row in before.items() if row[CONTOUR] != after[tile][CONTOUR]}
    require(before.keys() == after.keys() and changed == changes.keys() and len(changed) == len(audit['sampled_contour_changes']) == 19
            and all((changes[tile]['previous'], changes[tile]['appearing']) == (before[tile], after[tile]) for tile in changed)
            and sum(row[CLIMATE] != after[tile][CLIMATE] for tile, row in before.items()) == audit['n_sampled_climate_changes'] == 374,
            'Original complete contour or climate comparison differs')


def count_owners(rows):
    counts = {str(owner): 0 for owner in range(8)}
    for entry in rows:
        counts[str(entry['owner'])] += 1
    return counts


def validate_asteroid_intakes(witness, world):
    rows = witness['city_stored_intakes']
    require(witness['native_treasuries'] == energies(world)
            and len(rows) == len(world['native']['bases'])
            and [(r['slot'], r['owner'], r['tile']) for r in rows] ==
                [(c['runtime_id'], c['owner'], [c['x'], c['y']]) for c in world['native']['bases']]
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(v) is int for v in r['intake'].values()) for r in rows),
            'Original asteroid stored intake inventory differs')


def project_asteroid(audit, market, stages, worlds, raw, files, sealed, journal):
    require(audit['viewport']['size'] == COORDINATES['viewport_size']
            and source_ref(files, audit['separate_market_source'])['sha256'] == MARKET_AUDIT_SHA,
            'Original asteroid scope differs')
    before, after = (original_grid(raw[key]['world_tiles']) for key in (MARKETS[6], ASTEROID))
    verify_terrain(before, after, audit)
    return project_asteroid_metadata(audit, market, stages, worlds, files, sealed, journal)


def project_asteroid_metadata(audit, market, stages, worlds, files, sealed, journal):
    notice = audit['original_notice']
    stage = stages[ASTEROID]
    source_ref(files, notice['frame'])
    frame = source_ref(files, notice['exact_clicked_frame'])
    sealed(frame['name'], binary=True)
    require(normalize_action(notice['measured_actual_click']) == journal[4339]
            and notice['original_OK_bounds'] == NOTICE_OK, 'Original asteroid input differs')
    stage['paint'] = [measured(f'headline-{i}', p) for i, p in enumerate(notice['painted_headlines'])]
    stage['paint'].append(row('ok', 'OK', NOTICE_OK))
    stage['source'].update(asteroid_audit_sha256=ASTEROID_AUDIT_SHA, ack_before_frame_sha256=frame['sha256'])
    for key, field in ((MARKETS[6], 'previous'), (ASTEROID, 'appearing')):
        stages[key]['scoped_tiles'] = [dict(zip(TILE_COLUMNS, entry[field], strict=True))
                                       for entry in audit['sampled_contour_changes']]
    phases = audit['native_points']
    maximum = audit['maximum_observed_actors']
    require(maximum['original_measured_prompt'] in market['market_notice_stages']
            and maximum['original_measured_prompt']['original_world'] == {
                k: maximum['observations'][1]['world'][k] for k in ('name', 'sha256')},
            'Original maximum sample has mismatched market source')
    for identities, entries in ((ASTEROID_STAGES, phases), (MAX_STAGES, maximum['observations'])):
        for key, entry in zip(identities, entries, strict=True):
            match_boundary(files, key, stages[key], entry['world'], entry['frame'])

    refinery = []
    for key, ref in zip(REFINERY_STAGES, audit['retained_living_refinery_registry'], strict=True):
        source_ref(files, ref)
        current = stages[key]
        data = sealed(ref['name'])
        require(ref['name'] == source_stem(key) + '.living-refinery-and-aerospace.private.json'
                and (data['source_checkpoint'], data['source_checkpoint_sha256'], data['source_frame'],
                     data['source_frame_sha256'], data['source_original_session_sha256'], data['native_turn']) ==
                    (source_stem(key) + '.private.json', current['source']['checkpoint_sha256'], frame_name(key),
                     current['source']['frame_sha256'], SESSION_SHA, current['native']['turn']), 'Original Refinery source differs')
        current['source']['living-refinery-and-aerospace_sha256'] = ref['sha256']
        current['project_readback'] = {field: data[field] for field in ('original_catalogue_labels', 'project_id',
                                                                       'project_location_slot', 'city_queues_and_names')}
        refinery.append({'stage': key, 'receipt': ref})
    removed = audit['original_named_removed_site']
    require(source_ref(files, removed['observed_previous_name_source']) == refinery[0]['receipt'], 'Original removed-site name source differs')

    pending_ref = source_ref(files, audit['original_native_pending_dust'])
    pending = sealed(pending_ref['name'])
    require(pending_ref['name'] == ASTEROID + '.dust-cloud.private.json'
            and (pending['checkpoint_sha256'], pending['frame_sha256'], pending['native_turn'])
                == (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'], 1098),
            'Original pending dust source differs')
    stage['source']['dust-cloud_sha256'] = pending_ref['sha256']
    stage['intake_witness'] = dust_fields(pending)
    for key, entry in zip(WEATHER_STAGES, audit['weather_before_paused_after'], strict=True):
        current = stages[key]
        ref = source_ref(files, entry['receipt'])
        data = sealed(ref['name'])
        require(ref['name'] == source_stem(key) + '.oak-haze-native.private.json'
                and (data['native_turn'], data['checkpoint_sha256'], data['frame_sha256'], data['session_sha256'],
                     data['original_executable_sha256']) == (current['native']['turn'], current['source']['checkpoint_sha256'],
                                                            current['source']['frame_sha256'], SESSION_SHA,
                                                            CAMPAIGN_PROVENANCE['executable_sha256'])
                and data['global_stored_dust_word'] == entry['stored_global_dust']
                and [[c['city_name'], c['tile'], c['stored_intakes'], c['native_city']['runtime_id']]
                     for c in data['original_gaian_cities']] == entry['observed_city_rows']
                and all(c['native_city'] == native_city(worlds[current['world']]['native'], 1, c['tile'])
                        for c in data['original_gaian_cities']), 'Original settled weather readback differs')
        current['source']['oak-haze-native_sha256'] = ref['sha256']
    result = {'source_sha256': ASTEROID_AUDIT_SHA, 'notice': {'stage': ASTEROID, 'frame': notice['frame'],
                  'before_frame': frame, 'index': 4339, 'point': journal[4339]['point']},
              'native_points': phases, 'original_named_removed_site': removed,
              'missing_city_records': audit['missing_city_records'], 'refinery': refinery,
              'contour_changes': audit['sampled_contour_changes'], 'climate_change_count': audit['n_sampled_climate_changes'],
              'tile_columns': TILE_COLUMNS, 'weather': audit['weather_before_paused_after'], 'pending_dust_source': pending_ref,
              'maximum_observed_actors': {'value': maximum['value'], 'observations': maximum['observations'],
                                         'market_receipt': maximum['original_measured_prompt']['measured_market']}}
    validate_asteroid(result, stages, worlds)
    return result


def validate_focal_counts(entries, identities, totals, stages, worlds):
    for entry, key, (cities, units) in zip(entries, identities, totals, strict=True):
        stage = stages[key]
        world = worlds[stage['world']]['native']
        require(entry['world']['name'] == source_stem(key) + '.private.json' and entry['frame']['name'] == frame_name(key)
                and entry['world']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['frame']['sha256'] == stage['source']['frame_sha256']
                and entry['native_turn'] == stage['native']['turn']
                and entry['all_city_counts'] == count_owners(world['bases'])
                and entry['all_actor_counts'] == count_owners(world['units'])
                and (stage['native']['base_count'], stage['native']['unit_count']) == (cities, units),
                'Original focal city or actor census differs')


def validate_asteroid(audit, stages, worlds):
    require(audit['source_sha256'] == ASTEROID_AUDIT_SHA and audit['tile_columns'] == TILE_COLUMNS,
            'Original asteroid audit differs')
    validate_focal_counts(audit['native_points'], ASTEROID_STAGES,
                          ((40, 2023), (40, 2037), (37, 1623), (37, 1623), (37, 1643), (37, 1674), (37, 1674)),
                          stages, worlds)
    maximum = audit['maximum_observed_actors']
    validate_focal_counts(maximum['observations'], MAX_STAGES, ((40, 2014), (40, 2048), (40, 2014), (40, 2014)),
                          stages, worlds)
    market = stages[MAX_STAGES[1]]
    require(maximum['value'] == max(stage['native']['unit_count'] for stage in stages.values()) == 2048
            and maximum['observations'][1]['all_actor_counts'] == {
                '0': 33, '1': 13, '2': 2002, '3': 0, '4': 0, '5': 0, '6': 0, '7': 0}
            and maximum['market_receipt']['name'] == MAX_STAGES[1] + '.market-campaign.private.json'
            and maximum['market_receipt']['sha256'] == market['source']['market-campaign_sha256'],
            'Original maximum sample or its source differs')

    pending, before = (worlds[stages[key]['world']]['native'] for key in (ASTEROID, MARKETS[6]))
    missing = audit['missing_city_records']
    sites = {(2, 27, 1), (2, 31, 1), (2, 35, 1)}
    require({(c['owner'], c['x'], c['y']) for c in before['bases']}
            - {(c['owner'], c['x'], c['y']) for c in pending['bases']} == sites
            and len(missing) == len(sites)
            and max(c['runtime_id'] for c in pending['bases']) == 36,
            'Original pre-notice and pending city site difference differs')
    for item, (tile, slot, population) in zip(missing, (([27, 1], 13, 21), ([31, 1], 7, 24), ([35, 1], 9, 19)), strict=True):
        city = native_city(before, 2, tile)
        require(item == {'tile': tile, 'native_before': city}
                and (city['runtime_id'], city['population']) == (slot, population), 'Original missing city row differs')

    for key, entry, slot in zip(REFINERY_STAGES, audit['refinery'], (26, 23, 23), strict=True):
        stage = stages[key]
        world = worlds[stage['world']]
        data = stage['project_readback']
        refinery, = [c for c in data['city_queues_and_names'] if c['base_slot'] == data['project_location_slot']]
        require(entry['stage'] == key and entry['receipt']['name'] == source_stem(key) + '.living-refinery-and-aerospace.private.json'
                and entry['receipt']['sha256'] == stage['source']['living-refinery-and-aerospace_sha256']
                and data['project_id'] == 93 and data['project_location_slot'] == slot
                and (refinery['city_name'], refinery['owner'], refinery['tile']) == ('Society Grid', 2, [17, 13])
                and all(queue_fields(q) in world['queues'] for q in data['city_queues_and_names']),
                'Original installed Refinery site or queue differs')
    name = audit['original_named_removed_site']
    require(name == {'city_name': 'Proletarian Knot', 'tile': [31, 1], 'native_slot': 7,
                     'observed_previous_name_source': audit['refinery'][0]['receipt']}
            and any((q['city_name'], q['owner'], q['tile'], q['base_slot']) == ('Proletarian Knot', 2, [31, 1], 7)
                    for q in stages['MY3191']['project_readback']['city_queues_and_names']),
            'Original Proletarian Knot name linkage differs')

    changes = audit['contour_changes']
    require(len(changes) == len({tuple(c['tile']) for c in changes}) == 19
            and audit['climate_change_count'] == 374
            and all(c['previous'][1:3] == c['appearing'][1:3] == c['tile']
                    and native_tile(*c['tile']) and c['previous'][CONTOUR] != c['appearing'][CONTOUR]
                    for c in changes), 'Original contour or climate readback differs')
    site, = [c for c in changes if c['tile'] == [31, 1]]
    require((site['previous'][CONTOUR], site['appearing'][CONTOUR]) == (64, 70), 'Original named-site contour differs')
    for key, field in ((MARKETS[6], 'previous'), (ASTEROID, 'appearing')):
        require(stages[key]['scoped_tiles'] == [dict(zip(TILE_COLUMNS, c[field], strict=True)) for c in changes],
                'Original contour projection differs')

    stage = stages[ASTEROID]
    notice = audit['notice']
    require((notice['stage'], notice['index'], notice['point'], notice['frame']['name'], notice['before_frame']['name']) ==
            (ASTEROID, 4339, [511, 432], frame_name(ASTEROID), 'action-4339-before.png')
            and notice['frame']['sha256'] == stage['source']['frame_sha256']
            and notice['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] != notice['frame']['sha256']
            and stage['source']['asteroid_audit_sha256'] == ASTEROID_AUDIT_SHA
            and stage['paint'] == [
                row('headline-0', 'MAJOR ASTEROID STRIKE NEAR PROLETARIAN KNOT! MASSIVE CASUALTIES!', [389, 293, 827, 308]),
                row('headline-1', 'DUST CLOUDS WILL REDUCE GLOBAL ENERGY PRODUCTION FOR NEXT TEN', [389, 313, 810, 328]),
                row('headline-2', 'YEARS.', [388, 336, 429, 348]), row('ok', 'OK', NOTICE_OK)],
            'Original asteroid notice paint or input differs')
    witness = stage['intake_witness']
    validate_asteroid_intakes(witness, worlds[stage['world']])
    require(audit['pending_dust_source']['name'] == ASTEROID + '.dust-cloud.private.json'
            and audit['pending_dust_source']['sha256'] == stage['source']['dust-cloud_sha256']
            and witness['stored_dust_cloud_word'] == 10
            and [(c['tile'], c['intake']['energy']) for c in witness['city_stored_intakes'] if c['owner'] == 1]
                == [([0, 38], 4), ([4, 38], 3)], 'Original pending dust or energy differs')
    for key, entry, dust in zip(WEATHER_STAGES, audit['weather'], (0, 10, 9, 8, 7), strict=True):
        stage = stages[key]
        slot = 35 if dust else 38
        require(entry['native_turn'] == stage['native']['turn'] and entry['stored_global_dust'] == dust
                and entry['receipt']['name'] == source_stem(key) + '.oak-haze-native.private.json'
                and entry['receipt']['sha256'] == stage['source']['oak-haze-native_sha256']
                and entry['observed_city_rows'] == [
                    ['Children of Earth', [0, 38], [42, 2, 3 if dust else 4], slot],
                    ['Resplendent Oak', [4, 38], [33, 2, 2 if dust else 3], slot + 1]],
                'Original settled weather sample differs')


def project_cadence(audit, receipt, files, sealed):
    prior, current = [source_ref(files, ref) for ref in audit['prior_and_terminal_opened_save_inventory']]
    confirmed = source_ref(files, audit['original_final_save'])
    require(prior == PRIOR_INVENTORY and (current['name'], current['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA),
            'Original cadence inventory source differs')
    earlier, later = (sealed(ref['name'])['original_preexisting_saves'] for ref in (prior, current))
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1100, 10))}
    require(len(earlier) == 113 and len(later) == 114 and all(later[name] == value for name, value in earlier.items())
            and set(later) - set(earlier) == {'TRACE1090.SAV'}
            and later['TRACE1090.SAV'] == files['TRACE1090.SAV']
            and scheduled <= later.keys() and set(later) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and 'OAK010.SAV' not in files
            and later['OAK010.SAV'] == audit['external_file_read_only'] == {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')},
            'Original cadence continuity or foreign member differs')
    result = {'source_sha256': ASTEROID_AUDIT_SHA, 'previous_inventory': prior, 'current_inventory': current,
              'confirmed_receipt': confirmed, 'observed_preexisting_count': len(later),
              'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1100, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate Workshop fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit['source_sha256'] == ASTEROID_AUDIT_SHA and audit['previous_inventory'] == PRIOR_INVENTORY
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['confirmed_receipt']['name'], audit['confirmed_receipt']['sha256']) == ('save-1100.private.json', SAVE_HASHES[1100])
            and (audit['observed_preexisting_count'], audit['scheduled_primary_entries_through_confirmation']) == (114, 111)
            and audit['native_save_cadence'] == {'first_completed_turn': 0, 'last_completed_turn': 1100, 'step': 10}
            and audit['previous_files_byte_exact'] is True and audit['foreign_member_in_seal'] is False
            and audit['foreign_member'] == FOREIGN_SAVE and audit['foreign_member_scope'] == 'separate Workshop fork',
            'Original primary cadence differs')


if __name__ == '__main__':
    main()
