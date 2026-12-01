"""Project and validate the owner-sealed original Crossfire T1100–T1110 continuation."""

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
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import validate_workers

MANIFEST_SHA = '7f846e4e85e2797a4b1e495b723c7314398426436015346c026cd20941cf887e'
FOLLOW_ON_SHA = '2c0a0c20edfdf544726691bf88f8d009fbf388a9cb4e8f01eb79de024e2dca6f'
TAR_SHA = '4b4254643dcb503f00d31a1209ddacff44077114aebbb4456e0a396d82043e3a'
MARKET_AUDIT = 'campaign-my3211-hive-market-original-t1110-audit.private.json'
MARKET_AUDIT_SHA = '206c79a0b5a2724903f027b9396bf1ca85e7abb818b1f07e51c5f251c6f83f77'
SAVE_NAMED = 'campaign-my3211-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '6c61ef24d4c15f793f4e1d38cfa87e02c2503b2a05cd52d05ac3be8c6e95da70'
SAVE_BEFORE = 'campaign-my3211-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'a27a6062b8c777b4ed2125d493c770824e36319289c5b09c766b68dc6262bc44'
SAVE_HANDOFF = 'campaign-my3201-original-t1110-save-handoff.private.json'
SAVE_HANDOFF_SHA = '4cad4d6bb18823db6c0729e8accac52454ce099397ac66892dc378d9ce83dcb0'
NAMED = {'campaign-my3201-t1100-verified-map': (1101, 0, 37, 1674),
 'campaign-my3202-capital-riot-proceed-offer-t1110': (1102, 1, 37, 1681),
 'campaign-my3202-capital-riot-proceed-selected-t1110': (1102, 1, 37, 1681),
 'campaign-my3202-hive-market-initiative-notice-t1110': (1101, 1, 37, 1681),
 'campaign-my3203-capital-riot-proceed-offer-t1110': (1103, 1, 37, 1699),
 'campaign-my3203-capital-riot-proceed-selected-t1110': (1103, 1, 37, 1699),
 'campaign-my3203-hive-market-initiative-notice-t1110': (1102, 1, 37, 1699),
 'campaign-my3204-capital-riot-proceed-offer-t1110': (1104, 1, 37, 1722),
 'campaign-my3204-hive-market-initiative-notice-t1110': (1103, 1, 37, 1722),
 'campaign-my3205-capital-riot-proceed-offer-t1110': (1105, 1, 37, 1753),
 'campaign-my3205-capital-riot-proceed-selected-t1110': (1105, 1, 37, 1753),
 'campaign-my3205-hive-market-initiative-notice-t1110': (1104, 1, 37, 1753),
 'campaign-my3206-capital-riot-proceed-offer-t1110': (1106, 1, 37, 1757),
 'campaign-my3206-capital-riot-proceed-selected-t1110': (1106, 1, 37, 1757),
 'campaign-my3206-hive-market-initiative-notice-t1110': (1105, 1, 37, 1757),
 'campaign-my3207-capital-riot-proceed-offer-t1110': (1107, 1, 37, 1773),
 'campaign-my3207-capital-riot-proceed-selected-t1110': (1107, 1, 37, 1773),
 'campaign-my3207-hive-market-initiative-notice-t1110': (1106, 1, 37, 1773),
 'campaign-my3208-capital-riot-proceed-offer-t1110': (1108, 1, 37, 1795),
 'campaign-my3208-capital-riot-proceed-selected-t1110': (1108, 1, 37, 1795),
 'campaign-my3208-hive-market-initiative-notice-t1110': (1107, 1, 37, 1795),
 'campaign-my3208-original-dust-abated-t1110': (1108, 1, 37, 1795),
 'campaign-my3209-capital-riot-proceed-offer-t1110': (1109, 1, 37, 1826),
 'campaign-my3209-capital-riot-proceed-selected-t1110': (1109, 1, 37, 1826),
 'campaign-my3209-hive-market-initiative-notice-t1110': (1108, 1, 37, 1826),
 'campaign-my3210-capital-riot-proceed-offer-t1110': (1110, 1, 37, 1828),
 'campaign-my3210-capital-riot-proceed-selected-t1110': (1110, 1, 37, 1828),
 'campaign-my3210-hive-market-initiative-notice-t1110': (1109, 1, 37, 1828),
 'campaign-my3211-capital-riot-proceed-offer-t1110': (1111, 1, 37, 1837),
 'campaign-my3211-capital-riot-proceed-selected-t1110': (1111, 1, 37, 1837),
 'campaign-my3211-hive-market-initiative-notice-t1110': (1110, 1, 37, 1837),
 'campaign-my3211-t1110-verified-map': (1111, 0, 37, 1837),
 'save-1110-confirmed': (1111, 0, 37, 1837),
 'save-1110-named': (1111, 1, 37, 1837)}
