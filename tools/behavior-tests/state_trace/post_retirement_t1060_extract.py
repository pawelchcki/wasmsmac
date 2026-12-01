"""Project and validate the owner-sealed original Crossfire T1050–T1060 continuation."""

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

MANIFEST_SHA = '593e0b0a96dfd310e6c8066dfdb8f81ccd256c55ad53ba27a885c5e7338ae2db'
FOLLOW_ON_SHA = '6f7ccd7508a86396352d7c44f8d6e5cb61ffffa295ae47a3ed94a4806f9cf094'
TAR_SHA = 'eafd93629f33d3a619267d713be19a23a097924f5e564bdf200208291b9737b9'
MARKET_AUDIT = 'campaign-my3161-hive-market-original-t1060-audit.private.json'
MARKET_AUDIT_SHA = 'f548a7d598546d75b46feba0866bfa2cbb3afc556e540b45eabd013afb5c1fac'
SAVE_NAMED = 'campaign-my3161-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '998c83bbb52b8f96d541e69df693b007bdf5a8c493cd044a18bf5663390b1cb1'
SAVE_BEFORE = 'campaign-my3161-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '365812ff5359f2f05a58016fac93122a2675b8827a99606a72b62f679c32098d'
SAVE_HANDOFF = 'campaign-my3151-original-t1060-save-handoff.private.json'
SAVE_HANDOFF_SHA = '3c779118826b81ed2780b65105de48ec7c8d047c0f1664c2e0552316d7e45059'
NAMED = {'campaign-my3151-t1050-verified-map': (1051, 0, 40, 1365),
 'campaign-my3152-capital-riot-proceed-offer-t1060': (1052, 1, 40, 1373),
 'campaign-my3152-capital-riot-proceed-selected-t1060': (1052, 1, 40, 1373),
 'campaign-my3152-hive-market-initiative-notice-t1060': (1051, 1, 40, 1373),
 'campaign-my3153-capital-riot-proceed-offer-t1060': (1053, 1, 40, 1384),
 'campaign-my3153-capital-riot-proceed-selected-t1060': (1053, 1, 40, 1384),
 'campaign-my3153-hive-leaders-horde-geosynchronous-survey-pod-t1060': (1052, 1, 40, 1385),
 'campaign-my3153-hive-market-initiative-notice-t1060': (1052, 1, 40, 1385),
 'campaign-my3154-capital-riot-proceed-offer-t1060': (1054, 1, 40, 1398),
 'campaign-my3154-capital-riot-proceed-selected-t1060': (1054, 1, 40, 1398),
 'campaign-my3154-hive-market-initiative-notice-t1060': (1053, 1, 40, 1398),
 'campaign-my3155-capital-riot-proceed-offer-t1060': (1055, 1, 40, 1412),
 'campaign-my3155-capital-riot-proceed-selected-t1060': (1055, 1, 40, 1412),
 'campaign-my3155-hive-market-initiative-notice-t1060': (1054, 1, 40, 1412),
 'campaign-my3156-capital-riot-proceed-offer-t1060': (1056, 1, 40, 1428),
 'campaign-my3156-capital-riot-proceed-selected-t1060': (1056, 1, 40, 1428),
 'campaign-my3156-hive-market-initiative-notice-t1060': (1055, 1, 40, 1430),
 'campaign-my3157-capital-riot-proceed-offer-t1060': (1057, 1, 40, 1443),
 'campaign-my3157-capital-riot-proceed-selected-t1060': (1057, 1, 40, 1443),
 'campaign-my3157-hive-market-initiative-notice-t1060': (1056, 1, 40, 1443),
 'campaign-my3158-capital-riot-proceed-offer-t1060': (1058, 1, 40, 1462),
 'campaign-my3158-capital-riot-proceed-selected-t1060': (1058, 1, 40, 1462),
 'campaign-my3158-hive-market-initiative-notice-t1060': (1057, 1, 40, 1463),
 'campaign-my3159-capital-riot-proceed-offer-t1060': (1059, 1, 40, 1479),
 'campaign-my3159-capital-riot-proceed-selected-t1060': (1059, 1, 40, 1479),
 'campaign-my3159-hive-market-initiative-notice-t1060': (1058, 1, 40, 1479),
 'campaign-my3160-capital-riot-proceed-offer-t1060': (1060, 1, 40, 1498),
 'campaign-my3160-capital-riot-proceed-selected-t1060': (1060, 1, 40, 1498),
 'campaign-my3160-hive-market-initiative-notice-t1060': (1059, 1, 40, 1498),
 'campaign-my3161-capital-riot-proceed-offer-t1060': (1061, 1, 40, 1521),
 'campaign-my3161-capital-riot-proceed-selected-t1060': (1061, 1, 40, 1521),
 'campaign-my3161-hive-market-initiative-notice-t1060': (1060, 1, 40, 1522),
 'campaign-my3161-t1060-verified-map': (1061, 0, 40, 1521),
 'save-1060-confirmed': (1061, 0, 40, 1521),
 'save-1060-named': (1061, 1, 40, 1521)}
