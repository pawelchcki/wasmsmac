"""Project and validate the owner-sealed original Crossfire T1020–T1030 continuation."""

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

MANIFEST_SHA = '62af524ee3402f268f3cc7fa1cb12774a5308aa4475f6e015e659a0056a027d7'
FOLLOW_ON_SHA = '75f4ce16e98cc5cd2da8e72af738cd19c48c1950b63bd95a6253a380c8e6751b'
TAR_SHA = '38bf64dfabdfa961b9256b8a58b8871a138450fb81dd55e14a18864b90551ab0'
MARKET_AUDIT = 'campaign-my3131-hive-market-original-t1030-audit.private.json'
MARKET_AUDIT_SHA = '9e408049186873d97957cb4ccb3f9f81810499f7409293a6a5fdbf721751707b'
SAVE_NAMED = 'campaign-my3131-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '66a554bc8b4486477e4a49b14266fa115fdff67962f4f61d3fed814a56254851'
SAVE_BEFORE = 'campaign-my3131-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '5544c02f9b2c85ec05e62a7135147408e95dce1392859dbd0f2e68d46fee4635'
SAVE_HANDOFF = 'campaign-my3121-original-t1030-save-handoff.private.json'
SAVE_HANDOFF_SHA = '95c9d80a0b4fc25ad3bc68ae4933a957d3c01001a7f5b61e48ce22924f24fca0'
NAMED = {'campaign-my3121-t1020-verified-map': (1021, 0, 40, 928),
 'campaign-my3122-capital-riot-proceed-offer-t1030': (1022, 1, 40, 944),
 'campaign-my3122-capital-riot-proceed-selected-t1030': (1022, 1, 40, 944),
 'campaign-my3122-hive-market-initiative-notice-t1030': (1021, 1, 40, 944),
 'campaign-my3122-original-matter-compression-award-t1030': (1022, 1, 40, 944),
 'campaign-my3122-original-post-matter-compression-research-route-t1030': (1022, 1, 40, 944),
 'campaign-my3122-original-unified-field-theory-selected-t1030': (1022, 0, 40, 944),
 'campaign-my3123-capital-riot-proceed-offer-t1030': (1023, 1, 40, 962),
 'campaign-my3123-capital-riot-proceed-selected-t1030': (1023, 1, 40, 962),
 'campaign-my3123-hive-market-initiative-notice-t1030': (1022, 1, 40, 962),
 'campaign-my3123-hive-seat-of-proper-thought-geosynchronous-survey-pod-t1030': (1022, 1, 40, 959),
 'campaign-my3124-capital-riot-proceed-offer-t1030': (1024, 1, 40, 979),
 'campaign-my3124-capital-riot-proceed-selected-t1030': (1024, 1, 40, 979),
 'campaign-my3124-hive-market-initiative-notice-t1030': (1023, 1, 40, 979),
 'campaign-my3125-capital-riot-proceed-offer-t1030': (1025, 1, 40, 996),
 'campaign-my3125-capital-riot-proceed-selected-t1030': (1025, 1, 40, 996),
 'campaign-my3125-hive-great-clustering-geosynchronous-survey-pod-t1030': (1024, 1, 40, 996),
 'campaign-my3125-hive-market-initiative-notice-t1030': (1024, 1, 40, 996),
 'campaign-my3126-capital-riot-proceed-offer-t1030': (1026, 1, 40, 1013),
 'campaign-my3126-capital-riot-proceed-selected-t1030': (1026, 1, 40, 1013),
 'campaign-my3126-hive-market-initiative-notice-t1030': (1025, 1, 40, 1013),
 'campaign-my3127-capital-riot-proceed-offer-t1030': (1027, 1, 40, 1029),
 'campaign-my3127-capital-riot-proceed-selected-t1030': (1027, 1, 40, 1029),
 'campaign-my3127-hive-market-initiative-notice-t1030': (1026, 1, 40, 1031),
 'campaign-my3128-capital-riot-proceed-offer-t1030': (1028, 1, 40, 1046),
 'campaign-my3128-capital-riot-proceed-selected-t1030': (1028, 1, 40, 1046),
 'campaign-my3128-hive-market-initiative-notice-t1030': (1027, 1, 40, 1046),
 'campaign-my3129-capital-riot-proceed-offer-t1030': (1029, 1, 40, 1062),
 'campaign-my3129-capital-riot-proceed-selected-t1030': (1029, 1, 40, 1062),
 'campaign-my3129-hive-market-initiative-notice-t1030': (1028, 1, 40, 1062),
 'campaign-my3129-hive-un-equality-village-geosynchronous-survey-pod-t1030': (1028, 1, 40, 1053),
 'campaign-my3129-hive-un-information-agency-geosynchronous-survey-pod-t1030': (1028, 1, 40, 1050),
 'campaign-my3130-capital-riot-proceed-offer-t1030': (1030, 1, 40, 1082),
 'campaign-my3130-capital-riot-proceed-selected-t1030': (1030, 1, 40, 1082),
 'campaign-my3130-hive-market-initiative-notice-t1030': (1029, 1, 40, 1082),
 'campaign-my3131-capital-riot-proceed-offer-t1030': (1031, 1, 40, 1099),
 'campaign-my3131-capital-riot-proceed-selected-t1030': (1031, 1, 40, 1099),
 'campaign-my3131-hive-market-initiative-notice-t1030': (1030, 1, 40, 1099),
 'campaign-my3131-t1030-verified-map': (1031, 0, 40, 1099),
 'save-1030-confirmed': (1031, 0, 40, 1099),
 'save-1030-named': (1031, 1, 40, 1099)}
