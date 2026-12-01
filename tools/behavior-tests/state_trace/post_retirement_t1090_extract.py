"""Project and validate the owner-sealed original Crossfire T1080–T1090 continuation."""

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
from state_trace.post_retirement_t960_extract import validate_intakes
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import validate_workers
from state_trace.post_retirement_t1010_extract import original_grid

MANIFEST_SHA = '0c5065d6bf75c9d0c0c5a471bbe13a09f0b0aeff49a00c150abfd7f5b01bc2fa'
FOLLOW_ON_SHA = 'ed94c1e643569b80a25f7356cefbda43af91b761671f2358de526d802c9bb5ba'
TAR_SHA = 'da38d4940494966a675509e4b35566b335c129ecc3be9e6d35173ec408f6b737'
MARKET_AUDIT = 'campaign-my3191-hive-market-original-t1090-audit.private.json'
MARKET_AUDIT_SHA = 'ed8a9666e93dca494ec8b8df20e13746784c39c06e512e3892419efc18a99490'
SAVE_NAMED = 'campaign-my3191-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '19f3fbd931284709536442ca32bbc59f01c713fa17439abf30711896a68578ce'
SAVE_BEFORE = 'campaign-my3191-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'f9596629bbd3b478b2989dc4fdbb42430ae8705bfef9fc1e794af4cf6fc9b505'
SAVE_HANDOFF = 'campaign-my3181-original-t1090-save-handoff.private.json'
SAVE_HANDOFF_SHA = '1259f7f153121d4ae11330650877c0ad385c7f13ffe8ad962e94ec91e2053062'
NAMED = {'campaign-my3181-t1080-verified-map': (1081, 0, 40, 1838),
 'campaign-my3182-capital-riot-proceed-offer-t1090': (1082, 1, 40, 1841),
 'campaign-my3182-capital-riot-proceed-selected-t1090': (1082, 1, 40, 1841),
 'campaign-my3182-hive-market-initiative-notice-t1090': (1081, 1, 40, 1841),
 'campaign-my3183-capital-riot-proceed-offer-t1090': (1083, 1, 40, 1848),
 'campaign-my3183-capital-riot-proceed-selected-t1090': (1083, 1, 40, 1848),
 'campaign-my3183-hive-market-initiative-notice-t1090': (1082, 1, 40, 1848),
 'campaign-my3184-capital-riot-proceed-offer-t1090': (1084, 1, 40, 1855),
 'campaign-my3184-capital-riot-proceed-selected-t1090': (1084, 1, 40, 1855),
 'campaign-my3184-hive-market-initiative-notice-t1090': (1083, 1, 40, 1855),
 'campaign-my3185-capital-riot-proceed-offer-t1090': (1085, 1, 40, 1865),
 'campaign-my3185-capital-riot-proceed-selected-t1090': (1085, 1, 40, 1865),
 'campaign-my3185-hive-market-initiative-notice-t1090': (1084, 1, 40, 1865),
 'campaign-my3186-capital-riot-proceed-offer-t1090': (1086, 1, 40, 1877),
 'campaign-my3186-capital-riot-proceed-selected-t1090': (1086, 1, 40, 1877),
 'campaign-my3186-hive-market-initiative-notice-t1090': (1085, 1, 40, 1877),
 'campaign-my3187-capital-riot-proceed-offer-t1090': (1087, 1, 40, 1874),
 'campaign-my3187-capital-riot-proceed-selected-t1090': (1087, 1, 40, 1874),
 'campaign-my3187-hive-market-initiative-notice-t1090': (1086, 1, 40, 1874),
 'campaign-my3188-capital-riot-proceed-offer-t1090': (1088, 1, 40, 1885),
 'campaign-my3188-capital-riot-proceed-selected-t1090': (1088, 1, 40, 1885),
 'campaign-my3188-hive-market-initiative-notice-t1090': (1087, 1, 40, 1885),
 'campaign-my3188-original-hole-of-aspiration-hail-t1090': (1088, 1, 40, 1885),
 'campaign-my3189-capital-riot-proceed-offer-t1090': (1089, 1, 40, 1906),
 'campaign-my3189-capital-riot-proceed-selected-t1090': (1089, 1, 40, 1906),
 'campaign-my3189-hive-market-initiative-notice-t1090': (1088, 1, 40, 1906),
 'campaign-my3190-capital-riot-proceed-offer-t1090': (1090, 1, 40, 1929),
 'campaign-my3190-capital-riot-proceed-selected-t1090': (1090, 1, 40, 1929),
 'campaign-my3190-hive-market-initiative-notice-t1090': (1089, 1, 40, 1929),
 'campaign-my3191-capital-riot-proceed-offer-t1090': (1091, 1, 40, 1953),
 'campaign-my3191-capital-riot-proceed-selected-t1090': (1091, 1, 40, 1953),
 'campaign-my3191-hive-market-initiative-notice-t1090': (1090, 1, 40, 1953),
 'campaign-my3191-t1090-verified-map': (1091, 0, 40, 1953),
 'save-1090-confirmed': (1091, 0, 40, 1953),
 'save-1090-named': (1091, 1, 40, 1953)}