SETTLED_COUNTS = ((40, 1365),
 (40, 1373),
 (40, 1384),
 (40, 1398),
 (40, 1412),
 (40, 1428),
 (40, 1443),
 (40, 1462),
 (40, 1479),
 (40, 1498),
 (40, 1521))
INPUTS = [{'index': 3973, 'action': 'click', 'point': [437, 512], 'native_year': 3151},
 {'index': 3974, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3151},
 {'index': 3976, 'action': 'click', 'point': [511, 432], 'native_year': 3152},
 {'index': 3978, 'action': 'click', 'point': [511, 452], 'native_year': 3152},
 {'index': 3979, 'action': 'click', 'point': [675, 482], 'native_year': 3152},
 {'index': 3981, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3152},
 {'index': 3983, 'action': 'click', 'point': [511, 432], 'native_year': 3152},
 {'index': 3985, 'action': 'click', 'point': [511, 432], 'native_year': 3153},
 {'index': 3987, 'action': 'click', 'point': [511, 452], 'native_year': 3153},
 {'index': 3988, 'action': 'click', 'point': [675, 482], 'native_year': 3153},
 {'index': 3990, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3153},
 {'index': 3992, 'action': 'click', 'point': [511, 432], 'native_year': 3154},
 {'index': 3994, 'action': 'click', 'point': [511, 452], 'native_year': 3154},
 {'index': 3995, 'action': 'click', 'point': [675, 482], 'native_year': 3154},
 {'index': 3997, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3154},
 {'index': 3999, 'action': 'click', 'point': [511, 432], 'native_year': 3155},
 {'index': 4001, 'action': 'click', 'point': [511, 452], 'native_year': 3155},
 {'index': 4002, 'action': 'click', 'point': [675, 482], 'native_year': 3155},
 {'index': 4004, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3155},
 {'index': 4006, 'action': 'click', 'point': [511, 432], 'native_year': 3156},
 {'index': 4008, 'action': 'click', 'point': [511, 452], 'native_year': 3156},
 {'index': 4009, 'action': 'click', 'point': [675, 482], 'native_year': 3156},
 {'index': 4011, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3156},
 {'index': 4013, 'action': 'click', 'point': [511, 432], 'native_year': 3157},
 {'index': 4015, 'action': 'click', 'point': [511, 452], 'native_year': 3157},
 {'index': 4016, 'action': 'click', 'point': [675, 482], 'native_year': 3157},
 {'index': 4018, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3157},
 {'index': 4020, 'action': 'click', 'point': [511, 432], 'native_year': 3158},
 {'index': 4022, 'action': 'click', 'point': [511, 452], 'native_year': 3158},
 {'index': 4023, 'action': 'click', 'point': [675, 482], 'native_year': 3158},
 {'index': 4025, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3158},
 {'index': 4027, 'action': 'click', 'point': [511, 432], 'native_year': 3159},
 {'index': 4029, 'action': 'click', 'point': [511, 452], 'native_year': 3159},
 {'index': 4030, 'action': 'click', 'point': [675, 482], 'native_year': 3159},
 {'index': 4032, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3159},
 {'index': 4034, 'action': 'click', 'point': [511, 432], 'native_year': 3160},
 {'index': 4036, 'action': 'click', 'point': [511, 452], 'native_year': 3160},
 {'index': 4037, 'action': 'click', 'point': [675, 482], 'native_year': 3160},
 {'index': 4039, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3160},
 {'index': 4041, 'action': 'click', 'point': [511, 432], 'native_year': 3161},
 {'index': 4043, 'action': 'click', 'point': [511, 452], 'native_year': 3161},
 {'index': 4044, 'action': 'click', 'point': [675, 482], 'native_year': 3161}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1050, 1051, 3151, 298984, '28ad40fccdae03d4a862e4751daed24c2eb6dd202d556b827f0e433a04420b44'),
 (1060, 1061, 3161, 307096, 'cd6f04b955ba0ac023e2ab771a90a343aea9100d1926dec4b0e680533bf354d3'))