SETTLED_COUNTS = ((40, 928),
 (40, 944),
 (40, 962),
 (40, 979),
 (40, 996),
 (40, 1013),
 (40, 1029),
 (40, 1046),
 (40, 1062),
 (40, 1082),
 (40, 1099))
INPUTS = [{'index': 3735, 'action': 'click', 'point': [437, 512], 'native_year': 3121},
 {'index': 3736, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3121},
 {'index': 3738, 'action': 'click', 'point': [511, 432], 'native_year': 3122},
 {'index': 3740, 'action': 'click', 'point': [511, 452], 'native_year': 3122},
 {'index': 3741, 'action': 'click', 'point': [675, 482], 'native_year': 3122},
 {'index': 3743, 'action': 'click', 'point': [512, 658], 'native_year': 3122},
 {'index': 3744, 'action': 'click', 'point': [681, 246], 'native_year': 3122},
 {'index': 3746, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3122},
 {'index': 3748, 'action': 'click', 'point': [511, 432], 'native_year': 3122},
 {'index': 3750, 'action': 'click', 'point': [511, 432], 'native_year': 3123},
 {'index': 3752, 'action': 'click', 'point': [511, 452], 'native_year': 3123},
 {'index': 3753, 'action': 'click', 'point': [675, 482], 'native_year': 3123},
 {'index': 3755, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3123},
 {'index': 3757, 'action': 'click', 'point': [511, 432], 'native_year': 3124},
 {'index': 3759, 'action': 'click', 'point': [511, 452], 'native_year': 3124},
 {'index': 3760, 'action': 'click', 'point': [675, 482], 'native_year': 3124},
 {'index': 3762, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3124},
 {'index': 3764, 'action': 'click', 'point': [511, 432], 'native_year': 3124},
 {'index': 3766, 'action': 'click', 'point': [511, 432], 'native_year': 3125},
 {'index': 3768, 'action': 'click', 'point': [511, 452], 'native_year': 3125},
 {'index': 3769, 'action': 'click', 'point': [675, 482], 'native_year': 3125},
 {'index': 3771, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3125},
 {'index': 3773, 'action': 'click', 'point': [511, 432], 'native_year': 3126},
 {'index': 3775, 'action': 'click', 'point': [511, 452], 'native_year': 3126},
 {'index': 3776, 'action': 'click', 'point': [675, 482], 'native_year': 3126},
 {'index': 3778, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3126},
 {'index': 3780, 'action': 'click', 'point': [511, 432], 'native_year': 3127},
 {'index': 3782, 'action': 'click', 'point': [511, 452], 'native_year': 3127},
 {'index': 3783, 'action': 'click', 'point': [675, 482], 'native_year': 3127},
 {'index': 3785, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3127},
 {'index': 3787, 'action': 'click', 'point': [511, 432], 'native_year': 3128},
 {'index': 3789, 'action': 'click', 'point': [511, 452], 'native_year': 3128},
 {'index': 3790, 'action': 'click', 'point': [675, 482], 'native_year': 3128},
 {'index': 3792, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3128},
 {'index': 3794, 'action': 'click', 'point': [511, 432], 'native_year': 3128},
 {'index': 3796, 'action': 'click', 'point': [511, 432], 'native_year': 3128},
 {'index': 3798, 'action': 'click', 'point': [511, 432], 'native_year': 3129},
 {'index': 3800, 'action': 'click', 'point': [511, 452], 'native_year': 3129},
 {'index': 3801, 'action': 'click', 'point': [675, 482], 'native_year': 3129},
 {'index': 3803, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3129},
 {'index': 3805, 'action': 'click', 'point': [511, 432], 'native_year': 3130},
 {'index': 3807, 'action': 'click', 'point': [511, 452], 'native_year': 3130},
 {'index': 3808, 'action': 'click', 'point': [675, 482], 'native_year': 3130},
 {'index': 3810, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3130},
 {'index': 3812, 'action': 'click', 'point': [511, 432], 'native_year': 3131},
 {'index': 3814, 'action': 'click', 'point': [511, 452], 'native_year': 3131},
 {'index': 3815, 'action': 'click', 'point': [675, 482], 'native_year': 3131}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1020, 1021, 3121, 276260, '5e06c9305ab38f70c919e209246b93909a747d804c8361bacad2fc2cb4cd66b5'),
 (1030, 1031, 3131, 285152, '588ecea749f97383fd19aff439983944210d488882f52c4a0dc79078d4b5db52'))