SETTLED_COUNTS = ((40, 1838),
 (40, 1841),
 (40, 1848),
 (40, 1855),
 (40, 1865),
 (40, 1877),
 (40, 1874),
 (40, 1885),
 (40, 1906),
 (40, 1929),
 (40, 1953))
INPUTS = [{'index': 4213, 'action': 'click', 'point': [437, 512], 'native_year': 3181},
 {'index': 4214, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3181},
 {'index': 4216, 'action': 'click', 'point': [511, 432], 'native_year': 3182},
 {'index': 4218, 'action': 'click', 'point': [511, 452], 'native_year': 3182},
 {'index': 4219, 'action': 'click', 'point': [675, 482], 'native_year': 3182},
 {'index': 4221, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3182},
 {'index': 4223, 'action': 'click', 'point': [511, 432], 'native_year': 3183},
 {'index': 4225, 'action': 'click', 'point': [511, 452], 'native_year': 3183},
 {'index': 4226, 'action': 'click', 'point': [675, 482], 'native_year': 3183},
 {'index': 4228, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3183},
 {'index': 4230, 'action': 'click', 'point': [511, 432], 'native_year': 3184},
 {'index': 4232, 'action': 'click', 'point': [511, 452], 'native_year': 3184},
 {'index': 4233, 'action': 'click', 'point': [675, 482], 'native_year': 3184},
 {'index': 4235, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3184},
 {'index': 4237, 'action': 'click', 'point': [511, 432], 'native_year': 3185},
 {'index': 4239, 'action': 'click', 'point': [511, 452], 'native_year': 3185},
 {'index': 4240, 'action': 'click', 'point': [675, 482], 'native_year': 3185},
 {'index': 4242, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3185},
 {'index': 4244, 'action': 'click', 'point': [511, 432], 'native_year': 3186},
 {'index': 4246, 'action': 'click', 'point': [511, 452], 'native_year': 3186},
 {'index': 4247, 'action': 'click', 'point': [675, 482], 'native_year': 3186},
 {'index': 4249, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3186},
 {'index': 4251, 'action': 'click', 'point': [511, 432], 'native_year': 3187},
 {'index': 4253, 'action': 'click', 'point': [511, 452], 'native_year': 3187},
 {'index': 4254, 'action': 'click', 'point': [675, 482], 'native_year': 3187},
 {'index': 4256, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3187},
 {'index': 4258, 'action': 'click', 'point': [511, 432], 'native_year': 3188},
 {'index': 4260, 'action': 'click', 'point': [511, 432], 'native_year': 3188},
 {'index': 4262, 'action': 'click', 'point': [511, 452], 'native_year': 3188},
 {'index': 4263, 'action': 'click', 'point': [675, 482], 'native_year': 3188},
 {'index': 4265, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3188},
 {'index': 4267, 'action': 'click', 'point': [511, 432], 'native_year': 3189},
 {'index': 4269, 'action': 'click', 'point': [511, 452], 'native_year': 3189},
 {'index': 4270, 'action': 'click', 'point': [675, 482], 'native_year': 3189},
 {'index': 4272, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3189},
 {'index': 4274, 'action': 'click', 'point': [511, 432], 'native_year': 3190},
 {'index': 4276, 'action': 'click', 'point': [511, 452], 'native_year': 3190},
 {'index': 4277, 'action': 'click', 'point': [675, 482], 'native_year': 3190},
 {'index': 4279, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3190},
 {'index': 4281, 'action': 'click', 'point': [511, 432], 'native_year': 3191},
 {'index': 4283, 'action': 'click', 'point': [511, 452], 'native_year': 3191},
 {'index': 4284, 'action': 'click', 'point': [675, 482], 'native_year': 3191}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1080, 1081, 3181, 323580, '912f470710476213094050ed93b436d5c8dfd513e5ada572dee91323bc9391d7'),
 (1090, 1091, 3191, 329560, '36725510b674a37107c202cde78bb1905db2859c848d9247cbcd4a476bd16f33'))