SAVE_HASHES = {1050: '99e43cc69569b886c8d56709bfc344f3d70d949232e67231274d901c46f2f93b',
 1060: 'd5793a4682fc751d0efcea9fa262c1cdabd1923bb9a7d980120e6d6126f63e92'}
TERMINAL_HASH = 'ae6f9e7061050b2880524a6ce7559e3325bb056d2a7679a41b2d04b23bee6ea3'
LABELS = {'31': 'Super Tensile Solids', '88': 'Transcendent Thought'}
LABS = (((31, 61), (88, 5111)),
 ((31, 72), (88, 4960)),
 ((31, 83), (88, 4763)),
 ((31, 94), (88, 4458)),
 ((31, 105), (88, 4297)),
 ((31, 116), (88, 3982)),
 ((31, 127), (88, 3782)),
 ((31, 138), (88, 3441)),
 ((31, 149), (88, 3188)),
 ((31, 160), (88, 2841)),
 ((31, 171), (88, 2151)))
MARKET_ACKS = (3976, 3985, 3992, 3999, 4006, 4013, 4020, 4027, 4034, 4041)
MARKET_TREASURIES = (99367, 102414, 105541, 108626, 111865, 115005, 117987, 121000, 123905, 127071)
MARKET_SETTLED_VALUES = ((1070, 1033, 96313),
 (1071, 1033, 99367),
 (1072, 1033, 102484),
 (1073, 1033, 105541),
 (1074, 1033, 108626),
 (1075, 1033, 111935),
 (1076, 1033, 115005),
 (1077, 1033, 118057),
 (1078, 1033, 121000),
 (1079, 1033, 123905),
 (1080, 1033, 31785))
START = 'campaign-my3151-t1050-verified-map'
FINAL = 'campaign-my3161-t1060-verified-map'
NAMED_SAVE_STAGE = 'save-1060-named'
CONFIRMED_SAVE_STAGE = 'save-1060-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3151.json'
PRIOR_ARCHIVE_SHA = 'bba50a192312c1943703f1e1a29fdfedc5b2e2ef8f2d56cb5d8144da12ce6f82'
PRIOR_NAMED = 'save-1050-named'
PRIOR_FRAME_SHA = 'b79dfabb1676067429f6e503c6708381737379b770d1ecd0621b9d737dabbeb6'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3151-original-four-digit-save-named.private.json',
 'sha256': '0ecc7211d8e40ca7a869053ea27a3dfaf69d7b04f20fccd18d5f33a2c2ef299d'}
