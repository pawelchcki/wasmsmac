"""Project and validate the owner-sealed original Crossfire T1030–T1040 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t960_extract import validate_intakes
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import validate_workers

MANIFEST_SHA = '04d14e70926c1926ada641af1fb090e186bc4405d74b5443dda58b24970ea8c9'
FOLLOW_ON_SHA = '84da6732745b2b3d64bb4821183d0cf7bc4d293f78d985560d1d7efd0d1f7e31'
TAR_SHA = '1199e0d79839fbe1a6a0ddb45e24dedfa5f0f0631ac6589b0eecbe6ddcabc254'
MARKET_AUDIT = 'campaign-my3141-hive-market-original-t1040-audit.private.json'
MARKET_AUDIT_SHA = '795741117a066461bae227c7d9049860b9c34811fb028e7b5edf027d028b8b57'
SAVE_NAMED = 'campaign-my3141-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '1176fde36bf8f69b8f4c7e06f5863754402bd4137ff25a964307afa74c4b10c2'
SAVE_BEFORE = 'campaign-my3141-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '4eb60c81c5694aa3ed98b9095eb09ee00906f1a5e94b4cc3ee4ca2e40c4736a3'
SAVE_HANDOFF = 'campaign-my3131-original-t1040-save-handoff.private.json'
SAVE_HANDOFF_SHA = '7969de22a995fcbba8e52eecbb8d4d87b5825aa6638822b964e1704c69b5b127'
NAMED = {'campaign-my3131-t1030-verified-map': (1031, 0, 40, 1099),
 'campaign-my3132-capital-riot-proceed-offer-t1040': (1032, 1, 40, 1119),
 'campaign-my3132-capital-riot-proceed-selected-t1040': (1032, 1, 40, 1119),
 'campaign-my3132-hive-market-initiative-notice-t1040': (1031, 1, 40, 1119),
 'campaign-my3133-capital-riot-proceed-offer-t1040': (1033, 1, 40, 1140),
 'campaign-my3133-capital-riot-proceed-selected-t1040': (1033, 1, 40, 1140),
 'campaign-my3133-hive-market-initiative-notice-t1040': (1032, 1, 40, 1140),
 'campaign-my3134-capital-riot-proceed-offer-t1040': (1034, 1, 40, 1160),
 'campaign-my3134-capital-riot-proceed-selected-t1040': (1034, 1, 40, 1160),
 'campaign-my3134-hive-market-initiative-notice-t1040': (1033, 1, 40, 1160),
 'campaign-my3135-capital-riot-proceed-offer-t1040': (1035, 1, 40, 1178),
 'campaign-my3135-capital-riot-proceed-selected-t1040': (1035, 1, 40, 1178),
 'campaign-my3135-hive-market-initiative-notice-t1040': (1034, 1, 40, 1178),
 'campaign-my3136-capital-riot-proceed-offer-t1040': (1036, 1, 40, 1199),
 'campaign-my3136-capital-riot-proceed-selected-t1040': (1036, 1, 40, 1199),
 'campaign-my3136-hive-market-initiative-notice-t1040': (1035, 1, 40, 1199),
 'campaign-my3137-capital-riot-proceed-offer-t1040': (1037, 1, 40, 1218),
 'campaign-my3137-capital-riot-proceed-selected-t1040': (1037, 1, 40, 1218),
 'campaign-my3137-hive-market-initiative-notice-t1040': (1036, 1, 40, 1218),
 'campaign-my3138-capital-riot-proceed-offer-t1040': (1038, 1, 40, 1239),
 'campaign-my3138-capital-riot-proceed-selected-t1040': (1038, 1, 40, 1239),
 'campaign-my3138-hive-market-initiative-notice-t1040': (1037, 1, 40, 1239),
 'campaign-my3139-capital-riot-proceed-offer-t1040': (1039, 1, 40, 1261),
 'campaign-my3139-capital-riot-proceed-selected-t1040': (1039, 1, 40, 1261),
 'campaign-my3139-hive-market-initiative-notice-t1040': (1038, 1, 40, 1261),
 'campaign-my3139-hive-yang-mine-geosynchronous-survey-pod-t1040': (1038, 1, 40, 1257),
 'campaign-my3140-capital-riot-proceed-offer-t1040': (1040, 1, 40, 1286),
 'campaign-my3140-capital-riot-proceed-selected-t1040': (1040, 1, 40, 1286),
 'campaign-my3140-hive-market-initiative-notice-t1040': (1039, 1, 40, 1286),
 'campaign-my3141-capital-riot-proceed-offer-t1040': (1041, 1, 40, 1310),
 'campaign-my3141-capital-riot-proceed-selected-t1040': (1041, 1, 40, 1310),
 'campaign-my3141-hive-market-initiative-notice-t1040': (1040, 1, 40, 1311),
 'campaign-my3141-t1040-verified-map': (1041, 0, 40, 1310),
 'save-1040-confirmed': (1041, 0, 40, 1310),
 'save-1040-named': (1041, 1, 40, 1310)}
SETTLED_COUNTS = ((40, 1099),
 (40, 1119),
 (40, 1140),
 (40, 1160),
 (40, 1178),
 (40, 1199),
 (40, 1218),
 (40, 1239),
 (40, 1261),
 (40, 1286),
 (40, 1310))
INPUTS = [{'index': 3818, 'action': 'click', 'point': [437, 512], 'native_year': 3131},
 {'index': 3819, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3131},
 {'index': 3821, 'action': 'click', 'point': [511, 432], 'native_year': 3132},
 {'index': 3823, 'action': 'click', 'point': [511, 452], 'native_year': 3132},
 {'index': 3824, 'action': 'click', 'point': [675, 482], 'native_year': 3132},
 {'index': 3826, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3132},
 {'index': 3828, 'action': 'click', 'point': [511, 432], 'native_year': 3133},
 {'index': 3830, 'action': 'click', 'point': [511, 452], 'native_year': 3133},
 {'index': 3831, 'action': 'click', 'point': [675, 482], 'native_year': 3133},
 {'index': 3833, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3133},
 {'index': 3835, 'action': 'click', 'point': [511, 432], 'native_year': 3134},
 {'index': 3837, 'action': 'click', 'point': [511, 452], 'native_year': 3134},
 {'index': 3838, 'action': 'click', 'point': [675, 482], 'native_year': 3134},
 {'index': 3840, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3134},
 {'index': 3842, 'action': 'click', 'point': [511, 432], 'native_year': 3135},
 {'index': 3844, 'action': 'click', 'point': [511, 452], 'native_year': 3135},
 {'index': 3845, 'action': 'click', 'point': [675, 482], 'native_year': 3135},
 {'index': 3847, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3135},
 {'index': 3849, 'action': 'click', 'point': [511, 432], 'native_year': 3136},
 {'index': 3851, 'action': 'click', 'point': [511, 452], 'native_year': 3136},
 {'index': 3852, 'action': 'click', 'point': [675, 482], 'native_year': 3136},
 {'index': 3854, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3136},
 {'index': 3856, 'action': 'click', 'point': [511, 432], 'native_year': 3137},
 {'index': 3858, 'action': 'click', 'point': [511, 452], 'native_year': 3137},
 {'index': 3859, 'action': 'click', 'point': [675, 482], 'native_year': 3137},
 {'index': 3861, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3137},
 {'index': 3863, 'action': 'click', 'point': [511, 432], 'native_year': 3138},
 {'index': 3865, 'action': 'click', 'point': [511, 452], 'native_year': 3138},
 {'index': 3866, 'action': 'click', 'point': [675, 482], 'native_year': 3138},
 {'index': 3868, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3138},
 {'index': 3870, 'action': 'click', 'point': [511, 432], 'native_year': 3138},
 {'index': 3872, 'action': 'click', 'point': [511, 432], 'native_year': 3139},
 {'index': 3874, 'action': 'click', 'point': [511, 452], 'native_year': 3139},
 {'index': 3875, 'action': 'click', 'point': [675, 482], 'native_year': 3139},
 {'index': 3877, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3139},
 {'index': 3879, 'action': 'click', 'point': [511, 432], 'native_year': 3140},
 {'index': 3881, 'action': 'click', 'point': [511, 452], 'native_year': 3140},
 {'index': 3882, 'action': 'click', 'point': [675, 482], 'native_year': 3140},
 {'index': 3884, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3140},
 {'index': 3886, 'action': 'click', 'point': [511, 432], 'native_year': 3141},
 {'index': 3888, 'action': 'click', 'point': [511, 452], 'native_year': 3141},
 {'index': 3889, 'action': 'click', 'point': [675, 482], 'native_year': 3141}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1030, 1031, 3131, 285152, '588ecea749f97383fd19aff439983944210d488882f52c4a0dc79078d4b5db52'),
 (1040, 1041, 3141, 296124, '917a09b78c991c684d6f918a42f592dab1b03329a319599bbd222e568cc9d976'))
SAVE_HASHES = {1030: '3f9228d5174dae9fb931b819a60c1496245e6d8f6d3687ee039a2e2535f1bbe7',
 1040: '42026b73a9378b379ab3708c16c7a3cfe11ededdbf2e8634ea862ea1f4deb872'}
TERMINAL_HASH = 'ddc353cc29118d9edcabd614d7baf90d45e8ff522fb7d259ebb1f6ea0b4be79d'
LABELS = {'20': 'Unified Field Theory', '88': 'Transcendent Thought'}
LABS = (((20, 99), (88, 1973)),
 ((20, 110), (88, 1973)),
 ((20, 121), (88, 1960)),
 ((20, 132), (88, 1632)),
 ((20, 143), (88, 1530)),
 ((20, 154), (88, 1285)),
 ((20, 165), (88, 1010)),
 ((20, 176), (88, 877)),
 ((20, 187), (88, 505)),
 ((20, 198), (88, 179)),
 ((20, 209), (88, 8667)))
MARKET_ACKS = (3821, 3828, 3835, 3842, 3849, 3856, 3863, 3872, 3879, 3886)
MARKET_TREASURIES = (43656, 46276, 48758, 51293, 54090, 56681, 59616, 62148, 64802, 67519)
MARKET_SETTLED_VALUES = ((1050, 1000, 41217),
 (1051, 1000, 43656),
 (1052, 1000, 46276),
 (1053, 1000, 48758),
 (1054, 1000, 51293),
 (1055, 1000, 54090),
 (1056, 1000, 56681),
 (1057, 1000, 59616),
 (1058, 1000, 62148),
 (1059, 1000, 64802),
 (1060, 1000, 67589))
START = 'campaign-my3131-t1030-verified-map'
FINAL = 'campaign-my3141-t1040-verified-map'
NAMED_SAVE_STAGE = 'save-1040-named'
CONFIRMED_SAVE_STAGE = 'save-1040-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3131.json'
PRIOR_ARCHIVE_SHA = '60b9aa70da87e01691a8ec1dbe87113d71d392f8fb6df2867fb72a7289ad5832'
PRIOR_NAMED = 'save-1030-named'
PRIOR_FRAME_SHA = '2a32b24c5f4960e8f4c3acca66c6e57d1fbb75d7f587cc9f937bdfbc87532dae'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3131-original-four-digit-save-named.private.json',
 'sha256': '66a554bc8b4486477e4a49b14266fa115fdff67962f4f61d3fed814a56254851'}
CURRENT_FRAME_SHA = '897152ed20d1740b15dd17af8572f2fa8d408e87f459ccdd1e20153946f26497'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1040' for year in range(3132, 3142))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3132, 3142)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
CAP_MINE = 'campaign-my3141-original-cap-and-yang-mine-t1040-audit.private.json'
CAP_MINE_SHA = 'd188491bd8a10828ba79afbb9f717fa1e0a173a8fc4372e936fa58657facfe61'
RESERVE = 'campaign-my3134-original-hive-reserve-no-quarter-comparison-t1040.private.json'
RESERVE_SHA = 'a37907ea78cbc507c4e09172faf45d0368059cd27464b47f97e519dd1c38045c'

CAP_STAGE = 'campaign-my3140-hive-market-initiative-notice-t1040'
CAP_STAGES = ('MY3139', CAP_STAGE, 'MY3140', 'MY3141')
MINE_STAGE = 'campaign-my3139-hive-yang-mine-geosynchronous-survey-pod-t1040'
MINE_STAGES = ('MY3138', MINE_STAGE, 'MY3139')
RESERVE_STAGES = ('campaign-my3134-hive-market-initiative-notice-t1040', 'MY3134')
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (3870, MINE_STAGE, 'ok'))
ORDER = ('MY3131', START, *(key for year in range(3132, 3142) for key in (
    *((MINE_STAGE,) if year == 3139 else ()),
    MARKETS[year - 3132],
    f'campaign-my{year}-capital-riot-proceed-offer-t1040',
    f'campaign-my{year}-capital-riot-proceed-selected-t1040',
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
            'Expected an owner-only T1040 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 168
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1040 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1040.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1040 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3131, 3142)}, 'Unexpected T1040 settlement range')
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


    cap, pods = project_boundaries(pinned(CAP_MINE, CAP_MINE_SHA), stages, worlds, files, sealed, journal)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'population_boundary': cap, 'survey_pods': pods,
        'reserve': project_reserve(pinned(RESERVE, RESERVE_SHA), market, stages, files, sealed),
    }
    for year in range(3132, 3142):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1040'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3141']
    data = witness('MY3141', 'dust-cloud', stem='my3141')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1041, 3141), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3141', 'living-refinery-and-aerospace', stem='my3141', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3141.private.json' and data['source_frame'] == 'my3141-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1041, 3141), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3131-my3141.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3131, 3141)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3131, 3142)), 'Original annual research differs')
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
        if turn == 1030:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[3818])]
            result['seam_input'] = seam_input()
        if turn == 1040:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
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
    """Check normalized T1040 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1040 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1040 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1040 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3131])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1040 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1040 element')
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
    require(audits.keys() == {'market', 'population_boundary', 'survey_pods', 'reserve', 'seam_input', 'save_game'},
            'Original T1040 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_boundaries(audits['population_boundary'], audits['survey_pods'], stages, worlds)
    validate_reserve(audits['reserve'], stages)
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3131']['world']
            and stages[FINAL]['world'] == stages['MY3141']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3141']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3141']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3131 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [] for o in range(1, 8)},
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
                == {(1, 38, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3151, 3161), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1000}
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
    for key in ('MY3141', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 67589
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1060, 'stake': 1000},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3141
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
    require((before['native_turn'], before['completed'], before['source']) == (1041, 1040, 'my3141.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 107
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1040.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1040.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3892,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1031, 1030, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3131']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3141']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3141.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1041
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3892 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1040-before.png', before['original_before_sha256']),
                         ('save-1040-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    current['source']['save_named_proof_sha256'] = SAVE_NAMED_SHA
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1040], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1040], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 107, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3892,
    } and 3892 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1040.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 3818, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1030 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1030]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1030.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1030 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1030]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 3818 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1030],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1030.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1040 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1030 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1040 digest differs')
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