SETTLED_COUNTS = ((37, 1674),
 (37, 1681),
 (37, 1699),
 (37, 1722),
 (37, 1753),
 (37, 1757),
 (37, 1773),
 (37, 1795),
 (37, 1826),
 (37, 1828),
 (37, 1837))
INPUTS = [{'index': 4366, 'action': 'click', 'point': [437, 512], 'native_year': 3201},
 {'index': 4367, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3201},
 {'index': 4369, 'action': 'click', 'point': [511, 432], 'native_year': 3202},
 {'index': 4371, 'action': 'click', 'point': [511, 452], 'native_year': 3202},
 {'index': 4372, 'action': 'click', 'point': [675, 482], 'native_year': 3202},
 {'index': 4374, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3202},
 {'index': 4376, 'action': 'click', 'point': [511, 432], 'native_year': 3203},
 {'index': 4378, 'action': 'click', 'point': [511, 452], 'native_year': 3203},
 {'index': 4379, 'action': 'click', 'point': [675, 482], 'native_year': 3203},
 {'index': 4381, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3203},
 {'index': 4383, 'action': 'click', 'point': [511, 432], 'native_year': 3204},
 {'index': 4387, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3204},
 {'index': 4389, 'action': 'click', 'point': [511, 432], 'native_year': 3205},
 {'index': 4391, 'action': 'click', 'point': [511, 452], 'native_year': 3205},
 {'index': 4392, 'action': 'click', 'point': [675, 482], 'native_year': 3205},
 {'index': 4394, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3205},
 {'index': 4396, 'action': 'click', 'point': [511, 432], 'native_year': 3206},
 {'index': 4398, 'action': 'click', 'point': [511, 452], 'native_year': 3206},
 {'index': 4399, 'action': 'click', 'point': [675, 482], 'native_year': 3206},
 {'index': 4401, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3206},
 {'index': 4403, 'action': 'click', 'point': [511, 432], 'native_year': 3207},
 {'index': 4405, 'action': 'click', 'point': [511, 452], 'native_year': 3207},
 {'index': 4406, 'action': 'click', 'point': [675, 482], 'native_year': 3207},
 {'index': 4408, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3207},
 {'index': 4410, 'action': 'click', 'point': [511, 432], 'native_year': 3208},
 {'index': 4412, 'action': 'click', 'point': [511, 432], 'native_year': 3208},
 {'index': 4414, 'action': 'click', 'point': [511, 452], 'native_year': 3208},
 {'index': 4415, 'action': 'click', 'point': [675, 482], 'native_year': 3208},
 {'index': 4417, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3208},
 {'index': 4419, 'action': 'click', 'point': [511, 432], 'native_year': 3209},
 {'index': 4421, 'action': 'click', 'point': [511, 452], 'native_year': 3209},
 {'index': 4422, 'action': 'click', 'point': [675, 482], 'native_year': 3209},
 {'index': 4424, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3209},
 {'index': 4426, 'action': 'click', 'point': [511, 432], 'native_year': 3210},
 {'index': 4428, 'action': 'click', 'point': [511, 452], 'native_year': 3210},
 {'index': 4429, 'action': 'click', 'point': [675, 482], 'native_year': 3210},
 {'index': 4431, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3210},
 {'index': 4433, 'action': 'click', 'point': [511, 432], 'native_year': 3211},
 {'index': 4435, 'action': 'click', 'point': [511, 452], 'native_year': 3211},
 {'index': 4436, 'action': 'click', 'point': [675, 482], 'native_year': 3211}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1100, 1101, 3201, 314152, '2c294d1f65782bc288e32fe749c6769a204777faf4d8a8850f3ffd50b7da0251'),
 (1110, 1111, 3211, 322628, 'c38ade23fd6e6970958caa668f64f999c3b570b850c7fdfe19296aa829bfb10b'))
SAVE_HASHES = {1100: '669f5c67962e59ee820b5cb9c0ca028e55a17b47e6dd0f3ead714f575c1143ec',
 1110: 'e1aa9368c8dd49a3b318f675863362a3a079c4b523c4d6d4577987ea72b12dca'}
TERMINAL_HASH = '28d7a7ffc1c09cc7c7cf01beaee857b33ac3ae80e2250fbb99567e85a971fe0c'
LABELS = {'48': 'Secrets of the Human Brain', '88': 'Transcendent Thought'}
LABS = (((48, 58), (88, 8152)),
 ((48, 67), (88, 5892)),
 ((48, 76), (88, 3325)),
 ((48, 85), (88, 918)),
 ((48, 94), (88, 9433)),
 ((48, 103), (88, 6763)),
 ((48, 112), (88, 4316)),
 ((48, 122), (88, 1731)),
 ((48, 133), (88, 10598)),
 ((48, 144), (88, 8152)),
 ((48, 155), (88, 5762)))