CURRENT_FRAME_SHA = '08d2cd44df4d508286881af33f3f14e6d36b65d58d73f9652e6956259601cffe'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1060' for year in range(3152, 3162))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3152, 3162)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
RESERVE_HORDE = 'campaign-my3161-original-hive-reserve-and-leaders-horde-t1060-audit.private.json'
RESERVE_HORDE_SHA = 'd59077619651652cc57ab1e13dfc3a546155251b38682771f8881c3c787c8ecb'
INVENTORY = 'campaign-my3161-original-retained-save-inventory-t1060.private.json'
INVENTORY_SHA = '912e8e220282b76f9f1df29a9af25c9017657fb6fce6d7ea3964f360767c6e21'
PREVIOUS_CADENCE = 'campaign-my3151-original-external-save-member-and-cadence-t1050.private.json'
PREVIOUS_CADENCE_SHA = 'a224552e5d8ab771622a045e1112699e850fe90a745017a36fc3c858f356d5b7'
EARLY_PAIRS = 'campaign-my3117-original-hive-quarter-reserve-observations-t1020-audit.private.json'
EARLY_PAIRS_SHA = '25d13179a75a85c032c18395d4493106c8e9ec578b1e6ced4c26056d7e8f78b3'
UNCHANGED_PAIR = 'campaign-my3134-original-hive-reserve-no-quarter-comparison-t1040.private.json'
UNCHANGED_PAIR_SHA = 'a37907ea78cbc507c4e09172faf45d0368059cd27464b47f97e519dd1c38045c'