SAVE_HASHES = {1080: '560e8ba9354946d899717c38effd8754ff2208c2c1296e13a6e1fda4c324269b',
 1090: '279580b9f8bff1ec0aef8ec4c69a2a17bd2950fc7e33ee6801bfd27a838bc23c'}
TERMINAL_HASH = '48fbdb47bba00e8ee0daf4929c540aa6d18de60b13fe337aaef4c7711b90c128'
LABELS = {'14': 'Frictionless Surfaces', '88': 'Transcendent Thought'}
LABS = (((14, 121), (88, 8830)),
 ((14, 132), (88, 7754)),
 ((14, 143), (88, 7175)),
 ((14, 154), (88, 6389)),
 ((14, 165), (88, 5621)),
 ((14, 176), (88, 4933)),
 ((14, 187), (88, 4134)),
 ((14, 198), (88, 3388)),
 ((14, 209), (88, 2687)),
 ((14, 220), (88, 1757)),
 ((14, 231), (88, 919)))
MARKET_ACKS = (4216, 4223, 4230, 4237, 4244, 4251, 4258, 4267, 4274, 4281)
MARKET_TREASURIES = (105605, 109527, 113329, 117221, 121160, 124964, 128861, 132766, 136617, 140474)
MARKET_SETTLED_VALUES = ((1100, 1072, 101725),
 (1101, 1072, 105605),
 (1102, 1072, 109527),
 (1103, 1072, 113329),
 (1104, 1072, 117221),
 (1105, 1072, 121160),
 (1106, 1072, 124964),
 (1107, 1072, 128861),
 (1108, 1072, 132766),
 (1109, 1072, 136617),
 (1110, 1072, 140474))
START = 'campaign-my3181-t1080-verified-map'
FINAL = 'campaign-my3191-t1090-verified-map'
NAMED_SAVE_STAGE = 'save-1090-named'
CONFIRMED_SAVE_STAGE = 'save-1090-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3181.json'
PRIOR_ARCHIVE_SHA = '8388316d7e76a6e186a0cf86807db3cabf11b1537a2cc8183b49dcb281579aab'
PRIOR_NAMED = 'save-1080-named'
PRIOR_FRAME_SHA = 'c34d742c73b675ec8bff48459c0fbb70f18b047cb1547430f93476ff64440f7d'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3181-original-four-digit-save-named.private.json',
 'sha256': '05a47763c02207d41d6eba7d5074dedbdd732d76527b11a697ee053db21cf494'}
CURRENT_FRAME_SHA = 'a1ed4bb6075c75dcd619f3149195068a65710ec4871e6537e2a7c42311672aae'
CONFIRM_FRAME_SHA = '5c15754fe12b80617939ba724012dcb5ef6e6e027ac17e50f568a3c0e556c4dc'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1090' for year in range(3182, 3192))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3182, 3192)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
HAIL_AUDIT = 'campaign-my3191-original-hole-of-aspiration-hail-t1090-audit.private.json'
HAIL_AUDIT_SHA = 'ed748c213671ea8c26bca05b3ec94cf6edadecb9d9e9e6b847ac682de4aaa229'