CAP_FRAME = '3fb0c33a7d0d647d560823e5c9d8a18418426f7e0335c5306a86358c548efcdb'
MINE_FRAME = '4742b81b93341e337b2b31c692fbf2cfa79cc5bb24a949ea4ff01d479d0d1715'
CAP_FACILITY_SHA = 'c752cab6c63e72dd80696c0366648ef89243f65c9024ba3951cb341a2a405e49'
MINE_FACILITY_SHA = '15b81257c3b964c9966631d0b39dae6a7d2a2df7b921e700102daea6dd45c9b8'
PREVIOUS_RESERVE = 'campaign-my3117-original-hive-quarter-reserve-observations-t1020-audit.private.json'
PREVIOUS_RESERVE_SHA = '25d13179a75a85c032c18395d4493106c8e9ec578b1e6ced4c26056d7e8f78b3'


def city_boundaries(entries, identities, stages, files):
    for entry, identity in zip(entries, identities, strict=True):
        match_boundary(files, identity, stages[identity], entry['source'])
    return [{**entry, 'stage': identity} for entry, identity in zip(entries, identities, strict=True)]


def project_boundaries(audit, stages, worlds, files, sealed, journal):
    cap, mine = audit['population_boundary'], audit['yang_mine']
    end_source = stages[FINAL]['source']
    cap_ref = source_ref(files, cap['settled_facility_read'])
    mine_ref = source_ref(files, mine['settled_facility_read'])
    require(cap_ref['name'] == FINAL + '.hab-boundary-facility-read.private.json'
            and mine_ref['name'] == FINAL + '.survey-pod-builder-facilities.private.json',
            'Original terminal facility receipt names differ')
    cap_read, mine_read = sealed(cap_ref['name']), sealed(mine_ref['name'])
    for receipt, session in ((cap_read, 'session_sha256'), (mine_read, 'original_session_sha256')):
        require((receipt['source'], receipt['source_sha256'], receipt['native_turn'], receipt[session])
                == (FINAL + '.private.json', end_source['checkpoint_sha256'], 1041, SESSION_SHA),
                'Original terminal facility source differs')
    require(mine_read['frame_sha256'] == end_source['frame_sha256'], 'Original terminal Yang Mine frame differs')
    end_source.update(hab_boundary_facility_sha256=cap_ref['sha256'], survey_pod_facilities_sha256=mine_ref['sha256'])

    cap_stage = stages[CAP_STAGE]
    cap_boundaries = city_boundaries(cap['native_city_boundaries'], CAP_STAGES, stages, files)
    cap_frame = source_ref(files, cap['frame'])
    cap_stage['source']['population_notice_audit_sha256'] = CAP_MINE_SHA
    cap_stage['paint'].extend(measured(f'population-hud-{i}', p) | {'role': 'text'}
                              for i, p in enumerate(cap['painted_message']))
    cap_stage['city_witness'] = {'base': cap_boundaries[1]['city']}
    cap_terminal = {'base': cap_read['actual_city'], 'city_name': cap_read['actual_city_name'],
                    'labels': cap_read['actual_facility_catalogue'],
                    'installed_facility_bits': cap_read['installed_facility_bits']}
    cap_result = {'source_sha256': CAP_MINE_SHA, 'paint_stage': CAP_STAGE, 'frame': cap_frame,
                  'native_city_boundaries': cap_boundaries, 'terminal_stage': FINAL,
                  'facility_source': cap_ref, 'terminal_city': cap_terminal}

    notice = source_ref(files, mine['original_notice'])
    before = source_ref(files, mine['corresponding_clicked_frame'])
    after = source_ref(files, mine['next_original_view'])
    after_click = 'action-3870-after.png'
    require(files[after_click]['sha256'] == after['sha256'] and files[after_click]['bytes'] == after['bytes'],
            'Original Yang Mine following frame differs from acknowledgment after-frame')
    for frame in (before['name'], after['name'], after_click):
        sealed(frame, binary=True)
    require(normalize_action(mine['measured_original_click']) == journal[3870] and mine['original_OK'] == NOTICE_OK,
            'Original Yang Mine acknowledgment differs')
    boundaries = city_boundaries(mine['native_city_boundaries'], MINE_STAGES, stages, files)
    stage = stages[MINE_STAGE]
    stage['paint'] = [measured('headline-0', mine['painted_notice']), row('ok', 'OK', NOTICE_OK)]
    stage['source'].update(survey_pod_audit_sha256=CAP_MINE_SHA, ack_before_frame_sha256=before['sha256'],
                           ack_after_frame_sha256=after['sha256'])
    stage['original_builders'] = {'current_original_cities': [{'city_name': 'Yang Mine', 'city': boundaries[1]['city']}]}
    queues = [next(q for q in worlds[stages[identity]['world']]['queues'] if q['base_slot'] == 29)
              for identity in MINE_STAGES]
    pod_result = {'source_sha256': CAP_MINE_SHA, 'terminal_stage': FINAL, 'installed_facilities_source': mine_ref,
                  'observations': [{'stages': list(MINE_STAGES), 'native_city_boundaries': boundaries,
                                    'production_queues': queues, 'notice_frame': notice,
                                    'original_acknowledgement': {'action_index': 3870, 'point': journal[3870]['point'],
                                                                 'actual_before_frame': before, 'actual_after_frame': {
                                                                     'name': after_click, **files[after_click]}},
                                    'next_original_view': after,
                                    'terminal_city': {'base': mine_read['named_current_sites']['Yang Mine'],
                                                      'city_name': 'Yang Mine',
                                                      'labels': mine_read['checked_original_facility_label_entries'],
                                                      'installed_facility_ids': mine_read['installed_facility_ids']['Yang Mine']}}]}
    validate_boundaries(cap_result, pod_result, stages, worlds)
    return cap_result, pod_result