HORDE = 'campaign-my3153-hive-leaders-horde-geosynchronous-survey-pod-t1060'
HORDE_STAGES = ('MY3152', HORDE, 'MY3153', 'MY3161')
RESERVE_STAGES = (MARKETS[-1], 'MY3161')
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (3983, HORDE, 'ok'))
ORDER = ('MY3151', START, *(key for year in range(3152, 3162) for key in (
    *((HORDE,) if year == 3153 else ()),
    MARKETS[year - 3152],
    f'campaign-my{year}-capital-riot-proceed-offer-t1060',
    f'campaign-my{year}-capital-riot-proceed-selected-t1060',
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
            'Expected an owner-only T1060 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 168
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1060 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1060.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1060 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3151, 3162)}, 'Unexpected T1060 settlement range')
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


    focal = pinned(RESERVE_HORDE, RESERVE_HORDE_SHA)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'reserve': project_reserve(focal['measured_reserve'], market, stages, files, sealed),
        'survey_pods': project_horde(focal['site'], stages, worlds, files, sealed, journal),
        'save_cadence': project_inventory(pinned(INVENTORY, INVENTORY_SHA), files, sealed),
    }
    for year in range(3152, 3162):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1060'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3161']
    data = witness('MY3161', 'dust-cloud', stem='my3161')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1061, 3161), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3161', 'living-refinery-and-aerospace', stem='my3161', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3161.private.json' and data['source_frame'] == 'my3161-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1061, 3161), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3151-my3161.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3151, 3161)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3151, 3162)), 'Original annual research differs')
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
        if turn == 1050:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[3973])]
            result['seam_input'] = seam_input()
        if turn == 1060:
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
    """Check normalized T1060 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1060 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1060 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1060 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3151])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1060 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1060 element')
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
    require(audits.keys() == {'market', 'reserve', 'survey_pods', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1060 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_reserve(audits['reserve'], stages)
    validate_horde(audits['survey_pods'], stages, worlds)
    validate_inventory(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3151']['world']
            and stages[FINAL]['world'] == stages['MY3161']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3161']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3161']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3151 + offset}']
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
    for key, year, treasury in zip(MARKETS, range(3171, 3181), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1033}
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
    for key in ('MY3161', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 31785
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1080, 'stake': 1033},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3161
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1061, 1060, 'my3161.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 110
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1060.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1060.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] is None
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4047,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1051, 1050, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3151']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3161']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3161.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1061
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4047 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1060-before.png', before['original_before_sha256']),
                         ('save-1060-opened.png', before['original_opened_sha256'])):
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
        'save_receipt_sha256': SAVE_HASHES[1060], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1060], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 110, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4047,
    } and 4047 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1060.SAV', [366, 482, 459, 491])]
            and not any(p['id'] == 'filename-caret' for p in stage['paint'])
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 3973, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1050 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1050]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1050.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1050 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1050]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 3973 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1050],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1050.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1060 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1050 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1060 digest differs')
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


HORDE_NAME = "The Leader's Horde"
HORDE_FACILITY_SHA = '3264a638ff466f4cb8ffeca2e74cd2fcfd2573df221d0c5c841807c6d9a104b4'
FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
PREVIOUS_INVENTORY = {'name': 'campaign-my3151-original-four-digit-save-before.private.json',
                      'sha256': '803ba0dc9bf5b3fa4a736fe569c1f561ba78631761f9e10200d489a72e46626e', 'bytes': 15311}


def project_reserve(audit, market, stages, files, sealed):
    refs = {key: source_ref(files, audit[key]) for key in ('current_market_audit', 'earlier_pairs', 'earlier_unchanged_boundary')}
    require(refs['earlier_pairs']['name'] == EARLY_PAIRS and refs['earlier_pairs']['sha256'] == EARLY_PAIRS_SHA
            and refs['earlier_unchanged_boundary']['name'] == UNCHANGED_PAIR
            and refs['earlier_unchanged_boundary']['sha256'] == UNCHANGED_PAIR_SHA, 'Historical reserve sources differ')
    earlier = sealed(EARLY_PAIRS)
    unchanged = sealed(UNCHANGED_PAIR)
    require(unchanged['earlier_exact_audit'] == refs['earlier_pairs'], 'Historical reserve audit linkage differs')
    phases = [audit['original_pending'], audit['actual_first_settled']]
    fields = ('native_turn', 'measured_market', 'original_world', 'original_frame',
              'all_faction_market', 'all_faction_treasury', 'installed_headquarters')
    for phase, entries in zip(phases, (market['market_notice_stages'], market['points']), strict=True):
        require(phase in entries, 'Original current reserve phase differs from market audit')
    result = {'source_sha256': RESERVE_HORDE_SHA, **refs, 'stages': list(RESERVE_STAGES),
              'phases': [{key: phase[key] for key in fields} for phase in phases],
              'floor_quarter_of_observed_pending': audit['floor_quarter_of_observed_pending'],
              'actual_settled_minus_floor_quarter': audit['actual_settled_minus_floor_quarter'],
              'earlier_samples': [
                  {key: p[key] for key in ('settled_native_turn', 'original_pending_wallet', 'original_settled_wallet',
                                         'original_active_market', 'native_observations', 'all_seven_worlds',
                                         'original_notice_frame', 'settled_frame')}
                  for p in earlier['recorded_pairs']],
              'unchanged_sample': [
                  {key: unchanged[phase][key] for key in fields}
                  for phase in ('observed_current_pending', 'observed_current_settled')]}
    validate_reserve(result, stages)
    return result


def validate_reserve(audit, stages):
    require(audit['source_sha256'] == RESERVE_HORDE_SHA and audit['stages'] == list(RESERVE_STAGES),
            'Original reserve scope differs')
    for key, name, digest in (('earlier_pairs', EARLY_PAIRS, EARLY_PAIRS_SHA),
                              ('earlier_unchanged_boundary', UNCHANGED_PAIR, UNCHANGED_PAIR_SHA),
                              ('current_market_audit', MARKET_AUDIT, MARKET_AUDIT_SHA)):
        require((audit[key]['name'], audit[key]['sha256']) == (name, digest), 'Original reserve audit source differs')
    for p, values in zip(audit['earlier_samples'], ((983, 2768, 692), (1000, 26985, 6746), (1017, 37025, 9256)), strict=True):
        require(tuple(p[k] for k in ('settled_native_turn', 'original_pending_wallet', 'original_settled_wallet')) == values
                and p['original_active_market'] == {'deadline_turn': values[0] + 19, 'stake': 1000}
                and len(p['native_observations']) == len(p['all_seven_worlds']) == 2
                and all(SHA256.fullmatch(ref['sha256']) for ref in (
                    *p['native_observations'], *p['all_seven_worlds'], p['original_notice_frame'], p['settled_frame'])),
                'Earlier original reserve sample differs')
    for phase, turn in zip(audit['unchanged_sample'], (1033, 1034), strict=True):
        require(phase['native_turn'] == turn and phase['all_faction_treasury']['player:2'] == 48758
                and phase['all_faction_market']['player:2'] == {'deadline_turn': 1053, 'stake': 1000},
                'Earlier unchanged original reserve sample differs')
    for identity, phase, turn, wallet in zip(RESERVE_STAGES, audit['phases'], (1060, 1061), (127071, 31785), strict=True):
        stage = stages[identity]
        data = stage['market_witness']
        require(phase['native_turn'] == stage['native']['turn'] == turn
                and (phase['all_faction_market'], phase['all_faction_treasury'], phase['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters'])
                and phase['all_faction_market']['player:2'] == {'deadline_turn': 1080, 'stake': 1033}
                and phase['all_faction_treasury']['player:2'] == wallet, 'Original current reserve values differ')
        for key, name, field in (
            ('measured_market', source_stem(identity) + '.market-campaign.private.json', 'market-campaign_sha256'),
            ('original_world', source_stem(identity) + '.private.json', 'checkpoint_sha256'),
            ('original_frame', frame_name(identity), 'frame_sha256'),
        ):
            require(phase[key]['name'] == name and phase[key]['sha256'] == stage['source'][field],
                    'Original reserve phase source differs')
    pending, settled = (p['all_faction_treasury'] for p in audit['phases'])
    require(all(pending[k] == settled[k] for k in pending if k != 'player:2')
            and audit['floor_quarter_of_observed_pending'] == pending['player:2'] // 4 == 31767
            and audit['actual_settled_minus_floor_quarter'] == settled['player:2'] - pending['player:2'] // 4 == 18,
            'Original reserve comparison arithmetic differs')


def project_horde(audit, stages, worlds, files, sealed, journal):
    ref = source_ref(files, audit['named_installed_facility_read'])
    require(ref['name'] == FINAL + '.survey-pod-builder-facilities.private.json', 'Original Horde facility receipt name differs')
    data = sealed(ref['name'])
    source = stages[FINAL]['source']
    require((data['source'], data['source_sha256'], data['frame_sha256'], data['original_session_sha256'], data['native_turn'])
            == (FINAL + '.private.json', source['checkpoint_sha256'], source['frame_sha256'], SESSION_SHA, 1061),
            'Original Horde terminal source differs')
    source['survey_pod_facilities_sha256'] = ref['sha256']
    notice, before, following = (source_ref(files, audit[k]) for k in ('original_notice', 'clicked_frame', 'first_following_screen'))
    after = source_ref(files, {'name': 'action-3983-after.png', 'sha256': following['sha256'], 'bytes': following['bytes']})
    for frame in (before, following, after):
        sealed(frame['name'], binary=True)
    require(normalize_action(audit['measured_original_click']) == journal[3983]
            and audit['original_OK_bounds'] == NOTICE_OK and audit['site_world_tile'] == [19, 5],
            'Original Horde acknowledgment differs')
    entries = audit['native_observation_rows']
    for identity, entry in zip(HORDE_STAGES, entries, strict=True):
        match_boundary(files, identity, stages[identity], entry['source'])
    stage = stages[HORDE]
    stage['paint'] = [measured('headline-0', audit['painted_notice']), row('ok', 'OK', NOTICE_OK)]
    stage['source'].update(survey_pod_audit_sha256=RESERVE_HORDE_SHA, ack_before_frame_sha256=before['sha256'],
                           ack_after_frame_sha256=after['sha256'])
    stage['original_builders'] = {'current_original_cities': [{'city_name': HORDE_NAME, 'city': entries[1]['city']}]}
    result = {'source_sha256': RESERVE_HORDE_SHA, 'terminal_stage': FINAL, 'installed_facilities_source': ref,
              'observations': [{'stages': list(HORDE_STAGES), 'native_city_boundaries': entries,
                                'production_queues': [p['actual_queue'] for p in entries], 'notice_frame': notice,
                                'original_acknowledgement': {'action_index': 3983, 'point': journal[3983]['point'],
                                                             'actual_before_frame': before, 'actual_after_frame': after},
                                'next_original_view': following, 'last_settled_queued_design': audit['last_settled_queued_design'],
                                'terminal_city': {'base': data['named_current_sites'][HORDE_NAME], 'city_name': HORDE_NAME,
                                                  'labels': data['checked_original_facility_label_entries'],
                                                  'installed_facility_ids': data['installed_facility_ids'][HORDE_NAME]}}]}
    validate_horde(result, stages, worlds)
    return result


def validate_horde(audit, stages, worlds):
    end = stages[FINAL]
    (obs,) = audit['observations']
    require(audit['source_sha256'] == RESERVE_HORDE_SHA and audit['terminal_stage'] == FINAL
            and audit['installed_facilities_source']['sha256'] == end['source']['survey_pod_facilities_sha256'] == HORDE_FACILITY_SHA
            and obs['stages'] == list(HORDE_STAGES), 'Original Horde audit inventory differs')
    for identity, entry, queue, (turn, project, minerals) in zip(
        HORDE_STAGES, obs['native_city_boundaries'], obs['production_queues'],
        ((1052, -41, 140), (1052, -41, 16), (1053, -30, 29), (1061, 133, 71)), strict=True,
    ):
        stage = stages[identity]
        world = worlds[stage['world']]
        require(entry['native_turn'] == stage['native']['turn'] == turn
                and entry['source']['name'] == source_stem(identity) + '.private.json'
                and entry['source']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['city'] == native_city(world['native'], 2, [19, 5])
                and entry['actual_queue'] == queue and queue in world['queues']
                and tuple(queue[k] for k in ('base_slot', 'owner', 'tile', 'project', 'minerals'))
                == (20, 2, [19, 5], project, minerals), 'Original Horde city or queue differs')
    stage = stages[HORDE]
    terminal, ack, following = (obs[k] for k in ('terminal_city', 'original_acknowledgement', 'next_original_view'))
    world = worlds[end['world']]
    design = obs['last_settled_queued_design']
    require(terminal['base'] == native_city(world['native'], 2, [19, 5]) and terminal['base']['runtime_id'] == 20
            and terminal['city_name'] == HORDE_NAME and 41 in terminal['installed_facility_ids']
            and terminal['labels']['41'] == 'Geosynchronous Survey Pod'
            and terminal['labels']['30'] == 'Bioenhancement Center'
            and design in world['prototype_registry'] and (design['slot'], design['name']) == (133, 'Super Singularity Formers')
            and stage['original_builders'] == {'current_original_cities': [{
                'city_name': HORDE_NAME, 'city': obs['native_city_boundaries'][1]['city']}]}
            and stage['source']['survey_pod_audit_sha256'] == RESERVE_HORDE_SHA
            and stage['paint'] == [row('headline-0', "THE LEADER'S HORDE (HIVE) BUILDS GEOSYNCHRONOUS SURVEY POD.",
                                       [388, 293, 828, 308]), row('ok', 'OK', NOTICE_OK)]
            and (ack['action_index'], ack['point']) == (3983, [511, 432])
            and (obs['notice_frame']['name'], ack['actual_before_frame']['name'], ack['actual_after_frame']['name'],
                 following['name']) == (frame_name(HORDE), 'action-3983-before.png', 'action-3983-after.png', 'pending-3984.png')
            and obs['notice_frame']['sha256'] == stage['source']['frame_sha256'] == ack['actual_before_frame']['sha256']
                == stage['source']['ack_before_frame_sha256']
            and ack['actual_after_frame']['sha256'] == following['sha256'] == stage['source']['ack_after_frame_sha256']
                != stage['source']['frame_sha256'], 'Original Horde terminal facility or measured acknowledgment differs')


def project_inventory(audit, files, sealed):
    earlier, current = audit['both_save_menu_inventories']
    prior = source_ref(files, audit['primary_previous_cadence'])
    terminal = source_ref(files, audit['primary_current_save'])
    require(earlier == PREVIOUS_INVENTORY and earlier['name'] not in files
            and source_ref(files, current)['name'] == SAVE_BEFORE and current['sha256'] == SAVE_BEFORE_SHA
            and (prior['name'], prior['sha256']) == (PREVIOUS_CADENCE, PREVIOUS_CADENCE_SHA), 'Original inventory sources differ')
    history = sealed(prior['name'])
    require(history['primary_inventories'][-1] == earlier and history['other_save'] == FOREIGN_SAVE
            and history['external_save_data_not_copied'] is True, 'Original prior inventory metadata differs')
    current_files = sealed(current['name'])['original_preexisting_saves']
    require(len(current_files) == 110 and current_files[FOREIGN_SAVE['name']] ==
            {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')} and FOREIGN_SAVE['name'] not in files,
            'Original retained external member differs')
    for turn, entry in zip(range(0, 1051, 10), history['primary_scheduled_saves'], strict=True):
        save, receipt = entry['save'], entry['receipt']
        expected_save = 'TRACE.SAV' if turn == 0 else f'TRACE{turn:03}.SAV'
        require(entry['completed'] == turn and save['name'] == expected_save and receipt['name'] == f'save-{turn:03}.private.json'
                and current_files[save['name']] == {k: save[k] for k in ('bytes', 'sha256')},
                'Original retained scheduled save metadata differs')
    prior_endpoint = history['primary_scheduled_saves'][-1]
    source_ref(files, prior_endpoint['save'])
    require(source_ref(files, prior_endpoint['receipt'])
            == history['terminal_primary_save_confirmation']
            and prior_endpoint['receipt']['sha256'] == SAVE_HASHES[1050], 'Original prior cadence endpoint differs')
    result = {'source_sha256': INVENTORY_SHA, 'previous_cadence': prior, 'prior_inventory': earlier,
              'current_inventory': current, 'prior_inventory_in_current_seal': False,
              'foreign_save': audit['outside_cadence_read_only'], 'foreign_save_scope': 'separate player fork',
              'foreign_save_bytes_in_seal': False, 'foreign_save_excluded_from_primary_cadence': True,
              'external_save_not_copied': audit['outside_cadence_not_copied'],
              'primary_scheduled_save_count': audit['current_primary_receipts_count'],
              'completed_turn_range': [0, 1060], 'completed_turn_step': 10,
              'current_files_byte_exact_through_confirm': audit['byte_exact_preexisting_at_confirmation'],
              'terminal_primary_save_confirmation': terminal}
    validate_inventory(result)
    return result


def validate_inventory(audit):
    require(audit['source_sha256'] == INVENTORY_SHA
            and (audit['previous_cadence']['name'], audit['previous_cadence']['sha256']) == (PREVIOUS_CADENCE, PREVIOUS_CADENCE_SHA)
            and audit['prior_inventory'] == PREVIOUS_INVENTORY and audit['prior_inventory_in_current_seal'] is False
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and audit['foreign_save'] == FOREIGN_SAVE and audit['foreign_save_scope'] == 'separate player fork'
            and audit['external_save_not_copied'] is True and audit['foreign_save_bytes_in_seal'] is False
            and audit['foreign_save_excluded_from_primary_cadence'] is True
            and (audit['primary_scheduled_save_count'], audit['completed_turn_range'], audit['completed_turn_step'],
                 audit['current_files_byte_exact_through_confirm']) == (107, [0, 1060], 10, 110)
            and (audit['terminal_primary_save_confirmation']['name'], audit['terminal_primary_save_confirmation']['sha256'])
                == ('save-1060.private.json', SAVE_HASHES[1060]), 'Original retained inventory or cadence differs')


if __name__ == '__main__':
    main()