HAIL = 'campaign-my3188-original-hole-of-aspiration-hail-t1090'
HAIL_STAGES = ('MY3187', MARKETS[6], HAIL, 'MY3188', 'MY3189', 'MY3190', 'MY3191')
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (4260, HAIL, 'ok'))
ORDER = ('MY3181', START, *(key for year in range(3182, 3192) for key in (
    MARKETS[year - 3182], *((HAIL,) if year == 3188 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1090',
    f'campaign-my{year}-capital-riot-proceed-selected-t1090', f'MY{year}',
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
            'Expected an owner-only T1090 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 163
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1090 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1090.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1090 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3181, 3192)}, 'Unexpected T1090 settlement range')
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


    audit = pinned(HAIL_AUDIT, HAIL_AUDIT_SHA)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'hail': project_hail(audit, stages, worlds, raw, files, sealed, journal),
    }
    for year in range(3182, 3192):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1090'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3191']
    data = witness('MY3191', 'dust-cloud', stem='my3191')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1091, 3191), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3191', 'living-refinery-and-aerospace', stem='my3191', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3191.private.json' and data['source_frame'] == 'my3191-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1091, 3191), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3181-my3191.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3181, 3191)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3181, 3192)), 'Original annual research differs')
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
        if turn == 1080:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4213])]
            result['seam_input'] = seam_input()
        if turn == 1090:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
            result['save_cadence'] = project_cadence(audit, sealed(SAVE_BEFORE), receipt, files)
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
    """Check normalized T1090 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1090 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1090 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1090 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3181])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1090 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1090 element')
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
    require(audits.keys() == {'market', 'hail', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1090 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_hail(audits['hail'], stages, worlds)
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3181']['world']
            and stages[FINAL]['world'] == stages['MY3191']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3191']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3191']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3181 + offset}']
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
    for key, year, treasury in zip(MARKETS, range(3201, 3211), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1072}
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
    for key in ('MY3191', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 140474
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1110, 'stake': 1072},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3191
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
    require((before['native_turn'], before['completed'], before['source']) == (1091, 1090, 'my3191.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 113
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1090.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1090.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4287,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1081, 1080, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3181']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3191']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3191.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1091
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4287 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1090-before.png', before['original_before_sha256']),
                         ('save-1090-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4287-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1090], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1090], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 113, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4287,
        'original_confirm_before_frame': {'name': 'action-4287-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4287 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1090.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4213, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1080 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1080]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1080.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1080 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1080]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4213 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1080],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1080.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1090 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1080 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1090 digest differs')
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


SOLAR_ITEM = {'id': 3, 'name': 'Solar Collector', 'item_bit': 64}
SOLAR_COUNTS = (9, 9, 7, 7, 7, 7, 7)
SOLAR_TILES = ((0, 6), (3, 5))
ITEMS_INDEX = TILE_COLUMNS.index('items')
RADIUS = [[1, 7], [2, 6], [3, 7], [2, 8], [1, 9], [0, 8], [39, 7], [0, 6], [1, 5], [3, 5], [3, 9],
          [39, 9], [39, 5], [2, 4], [4, 6], [4, 8], [2, 10], [0, 10], [38, 8], [38, 6], [0, 4]]
SITE_SHA = '67fd1460740c8a6324da98a62792989e043e9ab7240bfdcdf80da55f15a4e414'
FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}


def validate_solar_rows(entries):
    require(tuple(tuple(p['tile']) for p in entries) == SOLAR_TILES, 'Original affected Solar locations differ')
    for entry in entries:
        rows = entry['original_rows']
        require(len(rows) == len(HAIL_STAGES)
                and all(len(r) == len(TILE_COLUMNS) and r[1:3] == entry['tile'] for r in rows)
                and [bool(r[ITEMS_INDEX] & 64) for r in rows] == entry['solar_item_present']
                    == [True, True, False, False, False, False, False]
                and rows[0] == rows[1]
                and [a ^ b for a, b in zip(rows[1], rows[2], strict=True)]
                    == [64 if i == ITEMS_INDEX else 0 for i in range(len(TILE_COLUMNS))],
                'Original measured Solar-loss boundary differs')


def verify_solar_grids(grids, audit):
    sets = [{site for site, data in grid.items() if data[ITEMS_INDEX] & 64} for grid in grids]
    require(tuple(map(len, sets)) == SOLAR_COUNTS and sets[0] == sets[1]
            and all(sites == sets[2] for sites in sets[2:])
            and sets[1] - sets[2] == set(SOLAR_TILES) and not sets[2] - sets[1]
            and audit['whole_map_solar_counts'] == list(SOLAR_COUNTS), 'Original whole-map Solar census differs')
    entries = audit['exact_affected_tiles']
    validate_solar_rows(entries)
    require(all(p['original_rows'] == [grid[tuple(p['tile'])] for grid in grids] for p in entries),
            'Original affected rows differ from full native grids')


def project_hail(audit, stages, worlds, raw, files, sealed, journal):
    grids = [original_grid(raw[k]['world_tiles']) for k in HAIL_STAGES]
    verify_solar_grids(grids, audit)
    return project_hail_metadata(audit, stages, worlds, grids, files, sealed, journal)


def project_hail_metadata(audit, stages, worlds, grids, files, sealed, journal):
    require(audit['viewport']['size'] == COORDINATES['viewport_size']
            and (audit['world_site'], audit['owner'], audit['native_city_slot']) == ([1, 7], 2, 25)
            and audit['other_hidden_item_or_non_solar_state_mechanism'] is None, 'Original hail scope differs')
    ref = source_ref(files, audit['original_named_site_read'])
    require(ref['name'] == HAIL + '.native-hail-site.private.json' and ref['sha256'] == SITE_SHA,
            'Original named-site receipt differs')
    data = sealed(ref['name'])
    source = stages[HAIL]['source']
    require((data['source'], data['source_sha256'], data['frame_sha256']) ==
            (HAIL + '.private.json', source['checkpoint_sha256'], source['frame_sha256']),
            'Original named-site source differs')
    before, after = (source_ref(files, audit[k]) for k in ('original_clicked_frame', 'following_original_frame'))
    for frame in (before, after):
        sealed(frame['name'], binary=True)
    require(normalize_action(audit['actual_OK']) == journal[4260] and audit['original_OK_bounds'] == NOTICE_OK,
            'Original hail acknowledgment differs')
    stage = stages[HAIL]
    stage['paint'] = [measured(f'headline-{i}', p) for i, p in enumerate(audit['original_hail_message'])]
    stage['paint'].append(row('ok', 'OK', NOTICE_OK))
    stage['source'].update(hail_audit_sha256=HAIL_AUDIT_SHA, hail_site_sha256=ref['sha256'],
                           ack_before_frame_sha256=before['sha256'], following_frame_sha256=after['sha256'])
    stage['original_builders'] = {'current_original_cities': [{'city_name': data['native_city_title'], 'city': data['native_city']}]}
    phases = []
    radius = data['original_radius_tiles']
    require(radius == RADIUS, 'Original measured radius differs')
    for key, entry, grid in zip(HAIL_STAGES, audit['native_observations'], grids, strict=True):
        current = stages[key]
        match_boundary(files, key, current, entry['world'], entry['frame'])
        current['scoped_tiles'] = [dict(zip(TILE_COLUMNS, grid[tile], strict=True)) for tile in SOLAR_TILES]
        phases.append({'stage': key, **entry, 'city': native_city(worlds[current['world']]['native'], 2, [1, 7]),
                       'radius_rows': [grid[tuple(tile)] for tile in radius]})
    result = {'source_sha256': HAIL_AUDIT_SHA, 'native_radius_source': ref, 'world_site': data['original_world_tile'],
              'native_city_slot': data['native_city']['runtime_id'], 'site_native_turn': data['native_turn'],
              'city_name': data['native_city_title'], 'ordered_sources': phases, 'radius_tiles': radius, 'tile_columns': TILE_COLUMNS,
              'solar_item': audit['solar_item'], 'whole_map_solar_presence_count': audit['whole_map_solar_counts'],
              'exact_removed_solar_rows': audit['exact_affected_tiles'],
              'other_simultaneous_tile_item_changes': audit['other_simultaneous_tile_item_changes'],
              'original_acknowledgement': {'index': 4260, 'point': journal[4260]['point'], 'before_frame': before, 'following_view': after}}
    validate_hail(result, stages, worlds)
    return result


def validate_hail(audit, stages, worlds):
    require(audit['source_sha256'] == HAIL_AUDIT_SHA and audit['native_radius_source']['sha256'] == SITE_SHA
            and audit['native_radius_source']['name'] == HAIL + '.native-hail-site.private.json'
            and (audit['world_site'], audit['native_city_slot'], audit['site_native_turn'], audit['city_name'])
                == ([1, 7], 25, 1088, 'Hole of Aspiration')
            and audit['radius_tiles'] == RADIUS and audit['tile_columns'] == TILE_COLUMNS
            and audit['solar_item'] == SOLAR_ITEM and audit['whole_map_solar_presence_count'] == list(SOLAR_COUNTS)
            and audit['other_simultaneous_tile_item_changes'] == 506, 'Original hail audit scope differs')
    tiles = audit['exact_removed_solar_rows']
    validate_solar_rows(tiles)
    for i, (key, entry, turn) in enumerate(zip(
        HAIL_STAGES, audit['ordered_sources'], (1087, 1087, 1088, 1088, 1089, 1090, 1091), strict=True,
    )):
        stage = stages[key]
        city = native_city(worlds[stage['world']]['native'], 2, [1, 7])
        require(entry['stage'] == key and entry['native_turn'] == stage['native']['turn'] == turn
                and entry['city'] == city and city['runtime_id'] == 25
                and entry['world']['name'] == source_stem(key) + '.private.json'
                and entry['frame']['name'] == frame_name(key)
                and entry['world']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['frame']['sha256'] == stage['source']['frame_sha256']
                and [row[1:3] for row in entry['radius_rows']] == RADIUS
                and all(len(row) == len(TILE_COLUMNS) for row in entry['radius_rows']),
                'Original hail phase world, source or measured radius differs')
        radius = {tuple(row[1:3]): row for row in entry['radius_rows']}
        rows = [p['original_rows'][i] for p in tiles]
        require(rows == [radius[tile] for tile in SOLAR_TILES]
                and stage['scoped_tiles'] == [dict(zip(TILE_COLUMNS, row, strict=True)) for row in rows],
                'Original hail radius and scoped tile rows differ')
    stage = stages[HAIL]
    ack = audit['original_acknowledgement']
    require((ack['index'], ack['point'], ack['before_frame']['name'], ack['following_view']['name']) ==
                (4260, [511, 432], 'action-4260-before.png', 'pending-4261.png')
            and ack['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] != stage['source']['frame_sha256']
            and ack['following_view']['sha256'] == stage['source']['following_frame_sha256']
            and stage['source']['hail_audit_sha256'] == HAIL_AUDIT_SHA and stage['source']['hail_site_sha256'] == SITE_SHA
            and stage['original_builders'] == {'current_original_cities': [{
                'city_name': 'Hole of Aspiration', 'city': audit['ordered_sources'][2]['city']}]}
            and stage['paint'] == [
                row('headline-0', 'SEVERE HAIL STORMS DESTROY ALL SOLAR COLLECTORS NEAR HOLE OF', [389, 293, 798, 308]),
                row('headline-1', 'ASPIRATION!', [388, 313, 460, 328]), row('ok', 'OK', NOTICE_OK)],
            'Original hail paint, city or acknowledgment differs')


def project_cadence(audit, before, receipt, files):
    inventory = before['original_preexisting_saves']
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1090, 10))}
    inventory_source = source_ref(files, audit['terminal_original_file_inventory'])
    save_source = source_ref(files, audit['original_primary_save'])
    require(scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and 'TRACE1090.SAV' not in inventory and inventory['TRACE1080.SAV'] == files['TRACE1080.SAV']
            and audit['observed_unchanged_external_member'] == inventory['OAK010.SAV'] == {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')}
            and 'OAK010.SAV' not in files, 'Original save cadence or external-member metadata differs')
    result = {'source_sha256': HAIL_AUDIT_SHA, 'current_inventory': inventory_source, 'confirmed_save_receipt': save_source,
              'observed_preexisting_count': len(inventory), 'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1090, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate Workshop fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit['source_sha256'] == HAIL_AUDIT_SHA
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['confirmed_save_receipt']['name'], audit['confirmed_save_receipt']['sha256'])
                == ('save-1090.private.json', SAVE_HASHES[1090])
            and (audit['observed_preexisting_count'], audit['scheduled_primary_entries_through_confirmation']) == (113, 110)
            and audit['native_save_cadence'] == {'first_completed_turn': 0, 'last_completed_turn': 1090, 'step': 10}
            and audit['previous_files_byte_exact'] is True and audit['foreign_member_in_seal'] is False
            and audit['foreign_member'] == FOREIGN_SAVE and audit['foreign_member_scope'] == 'separate Workshop fork',
            'Original primary cadence differs')


if __name__ == '__main__':
    main()