SAVE_HASHES = {1020: '97163f26bd5741c31031f462438a91808702add1a70067c6965c821dc0be18db',
 1030: '3f9228d5174dae9fb931b819a60c1496245e6d8f6d3687ee039a2e2535f1bbe7'}
TERMINAL_HASH = '528a1b5435f706541d9bd4454180bc50c57024084e4c7a54762ad6cf67fb0583'
LABELS = {'19': 'Matter Compression', '20': 'Unified Field Theory', '88': 'Transcendent Thought'}
LABS = (((19, 238), (88, 1922)),
 ((20, 0), (88, 1937)),
 ((20, 11), (88, 1940)),
 ((20, 22), (88, 1940)),
 ((20, 33), (88, 1940)),
 ((20, 44), (88, 1943)),
 ((20, 55), (88, 1943)),
 ((20, 66), (88, 1943)),
 ((20, 77), (88, 1957)),
 ((20, 88), (88, 1973)),
 ((20, 99), (88, 1973)))
MARKET_ACKS = (3738, 3750, 3757, 3766, 3773, 3780, 3787, 3798, 3805, 3812)
MARKET_TREASURIES = (20144, 22168, 24445, 26723, 29189, 31565, 33894, 35982, 38626, 41217)
MARKET_SETTLED_VALUES = ((1040, 1000, 17818),
 (1041, 1000, 20144),
 (1042, 1000, 22168),
 (1043, 1000, 24445),
 (1044, 1000, 26723),
 (1045, 1000, 29189),
 (1046, 1000, 31635),
 (1047, 1000, 33894),
 (1048, 1000, 35982),
 (1049, 1000, 38626),
 (1050, 1000, 41217))
START = 'campaign-my3121-t1020-verified-map'
FINAL = 'campaign-my3131-t1030-verified-map'
NAMED_SAVE_STAGE = 'save-1030-named'
CONFIRMED_SAVE_STAGE = 'save-1030-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3121.json'
PRIOR_ARCHIVE_SHA = '38a8a1831dbf5f0da9803454227b0ba69e131d250d951245db4bd350dd294f68'
PRIOR_NAMED = 'save-1020-named'
PRIOR_FRAME_SHA = 'f38ca1a44c4eea06ab01385fe261af9860804ebf2556d2af26f820a39ada7788'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3121-original-four-digit-save-named.private.json',
 'sha256': 'bb3763f3498aa2de0e561f6835181a94d1391971d7955af518be0d424bdfb9c8'}