def validate_city_boundaries(entries, identities, clocks, owner, slot, tile, stages, worlds):
    for entry, identity, clock in zip(entries, identities, clocks, strict=True):
        stage = stages[identity]
        require(entry['stage'] == identity and entry['observed_native_turn'] == stage['native']['turn'] == clock
                and entry['source']['name'] == source_stem(identity) + '.private.json'
                and entry['source']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['city'] == native_city(worlds[stage['world']]['native'], owner, tile)
                and entry['city']['runtime_id'] == slot, 'Original focal city or checkpoint differs')


def validate_boundaries(cap, pods, stages, worlds):
    end = stages[FINAL]
    native = worlds[end['world']]['native']
    require(cap['source_sha256'] == pods['source_sha256'] == CAP_MINE_SHA
            and cap['terminal_stage'] == pods['terminal_stage'] == FINAL and end['native']['turn'] == 1041
            and cap['facility_source']['sha256'] == end['source']['hab_boundary_facility_sha256'] == CAP_FACILITY_SHA
            and pods['installed_facilities_source']['sha256'] == end['source']['survey_pod_facilities_sha256'] == MINE_FACILITY_SHA,
            'Original focal facility evidence differs')
    cap_stage = stages[CAP_STAGE]
    require(cap['paint_stage'] == CAP_STAGE and cap['frame']['name'] == frame_name(CAP_STAGE)
            and cap['frame']['sha256'] == cap_stage['source']['frame_sha256'] == CAP_FRAME
            and cap_stage['source']['population_notice_audit_sha256'] == CAP_MINE_SHA
            and [(p['label'], p['bounds'], p['role']) for p in cap_stage['paint'] if p['id'].startswith('population-hud-')]
                == [('CHILDREN OF EARTH HAS REACHED ITS MAXIMUM POPULATION UNTIL A HABITATION DOME',
                     [294, 588, 723, 599], 'text'), ('IS BUILT.', [294, 602, 331, 611], 'text')],
            'Original population notice geometry or frame differs')
    readings = cap['native_city_boundaries']
    validate_city_boundaries(readings, CAP_STAGES, (1039, 1039, 1040, 1041), 1, 38, [0, 38], stages, worlds)
    for entry, nutrient in zip(readings, (66, 66, 80, 94), strict=True):
        city = entry['city']
        require(tuple(city[k] for k in ('population', 'workers', 'specialists', 'worked_mask', 'raw_nutrients'))
                == (14, 12, 2, 8191, nutrient), 'Original population boundary city fields differ')
    require(cap['terminal_city'] == {
        'base': native_city(native, 1, [0, 38]), 'city_name': 'Children of Earth',
        'labels': {'24': 'Hab Complex', '25': 'Habitation Dome'}, 'installed_facility_bits': {'24': True, '25': False}},
        'Original Hab Complex and Habitation Dome readback differs')

    (mine,) = pods['observations']
    stage = stages[MINE_STAGE]
    require(mine['stages'] == list(MINE_STAGES), 'Original Yang Mine stage sequence differs')
    validate_city_boundaries(mine['native_city_boundaries'], MINE_STAGES, (1038, 1038, 1039), 2, 29, [21, 9], stages, worlds)
    for identity, queue, project, stock in zip(MINE_STAGES, mine['production_queues'], (-41, -41, -30), (130, 3, 17), strict=True):
        require(queue in worlds[stages[identity]['world']]['queues']
                and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                == (2, 29, [21, 9], project, stock), 'Original Yang Mine queue differs')
    terminal, ack, following = (mine[k] for k in ('terminal_city', 'original_acknowledgement', 'next_original_view'))
    require(terminal['base'] == native_city(native, 2, [21, 9]) and terminal['base']['runtime_id'] == 29
            and terminal['city_name'] == 'Yang Mine' and 41 in terminal['installed_facility_ids']
            and terminal['labels']['41'] == 'Geosynchronous Survey Pod' and terminal['labels']['30'] == 'Bioenhancement Center'
            and stage['original_builders'] == {'current_original_cities': [{
                'city_name': 'Yang Mine', 'city': mine['native_city_boundaries'][1]['city']}]}
            and stage['source']['survey_pod_audit_sha256'] == CAP_MINE_SHA
            and mine['notice_frame']['name'] == frame_name(MINE_STAGE)
            and mine['notice_frame']['sha256'] == stage['source']['frame_sha256'] == MINE_FRAME
            and stage['paint'] == [row('headline-0', 'YANG MINE (HIVE) BUILDS GEOSYNCHRONOUS SURVEY POD.', [388, 293, 764, 308]),
                                   row('ok', 'OK', NOTICE_OK)]
            and (ack['action_index'], ack['point']) == (3870, [511, 432])
            and ack['actual_before_frame']['name'] == 'action-3870-before.png'
            and ack['actual_before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] == MINE_FRAME
            and ack['actual_after_frame']['name'] == 'action-3870-after.png' and following['name'] == 'pending-3871.png'
            and ack['actual_after_frame']['sha256'] == following['sha256'] == stage['source']['ack_after_frame_sha256'] != MINE_FRAME,
            'Original Yang Mine paint, acknowledgment or terminal facility differs')


def project_reserve(audit, market, stages, files, sealed):
    earlier = source_ref(files, audit['earlier_exact_audit'])
    current = source_ref(files, audit['current_exact_market_audit'])
    require((earlier['name'], earlier['sha256']) == (PREVIOUS_RESERVE, PREVIOUS_RESERVE_SHA)
            and (current['name'], current['sha256']) == (MARKET_AUDIT, MARKET_AUDIT_SHA), 'Original market audit links differ')
    history = sealed(earlier['name'])
    require(audit['earlier_settled_native_turns'] == [p['settled_native_turn'] for p in history['recorded_pairs']],
            'Earlier original reserve sample years differ')
    phases = [audit['observed_current_pending'], audit['observed_current_settled']]
    for phase, entries in zip(phases, (market['market_notice_stages'], market['points']), strict=True):
        require(phase in entries, 'Original reserve current readback differs from market audit')
        for key in ('measured_market', 'original_world', 'original_frame'):
            source_ref(files, phase[key])
    result = {'source_sha256': RESERVE_SHA, 'earlier_exact_audit': earlier, 'current_exact_market_audit': current,
              'earlier_samples': history['recorded_pairs'], 'current_stages': list(RESERVE_STAGES), 'current_phases': phases}
    validate_reserve(result, stages)
    return result


def validate_reserve(audit, stages):
    require(audit['source_sha256'] == RESERVE_SHA and audit['current_stages'] == list(RESERVE_STAGES)
            and (audit['earlier_exact_audit']['name'], audit['earlier_exact_audit']['sha256']) ==
                (PREVIOUS_RESERVE, PREVIOUS_RESERVE_SHA)
            and (audit['current_exact_market_audit']['name'], audit['current_exact_market_audit']['sha256']) ==
                (MARKET_AUDIT, MARKET_AUDIT_SHA), 'Original reserve comparison evidence differs')
    for p, values in zip(audit['earlier_samples'], ((983, 2768, 692), (1000, 26985, 6746), (1017, 37025, 9256)), strict=True):
        require(tuple(p[k] for k in ('settled_native_turn', 'original_pending_wallet', 'original_settled_wallet')) == values,
                'Earlier original reserve readback differs')
    for identity, phase, turn in zip(RESERVE_STAGES, audit['current_phases'], (1033, 1034), strict=True):
        stage = stages[identity]
        readback = stage['market_witness']
        require(phase['native_turn'] == stage['native']['turn'] == turn
                and (phase['all_faction_market'], phase['all_faction_treasury'], phase['installed_headquarters']) ==
                    (readback['faction_market_native_fields'], readback['faction_energy'], readback['original_installed_headquarters'])
                and phase['all_faction_market']['player:2'] == {'deadline_turn': 1053, 'stake': 1000}
                and phase['all_faction_treasury']['player:2'] == 48758,
                'Original current reserve values differ')
        for key, suffix, name in (('measured_market', 'market-campaign_sha256', source_stem(identity) + '.market-campaign.private.json'),
                                  ('original_world', 'checkpoint_sha256', source_stem(identity) + '.private.json'),
                                  ('original_frame', 'frame_sha256', frame_name(identity))):
            require(phase[key]['name'] == name and phase[key]['sha256'] == stage['source'][suffix],
                    'Original reserve phase source differs')


if __name__ == '__main__':
    main()