MARKET_ACKS = (4369, 4376, 4383, 4389, 4396, 4403, 4410, 4419, 4426, 4433)
MARKET_TREASURIES = (183290, 186569, 189756, 193261, 196771, 200337, 203683, 207244, 211038, 214884)
MARKET_SETTLED_VALUES = ((1120, 1112, 179986),
 (1121, 1112, 183290),
 (1122, 1112, 186569),
 (1123, 1112, 189756),
 (1124, 1112, 193261),
 (1125, 1112, 196771),
 (1126, 1112, 200337),
 (1127, 1112, 203683),
 (1128, 1112, 207244),
 (1129, 1112, 211038),
 (1130, 1112, 214884))
START = 'campaign-my3201-t1100-verified-map'
FINAL = 'campaign-my3211-t1110-verified-map'
NAMED_SAVE_STAGE = 'save-1110-named'
CONFIRMED_SAVE_STAGE = 'save-1110-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3201.json'
PRIOR_ARCHIVE_SHA = '1e7d5f9069e2b121831fe4730070539d114099ca9f8044d5959dcd80521164f5'
PRIOR_NAMED = 'save-1100-named'
PRIOR_FRAME_SHA = '4d959479bdaa59fb29ea5b0e9dce27b7e2b0925dff5318036861e9ea11ec2e11'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3201-original-four-digit-save-named.private.json',
 'sha256': '4458173b65c68e21bbadd35edf57e5ef9ef86af7ffa0272efe5c1c60a971231b'}
CURRENT_FRAME_SHA = '2f136f028914670d89a1cdaae4c0aa402fc6e2131fbce231862cadc04bcce247'
CONFIRM_FRAME_SHA = 'e8b8559e3783472b1b007a5b63491ecb63b2c8336d705f7ba3eb1b3e6b20bcde'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1110' for year in range(3202, 3212))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3202, 3212)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
DUST_AUDIT = 'campaign-my3211-original-asteroid-dust-clearing-and-recovery-t1110-audit.private.json'
DUST_AUDIT_SHA = '28d95e55540a83a61e9186ab2d5211c6edb13935a1f1f7619b7ed8cf439597f7'
GAP = 'campaign-my3204-original-transport-journal-boundary-and-recovery.private.json'
GAP_SHA = 'c75b8fe83a9467ef7f6e37aee26a9317e29bf7bf0aaabf38b2ebe121f7681cd2'
DRIVER = 'campaign-my3204-original-transport-archive-index-t1110.private.json'
DRIVER_SHA = 'e73696f2f79348ce36ec7aeddaa96a6061b0614529b6eb7cdd00efd9bea36e66'
IDENTITY = 'campaign-my3204-original-deleted-image-boundary.private.json'
IDENTITY_SHA = '6df4ec50800012a2aea70cf815512775b813c2493ae8c80d85cd81b2468f2a16'
RESTORE = 'campaign-my3204-original-stock-runtime-restoration.private.json'
RESTORE_SHA = 'c5d771d49b10cd0855c7ec056161069284b126c8a487f49ea1855c22f528e0bb'
RECOVERY = 'campaign-my3204-original-t1110-verified-image-recovery.private.json'
RECOVERY_SHA = '37f0aec3c8ca68a4a33e2af863ff7983f83ee18413b78019dbdd807578501060'
ONSET = 'campaign-my3201-original-proletarian-knot-asteroid-dust-t1100-audit.private.json'
ONSET_SHA = '7340bb7c74d9e041fe9d0f05bf53ebf07aac1fc1aa1e51db4278a8c3c3f1f584'