CURRENT_FRAME_SHA = '2a32b24c5f4960e8f4c3acca66c6e57d1fbb75d7f587cc9f937bdfbc87532dae'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1030' for year in range(3122, 3132))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3122, 3132)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
SCIENCE = 'campaign-my3122-original-matter-compression-and-unified-field-theory-t1030-audit.private.json'
SCIENCE_SHA = 'c603a4e514b3ffddb6a0b01dbc83ca548709d84ac7f90cbc68b25984df032b7e'
PODS = 'campaign-my3131-original-hive-survey-pod-announcements-t1030-audit.private.json'
PODS_SHA = 'dda6cfe9b753d5c92489c319f47c4033cbe86f76cb75674c55485a790750c064'
FACILITIES = 'campaign-my3131-original-hive-survey-pod-facility-supplement-t1030.private.json'
FACILITIES_SHA = '6679bf6d22a737c0bb920856f75c20d27819055804512d4de509048e0456a501'
SCIENCE_STAGES = {'before': 'MY3121',
 'award': 'campaign-my3122-original-matter-compression-award-t1030',
 'actual_chooser': 'campaign-my3122-original-post-matter-compression-research-route-t1030',
 'selected': 'campaign-my3122-original-unified-field-theory-selected-t1030',
 'settled': 'MY3122',
 'following_settled': 'MY3123'}
POD_STAGES = ((3123,
  'Seat of Proper Thought',
  23,
  [20, 28],
  'campaign-my3123-hive-seat-of-proper-thought-geosynchronous-survey-pod-t1030',
  3748,
  (121, 26, 39)),
 (3125,
  'Great Clustering',
  33,
  [33, 13],
  'campaign-my3125-hive-great-clustering-geosynchronous-survey-pod-t1030',
  3764,
  (109, 9, 22)),
 (3129,
  'U.N. Information Agency',
  6,
  [12, 48],
  'campaign-my3129-hive-un-information-agency-geosynchronous-survey-pod-t1030',
  3794,
  (154, 45, 56)),
 (3129,
  'U.N. Equality Village',
  12,
  [18, 60],
  'campaign-my3129-hive-un-equality-village-geosynchronous-survey-pod-t1030',
  3796,
  (113, 1, 15)))

LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True),
         (3743, SCIENCE_STAGES['award'], 'ok'), (3744, SCIENCE_STAGES['actual_chooser'], 'offer-1'),
         *((ack, stage, 'ok') for _, _, _, _, stage, ack, _ in POD_STAGES))