ABATED = 'campaign-my3208-original-dust-abated-t1110'
OFFER = 'campaign-my3204-capital-riot-proceed-offer-t1110'
PROCEED = 'campaign-my3204-capital-riot-proceed-selected-t1110'
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (4412, ABATED, 'ok'))
ORDER = ('MY3201', START, *(key for year in range(3202, 3212) for key in (
    MARKETS[year - 3202], *((ABATED,) if year == 3208 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1110',
    *((f'campaign-my{year}-capital-riot-proceed-selected-t1110',) if year != 3204 else ()),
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
            'Expected an owner-only T1110 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 182
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1110 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1110.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1110 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3201, 3212)}, 'Unexpected T1110 settlement range')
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


    audit = pinned(DUST_AUDIT, DUST_AUDIT_SHA)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'dust': project_dust(audit, stages, worlds, files, sealed, journal),
        'recovery': project_recovery(audit, stages, raw, files, sealed, pinned, journal),
    }
    for year in range(3202, 3212):
        for suffix in (('offer',) if year == 3204 else ('offer', 'selected')):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1110'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3211']
    data = witness('MY3211', 'dust-cloud', stem='my3211')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1111, 3211), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3211', 'living-refinery-and-aerospace', stem='my3211', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3211.private.json' and data['source_frame'] == 'my3211-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1111, 3211), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3201-my3211.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3201, 3211)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3201, 3212)), 'Original annual research differs')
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
        if turn == 1100:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4366])]
            result['seam_input'] = seam_input()
        if turn == 1110:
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
    """Check normalized T1110 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1110 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1110 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1110 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3201])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1110 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1110 element')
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
    require(audits.keys() == {'market', 'dust', 'recovery', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1110 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_dust(audits['dust'], stages, worlds)
    validate_recovery(audits['recovery'], stages, doc['original_inputs'])
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3201']['world']
            and stages[FINAL]['world'] == stages['MY3211']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3211']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3211']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3201 + offset}']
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
                == {(1, 35, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3221, 3231), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1112}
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
    for key in ('MY3211', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 214884
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1130, 'stake': 1112},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3211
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
    require((before['native_turn'], before['completed'], before['source']) == (1111, 1110, 'my3211.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 115
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1110.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1110.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4439,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1101, 1100, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3201']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3211']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3211.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1111
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4439 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1110-before.png', before['original_before_sha256']),
                         ('save-1110-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4439-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1110], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1110], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 115, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4439,
        'original_confirm_before_frame': {'name': 'action-4439-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4439 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1110.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4366, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1100 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1100]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1100.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1100 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1100]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4366 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1100],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1100.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1110 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1100 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1110 digest differs')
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


def validate_intakes(witness, world):
    rows = witness['city_stored_intakes']
    require(witness['native_treasuries'] == energies(world)
            and len(rows) == len(world['native']['bases'])
            and [(r['slot'], r['owner'], r['tile']) for r in rows] ==
                [(c['runtime_id'], c['owner'], [c['x'], c['y']]) for c in world['native']['bases']]
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(v) is int for v in r['intake'].values()) for r in rows),
            'Original asteroid stored intake inventory differs')


def project_cadence(audit, receipt, files, sealed):
    prior, current = [source_ref(files, ref) for ref in audit['exact_saves_before_restoration']]
    confirmed = source_ref(files, audit['actual_save'])
    require(prior == PRIOR_INVENTORY and (current['name'], current['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA),
            'Original cadence inventory source differs')
    earlier, later = (sealed(ref['name'])['original_preexisting_saves'] for ref in (prior, current))
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1110, 10))}
    require(len(earlier) == 114 and len(later) == 115 and all(later[name] == value for name, value in earlier.items())
            and set(later) - set(earlier) == {'TRACE1100.SAV'}
            and later['TRACE1100.SAV'] == files['TRACE1100.SAV']
            and scheduled <= later.keys() and set(later) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and 'OAK010.SAV' not in files
            and later['OAK010.SAV'] == audit['foreign_file_byte_exact'] == {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')},
            'Original cadence continuity or foreign member differs')
    result = {'source_sha256': DUST_AUDIT_SHA, 'previous_inventory': prior, 'current_inventory': current,
              'confirmed_receipt': confirmed, 'observed_preexisting_count': len(later),
              'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1110, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate Workshop fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit['source_sha256'] == DUST_AUDIT_SHA and audit['previous_inventory'] == PRIOR_INVENTORY
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['confirmed_receipt']['name'], audit['confirmed_receipt']['sha256']) == ('save-1110.private.json', SAVE_HASHES[1110])
            and (audit['observed_preexisting_count'], audit['scheduled_primary_entries_through_confirmation']) == (115, 112)
            and audit['native_save_cadence'] == {'first_completed_turn': 0, 'last_completed_turn': 1110, 'step': 10}
            and audit['previous_files_byte_exact'] is True and audit['foreign_member_in_seal'] is False
            and audit['foreign_member'] == FOREIGN_SAVE and audit['foreign_member_scope'] == 'separate Workshop fork',
            'Original primary cadence differs')


FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
PRIOR_INVENTORY = {'name': 'campaign-my3201-original-four-digit-save-before.private.json',
                   'sha256': '941893793253bb74643d7bf9cc501dac76c5a5a71cf398263b01f10da1c9499d', 'bytes': 15991}
PENDING_DUST_SHA = '4bd813e567dc1218d9cddc5ad96b86a415e7d965f1bec292f81d53b07df2a71b'
CONTROL_POINTS = ([890, 584], [511, 432], [511, 452], [675, 482])
RECOVERED = 'MY3204'
SPAN_VALUES = ((0, 2506752, True, 0), (2527232, 102400, False, 879), (2813952, 270336, True, 0))


def project_dust(audit, stages, worlds, files, sealed, journal):
    onset = source_ref(files, audit['original_onset_archive_record'])
    require((onset['name'], onset['sha256']) == (ONSET, ONSET_SHA), 'Original asteroid onset audit differs')
    onset_rows = sealed(ONSET)['weather_before_paused_after']
    weather = audit['original_settled_weather']
    require(onset_rows[-1]['native_turn'] == weather[0]['native_turn'] == 1101
            and onset_rows[-1]['stored_global_dust'] == weather[0]['stored_global_dust'] == 7
            and onset_rows[-1]['receipt'] == weather[0]['native_observation']
            and onset_rows[-1]['observed_city_rows'] == weather[0]['observed_intake_rows'],
            'Original continuation weather seam differs')
    require(audit['viewport']['size'] == COORDINATES['viewport_size']
            and audit['ending_research'] == {'target': 48, 'labs': 155}, 'Original dust audit scope differs')
    for entry, year in zip(weather, range(3201, 3212), strict=True):
        stage = stages[f'MY{year}']
        match_boundary(files, f'MY{year}', stage, entry['actual_original_world'])
        if year == 3201:
            require(entry['native_observation']['name'] not in files,
                    'Original overlap weather should cite the earlier sealed audit')
            continue
        ref = source_ref(files, entry['native_observation'])
        direct = sealed(ref['name'])
        world = worlds[stage['world']]['native']
        require((direct['native_turn'], direct['checkpoint_sha256'], direct['frame_sha256'], direct['session_sha256'],
                 direct['original_executable_sha256'], direct['global_stored_dust_word'])
                == (stage['native']['turn'], stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'],
                    SESSION_SHA, CAMPAIGN_PROVENANCE['executable_sha256'], entry['stored_global_dust'])
                and [[c['city_name'], c['tile'], c['stored_intakes'], c['native_city']['runtime_id']]
                     for c in direct['original_gaian_cities']] == entry['observed_intake_rows']
                and all(c['native_city'] == native_city(world, 1, c['tile']) for c in direct['original_gaian_cities']),
                'Original settled dust and city receipt differs')
        stage['source']['oak-haze-native_sha256'] = ref['sha256']

    notice = audit['original_abated_notice']
    stage = stages[ABATED]
    match_boundary(files, ABATED, stage, notice['pending_world'], notice['frame'])
    before = source_ref(files, notice['exact_clicked_frame'])
    sealed(before['name'], binary=True)
    ref = source_ref(files, notice['actual_pending_dust'])
    direct = sealed(ref['name'])
    require(ref['sha256'] == PENDING_DUST_SHA and notice['observed_button'] == NOTICE_OK
            and normalize_action(notice['measured_click']) == journal[4412]
            and (direct['native_turn'], direct['checkpoint_sha256'], direct['frame_sha256'])
                == (1108, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256']),
            'Original pending dust notice or click differs')
    stage['paint'] = [measured(f'headline-{i}', p) for i, p in enumerate(notice['painted_headlines'])]
    stage['paint'].append(row('ok', 'OK', NOTICE_OK))
    stage['intake_witness'] = dust_fields(direct)
    stage['source'].update(dust_audit_sha256=DUST_AUDIT_SHA, dust_cloud_sha256=ref['sha256'],
                           ack_before_frame_sha256=before['sha256'])
    result = {'source_sha256': DUST_AUDIT_SHA, 'onset': onset, 'settled_weather': weather, 'pending_dust_source': ref,
              'notice': {'stage': ABATED, 'frame': notice['frame'], 'before_frame': before, 'index': 4412,
                         'point': journal[4412]['point']}}
    validate_dust(result, stages, worlds)
    return result


def validate_dust(audit, stages, worlds):
    require(audit['source_sha256'] == DUST_AUDIT_SHA and (audit['onset']['name'], audit['onset']['sha256']) == (ONSET, ONSET_SHA),
            'Original dust source differs')
    for entry, year, value in zip(audit['settled_weather'], range(3201, 3212), (7, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0), strict=True):
        stage = stages[f'MY{year}']
        ref, world = (entry[key] for key in ('native_observation', 'actual_original_world'))
        expect = [['Children of Earth', [0, 38], [42, 2, 3 if value else 4], 35],
                  ['Resplendent Oak', [4, 38], [33, 2, 2 if value else 3], 36]]
        require(entry['native_turn'] == stage['native']['turn'] == year - 2100 and entry['stored_global_dust'] == value
                and ref['name'] == f'my{year}.oak-haze-native.private.json'
                and ref['sha256'] == ('8aa8e9b49fc5cd836f152871076144c5f1786d8649bc81674270a7a758097acc'
                                     if year == 3201 else stage['source']['oak-haze-native_sha256'])
                and (world['name'], world['sha256']) == (f'my{year}.private.json', stage['source']['checkpoint_sha256'])
                and entry['observed_intake_rows'] == expect, 'Original settled dust phase differs')
    stage, notice = stages[ABATED], audit['notice']
    witness = stage['intake_witness']
    validate_intakes(witness, worlds[stage['world']])
    require((stage['native']['turn'], stage['native']['modal']) == (1108, 1)
            and witness['stored_dust_cloud_word'] == 0
            and [(c['tile'], c['intake']['energy']) for c in witness['city_stored_intakes'] if c['owner'] == 1]
                == [([0, 38], 3), ([4, 38], 2)]
            and (audit['pending_dust_source']['name'], audit['pending_dust_source']['sha256'])
                == (ABATED + '.dust-cloud.private.json', PENDING_DUST_SHA)
            and stage['source']['dust_cloud_sha256'] == PENDING_DUST_SHA and stage['source']['dust_audit_sha256'] == DUST_AUDIT_SHA
            and (notice['stage'], notice['index'], notice['point'], notice['frame']['name'], notice['before_frame']['name'])
                == (ABATED, 4412, [511, 432], frame_name(ABATED), 'action-4412-before.png')
            and notice['frame']['sha256'] == stage['source']['frame_sha256']
            and notice['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] != notice['frame']['sha256']
            and stage['paint'] == [
                row('headline-0', 'DUST CLOUDS HAVE ABATED; ENERGY PRODUCTION HAS RETURNED TO', [389, 293, 803, 308]),
                row('headline-1', 'NORMAL.', [389, 313, 437, 325]), row('ok', 'OK', NOTICE_OK)],
            'Original pending zero dust, energy or notice differs')


# Both exact source frames were measured with the original riot paint reader.
RECOVERY_RIOT_PAINT = (
    ('notice', 'PSYCH CHAPLAIN', [168, 251, 856, 548], 'dialog', 'painted-outline'),
    ('notice-title', 'PSYCH CHAPLAIN', [451, 266, 570, 276], 'text', 'glyph-pixels'),
    ('notice-image', None, [178, 287, 378, 407], 'image', 'painted-frame'),
    ('riot-line', 'DRONE RIOTS AT CHILDREN OF EARTH! NON-ESSENTIAL BASE FUNCTIONS', [390, 293, 814, 305], 'text', 'glyph-pixels'),
    ('riot-continuation', 'SUSPENDED.', [390, 313, 469, 328], 'text', 'glyph-pixels'),
    ('zoom', 'ZOOM TO BASE CONTROL', [183, 420, 838, 440], 'button', 'painted-control'),
    ('zoom-label', 'ZOOM TO BASE CONTROL', [186, 424, 335, 436], 'text', 'glyph-pixels'),
    ('proceed', 'PROCEED', [183, 442, 838, 462], 'button', 'painted-control'),
    ('proceed-label', 'PROCEED', [187, 446, 244, 458], 'text', 'glyph-pixels'),
    ('no-popup', 'DON’T SHOW AS POPUP', [184, 472, 508, 492], 'button', 'painted-control'),
    ('no-popup-label', 'DON’T SHOW AS POPUP', [274, 476, 422, 491], 'text', 'glyph-pixels'),
    ('ok', 'OK', [514, 472, 838, 492], 'button', 'painted-control'),
    ('ok-label', 'OK', [666, 476, 685, 488], 'text', 'glyph-pixels'),
)


def recovery_riot_views(frames):
    layout = []
    for key, digest, message, focus, control in (
        ('original_riot_offer', '5a8775d33ae41fb6da15b19ac3d9c0d35720929f0236214a9640828f55fd814b',
         10, 'zoom', 'proceed'),
        ('last_physical_button_frame', '67dc71f10ca4f6d3bb7732810b9cbe79e339fc9334e77f7e00f79f03ff035a63',
         11, 'proceed', 'ok'),
    ):
        require(frames[key]['sha256'] == digest, 'Original measured riot paint source differs')
        paint = [dict(zip(('id', 'label', 'bounds', 'role', 'measurement'), row, strict=True))
                 for row in RECOVERY_RIOT_PAINT]
        for item in paint:
            if item['id'] in ('zoom', 'proceed'):
                item['selected'] = item['id'] == focus
        layout.append({'frame': frames[key], 'transport_message': message, 'control': control, 'paint': paint})
    return layout


def project_transport(gap, index, files, sealed, journal):
    refs = index['original_control_receipts']
    controls = []
    observed_targets = []
    for message, point, indexed, legacy in zip(range(8, 12), CONTROL_POINTS, refs,
                                                gap['original_lower_level_transport_receipts'], strict=True):
        artifact = legacy['artifact']
        attachment = indexed['identical_archive_attachment']
        ref = {'name': attachment, 'sha256': indexed['sha256'], 'bytes': artifact['bytes']}
        source_ref(files, ref)
        observed = legacy['observed']
        require(indexed['original_basename'] == artifact['name'] == f'control-message-{message}.json'
                and indexed['sha256'] == artifact['sha256']
                and attachment == f'campaign-my3204-actual-original-transport-control-message-{message}-t1110.private.json'
                and sealed(attachment) == observed and observed['ok'] is True and observed['point'] == point,
                'Original accepted transport receipt differs')
        observed_targets.append(observed['target'])
        controls.append({'message': message, 'source': ref, 'point': point, 'accepted': True,
                         'verified_same_original_window': True})
    require(all(target == observed_targets[0] for target in observed_targets)
            and observed_targets[0]['origin'] == [0, 0], 'Original transport target or viewport origin differs')
    for control, idx in zip(controls[:2], (4381, 4383), strict=True):
        require(journal[idx]['point'] == control['point'], 'Original transport and journal overlap differs')
        control['journal_index'] = idx
    return controls


def project_recovery(audit, stages, raw, files, sealed, pinned, journal):
    gap_ref, index_ref = (source_ref(files, audit[k]) for k in ('exact_transport_gap', 'transport_archive_index'))
    require((gap_ref['name'], gap_ref['sha256'], index_ref['name'], index_ref['sha256'])
            == (GAP, GAP_SHA, DRIVER, DRIVER_SHA), 'Original recovery audit links differ')
    gap, index = pinned(GAP, GAP_SHA), pinned(DRIVER, DRIVER_SHA)
    require(gap['actual_original_dismissals_journal_unavailable'] is True
            and gap['actual_original_turn_complete_repeated'] is False
            and gap['actual_native_turn'] == 1104, 'Original observer gap scope differs')
    tail = gap['actual_existing_journal_tail']
    require([entry['index'] for entry in tail] == [4381, 4382, 4383, 4384]
            and all(entry['action'] == 'decision-required' for entry in tail[1::2])
            and all(normalize_action(entry) == journal[entry['index']] for entry in tail[::2]),
            'Original surviving journal boundary differs')
    controls = project_transport(gap, index, files, sealed, journal)
    frames = {k: source_ref(files, gap[k]) for k in ('original_riot_offer', 'original_proceed_focused', 'last_physical_button_frame')}
    for ref in frames.values():
        sealed(ref['name'], binary=True)

    identity_ref, restore_ref = (source_ref(files, gap[key]) for key in ('after_image_identity_attestation', 'stock_disk_restoration'))
    require((identity_ref['name'], identity_ref['sha256'], restore_ref['name'], restore_ref['sha256'])
            == (IDENTITY, IDENTITY_SHA, RESTORE, RESTORE_SHA), 'Original recovery identity sources differ')
    identity = pinned(IDENTITY, IDENTITY_SHA)
    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    require(identity['executable_sha256'] == executable and identity['session_sha256'] == SESSION_SHA
            and identity['missing_expected_runtime_executable'] is True and identity['original_game_input_sent'] is False
            and identity['last_observed_game_frame_sha256'] == frames['original_riot_offer']['sha256'],
            'Original stock identity attestation differs')
    spans = [{k: entry[k] for k in ('file_offset', 'bytes', 'sha256', 'stock_bytes_exact', 'disagreements')}
             for entry in identity['immutable_mapped_region_comparisons']]
    restore = pinned(RESTORE, RESTORE_SHA)
    restoration = {k: restore[k] for k in ('restored_count', 'originally_present_paths_preserved', 'save_files_unchanged',
                                           'previous_sealed_save_sha256',
                                           'retained_custom_map_sha256', 'restored_disk_executable_sha256')}
    restoration['withheld_path_count'] = len(restore['withheld'])
    stage = stages[RECOVERED]
    checkpoint = source_ref(files, audit['same_process_new_settled_checkpoint'])
    match_boundary(files, RECOVERED, stage, checkpoint)
    handoff = pinned(RECOVERY, RECOVERY_SHA)
    recovery_frame = RECOVERY.removesuffix('.private.json') + '.png'
    sealed(recovery_frame, binary=True)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'],
             handoff['exact_primary_world_sha256'], handoff['original_restoration_sha256'],
             handoff['original_observer_recovery_sha256'], handoff['original_frame_sha256'])
            == (1104, 1103, executable, checkpoint['sha256'], RESTORE_SHA, GAP_SHA, files[recovery_frame]['sha256']),
            'Original observer recovery handoff differs')
    samples = []
    for label, ref in zip(('a', 'b'), gap['independently_equal_complete_settled_worlds'], strict=True):
        source_ref(files, ref)
        evidence = sealed(ref['name'])
        require(evidence['fresh_sample'] == label and evidence['direct_original_session_sha256'] == SESSION_SHA
                and evidence['actual_last_original_input_journal']['index'] == 4384
                and evidence['actual_native_world'] == raw[RECOVERED], 'Original independently sampled complete settled world differs')
        frame = source_ref(files, {'name': Path(evidence['frame']).name, 'sha256': evidence['frame_sha256']})
        sealed(frame['name'], binary=True)
        samples.append({'receipt': ref, 'frame': frame, 'world': stage['world']})
    stage['source']['original_recovery_sha256'] = RECOVERY_SHA
    result = {'source_sha256': DUST_AUDIT_SHA, 'gap_receipt': gap_ref, 'driver_index': index_ref, 'transport_controls': controls,
              'observed_journal_tail': [{'index': entry['index'], 'action': entry['action']} for entry in tail],
              'riot_frames': frames, 'riot_views': recovery_riot_views(frames),
              'identity_receipt': identity_ref, 'mapped_spans': spans,
              'restoration_receipt': restore_ref, 'restoration': restoration,
              'handoff': {'name': RECOVERY, 'sha256': RECOVERY_SHA}, 'stage': RECOVERED,
              'checkpoint': checkpoint, 'independent_samples': samples, 'next_turn_complete_index': 4387}
    validate_recovery(result, stages, list(journal.values()))
    return result


def validate_recovery(audit, stages, actions):
    for key, name, digest in (('gap_receipt', GAP, GAP_SHA), ('driver_index', DRIVER, DRIVER_SHA),
                              ('identity_receipt', IDENTITY, IDENTITY_SHA), ('restoration_receipt', RESTORE, RESTORE_SHA),
                              ('handoff', RECOVERY, RECOVERY_SHA)):
        require((audit[key]['name'], audit[key]['sha256']) == (name, digest), 'Original recovery source differs')
    require(audit['source_sha256'] == DUST_AUDIT_SHA and audit['stage'] == RECOVERED,
            'Original recovery audit scope differs')
    require(audit['riot_views'] == recovery_riot_views(audit['riot_frames']), 'Original measured riot paint differs')
    expected_tail = ((4381, 'turn-complete'), (4382, 'decision-required'), (4383, 'click'), (4384, 'decision-required'))
    require([(r['index'], r['action']) for r in audit['observed_journal_tail']] == list(expected_tail),
            'Original surviving journal tail differs')
    journal = {entry['index']: entry for entry in actions}
    for control, message, point in zip(audit['transport_controls'], range(8, 12), CONTROL_POINTS, strict=True):
        expected = {'message', 'point', 'accepted', 'verified_same_original_window', 'source'}
        require(control.keys() == (expected | {'journal_index'} if message < 10 else expected)
                and control['message'] == message and control['point'] == point and control['accepted'] is True
                and control['verified_same_original_window'] is True
                and control['source']['name'] == f'campaign-my3204-actual-original-transport-control-message-{message}-t1110.private.json'
                and SHA256.fullmatch(control['source']['sha256']), 'Original accepted transport scope differs')
        if message < 10:
            ordinal = {8: 4381, 9: 4383}[message]
            require(control['journal_index'] == ordinal and journal[ordinal]['point'] == point,
                    'Original journal and transport overlap differs')
    require([a['index'] for a in actions if 4381 <= a['index'] <= 4387] == [4381, 4383, 4387]
            and audit['next_turn_complete_index'] == 4387
            and journal[4387] == {'index': 4387, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3204},
            'Original unrepeated settled continuation or journal gap differs')
    frames = audit['riot_frames']
    require((frames['original_riot_offer']['name'], frames['original_riot_offer']['sha256']) ==
            (frame_name(OFFER), stages[OFFER]['source']['frame_sha256']), 'Original riot offer differs')
    require(frames['original_proceed_focused']['name'] == frame_name(PROCEED)
            and frames['last_physical_button_frame']['name'] == 'action-4385-before.png'
            and frames['last_physical_button_frame']['sha256'] == frames['original_proceed_focused']['sha256'],
            'Original Proceed paint-only pre-click frame differs')
    for span, expected in zip(audit['mapped_spans'], SPAN_VALUES, strict=True):
        require(span.keys() == {'file_offset', 'bytes', 'sha256', 'stock_bytes_exact', 'disagreements'}
                and tuple(span[k] for k in ('file_offset', 'bytes', 'stock_bytes_exact', 'disagreements')) == expected
                and SHA256.fullmatch(span['sha256']), 'Original mapped span result differs')
    restore = audit['restoration']
    require(restore.keys() == {'restored_count', 'originally_present_paths_preserved', 'save_files_unchanged',
                              'withheld_path_count', 'previous_sealed_save_sha256', 'retained_custom_map_sha256',
                              'restored_disk_executable_sha256'}
            and (restore['restored_count'], restore['originally_present_paths_preserved'], restore['save_files_unchanged'],
                 restore['withheld_path_count']) == (1652, 182, 123, 1)
            and restore['previous_sealed_save_sha256'] == SAVES[0][-1]
            and restore['restored_disk_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and SHA256.fullmatch(restore['retained_custom_map_sha256']), 'Original stock restoration differs')
    stage = stages[RECOVERED]
    require(stage['native'] == {'turn': 1104, 'modal': 0, 'base_count': 37, 'unit_count': 1722}
            and (audit['checkpoint']['name'], audit['checkpoint']['sha256'])
                == ('my3204.private.json', stage['source']['checkpoint_sha256'])
            and stage['source']['original_recovery_sha256'] == RECOVERY_SHA,
            'Original recovered native checkpoint differs')
    for label, sample in zip(('a', 'b'), audit['independent_samples'], strict=True):
        stem = f'campaign-my3204-deleted-image-observed-settled-hud-{label}'
        require(sample['receipt']['name'] == stem + '.private.json' and sample['frame']['name'] == stem + '.png'
                and sample['world'] == stage['world']
                and all(SHA256.fullmatch(sample[k]['sha256']) for k in ('receipt', 'frame')),
                'Original independent settled sample differs')


if __name__ == '__main__':
    main()