ORDER = ('MY3121', START, *(key for year in range(3122, 3132) for key in (
    *(stage for y, _, _, _, stage, _, _ in POD_STAGES if y == year),
    MARKETS[year - 3122],
    f'campaign-my{year}-capital-riot-proceed-offer-t1030',
    f'campaign-my{year}-capital-riot-proceed-selected-t1030',
    *((SCIENCE_STAGES[k] for k in ('award', 'actual_chooser', 'selected')) if year == 3122 else ()),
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
            'Expected an owner-only T1030 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 193
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1030 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1030.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1030 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3121, 3132)}, 'Unexpected T1030 settlement range')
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


    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'science': project_science(pinned(SCIENCE, SCIENCE_SHA), stages, worlds, files, sealed, journal),
        'survey_pods': project_pods(pinned(PODS, PODS_SHA), pinned(FACILITIES, FACILITIES_SHA),
                                   stages, worlds, raw, files, sealed, journal),
    }
    for year in range(3122, 3132):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1030'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3131']
    data = witness('MY3131', 'dust-cloud', stem='my3131')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1031, 3131), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3131', 'living-refinery-and-aerospace', stem='my3131', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3131.private.json' and data['source_frame'] == 'my3131-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1031, 3131), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3121-my3131.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3121, 3131)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3121, 3132)), 'Original annual research differs')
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
        if turn == 1020:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[3735])]
            result['seam_input'] = seam_input()
        if turn == 1030:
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
    """Check normalized T1030 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1030 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1030 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1030 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3121])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1030 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1030 element')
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
    require(audits.keys() == {'market', 'science', 'survey_pods', 'seam_input', 'save_game'},
            'Original T1030 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_science(audits['science'], stages, worlds)
    validate_pods(audits['survey_pods'], stages, worlds)
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3121']['world']
            and stages[FINAL]['world'] == stages['MY3131']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3131']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3131']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3121 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [19] if o == 1 and offset == 1 else [] for o in range(1, 8)},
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
    for key, year, treasury in zip(MARKETS, range(3141, 3151), MARKET_TREASURIES, strict=True):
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
    for key in ('MY3131', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 41217
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1050, 'stake': 1000},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3131
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1031, 1030, 'my3131.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 106
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1030.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1030.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] is None
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3818,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1021, 1020, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3121']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3131']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3131.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1031
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3818 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1030-before.png', before['original_before_sha256']),
                         ('save-1030-opened.png', before['original_opened_sha256'])):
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
        'save_receipt_sha256': SAVE_HASHES[1030], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1030], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 106, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3818,
    } and 3818 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1030.SAV', [366, 482, 459, 491])]
            and not any(p['id'] == 'filename-caret' for p in stage['paint'])
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 3735, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1020 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1020]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1020.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1020 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1020]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 3735 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1020],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1020.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1030 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1020 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1030 digest differs')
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
             *(measured(f'advance-{i}', p) for i, p in enumerate(receipt['unit_advances'])),
             measured('linked-technology', receipt['linked_technology']), row('ok', 'OK', receipt['OK_bounds'])]
    receipt = audit['actual_chooser']['paint']
    chooser = [measured('heading', receipt['heading'])]
    for i, offer in enumerate(receipt['actual_offers']):
        chooser.extend([
            row(f'offer-{i}', offer['title']['text'], offer['card_border_bounds'])
            | {'visually_focused': offer['visually_focused']},
            measured(f'offer-title-{i}', offer['title']),
        ])
        if 'original_preview' in offer:
            chooser.append(measured(f'offer-preview-{i}', offer['original_preview']))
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
    for phase, key, index in (('award', 'original_acknowledgement', 3743),
                              ('actual_chooser', 'original_selection', 3744)):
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
        (1021, 0, 19, 238), (1022, 1, -1, 249), (1022, 1, -1, 249),
        (1022, 0, 20, 0), (1022, 0, 20, 0), (1023, 0, 20, 11),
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
                and 19 not in initial and ownership == (initial if phase == 'before' else initial | {19})
                and stage['source']['research_event_sha256'] == SCIENCE_SHA, 'Original research phase differs')
    award = stages[SCIENCE_STAGES['award']]
    chooser = stages[SCIENCE_STAGES['actual_chooser']]
    require(award['world'] == chooser['world'] and award['source']['frame_sha256'] != chooser['source']['frame_sha256']
            and all(s['source']['ack_before_frame_sha256'] == s['source']['frame_sha256'] for s in (award, chooser)),
            'Original award and chooser sources differ')
    for phase, index, point, stage in (('award', 3743, [512, 658], award),
                                        ('actual_chooser', 3744, [681, 246], chooser)):
        entry = audit['original_inputs'][phase]
        require((entry['action_index'], entry['point'], entry['before_frame']['name'],
                 entry['before_frame']['sha256']) ==
                (index, point, f'action-{index}-before.png', stage['source']['frame_sha256']),
                'Original research input differs')
    a = {p['id']: (p['label'], p['bounds']) for p in award['paint']}
    c = {p['id']: p for p in chooser['paint']}
    require(a == {
        'heading': ('OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', [321, 104, 701, 116]),
        'technology': ('MATTER COMPRESSION', [360, 136, 666, 175]),
        'advance-0': ('NEUTRONIUM ARMOR (8)', [256, 474, 385, 488]),
        'advance-1': ('FUEL NANOCELLS', [256, 491, 345, 504]),
        'linked-technology': ('SUPER TENSILE SOLIDS', [517, 372, 642, 386]),
        'ok': ('OK', [252, 649, 772, 669]),
    } and [k for k in c if k.startswith('offer-') and k[6:].isdigit()] == ['offer-0', 'offer-1']
        and c['offer-0'] == row('offer-0', 'SECRETS OF THE HUMAN BRAIN', [172, 143, 508, 651]) | {'visually_focused': True}
        and c['offer-1'] == row('offer-1', 'UNIFIED FIELD THEORY', [512, 143, 850, 651]) | {'visually_focused': False}
        and c['offer-preview-1'] == row('offer-preview-1', 'TACHYON BOLT (12)', [620, 583, 739, 596]),
        'Original research paint, focus or offer inventory differs')


def project_pods(audit, supplement, stages, worlds, raw, files, sealed, journal):
    names_ref = source_ref(files, audit['named_sites_and_checked_facility_list'])
    facilities_ref = source_ref(files, supplement['settled_catalogue_and_installed_native_read'])
    require(source_ref(files, supplement['all_announcements'])['sha256'] == PODS_SHA,
            'Original Survey Pod supplement refers to another audit')
    named, installed = sealed(names_ref['name']), sealed(facilities_ref['name'])
    source = stages[FINAL]['source']
    for receipt in (named, installed):
        require((receipt['native_turn'], receipt['source'], receipt['source_sha256'], receipt['frame_sha256'],
                 receipt['original_session_sha256']) == (1031, FINAL + '.private.json', source['checkpoint_sha256'],
                                                         source['frame_sha256'], SESSION_SHA),
                'Original Survey Pod terminal receipt link differs')
    labels = installed['checked_original_facility_label_entries']
    require(named['named_current_sites'] == installed['named_current_sites']
            and labels['41'] == 'Geosynchronous Survey Pod' and labels['30'] == 'Bioenhancement Center',
            'Original Survey Pod native site register or facility labels differ')
    readings = []
    for obs, extra, (year, label, slot, tile, identity, ack_index, stocks) in zip(
        audit['observations'], supplement['observed'], POD_STAGES, strict=True,
    ):
        boundary = (f'MY{year-1}', identity, f'MY{year}')
        notice, ack, follow = (obs[k] for k in ('original_notice', 'original_acknowledgement', 'next_observed_action'))
        require((obs['year'], obs['named_original_city'], obs['base_slot'], obs['world_tile'], obs['owner'])
                    == (year, label, slot, tile, 2)
                and extra == {'city_name': label, 'year': year, 'native_base_slot': slot, 'world_tile': tile,
                              'owner': 2, 'queue_catalogue_id': [41, 41, 30], 'measured_minerals': list(stocks),
                              'installed_geosynchronous_survey_pod_at_settled_clock': 1031},
                'Original Survey Pod supplement readback differs')
        for key, checkpoint, clock, city, queue, players, selection in zip(
            boundary, obs['source_boundaries'], obs['native_clocks'], obs['native_city_rows'],
            obs['original_production_queues'], obs['all_player_research'], obs['original_selection'], strict=True,
        ):
            stage = stages[key]
            match_boundary(files, key, stage, checkpoint)
            world = worlds[stage['world']]
            require(stage['native']['turn'] == clock
                    and research_rows(world['native']['players']) == research_rows(players)
                    and native_city(world['native'], 2, tile) == city and queue in world['queues']
                    and raw[key]['active_selection'] == selection, 'Original Survey Pod boundary readback differs')
        stage = stages[identity]
        match_boundary(files, identity, stage, obs['source_boundaries'][1], notice['frame'])
        match_boundary(files, boundary[2], stages[boundary[2]], obs['source_boundaries'][2], obs['settled_map'])
        for frame in (ack['actual_before_frame'], ack['actual_after_frame'], follow['frame']):
            sealed(source_ref(files, frame)['name'], binary=True)
        require(ack['action_index'] == ack_index and ack['point'] == journal[ack_index]['point'] == [511, 432]
                and notice['OK_bounds'] == NOTICE_OK
                and ack['actual_before_frame']['name'] == f'action-{ack_index}-before.png'
                and ack['actual_after_frame']['name'] == f'action-{ack_index}-after.png'
                and ack['actual_before_frame']['sha256'] == notice['frame']['sha256']
                and ack['actual_after_frame']['sha256'] != notice['frame']['sha256']
                and (follow['index'], follow['kind'], follow['frame']['name'])
                    == (ack_index + 1, 'decision-required', f'pending-{ack_index+1}.png')
                and follow['frame']['sha256'] == ack['actual_after_frame']['sha256'],
                'Original Survey Pod acknowledgment or following screen differs')
        stage['paint'] = [measured(f'headline-{i}', p) for i, p in enumerate(notice['painted_headline'])]
        stage['paint'].append(row('ok', 'OK', NOTICE_OK))
        stage['source'].update(survey_pod_audit_sha256=PODS_SHA,
                               ack_before_frame_sha256=ack['actual_before_frame']['sha256'],
                               ack_after_frame_sha256=ack['actual_after_frame']['sha256'])
        stage['original_builders'] = {'current_original_cities': [{'city_name': label, 'city': obs['native_city_rows'][1]}]}
        readings.append({'stages': list(boundary), 'production_queues': obs['original_production_queues'],
                         'original_checkpoints': obs['source_boundaries'], 'settled_frame': obs['settled_map'],
                         'notice_frame': notice['frame'],
                         'original_acknowledgement': ack, 'next_observed_action': follow,
                         'terminal_city': {'base': installed['named_current_sites'][label],
                                           'installed_facility_ids': installed['installed_facility_ids'][label],
                                           'labels': labels, 'city_name': label}})
    stages[FINAL]['source'].update(survey_pod_sites_sha256=names_ref['sha256'],
                                  survey_pod_facilities_sha256=facilities_ref['sha256'])
    result = {'source_sha256': PODS_SHA, 'supplement_sha256': FACILITIES_SHA, 'terminal_stage': FINAL,
              'named_sites_source': names_ref, 'installed_facilities_source': facilities_ref, 'observations': readings}
    validate_pods(result, stages, worlds)
    return result


def validate_pods(audit, stages, worlds):
    end = stages[FINAL]
    require((audit['source_sha256'], audit['supplement_sha256'], audit['terminal_stage'])
                == (PODS_SHA, FACILITIES_SHA, FINAL)
            and end['source']['survey_pod_sites_sha256'] == audit['named_sites_source']['sha256']
            and end['source']['survey_pod_facilities_sha256'] == audit['installed_facilities_source']['sha256']
            and end['native']['turn'] == 1031, 'Original Survey Pod audit inventory differs')
    for obs, (year, label, slot, tile, identity, ack_index, stocks) in zip(audit['observations'], POD_STAGES, strict=True):
        before, pending, after = obs['stages']
        require((before, pending, after) == (f'MY{year-1}', identity, f'MY{year}'),
                'Original Survey Pod chronology differs')
        for key, checkpoint, queue, project, minerals in zip(
            (before, pending, after), obs['original_checkpoints'], obs['production_queues'],
            (-41, -41, -30), stocks, strict=True,
        ):
            require(checkpoint['name'] == source_stem(key) + '.private.json'
                    and checkpoint['sha256'] == stages[key]['source']['checkpoint_sha256'],
                    'Original Survey Pod checkpoint source differs')
            world = worlds[stages[key]['world']]
            require(queue in world['queues'] and (queue['base_slot'], queue['owner'], queue['tile'],
                        queue['project'], queue['minerals']) == (slot, 2, tile, project, minerals)
                    and native_city(world['native'], 2, tile)['runtime_id'] == slot, 'Original Survey Pod queue differs')
        terminal = obs['terminal_city']
        stage = stages[identity]
        city = native_city(worlds[stage['world']]['native'], 2, tile)
        ack, follow = obs['original_acknowledgement'], obs['next_observed_action']
        require(terminal['base'] == native_city(worlds[end['world']]['native'], 2, tile)
                and terminal['city_name'] == label and terminal['base']['runtime_id'] == slot
                and 41 in terminal['installed_facility_ids'] and terminal['labels']['41'] == 'Geosynchronous Survey Pod'
                and stage['original_builders'] == {'current_original_cities': [{'city_name': label, 'city': city}]}
                and stage['source']['survey_pod_audit_sha256'] == PODS_SHA
                and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and ' '.join(p['label'] for p in stage['paint'] if p['id'].startswith('headline-'))
                    == f'{label.upper()} (HIVE) BUILDS GEOSYNCHRONOUS SURVEY POD.'
                and obs['notice_frame']['name'] == frame_name(identity)
                and obs['notice_frame']['sha256'] == stage['source']['frame_sha256']
                and obs['settled_frame']['name'] == frame_name(after)
                and obs['settled_frame']['sha256'] == stages[after]['source']['frame_sha256']
                and ack['action_index'] == ack_index and ack['point'] == [511, 432]
                and ack['actual_before_frame']['name'] == f'action-{ack_index}-before.png'
                and ack['actual_after_frame']['name'] == f'action-{ack_index}-after.png'
                and (follow['index'], follow['kind'], follow['frame']['name']) ==
                    (ack_index + 1, 'decision-required', f'pending-{ack_index+1}.png')
                and stage['source']['frame_sha256'] != stage['source']['ack_after_frame_sha256']
                and stage['source']['frame_sha256'] == stage['source']['ack_before_frame_sha256'] == ack['actual_before_frame']['sha256']
                and stage['source']['ack_after_frame_sha256'] == ack['actual_after_frame']['sha256'] == follow['frame']['sha256'],
                'Original Survey Pod paint, acknowledgment or terminal installed witness differs')


if __name__ == '__main__':
    main()
